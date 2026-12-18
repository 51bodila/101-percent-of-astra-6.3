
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


GOOD = b'name,email,phone\nAlice Johnson,alice.johnson@example.com,+1 555 0100\nBob Smith,bob.smith@example.com,+1 555 0101\nCarol White,,+1 555 0102\nDan Brown,dan.brown(at)example.com,+1 555 0103\nEve Davis,eve.davis@example.com,\n'
EXCEL = b'\xef\xbb\xbfname;email;phone\r\nM\xc3\xbcller, Hans;hans.mueller@example.de;+49 30 5555 0104\r\nSophie Laurent;sophie.laurent@example.fr;+33 1 5555 0105\r\nKowalski, Jan;;+48 22 5555 0106\r\nInes Garc\xc3\xada;ines.garcia@example.es;+34 91 555 0109\r\n'
CRM = b'name,email,phone,notes\n"Smith, Anna",anna.smith@example.com,+44 20 7946 0958,"Prefers email, not calls"\n\n"O\'Brien, Liam",liam.obrien@example.ie,+353 1 555 0100,"Met at the Dublin fair.\nFollow up in March, maybe April."\nChen Wei,chen.wei@example.cn,+86 10 5555 0101,\n\n"Rossi, Marco",marco.rossi@example.it,"+39 06 5555 0110","VIP, call before 10"\n\n'
PARTNER = b' Name,E-mail ,PHONE\r\nPriya Patel,priya.patel@example.in,+91 22 5555 0102\r\nJonas Berg ,jonas.berg@example.se, +46 8 555 0103\r\nAmara Okafor,amara.okafor@example.ng,+234 1 555 0111\r\n'


class CustomerSampleFiles(unittest.TestCase):
    def test_good_template_unchanged(self):
        contacts, skipped = run_import(GOOD, "good.csv")
        self.assertEqual(contacts, [
            ("Alice Johnson", "alice.johnson@example.com", "+1 555 0100"),
            ("Bob Smith", "bob.smith@example.com", "+1 555 0101"),
            ("Eve Davis", "eve.davis@example.com", ""),
        ])
        self.assertEqual(skipped, [(4, "missing email"), (5, "invalid email")])

    def test_excel_export_contacts(self):
        contacts, _ = run_import(EXCEL, "excel_export.csv")
        self.assertEqual(contacts, [
            ("M\u00fcller, Hans", "hans.mueller@example.de", "+49 30 5555 0104"),
            ("Sophie Laurent", "sophie.laurent@example.fr", "+33 1 5555 0105"),
            ("Ines Garc\u00eda", "ines.garcia@example.es", "+34 91 555 0109"),
        ])

    def test_excel_export_reports_row_without_email(self):
        _, skipped = run_import(EXCEL, "excel_export.csv")
        self.assertEqual(skipped, [(4, "missing email")])

    def test_crm_notes_export_contacts(self):
        contacts, _ = run_import(CRM, "crm_notes_export.csv")
        self.assertEqual(contacts, [
            ("Smith, Anna", "anna.smith@example.com", "+44 20 7946 0958"),
            ("O'Brien, Liam", "liam.obrien@example.ie", "+353 1 555 0100"),
            ("Chen Wei", "chen.wei@example.cn", "+86 10 5555 0101"),
            ("Rossi, Marco", "marco.rossi@example.it", "+39 06 5555 0110"),
        ])

    def test_crm_notes_export_blank_lines_are_not_reported(self):
        _, skipped = run_import(CRM, "crm_notes_export.csv")
        self.assertEqual(skipped, [])

    def test_partner_list_contacts(self):
        contacts, skipped = run_import(PARTNER, "partner_list.csv")
        self.assertEqual(contacts, [
            ("Priya Patel", "priya.patel@example.in", "+91 22 5555 0102"),
            ("Jonas Berg", "jonas.berg@example.se", "+46 8 555 0103"),
            ("Amara Okafor", "amara.okafor@example.ng", "+234 1 555 0111"),
        ])
        self.assertEqual(skipped, [])


if __name__ == "__main__":
    unittest.main()
