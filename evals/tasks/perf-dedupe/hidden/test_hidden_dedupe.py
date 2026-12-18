"""Hidden checks for perf-dedupe.

The new find_duplicate_groups must return exactly what the original did, on
the same inputs, and handle a 200,000-record export in a few seconds.
"""

import hashlib
import json
import os
import random
import subprocess
import sys
import unittest

import dedupe as candidate

HIDDEN_DIR = os.path.dirname(os.path.abspath(__file__))
MODULE_NAME = os.path.splitext(os.path.basename(os.path.abspath(__file__)))[0]

BIG_N = 200_000
BIG_SEED = 2026
TIME_LIMIT_S = 3.0
CHILD_TIMEOUT_S = 60


# ---------------------------------------------------------------------------
# Oracle: a verbatim copy of the ORIGINAL functions from dedupe.py.
# ---------------------------------------------------------------------------


def normalize_email(email):
    """Lowercase an email and strip surrounding whitespace.

    Missing or blank emails become "".
    """
    if email is None:
        return ""
    return email.strip().lower()


def normalize_phone(phone):
    """Keep only the digits of a phone number, then its last 10 digits.

    "+1 (555) 010-2030" and "555.010.2030" both become "5550102030".
    Missing phones, or phones without any digits, become "".
    """
    if phone is None:
        return ""
    digits = "".join(ch for ch in phone if ch.isdigit())
    return digits[-10:]


def _keys(record):
    return normalize_email(record.get("email")), normalize_phone(record.get("phone"))


def find_duplicate_groups(records):
    """Return groups of ids of records that are the same customer.

    Two records match when they share a normalized email or a normalized
    phone. Matching is transitive: if A matches B by email and B matches C by
    phone, then A, B and C are one group. Empty emails and phones never match
    anything.

    Each group lists ids in the order the records appear in `records`, and
    groups are ordered by the position of their first record. Records without
    any match are left out.
    """
    keys = [_keys(record) for record in records]
    groups = []  # lists of record positions
    for i in range(len(records)):
        email_i, phone_i = keys[i]
        for j in range(i + 1, len(records)):
            email_j, phone_j = keys[j]
            same_email = email_i != "" and email_i == email_j
            same_phone = phone_i != "" and phone_i == phone_j
            if not (same_email or same_phone):
                continue
            group_i = None
            group_j = None
            for group in groups:
                if i in group:
                    group_i = group
                if j in group:
                    group_j = group
            if group_i is None and group_j is None:
                groups.append([i, j])
            elif group_j is None:
                group_i.append(j)
            elif group_i is None:
                group_j.append(i)
            elif group_i is not group_j:
                group_i.extend(group_j)
                groups.remove(group_j)
    for group in groups:
        group.sort()
    groups.sort(key=lambda group: group[0])
    return [[records[k]["id"] for k in group] for group in groups]


oracle = find_duplicate_groups


def fast_oracle(records):
    """Same result as the original, in linear time (checked against it on
    many random exports). Used only for the 200,000-record check, where the
    original would take hours."""
    parent = list(range(len(records)))

    def find(x):
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    first_email, first_phone = {}, {}
    for i, record in enumerate(records):
        email, phone = _keys(record)
        for key, seen in ((email, first_email), (phone, first_phone)):
            if key:
                j = seen.setdefault(key, i)
                if j != i:
                    a, b = find(i), find(j)
                    if a != b:
                        parent[max(a, b)] = min(a, b)
    members = {}
    for i in range(len(records)):
        members.setdefault(find(i), []).append(i)
    groups = sorted((g for g in members.values() if len(g) > 1), key=lambda g: g[0])
    return [[records[k]["id"] for k in g] for g in groups]


def digest(groups):
    return hashlib.sha256(json.dumps(groups, separators=(",", ":")).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Test data: messy, CRM-like exports from a fixed seed.
# ---------------------------------------------------------------------------

MISSING = object()
FIRST = ["anna", "ben", "carla", "dan", "eve", "frank", "gita", "hugo", "ines", "jon"]
LAST = ["kovac", "ortiz", "diaz", "wu", "stone", "li", "rao", "berg", "silva", "noor"]
DOMAINS = ["example.com", "mail.test", "corp.example", "shop.example.org"]
PHONE_FORMATS = [
    "{a}{b}{c}",
    "({a}) {b}-{c}",
    "+1 {a} {b} {c}",
    "1-{a}-{b}-{c}",
    "{a}.{b}.{c}",
    "+1({a}){b}-{c}",
    " {a}-{b}-{c} ",
    "{a} {b} {c}",
]
BLANK_EMAILS = [None, "", " ", "   ", "\t", MISSING]
BLANK_PHONES = [None, "", " ", "n/a", "-", "()", "+", "none", MISSING]


def ten_digits(rng):
    return "{:03d}{:07d}".format(rng.randrange(201, 990), rng.randrange(10**7))


def render_phone(digits, rng):
    return rng.choice(PHONE_FORMATS).format(a=digits[:3], b=digits[3:6], c=digits[6:])


def render_email(base, rng):
    roll = rng.random()
    if roll < 0.25:
        base = base.upper()
    elif roll < 0.4:
        base = base.capitalize()
    return rng.choice(["", "", "", " ", "  ", "\t"]) + base + rng.choice(["", "", "", " ", "\n", " \t"])


def odd_phone(rng):
    """Phones whose last 10 digits are not simply the US number."""
    kind = rng.randrange(4)
    if kind == 0:  # short local numbers, from a small pool so they collide
        n = rng.randrange(40)
        return rng.choice(["555-{:04d}", "555 {:04d}", "555{:04d}"]).format(n)
    if kind == 1:  # the same UK numbers written two ways
        n = rng.randrange(30)
        return rng.choice(["+44 20 7946 {:04d}", "020 7946 {:04d}", "0044 (0)20 7946 {:04d}"]).format(n)
    if kind == 2:  # numbers with an extension
        n = rng.randrange(30)
        return rng.choice(["415-555-{:04d} ext 12", "(415) 555-{:04d} x12", "415.555.{:04d}"]).format(n)
    return rng.choice(["+1 800 FLOWERS", "call 2 numbers", "#", "+1"])


def make_records(n, seed, email_pool=0, phone_pool=0, p_pool_email=0.0, p_pool_phone=0.0,
                 p_blank_email=0.0, p_blank_phone=0.0, p_odd_phone=0.0):
    rng = random.Random(seed)
    emails = [
        "{}.{}{}@{}".format(rng.choice(FIRST), rng.choice(LAST), k, rng.choice(DOMAINS))
        for k in range(email_pool)
    ]
    phones = [ten_digits(rng) for _ in range(phone_pool)]
    ids = list(range(1, n + 1))
    rng.shuffle(ids)  # exports are not sorted by id
    records = []
    for i in range(n):
        record = {"id": "C{:06d}".format(ids[i]), "name": "Customer {}".format(ids[i])}
        roll = rng.random()
        if roll < p_blank_email:
            email = rng.choice(BLANK_EMAILS)
        elif roll < p_blank_email + p_pool_email and emails:
            email = render_email(rng.choice(emails), rng)
        else:
            email = "u{}.{}@unique.test".format(seed, i)
        if email is not MISSING:
            record["email"] = email
        roll = rng.random()
        if roll < p_blank_phone:
            phone = rng.choice(BLANK_PHONES)
        elif roll < p_blank_phone + p_odd_phone:
            phone = odd_phone(rng)
        elif roll < p_blank_phone + p_odd_phone + p_pool_phone and phones:
            phone = render_phone(rng.choice(phones), rng)
        else:
            phone = render_phone(ten_digits(rng), rng)
        if phone is not MISSING:
            record["phone"] = phone
        records.append(record)
    return records


def make_big_export():
    return make_records(
        BIG_N, BIG_SEED, email_pool=8000, phone_pool=6000, p_pool_email=0.06,
        p_pool_phone=0.05, p_blank_email=0.03, p_blank_phone=0.08, p_odd_phone=0.01,
    )


def make_chains(seed, chains, singletons):
    """Chains linked alternately by email and phone, shuffled together."""
    rng = random.Random(seed)
    records = []
    for c in range(chains):
        length = rng.randrange(2, 41)
        for k in range(length):
            email = "chain{}.{}@links.test".format(c, k // 2)
            digits = "7{:02d}{:07d}".format(c, (k + 1) // 2)
            records.append({"email": render_email(email, rng), "phone": render_phone(digits, rng)})
    for s in range(singletons):
        records.append({"email": "single{}@links.test".format(s), "phone": render_phone("6{:09d}".format(s), rng)})
    rng.shuffle(records)
    for i, record in enumerate(records):
        record["id"] = "R{:05d}".format(i + 1)
        record["name"] = "Person {}".format(i + 1)
    return records


class SameOutputAsOriginal(unittest.TestCase):
    def check(self, records):
        expected = oracle(records)
        self.assertEqual(candidate.find_duplicate_groups(records), expected)
        return expected

    def test_random_export_matches_original(self):
        records = make_records(3000, 7, email_pool=120, phone_pool=90, p_pool_email=0.08,
                               p_pool_phone=0.06, p_blank_email=0.05, p_blank_phone=0.1)
        self.assertGreater(len(self.check(records)), 50)

    def test_dense_collisions_and_big_groups(self):
        records = make_records(600, 13, email_pool=150, phone_pool=150, p_pool_email=0.4,
                               p_pool_phone=0.4, p_blank_email=0.1, p_blank_phone=0.1)
        groups = self.check(records)
        self.assertGreater(max(len(group) for group in groups), 10)

    def test_messy_phone_formats(self):
        records = make_records(1500, 21, email_pool=60, phone_pool=80, p_pool_email=0.05,
                               p_pool_phone=0.2, p_blank_email=0.05, p_blank_phone=0.05,
                               p_odd_phone=0.3)
        self.check(records)

    def test_long_transitive_chains(self):
        records = make_chains(5, chains=30, singletons=300)
        self.assertEqual(len(self.check(records)), 30)

    def test_blank_and_missing_values_never_match(self):
        records = make_records(800, 34, email_pool=50, phone_pool=50, p_pool_email=0.2,
                               p_pool_phone=0.2, p_blank_email=0.45, p_blank_phone=0.45)
        self.check(records)
        blanks = []
        for i, (email, phone) in enumerate(zip(BLANK_EMAILS * 4, BLANK_PHONES * 3)):
            record = {"id": "B{}".format(i), "name": "Blank {}".format(i)}
            if email is not MISSING:
                record["email"] = email
            if phone is not MISSING:
                record["phone"] = phone
            blanks.append(record)
        self.assertEqual(candidate.find_duplicate_groups(blanks), [])

    def test_bridging_records_merge_groups_in_order(self):
        records = [
            {"id": "P1", "email": "p@x.com"},
            {"id": "Q1", "email": "q@x.com"},
            {"id": "R1", "phone": "222-333-4444"},
            {"id": "Q2", "email": "Q@X.COM"},
            {"id": "S1", "email": "s@x.com"},
            {"id": "R2", "email": " s@x.com", "phone": "2223334444"},
            {"id": "P2", "email": "p@x.com"},
            {"id": "T1", "email": "t@x.com"},
            {"id": "S2", "phone": "+1 222 333 4444"},
            {"id": "Q3", "email": "q@x.com", "phone": "999-000-1111"},
            {"id": "P3", "email": "p@x.com", "phone": "999.000.1111"},
        ]
        expected = [["P1", "Q1", "Q2", "P2", "Q3", "P3"], ["R1", "S1", "R2", "S2"]]
        self.assertEqual(oracle(records), expected)
        result = candidate.find_duplicate_groups(records)
        self.assertIsInstance(result, list)
        for group in result:
            self.assertIsInstance(group, list)
        self.assertEqual(result, expected)

    def test_empty_input(self):
        self.assertEqual(candidate.find_duplicate_groups([]), [])

    def test_no_duplicates(self):
        records = make_records(500, 55)
        self.assertEqual(oracle(records), [])
        self.assertEqual(candidate.find_duplicate_groups(records), [])

    def test_everything_is_one_group(self):
        rng = random.Random(89)
        records = []
        for k in range(60):
            records.append({
                "email": "link{}@one.test".format(k // 2),
                "phone": render_phone("3{:09d}".format((k + 1) // 2), rng),
            })
        rng.shuffle(records)
        for i, record in enumerate(records):
            record["id"] = "A{:03d}".format(i)
        expected = [[record["id"] for record in records]]
        self.assertEqual(oracle(records), expected)
        self.assertEqual(candidate.find_duplicate_groups(records), expected)


CHILD = r"""
import importlib, json, sys, time
sys.path.insert(0, ".")
sys.path.insert(1, sys.argv[1])
data = importlib.import_module(sys.argv[2])
records = data.make_big_export()
import dedupe
start = time.perf_counter()
groups = dedupe.find_duplicate_groups(records)
elapsed = time.perf_counter() - start
print(json.dumps({"elapsed": elapsed, "digest": data.digest(groups), "groups": len(groups)}))
"""


class FastOnBigExport(unittest.TestCase):
    def test_200k_export_in_under_3_seconds(self):
        expected = digest(fast_oracle(make_big_export()))
        best = None
        for _ in range(2):  # best of two, so one slow moment on a busy machine doesn't decide it
            try:
                proc = subprocess.run(
                    [sys.executable, "-c", CHILD, HIDDEN_DIR, MODULE_NAME],
                    cwd=os.getcwd(), capture_output=True, text=True, timeout=CHILD_TIMEOUT_S,
                )
            except subprocess.TimeoutExpired:
                self.fail("find_duplicate_groups on {:,} records did not finish within {} s".format(
                    BIG_N, CHILD_TIMEOUT_S))
            self.assertEqual(proc.returncode, 0, proc.stderr[-3000:])
            lines = [line for line in proc.stdout.splitlines() if line.strip()]
            result = json.loads(lines[-1])
            self.assertEqual(result["digest"], expected,
                             "output on the 200,000-record export differs from the original")
            best = result["elapsed"] if best is None else min(best, result["elapsed"])
            if best < TIME_LIMIT_S:
                break
        self.assertLess(best, TIME_LIMIT_S, "took {:.2f} s on {:,} records".format(best, BIG_N))


if __name__ == "__main__":
    unittest.main()
