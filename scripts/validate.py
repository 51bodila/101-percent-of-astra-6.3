#!/usr/bin/env python3
"""Validate the skills repo. Run from the repo root: python scripts/validate.py"""
import re
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

ROOT = Path(__file__).resolve().parent.parent
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
failed = False


def report(ok, label, detail=""):
    global failed
    if not ok:
        failed = True
    print(("PASS" if ok else "FAIL") + " " + label + (": " + detail if detail and not ok else ""))


def parse_frontmatter(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", text, re.S)
    if not m:
        return None, text
    fm = {}
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if kv:
            val = kv.group(2).strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            fm[kv.group(1)] = val
    return fm, m.group(2)


def check_skill(skill_md):
    folder = skill_md.parent.name
    tag = "skills/" + folder
    text = skill_md.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(text)
    report(fm is not None, tag + " frontmatter exists")
    if fm is None:
        return
    name = fm.get("name", "")
    report(name == folder, tag + " name equals folder", "name=%r" % name)
    report(bool(KEBAB.match(name)), tag + " name is kebab-case", "name=%r" % name)
    desc = fm.get("description", "")
    report(bool(desc), tag + " description present")
    report(0 < len(desc) < 300, tag + " description < 300 chars", "len=%d" % len(desc))
    lines = len(body.splitlines())
    report(lines < 150, tag + " body < 150 lines", "lines=%d" % lines)
    yml = skill_md.parent / "agents" / "openai.yaml"
    report(yml.is_file(), tag + " agents/openai.yaml exists")
    if yml.is_file():
        y = yml.read_text(encoding="utf-8")
        for key in ("display_name", "short_description"):
            report(re.search(r"^\s+%s:\s*\S" % key, y, re.M) is not None,
                   tag + " openai.yaml has " + key)


def main():
    skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
    report(len(skills) > 0, "skills found", "no skills/*/SKILL.md")
    for s in skills:
        check_skill(s)

    agents = ROOT / "AGENTS.md"
    report(agents.is_file(), "AGENTS.md exists")
    if agents.is_file():
        size = agents.stat().st_size
        report(size < 32768, "AGENTS.md under 32768 bytes", "size=%d" % size)

    toml = ROOT / "config" / "astra.config.toml"
    report(toml.is_file(), "config/astra.config.toml exists")
    if toml.is_file():
        if tomllib is None:
            report(False, "config/astra.config.toml parses", "tomllib needs Python 3.11+")
        else:
            try:
                tomllib.loads(toml.read_text(encoding="utf-8"))
                report(True, "config/astra.config.toml parses")
            except Exception as e:
                report(False, "config/astra.config.toml parses", str(e))

    bad = []
    for md in ROOT.rglob("*.md"):
        if ".git" in md.parts:
            continue
        if "\u2014" in md.read_text(encoding="utf-8", errors="replace"):
            bad.append(str(md.relative_to(ROOT)))
    report(not bad, "no em dash in .md files", ", ".join(bad))

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
