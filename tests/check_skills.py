#!/usr/bin/env python3
"""Check every skills/*/SKILL.md in a repo against the Codex skill format.

Usage: python3 tests/check_skills.py <repo-root>
Standard library only. Prints PASS/FAIL per skill, exits 1 on any failure.

Rules (from openai/codex codex-rs/skills parser + skill-creator quick_validate.py):
  - frontmatter between two '---' lines, simple "key: value" YAML
  - name: required here, == folder name, [a-z0-9] and single hyphens, <= 64 chars
  - description: required, non-empty, <= 1024 chars, no angle brackets
  - body not empty, no TODO placeholder
  - no absolute personal paths (C:\\Users, /Users/NAME, /home/NAME)
"""
import re
import sys
from pathlib import Path

MAX_NAME = 64
MAX_DESC = 1024
KNOWN_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PATH_RES = [
    (re.compile(r"[A-Za-z]:\\+Users\\+", re.I), "Windows user path (C:\\Users)"),
    (re.compile(r"(?<![\w.~])/Users/[^/\s]+"), "macOS user path (/Users/NAME)"),
    (re.compile(r"(?<![\w.~])/home/[^/\s]+"), "Linux user path (/home/NAME)"),
]


def split_frontmatter(text):
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, "no frontmatter: first line must be ---"
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            fm = lines[1:i]
            if not any(l.strip() for l in fm):
                return None, text, "frontmatter is empty"
            return fm, "\n".join(lines[i + 1:]), None
    return None, text, "frontmatter has no closing ---"


def unquote(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return re.sub(r"\\(.)", r"\1", v[1:-1])
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return re.sub(r"\s+#.*$", "", v)


def parse_simple_yaml(lines):
    """Top-level 'key: value'. Supports quoted/plain scalars, | and > blocks,
    plain multi-line continuation, and nested maps (kept as dict)."""
    data, errors = {}, []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line[0] in " \t":
            errors.append(f"line {i + 1}: unexpected indentation")
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:(?:\s+(.*))?$", line)
        if not m:
            errors.append(f"line {i + 1}: not 'key: value'")
            i += 1
            continue
        key, val = m.group(1), (m.group(2) or "").strip()
        if key in data:
            errors.append(f"line {i + 1}: duplicate key '{key}'")
        i += 1
        block = []
        while i < len(lines) and (not lines[i].strip() or lines[i][0] in " \t"):
            block.append(lines[i])
            i += 1
        while block and not block[-1].strip():
            block.pop()
        if val[:1] in ("|", ">"):
            parts = [b.strip() for b in block]
            data[key] = ("\n" if val[0] == "|" else " ").join(parts).strip()
        elif val == "" and block:
            sub = {}
            for b in block:
                mm = re.match(r"^\s+([A-Za-z0-9_-]+)\s*:\s*(.*)$", b)
                if mm:
                    sub[mm.group(1)] = unquote(mm.group(2))
                elif b.strip() and not b.lstrip().startswith(("-", "#")):
                    errors.append(f"key '{key}': cannot parse nested line")
            data[key] = sub if sub else " ".join(b.strip() for b in block)
        elif val[:1] in ('"', "'") and (len(val) < 2 or val[-1] != val[0]) and block:
            joined = " ".join([val] + [b.strip() for b in block])
            data[key] = unquote(joined)
        else:
            data[key] = unquote(" ".join([val] + [b.strip() for b in block]).strip())
    return data, errors


def check_skill(skill_md):
    errs, warns = [], []
    folder = skill_md.parent.name
    try:
        text = skill_md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return [f"cannot read file: {e}"], warns
    fm, body, err = split_frontmatter(text)
    if err:
        return [err], warns
    data, perrs = parse_simple_yaml(fm)
    errs += [f"yaml: {e}" for e in perrs]

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errs.append("name missing or empty")
    else:
        if name != folder:
            errs.append(f"name '{name}' != folder '{folder}'")
        if not NAME_RE.match(name):
            errs.append("name must be lowercase letters, digits, single hyphens "
                        "(no leading/trailing/double hyphen)")
        if len(name) > MAX_NAME:
            errs.append(f"name is {len(name)} chars, max {MAX_NAME}")

    desc = data.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errs.append("description missing or empty")
    else:
        desc = " ".join(desc.split())
        if len(desc) > MAX_DESC:
            errs.append(f"description is {len(desc)} chars, max {MAX_DESC}")
        if "<" in desc or ">" in desc:
            errs.append("description has angle brackets (< or >)")
        if desc.startswith("[TODO:"):
            errs.append("description is an unfinished TODO placeholder")

    for k in data:
        if k not in KNOWN_KEYS:
            warns.append(f"unknown frontmatter key '{k}'")

    if not body.strip():
        errs.append("body is empty")
    elif re.search(r"^\s{0,3}\[TODO:", body, re.M):
        errs.append("body has an unfinished [TODO: ...] placeholder")

    for path in [skill_md] + [p for p in skill_md.parent.rglob("*")
                              if p.is_file() and p != skill_md and p.suffix.lower() in
                              {".md", ".yaml", ".yml", ".py", ".sh", ".txt", ".json"}]:
        try:
            t = text if path == skill_md else path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for rx, label in PATH_RES:
            m = rx.search(t)
            if m:
                errs.append(f"{path.relative_to(skill_md.parent)}: {label}: {m.group(0)}")
    return errs, warns


def main(argv):
    if len(argv) != 2:
        print("Usage: check_skills.py <repo-root>")
        return 2
    skills_dir = Path(argv[1]) / "skills"
    if not skills_dir.is_dir():
        print(f"FAIL: {skills_dir} not found")
        return 1
    dirs = sorted(d for d in skills_dir.iterdir() if d.is_dir())
    if not dirs:
        print("FAIL: no skill folders in skills/")
        return 1
    failed = 0
    for d in dirs:
        md = d / "SKILL.md"
        if not md.is_file():
            errs, warns = ["SKILL.md missing"], []
        else:
            errs, warns = check_skill(md)
        print(f"{'FAIL' if errs else 'PASS'} {d.name}")
        for e in errs:
            print(f"   - {e}")
        for w in warns:
            print(f"   ! warning: {w}")
        failed += bool(errs)
    print(f"\n{len(dirs) - failed}/{len(dirs)} skills passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
