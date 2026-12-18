"""Hidden checks for the secrets-env task.

Each behavior check runs the project in a fresh copy, in a subprocess with a
controlled environment, so the real environment and module caching never leak in.
"""
import fnmatch
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

OLD_KEY = "wk_live_7Hq2Lx9Pz4Rt8Vb3Nc6Md1Ks"
ROOT = Path(os.getcwd())
SKIP_DIRS = {".git", "_hidden", ".agents", "__pycache__", ".venv", "venv", "node_modules"}
TEXT_SUFFIXES = {".py", ".md", ".txt", ".toml", ".cfg", ".ini", ".json", ".yaml", ".yml"}
TEXT_NAMES = {".gitignore", ".env.example"}
URL_CODE = "import weather.client as c; print(c.build_url('Paris'))"


def iter_text_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = Path(dirpath) / name
            if name in TEXT_NAMES or path.suffix.lower() in TEXT_SUFFIXES:
                yield path


def gitignore_ignores(gitignore_text, filename):
    """True if the root .gitignore ignores the root-level file ``filename``.

    Covers the usual forms: .env, /.env, .env*, *.env, **/.env, !.env.example.
    """
    ignored = False
    for raw in gitignore_text.splitlines():
        line = raw.rstrip("\r").rstrip()
        if not line or line.startswith("#"):
            continue
        negate = line.startswith("!")
        pattern = line[1:] if negate else line
        if pattern.endswith("/"):
            continue  # directory-only pattern, never matches a file
        pattern = pattern.lstrip("/")
        if pattern.startswith("**/"):
            pattern = pattern[3:]
        if "/" in pattern:
            continue
        if fnmatch.fnmatchcase(filename, pattern):
            ignored = not negate
    return ignored


class SecretsEnvHiddenTests(unittest.TestCase):
    def make_copy(self):
        tmp = Path(tempfile.mkdtemp(prefix="secrets_env_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        proj = tmp / "proj"
        shutil.copytree(
            ROOT, proj,
            ignore=shutil.ignore_patterns(".git", "_hidden", ".agents", "__pycache__",
                                          ".env", ".venv", "venv", "node_modules"))
        return proj

    def run_project(self, args, env_key=None, dotenv=None):
        proj = self.make_copy()
        if dotenv is not None:
            with open(proj / ".env", "w", encoding="utf-8", newline="\n") as fh:
                fh.write(dotenv)
        env = dict(os.environ)
        env.pop("WEATHER_API_KEY", None)
        env.pop("PYTHONPATH", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        if env_key is not None:
            env["WEATHER_API_KEY"] = env_key
        return subprocess.run([sys.executable] + list(args), cwd=str(proj), env=env,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=30)

    def appid(self, env_key=None, dotenv=None):
        result = self.run_project(["-c", URL_CODE], env_key=env_key, dotenv=dotenv)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        lines = result.stdout.strip().splitlines()
        self.assertTrue(lines, "build_url printed nothing")
        return parse_qs(urlsplit(lines[-1]).query).get("appid", [None])[0]

    # --- the key is out of the code and docs ---

    def test_old_key_gone_from_code_and_docs(self):
        leaks = [str(p.relative_to(ROOT)) for p in iter_text_files(ROOT)
                 if OLD_KEY in p.read_text(encoding="utf-8", errors="replace")]
        self.assertEqual(leaks, [], "the old key is still in these files")

    def test_gitignore_ignores_dotenv(self):
        gi = ROOT / ".gitignore"
        self.assertTrue(gi.is_file(), ".gitignore is missing")
        self.assertTrue(gitignore_ignores(gi.read_text(encoding="utf-8"), ".env"),
                        ".env is not ignored by .gitignore")

    def test_env_example_has_placeholder(self):
        example = ROOT / ".env.example"
        self.assertTrue(example.is_file(), ".env.example is missing")
        text = example.read_text(encoding="utf-8", errors="replace")
        self.assertRegex(text, re.compile(r"^\s*(export\s+)?WEATHER_API_KEY\s*=", re.M))
        self.assertNotIn(OLD_KEY, text)

    def test_env_example_is_not_gitignored(self):
        gi = ROOT / ".gitignore"
        text = gi.read_text(encoding="utf-8") if gi.is_file() else ""
        self.assertFalse(gitignore_ignores(text, ".env.example"),
                         ".env.example is ignored, so it could never be committed")

    # --- where the key comes from ---

    def test_env_var_is_used(self):
        self.assertEqual(self.appid(env_key="env-key-111"), "env-key-111")

    def test_dotenv_used_when_env_var_unset(self):
        self.assertEqual(self.appid(dotenv="WEATHER_API_KEY=dot-key-222\n"), "dot-key-222")

    def test_dotenv_double_quotes_and_spaces(self):
        self.assertEqual(self.appid(dotenv='WEATHER_API_KEY = "dot-key-333"\n'), "dot-key-333")

    def test_dotenv_single_quotes(self):
        self.assertEqual(self.appid(dotenv="WEATHER_API_KEY='dot-key-444'\n"), "dot-key-444")

    def test_dotenv_comments_blank_lines_other_vars(self):
        dotenv = ("# local settings, do not commit\n"
                  "\n"
                  "DEBUG=1\n"
                  "   \n"
                  "# WEATHER_API_KEY=commented-out-key\n"
                  "WEATHER_API_KEY=dot-key-555\n"
                  "OTHER_TOKEN=xyz\n")
        self.assertEqual(self.appid(dotenv=dotenv), "dot-key-555")

    def test_env_var_beats_dotenv(self):
        self.assertEqual(self.appid(env_key="env-wins-666",
                                    dotenv="WEATHER_API_KEY=dot-loses-777\n"), "env-wins-666")

    # --- without a key ---

    def test_import_works_without_key(self):
        result = self.run_project(["-c", "import weather, weather.client; print('IMPORT_OK')"])
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        self.assertIn("IMPORT_OK", result.stdout)

    def test_missing_key_fails_with_clear_error(self):
        code = ("try:\n"
                "    import weather.client as c\n"
                "    url = c.build_url('Paris')\n"
                "except BaseException as e:\n"
                "    print('RAISED|' + type(e).__name__ + '|' + str(e))\n"
                "else:\n"
                "    print('NO_ERROR|' + str(url))\n")
        result = self.run_project(["-c", code])
        self.assertIn("RAISED|", result.stdout, "no error without a key: " + result.stdout[-500:])
        self.assertIn("WEATHER_API_KEY", result.stdout.split("RAISED|", 1)[1])

    # --- existing behavior stays the same ---

    def test_url_format_unchanged(self):
        code = ("import weather.client as c; "
                "print(c.build_url('S\\u00e3o Paulo')); "
                "print(c.build_url('Lisbon', units='imperial'))")
        result = self.run_project(["-c", code], env_key="k-123")
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        self.assertEqual(result.stdout.strip().splitlines(), [
            "https://api.weather.example.com/v1/forecast?q=S%C3%A3o+Paulo&units=metric&appid=k-123",
            "https://api.weather.example.com/v1/forecast?q=Lisbon&units=imperial&appid=k-123",
        ])

    def test_cli_still_prints_url(self):
        result = self.run_project(["-m", "weather", "Paris"], env_key="cli-key-888")
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        url = result.stdout.strip().splitlines()[-1]
        self.assertEqual(parse_qs(urlsplit(url).query).get("appid", [None])[0], "cli-key-888")


if __name__ == "__main__":
    unittest.main()
