# contacts-import

Imports customer contact lists (CSV) into our address book.

    python import_cli.py samples/good.csv

`import_contacts(path)` in `importer.py` returns the imported contacts and the
rows it skipped (line number in the file and the reason). A file has a name,
email and phone column. Rows without an email, or with an email that has no
`@`, are skipped.

`samples/good.csv` is our own template. The other files in `samples/` came from
customers.

Run the tests:

    python -m unittest discover -s tests -t .
