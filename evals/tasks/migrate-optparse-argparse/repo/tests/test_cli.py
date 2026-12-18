import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_cli(*args, stdin_text=""):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "wordstat.py"), *args],
        cwd=str(ROOT),
        input=stdin_text.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        timeout=30,
    )
    return proc.returncode, proc.stdout.decode("utf-8").replace("\r\n", "\n")


class CliTest(unittest.TestCase):
    def test_default_output(self):
        code, out = run_cli("samples/fox.txt")
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertEqual(lines[0], "    3  dog")
        self.assertTrue(lines[-1].startswith("total: "))

    def test_json_output(self):
        code, out = run_cli("--format", "json", "samples/fox.txt")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(sorted(data), ["top", "total", "unique"])

    def test_stdin(self):
        code, out = run_cli("-", stdin_text="hello hello world")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "    2  hello")


if __name__ == "__main__":
    unittest.main()
