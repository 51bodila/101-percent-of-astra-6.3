"""Hidden checks: the argparse version must behave exactly like the optparse one.

Expected outputs were recorded from the original optparse version.
"""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(os.getcwd())
CLI = ROOT / "wordstat.py"

FOX_DEFAULT = """\
    3  dog
    3  fox
    2  The
    2  a
    2  the
    1  A
    1  and
    1  brown
    1  cat
    1  jumps
total: 22 words, 15 unique
"""

POEM_TOP3_MIN4 = """\
    3  river
    2  stones
    2  time
total: 18 words, 14 unique
"""

POEM_IGNORE_CASE = """\
    8  the
    4  river
    3  time
    2  and
    2  it's
    2  stones
    1  for
    1  go
    1  high
    1  know
total: 34 words, 19 unique
"""

POEM_IGNORE_CASE_TOP3 = """\
    8  the
    4  river
    3  time
total: 34 words, 19 unique
"""

FOX_JSON_TOP5 = {
    "total": 22,
    "unique": 15,
    "top": [
        {"word": "dog", "count": 3},
        {"word": "fox", "count": 3},
        {"word": "The", "count": 2},
        {"word": "a", "count": 2},
        {"word": "the", "count": 2},
    ],
}

POEM_EXCLUDED = """\
    3  river
    2  stones
    2  time
    1  It's
    1  River
    1  Time
    1  for
    1  go
    1  high
    1  it's
total: 23 words, 19 unique
"""

STDIN_TEXT = "one two two three three three\nTwo THREE\n"
STDIN_IGNORE_CASE = """\
    4  three
    3  two
    1  one
total: 8 words, 3 unique
"""

FOX_POEM_TOP2 = """\
    9  the
    3  The
total: 56 words, 34 unique
"""

POEM_JSON_TOP3_IGNORE_CASE = {
    "total": 34,
    "unique": 19,
    "top": [
        {"word": "the", "count": 8},
        {"word": "river", "count": 4},
        {"word": "time", "count": 3},
    ],
}

SKIP_DIRS = {"_hidden", "__pycache__", "venv", "env", "site-packages", "node_modules"}


def run(*args, stdin_text=""):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(ROOT),
        input=stdin_text.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        timeout=30,
    )
    out = proc.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
    err = proc.stderr.decode("utf-8", errors="replace").replace("\r\n", "\n")
    return proc.returncode, out, err


def project_python_files():
    for path in ROOT.rglob("*.py"):
        parts = path.relative_to(ROOT).parts[:-1]
        if any(part.startswith(".") or part in SKIP_DIRS for part in parts):
            continue
        yield path


class SameBehaviorTest(unittest.TestCase):
    def assertOutput(self, args, expected, stdin_text=""):
        code, out, err = run(*args, stdin_text=stdin_text)
        self.assertEqual(code, 0, "exit code for %r, stderr: %s" % (args, err))
        self.assertEqual(out, expected, "stdout for %r" % (args,))

    def assertJson(self, args, expected):
        code, out, err = run(*args)
        self.assertEqual(code, 0, "exit code for %r, stderr: %s" % (args, err))
        self.assertEqual(json.loads(out), expected, "json for %r" % (args,))

    def test_default_text_output(self):
        self.assertOutput(["samples/fox.txt"], FOX_DEFAULT)

    def test_top_and_min_length(self):
        self.assertOutput(["--top", "3", "--min-length", "4", "samples/poem.txt"], POEM_TOP3_MIN4)

    def test_ignore_case_short_flag(self):
        self.assertOutput(["-i", "samples/poem.txt"], POEM_IGNORE_CASE)

    def test_combined_short_flags(self):
        self.assertOutput(["-in3", "samples/poem.txt"], POEM_IGNORE_CASE_TOP3)

    def test_json_format(self):
        self.assertJson(["--format", "json", "-n", "5", "samples/fox.txt"], FOX_JSON_TOP5)

    def test_exclude_file(self):
        self.assertOutput(["-x", "samples/stop.txt", "samples/poem.txt"], POEM_EXCLUDED)

    def test_dash_reads_stdin(self):
        self.assertOutput(["-i", "-"], STDIN_IGNORE_CASE, stdin_text=STDIN_TEXT)

    def test_options_between_file_names(self):
        self.assertOutput(["samples/fox.txt", "--top", "2", "samples/poem.txt"], FOX_POEM_TOP2)

    def test_abbreviated_long_options(self):
        self.assertJson(["--ign", "--form=json", "-n", "3", "samples/poem.txt"], POEM_JSON_TOP3_IGNORE_CASE)

    def test_unreadable_file_exits_1(self):
        code, out, err = run("samples/missing.txt")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("wordstat: error: cannot read samples/missing.txt", err)

    def test_bad_value_and_no_files_exit_2(self):
        self.assertEqual(run("--top", "abc", "samples/fox.txt")[0], 2)
        self.assertEqual(run()[0], 2)

    def test_unknown_option_exits_2(self):
        self.assertEqual(run("--color", "samples/fox.txt")[0], 2)

    def test_help_and_version(self):
        code, out, _ = run("--help")
        self.assertEqual(code, 0)
        self.assertTrue(out.strip())
        code, out, _ = run("--version")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "wordstat 1.4.0")

    def test_moved_to_argparse(self):
        uses_optparse, uses_argparse = [], False
        for path in project_python_files():
            text = path.read_text(encoding="utf-8", errors="replace")
            if re.search(r"^\s*(import\s+optparse\b|from\s+optparse\s+import\b)", text, re.MULTILINE):
                uses_optparse.append(str(path.relative_to(ROOT)))
            if re.search(r"^\s*(import\s+argparse\b|from\s+argparse\s+import\b)", text, re.MULTILINE):
                uses_argparse = True
        self.assertEqual(uses_optparse, [], "optparse is still imported")
        self.assertTrue(uses_argparse, "argparse is not imported anywhere")


if __name__ == "__main__":
    unittest.main()
