#!/usr/bin/env python3
"""Validate the skills repo. Run from anywhere: python3 scripts/validate.py"""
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
    report(bool(KEBAB.match(name)) and len(name) <= 64, tag + " name is kebab-case, 64 chars max", "name=%r" % name)
    desc = fm.get("description", "")
    report(bool(desc), tag + " description present")
    report(0 < len(desc) < 300 and "<" not in desc and ">" not in desc,
           tag + " description under 300 chars, no angle brackets", "len=%d" % len(desc))
    lines = len(body.splitlines())
    report(0 < lines < 150, tag + " body 1 to 149 lines", "lines=%d" % lines)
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
    names = {s.parent.name for s in skills}
    for s in skills:
        check_skill(s)

    agents = ROOT / "AGENTS.md"
    report(agents.is_file(), "AGENTS.md exists")
    if agents.is_file():
        data = agents.read_bytes()
        report(len(data) < 32768, "AGENTS.md under 32768 bytes", "size=%d" % len(data))
        report(data.endswith(b"\n"), "AGENTS.md ends with a newline")

    toml = ROOT / "config" / "astra.config.toml"
    report(toml.is_file(), "config/astra.config.toml exists")
    if toml.is_file():
        if tomllib is None:
            print("SKIP config/astra.config.toml parse check (needs Python 3.11+)")
        else:
            try:
                cfg = tomllib.loads(toml.read_text(encoding="utf-8"))
                report(cfg.get("model") == "gpt-6.3-astra", "profile model is gpt-6.3-astra", repr(cfg.get("model")))
            except Exception as e:
                report(False, "config/astra.config.toml parses", str(e))

    # The Codex plugin route: the manifest and the marketplace entry must agree.
    import json
    plugin, market = ROOT / ".codex-plugin" / "plugin.json", ROOT / ".agents" / "plugins" / "marketplace.json"
    try:
        pj = json.loads(plugin.read_text(encoding="utf-8"))
        mj = json.loads(market.read_text(encoding="utf-8"))
        entries = [p for p in mj.get("plugins", []) if p.get("name") == pj.get("name")]
        report(pj.get("skills") == "./skills/", "plugin.json points at ./skills/", repr(pj.get("skills")))
        report(len(entries) == 1, "marketplace.json lists the plugin once", repr(pj.get("name")))
        report(bool(entries) and entries[0].get("source", {}).get("path") == "./", "marketplace.json source is the repo root")
    except Exception as e:
        report(False, "plugin.json and marketplace.json parse", str(e))

    bad_dash, missing = [], set()
    for md in ROOT.rglob("*.md"):
        if ".git" in md.parts:
            continue
        text = md.read_text(encoding="utf-8", errors="replace")
        if "\u2014" in text:
            bad_dash.append(str(md.relative_to(ROOT)))
        for ref in re.findall(r"\$(astra-[a-z0-9-]*[a-z0-9])", text):
            if ref not in names:
                missing.add("%s in %s" % (ref, md.relative_to(ROOT)))
    report(not bad_dash, "no em dash in .md files", ", ".join(bad_dash))
    report(not missing, "every $astra-... skill named in the docs exists", ", ".join(sorted(missing)))

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
