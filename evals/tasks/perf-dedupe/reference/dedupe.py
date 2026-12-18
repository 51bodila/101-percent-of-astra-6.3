"""Find groups of customer records that belong to the same person.

The CRM merge tool reads these groups and merges each one into a single
customer, so the shape and order of the output matter.
"""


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


def find_duplicate_groups(records):
    """Return groups of ids of records that are the same customer.

    Two records match when they share a normalized email or a normalized
    phone. Matching is transitive: if A matches B by email and B matches C by
    phone, then A, B and C are one group. Empty emails and phones never match
    anything.

    Each group lists ids in the order the records appear in `records`, and
    groups are ordered by the position of their first record. Records without
    any match are left out.

    Runs in roughly linear time: each record is linked to the first record
    with the same email and the first record with the same phone, and the
    links are joined with a union-find.
    """
    parent = list(range(len(records)))

    def find(x):
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    def union(a, b):
        root_a, root_b = find(a), find(b)
        if root_a != root_b:
            # Keep the smaller position as the root.
            if root_a < root_b:
                parent[root_b] = root_a
            else:
                parent[root_a] = root_b

    first_with_email = {}
    first_with_phone = {}
    for i, record in enumerate(records):
        email = normalize_email(record.get("email"))
        if email:
            j = first_with_email.setdefault(email, i)
            if j != i:
                union(i, j)
        phone = normalize_phone(record.get("phone"))
        if phone:
            j = first_with_phone.setdefault(phone, i)
            if j != i:
                union(i, j)

    members = {}
    for i in range(len(records)):
        members.setdefault(find(i), []).append(i)
    # Positions are added in increasing order, so each group is already in
    # record order; sort the groups by their first record.
    groups = sorted((group for group in members.values() if len(group) > 1), key=lambda group: group[0])
    return [[records[k]["id"] for k in group] for group in groups]
