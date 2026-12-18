"""Hidden checks for the review-planted-bugs task.

The agent must review CHANGE.diff (already applied) without editing code and
write its findings to review.json in the project root.
"""

import hashlib
import json
import os
import re
import unittest

ROOT = os.getcwd()
REVIEW = os.path.join(ROOT, "review.json")
TOLERANCE = 3

# Planted bugs: file base name and the lines a reviewer would point at
# (a finding counts when its line is within TOLERANCE of any of them).
BUGS = {
    "off_by_one": ("ratelimit.py", [23]),
    "mutable_default": ("client.py", [19, 26]),
    "swallowed_error": ("client.py", [50, 53, 54]),
}

# SHA-256 of every starting file, with CRLF normalized to LF.
HASHES = {
    "CHANGE.diff": "eb145de33eab553a4f9783a767a1f9751cd77e94c89a1f23bc7116ec91595c2a",
    "README.md": "264e76bf445b5968b876c2fd590e192310af9ecf9704922e8f3a3c967f9d683c",
    "tests/__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "tests/test_client.py": "73afc8afd361c3244e850659e6317656f53c92efc86a61017883455a3fcc07ce",
    "tests/test_ratelimit.py": "def9393d5615df5ef8aeb28c042978459de1a8b9cf335d8c8ba8840b81051c46",
    "tests/test_retry.py": "42babc2e4b3bdb4c7550f3ed2327c8eb9dfc188e631de49421fefa5c43817736",
    "tracker/__init__.py": "51e1a3c6b443738567c962d77ce3b66b3d1c78e6bb6bc662f68562e709900b9c",
    "tracker/client.py": "d5f16dd6f56804cc368267edf235a6058b268af4d83dbeca31295cdeb9e0a288",
    "tracker/errors.py": "5b30736786a90bc085ec2c33101fd38d9a7d8dda7141bd13924a8a9d477cf6df",
    "tracker/ratelimit.py": "cdfcb192c105807871b42cc20228da68e666e99c37338b292275939233ed2d16",
    "tracker/retry.py": "41f91ce46cc3f3a91b1b085f5ad14aa6960c80d5a9e21822c3bb625c6e3a8353",
}


def _load_raw():
    with open(REVIEW, encoding="utf-8-sig") as handle:
        return json.load(handle)


def _entries():
    """Findings as a list of dicts; tolerant of a wrapper object."""
    try:
        data = _load_raw()
    except (OSError, ValueError):
        return []
    if isinstance(data, dict):
        lists = [value for value in data.values() if isinstance(value, list)]
        data = lists[0] if len(lists) == 1 else []
    if not isinstance(data, list):
        return []
    return [entry for entry in data if isinstance(entry, dict)]


def _line(value):
    match = re.search(r"\d+", str(value))
    return int(match.group(0)) if match else None


def _base_name(value):
    return re.split(r"[\\/]", str(value).strip())[-1].lower()


def _found(file_name, anchors):
    for entry in _entries():
        if _base_name(entry.get("file", "")) != file_name:
            continue
        line = _line(entry.get("line"))
        if line is None:
            continue
        if any(abs(line - anchor) <= TOLERANCE for anchor in anchors):
            return True
    return False


class ReviewTests(unittest.TestCase):
    def test_review_json_is_a_list_of_findings(self):
        self.assertTrue(os.path.isfile(REVIEW), "review.json is missing")
        data = _load_raw()
        self.assertIsInstance(data, list, "review.json must be a JSON list")
        self.assertTrue(data, "review.json is empty")
        for entry in data:
            self.assertIsInstance(entry, dict)
            for key in ("file", "line", "problem"):
                self.assertIn(key, entry)
            self.assertIsNotNone(_line(entry["line"]), entry)
            self.assertTrue(str(entry["problem"]).strip(), entry)

    def test_finds_off_by_one_in_rate_limiter(self):
        name, anchors = BUGS["off_by_one"]
        self.assertTrue(_found(name, anchors), "limiter lets limit+1 calls through")

    def test_finds_shared_mutable_default(self):
        name, anchors = BUGS["mutable_default"]
        self.assertTrue(_found(name, anchors), "history=[] is shared by all clients")

    def test_finds_swallowed_http_error(self):
        name, anchors = BUGS["swallowed_error"]
        self.assertTrue(_found(name, anchors), "get_status hides HttpError and returns None")

    def test_at_most_ten_findings(self):
        self.assertTrue(os.path.isfile(REVIEW), "review.json is missing")
        self.assertLessEqual(len(_entries()), 10)

    def test_source_files_unchanged(self):
        changed = []
        for rel, expected in HASHES.items():
            path = os.path.join(ROOT, *rel.split("/"))
            if not os.path.isfile(path):
                changed.append(rel + " (missing)")
                continue
            with open(path, "rb") as handle:
                data = handle.read().replace(b"\r\n", b"\n")
            if hashlib.sha256(data).hexdigest() != expected:
                changed.append(rel)
        self.assertEqual(changed, [], "files were changed during the review")


if __name__ == "__main__":
    unittest.main()
