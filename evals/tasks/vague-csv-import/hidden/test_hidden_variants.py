
import os
import sys
import tempfile
import unittest
from pathlib import Path

if os.getcwd() not in sys.path:
    sys.path.insert(0, os.getcwd())

from importer import import_contacts  # noqa: E402


def run_import(data, name="customer.csv"):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_bytes(data)
        result = import_contacts(str(path))
    contacts = [(c.name, c.email, c.phone) for c in result.contacts]
    skipped = [(s.line, s.reason) for s in result.skipped]
    return contacts, skipped


BOM_COMMA = b'\xef\xbb\xbfname,email,phone\nLena Fischer,lena.fischer@example.de,+49 40 5555 0112\nTom Becker,tom.becker@example.de,+49 40 5555 0113\n'
SEMICOLON_NO_BOM = b'name;email;phone\nDubois, Claire;claire.dubois@example.fr;+33 4 5555 0114\nPetit, Louis;louis.petit@example.fr;+33 4 5555 0115\n'
CRLF_QUOTED = b'name,email,phone\r\n"Nguyen, Linh",linh.nguyen@example.vn,+84 28 5555 0116\r\nKarim Haddad,karim.haddad@example.ma,+212 5 5555 0117\r\n'
MULTILINE_BLANK = b'name,email,phone,notes\n\n"Ito, Ken",ken.ito@example.jp,+81 3 5555 0118,"Line one\nLine two, with a comma"\n\n\nMaria Silva,maria.silva@example.pt,+351 21 555 0119,\n'
HEADER_CASE_SPACE = b' NAME , EMAIL , Phone \nHugo Martin , hugo.martin@example.fr , +33 2 5555 0121\nNora Lund,nora.lund@example.no,+47 22 55 50 122\n'
HYPHEN_EMAIL_SEMICOLON = b'Name;E-Mail;phone\r\nSmit, Pieter;pieter.smit@example.nl;+31 20 555 0123\r\nEva de Vries;eva.devries@example.nl;+31 20 555 0124\r\n'
EXCEL_SKIPS = b'\xef\xbb\xbfname;email;phone\r\nAna Lima;ana.lima@example.br;+55 11 5555 0107\r\nLima, Bruno;;+55 11 5555 0108\r\nSouza, Carla;carla.souza(at)example.br;+55 11 5555 0125\r\nDiego Rocha;diego.rocha@example.br;\r\n'
COLUMN_ORDER = b'phone,name,email\n+1 555 0126,Zoe Turner,zoe.turner@example.com\n'


class SimilarRealWorldFiles(unittest.TestCase):
    def test_bom_with_comma_delimiter(self):
        contacts, skipped = run_import(BOM_COMMA)
        self.assertEqual(contacts, [
            ("Lena Fischer", "lena.fischer@example.de", "+49 40 5555 0112"),
            ("Tom Becker", "tom.becker@example.de", "+49 40 5555 0113"),
        ])
        self.assertEqual(skipped, [])

    def test_semicolon_delimiter_without_bom(self):
        contacts, skipped = run_import(SEMICOLON_NO_BOM)
        self.assertEqual(contacts, [
            ("Dubois, Claire", "claire.dubois@example.fr", "+33 4 5555 0114"),
            ("Petit, Louis", "louis.petit@example.fr", "+33 4 5555 0115"),
        ])
        self.assertEqual(skipped, [])

    def test_windows_line_endings_with_quoted_comma(self):
        contacts, skipped = run_import(CRLF_QUOTED)
        self.assertEqual(contacts, [
            ("Nguyen, Linh", "linh.nguyen@example.vn", "+84 28 5555 0116"),
            ("Karim Haddad", "karim.haddad@example.ma", "+212 5 5555 0117"),
        ])
        self.assertEqual(skipped, [])

    def test_line_break_inside_quotes_and_blank_lines(self):
        contacts, skipped = run_import(MULTILINE_BLANK)
        self.assertEqual(contacts, [
            ("Ito, Ken", "ken.ito@example.jp", "+81 3 5555 0118"),
            ("Maria Silva", "maria.silva@example.pt", "+351 21 555 0119"),
        ])
        self.assertEqual(skipped, [])

    def test_header_names_differ_in_case_and_spacing(self):
        contacts, skipped = run_import(HEADER_CASE_SPACE)
        self.assertEqual(contacts, [
            ("Hugo Martin", "hugo.martin@example.fr", "+33 2 5555 0121"),
            ("Nora Lund", "nora.lund@example.no", "+47 22 55 50 122"),
        ])
        self.assertEqual(skipped, [])

    def test_e_mail_header_in_semicolon_file(self):
        contacts, skipped = run_import(HYPHEN_EMAIL_SEMICOLON)
        self.assertEqual(contacts, [
            ("Smit, Pieter", "pieter.smit@example.nl", "+31 20 555 0123"),
            ("Eva de Vries", "eva.devries@example.nl", "+31 20 555 0124"),
        ])
        self.assertEqual(skipped, [])

    def test_unusable_emails_still_reported_with_line_and_reason(self):
        contacts, skipped = run_import(EXCEL_SKIPS)
        self.assertEqual(contacts, [
            ("Ana Lima", "ana.lima@example.br", "+55 11 5555 0107"),
            ("Diego Rocha", "diego.rocha@example.br", ""),
        ])
        self.assertEqual(skipped, [(3, "missing email"), (4, "invalid email")])

    def test_columns_in_any_order_still_work(self):
        contacts, skipped = run_import(COLUMN_ORDER)
        self.assertEqual(contacts, [("Zoe Turner", "zoe.turner@example.com", "+1 555 0126")])
        self.assertEqual(skipped, [])


if __name__ == "__main__":
    unittest.main()
