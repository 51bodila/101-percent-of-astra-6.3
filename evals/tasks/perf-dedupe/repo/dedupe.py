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
