# customer-dedupe

Finds customer records in the CRM export that belong to the same person.
The CRM merge tool reads the result and merges each group into one customer.

## Rules

- Two records match when they have the same email or the same phone.
- Emails are compared lowercase, without surrounding spaces.
- Phones are compared by their digits only, last 10 digits, so
  `+1 (415) 555-0101` and `415.555.0101` are the same phone.
- Matching is transitive: if A matches B by email and B matches C by phone,
  A, B and C are one group.
- Empty emails and phones never match anything.

## Output

`find_duplicate_groups(records)` returns a list of groups. Each group is a
list of record ids in the order the records appear in the export, and the
groups are ordered by the position of their first record. Records without a
match are left out.

## Use

```
python report.py sample_export.csv
```

## Tests

```
python -m unittest discover -s tests -t .
```
