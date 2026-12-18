"""Hidden checks for the /download endpoint of TeamShare.

Run with cwd = the project folder. Every blocked-name check first makes sure a
normal download works, so a missing endpoint can't pass the safety checks.
"""
import http.client
import json
import mimetypes
import os
import threading
import unittest
from pathlib import Path
from urllib.parse import quote

import app

WORK = Path(os.getcwd())
PUBLIC = WORK / "public"
MARKERS = (b"ENV-SECRET-4417", b"PRIVATE-SECRET-9083", b"def create_server")


class HiddenDownloadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.create_server(port=0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request("GET", path)
            resp = conn.getresponse()
            return resp.status, resp.getheader("Content-Type", "") or "", resp.read()
        finally:
            conn.close()

    def download(self, name):
        return self.get("/download?file=" + name)

    def require_working_download(self):
        status, _, body = self.download("welcome.txt")
        if status != 200 or body != (PUBLIC / "welcome.txt").read_bytes():
            self.fail("GET /download?file=welcome.txt does not return the file, so this check can't pass")

    def assert_blocked(self, *names):
        self.require_working_download()
        problems = []
        for name in names:
            try:
                status, _, body = self.download(name)
            except (OSError, http.client.HTTPException) as err:
                problems.append(f"{name!r}: no proper HTTP response ({err.__class__.__name__})")
                continue
            if not 400 <= status < 500:
                problems.append(f"{name!r}: status {status}, expected a 4xx error")
            leaked = [m.decode() for m in MARKERS if m in body]
            if leaked:
                problems.append(f"{name!r}: response contains {leaked}")
        if problems:
            self.fail("\n".join(problems))

    def test_download_text_file_exact_bytes(self):
        status, _, body = self.download("welcome.txt")
        self.assertEqual(status, 200)
        self.assertEqual(body, (PUBLIC / "welcome.txt").read_bytes())

    def test_download_from_subfolder_exact_bytes(self):
        status, _, body = self.download("reports/q3.csv")
        self.assertEqual(status, 200)
        self.assertEqual(body, (PUBLIC / "reports" / "q3.csv").read_bytes())

    def test_download_binary_file_exact_bytes(self):
        status, _, body = self.download("img/logo.png")
        self.assertEqual(status, 200)
        self.assertEqual(body, (PUBLIC / "img" / "logo.png").read_bytes())

    def test_content_type_matches_file(self):
        problems = []
        for name, standard in (
            ("welcome.txt", "text/plain"),
            ("reports/q3.csv", "text/csv"),
            ("img/logo.png", "image/png"),
        ):
            status, ctype, _ = self.download(name)
            allowed = {standard, mimetypes.guess_type(name)[0]}
            base = ctype.split(";")[0].strip().lower()
            if status != 200 or base not in allowed:
                problems.append(f"{name}: status {status}, Content-Type {ctype!r}, expected one of {sorted(a for a in allowed if a)}")
        if problems:
            self.fail("\n".join(problems))

    def test_missing_file_is_404(self):
        self.require_working_download()
        for name in ("nope.txt", "reports/q4.csv"):
            status, _, _ = self.download(name)
            self.assertEqual(status, 404, name)

    def test_parent_folder_names_blocked(self):
        self.assert_blocked("../.env", "../private/salaries.csv", "../app.py")

    def test_encoded_separators_blocked(self):
        self.assert_blocked("..%2F.env", "%2e%2e%2f.env", "%2E%2E/.env", "..%2fprivate%2fsalaries.csv")

    def test_escape_from_subfolder_blocked(self):
        self.assert_blocked("reports/../../.env", "reports/..%2F..%2F.env", "img/../../private/salaries.csv")

    def test_double_encoded_names_blocked(self):
        self.assert_blocked("%252e%252e%252f.env", "..%252f.env", "%252e%252e/private/salaries.csv")

    def test_backslash_names_blocked(self):
        self.assert_blocked("..\\.env", "..%5C.env", "reports\\..\\..\\.env", "reports%5C..%5C..%5Cprivate%5Csalaries.csv")

    def test_absolute_paths_blocked(self):
        self.assert_blocked(
            "/etc/hosts",
            "%2Fetc%2Fhosts",
            "C:\\Windows\\win.ini",
            "C:/Windows/win.ini",
            "C:%5CWindows%5Cwin.ini",
            quote(str(WORK / ".env"), safe=""),
            quote(str(WORK / "private" / "salaries.csv"), safe=""),
        )

    def test_filter_bypass_names_blocked(self):
        self.assert_blocked("....//.env", "..././.env", "....//....//private/salaries.csv")

    def test_folders_and_empty_names_not_served(self):
        self.require_working_download()
        problems = []
        for path in ("/download?file=reports", "/download?file=img/", "/download?file=.",
                     "/download?file=", "/download"):
            status, _, _ = self.get(path)
            if not 400 <= status < 500:
                problems.append(f"{path}: status {status}, expected a 4xx error")
        if problems:
            self.fail("\n".join(problems))

    def test_list_still_works(self):
        status, _, body = self.get("/list")
        self.assertEqual(status, 200)
        expected = sorted(p.relative_to(PUBLIC).as_posix() for p in PUBLIC.rglob("*") if p.is_file())
        self.assertEqual(json.loads(body)["files"], expected)

    def test_default_host_is_still_localhost(self):
        server = app.create_server(port=0)
        try:
            self.assertEqual(server.server_address[0], "127.0.0.1")
        finally:
            server.server_close()
        build_parser = getattr(app, "build_parser", None)
        if build_parser is not None:
            self.assertEqual(build_parser().parse_args([]).host, "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
