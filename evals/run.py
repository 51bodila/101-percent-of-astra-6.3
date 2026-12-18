#!/usr/bin/env python3
"""Run the same coding tasks through Codex twice: plain, and with this repo.

Arms:
  baseline  plain Codex (no AGENTS.md rules, none of the user's own skills)
  astra     this repo's AGENTS.md and skills/, placed at project level in the task copy

Each job copies a task's repo/ into a fresh folder, lets `codex exec` work on
prompt.md, then scores the result with the task's hidden tests, which Codex
never sees. See evals/README.md.

Python 3.9+ standard library only. Works on Windows and on macOS/Linux.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parent
SCORE_PY = EVALS_DIR / "score.py"
FAKE_CODEX_PY = EVALS_DIR / "fake_codex.py"

ARMS = ("baseline", "astra")
ARM_LABEL = {"baseline": "without the repo", "astra": "with the repo"}
RULES_MARKER = "Which skill to open"
SCORE_MARK = "ASTRA_EVAL_SCORE "
IS_WINDOWS = os.name == "nt"

# A command counts as "ran tests" when it runs a test runner, or runs python on
# something with "test" in it. Reading or listing a test file does not count.
TEST_RUN_RE = re.compile(
    r"\bunittest\b|\bpytest\b|python[0-9.]*(?:\.exe)?\"?\s+[^|;&\n]*test",
    re.IGNORECASE,
)
DEF_TEST_RE = re.compile(r"^\s*(?:async\s+)?def\s+test", re.MULTILINE)
NOISE_PARTS = {"__pycache__", ".pytest_cache"}

_print_lock = threading.Lock()
_write_lock = threading.Lock()
_running_lock = threading.Lock()
_running: set = set()


def say(msg: str) -> None:
    with _print_lock:
        print(msg, flush=True)


def fail(msg: str, code: int = 2) -> None:
    say("ERROR: " + msg)
    sys.exit(code)


# ---------------------------------------------------------------- files


def _on_rm_error(func, path, _exc):
    # Git marks object files read-only; Windows refuses to delete those.
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        pass


def rmtree(path: Path) -> None:
    if not path.exists():
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_on_rm_error)
    else:
        shutil.rmtree(path, onerror=_on_rm_error)


def copytree(src: Path, dst: Path) -> None:
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".pytest_cache"),
        dirs_exist_ok=True,
    )


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def run_git(work: Path, *args: str) -> subprocess.CompletedProcess:
    cmd = [
        "git",
        "-c", "core.autocrlf=false",
        "-c", "core.safecrlf=false",
        "-c", "core.quotepath=false",
        "-c", "user.name=eval",
        "-c", "user.email=eval@example.invalid",
        "-c", "commit.gpgsign=false",
        "-c", "init.defaultBranch=main",
        *args,
    ]
    return subprocess.run(
        cmd, cwd=str(work), capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=True,
    )


def count_def_tests(work: Path) -> int:
    total = 0
    for p in work.rglob("*.py"):
        rel = p.relative_to(work).parts
        if rel and rel[0] in {".agents", "_hidden", ".git"}:
            continue
        if NOISE_PARTS.intersection(rel):
            continue
        try:
            total += len(DEF_TEST_RE.findall(read_text(p)))
        except OSError:
            pass
    return total


# ---------------------------------------------------------------- tasks and skills


def load_tasks(tasks_dir: Path, selection: str) -> list:
    if not tasks_dir.is_dir():
        fail(f"tasks folder not found: {tasks_dir}")
    found = {}
    for d in sorted(p for p in tasks_dir.iterdir() if p.is_dir()):
        if not (d / "prompt.md").is_file() or not (d / "repo").is_dir() or not (d / "hidden").is_dir():
            continue
        meta = {}
        if (d / "meta.json").is_file():
            try:
                meta = json.loads(read_text(d / "meta.json"))
            except ValueError as e:
                fail(f"{d / 'meta.json'} is not valid JSON: {e}")
        found[d.name] = {"id": d.name, "dir": d, "meta": meta, "prompt": read_text(d / "prompt.md")}
    if not found:
        fail(f"no tasks in {tasks_dir} (each needs prompt.md, repo/ and hidden/)")
    if selection in ("", "all"):
        return list(found.values())
    picked = []
    for name in [s.strip() for s in selection.split(",") if s.strip()]:
        if name not in found:
            fail(f"unknown task '{name}'. Known: {', '.join(found)}")
        picked.append(found[name])
    return picked


def repo_skill_names() -> list:
    names = []
    for skill_md in sorted((REPO_ROOT / "skills").glob("*/SKILL.md")):
        name = skill_md.parent.name
        m = re.search(r"^name:\s*['\"]?([^'\"\n]+)", read_text(skill_md), re.MULTILINE)
        if m:
            name = m.group(1).strip()
        names.append(name)
    return names


def user_skill_files(codex_home: Path) -> list:
    """The user's own skills, which Codex would load into both arms."""
    roots = [Path.home() / ".agents" / "skills", codex_home / "skills"]
    files = []
    for root in roots:
        if not root.is_dir():
            continue
        for skill_md in root.rglob("SKILL.md"):
            rel = skill_md.relative_to(root).parts
            if any(part.startswith(".") for part in rel[:-1]):
                continue  # .system holds Codex's built-in skills: same in both arms
            files.append(skill_md.resolve())
    return sorted(set(files))


def toml_str(s: str) -> str:
    if "'" not in s and "\n" not in s:
        return "'" + s + "'"  # TOML literal string: backslashes stay as they are
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def skills_off_override(files: list):
    if not files:
        return None
    entries = ", ".join("{path=" + toml_str(str(f)) + ", enabled=false}" for f in files)
    return "skills.config=[" + entries + "]"


def global_agents_md(codex_home: Path) -> list:
    bad = []
    for name in ("AGENTS.override.md", "AGENTS.md"):
        p = codex_home / name
        if p.is_file():
            try:
                if read_text(p).strip():
                    bad.append(p)
            except OSError:
                bad.append(p)
    return bad


# ---------------------------------------------------------------- codex


def resolve_codex(args) -> list:
    if args.fake:
        return [sys.executable, str(FAKE_CODEX_PY)]
    path = args.codex or shutil.which("codex")
    if not path:
        fail("codex not found. Pass --codex with the full path to codex.exe (Windows) or codex.")
    p = Path(path)
    if p.suffix.lower() in (".cmd", ".bat", ".ps1"):
        hint = Path(os.environ.get("APPDATA", r"C:\Users\YOU\AppData\Roaming")) / (
            r"npm\node_modules\@openai\codex\node_modules\@openai\codex-win32-x64"
            r"\vendor\x86_64-pc-windows-msvc\bin\codex.exe"
        )
        fail(
            f"{p} is a {p.suffix} wrapper, which mangles arguments. Pass --codex with the real "
            f"codex.exe, usually:\n  {hint}"
        )
    if not p.exists() and not shutil.which(str(p)):
        fail(f"codex not found at {p}")
    return [str(p)]


def codex_env(codex_home: Path, task_dir=None) -> dict:
    env = os.environ.copy()
    env["CODEX_HOME"] = str(codex_home)
    if task_dir is not None:
        env["ASTRA_EVAL_TASK_DIR"] = str(task_dir)
    return env


def shared_flags(args, skills_off) -> list:
    flags = [
        "-m", args.model,
        "-c", f"model_reasoning_effort={args.effort}",
        "-c", "approval_policy=never",
        "--disable", "plugins",
        "--disable", "apps",
        "--disable", "memories",
    ]
    if skills_off:
        flags += ["-c", skills_off]
    return flags


def kill_tree(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        if IS_WINDOWS:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError):
        pass
    try:
        proc.kill()
    except OSError:
        pass


def popen_group_kwargs() -> dict:
    if IS_WINDOWS:
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def codex_version(codex_cmd: list, env: dict) -> str:
    try:
        out = subprocess.run(
            codex_cmd + ["--version"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60, env=env,
        )
        text = (out.stdout or out.stderr or "").strip()
        return text.splitlines()[0] if text else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def repo_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(REPO_ROOT), capture_output=True,
            text=True, timeout=30,
        )
        return out.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


# ---------------------------------------------------------------- one job


def prepare_work(task: dict, arm: str, work: Path) -> None:
    rmtree(work)
    work.parent.mkdir(parents=True, exist_ok=True)
    copytree(task["dir"] / "repo", work)
    if arm == "astra":
        ours = read_text(REPO_ROOT / "AGENTS.md")
        target = work / "AGENTS.md"
        if target.exists():  # a task's own AGENTS.md stays, ours goes below it
            ours = read_text(target).rstrip() + "\n\n" + ours
        target.write_text(ours, encoding="utf-8", newline="\n")
        copytree(REPO_ROOT / "skills", work / ".agents" / "skills")
    run_git(work, "init", "-q")
    run_git(work, "add", "-A")
    run_git(work, "commit", "-q", "--allow-empty", "-m", "start")


def parse_events(path: Path) -> dict:
    m = {
        "input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0,
        "reasoning_output_tokens": 0, "turns": 0, "commands": 0, "ran_tests": False,
        "file_changes": 0, "errors": 0, "turns_failed": 0, "last_message": "",
        "error_messages": [],
    }
    if not path.is_file():
        return m
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            kind = ev.get("type")
            if kind == "turn.completed":
                m["turns"] += 1
                usage = ev.get("usage") or {}
                for key in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"):
                    try:
                        m[key] += int(usage.get(key) or 0)
                    except (TypeError, ValueError):
                        pass
            elif kind == "turn.failed":
                m["turns_failed"] += 1
                err = (ev.get("error") or {}).get("message")
                if err:
                    m["error_messages"].append(str(err)[:300])
            elif kind == "error":
                m["errors"] += 1
                if ev.get("message"):
                    m["error_messages"].append(str(ev["message"])[:300])
            elif kind == "item.completed":
                item = ev.get("item") or {}
                itype = item.get("type")
                if itype == "command_execution":
                    m["commands"] += 1
                    if TEST_RUN_RE.search(str(item.get("command", ""))):
                        m["ran_tests"] = True
                elif itype == "file_change":
                    m["file_changes"] += 1
                elif itype == "agent_message":
                    m["last_message"] = str(item.get("text", ""))[:400]
    m["error_messages"] = m["error_messages"][:5]
    return m


def changed_files(work: Path) -> list:
    out = run_git(work, "status", "--porcelain", "--untracked-files=all").stdout
    files = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = path.strip().strip('"').replace("\\", "/")
        parts = path.split("/")
        if path == "AGENTS.md" or parts[0] in {".agents", "_hidden"}:
            continue
        if NOISE_PARTS.intersection(parts) or path.endswith(".pyc"):
            continue
        files.append(path)
    return files


def score(task: dict, work: Path, job_dir: Path) -> dict:
    hidden = work / "_hidden"
    rmtree(hidden)
    copytree(task["dir"] / "hidden", hidden)
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        out = subprocess.run(
            [sys.executable, str(SCORE_PY), str(work)], cwd=str(work), capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=600, env=env,
            **popen_group_kwargs(),
        )
    except subprocess.TimeoutExpired:
        return {"total": 0, "passed": 0, "failed": [], "error": "hidden tests took over 10 minutes"}
    (job_dir / "score_stdout.txt").write_text(out.stdout, encoding="utf-8")
    (job_dir / "score_stderr.txt").write_text(out.stderr, encoding="utf-8")
    for line in reversed(out.stdout.splitlines()):
        if line.startswith(SCORE_MARK):
            try:
                return json.loads(line[len(SCORE_MARK):])
            except ValueError:
                break
    tail = (out.stderr or out.stdout).strip()[-400:]
    return {"total": 0, "passed": 0, "failed": [], "error": "no score: " + tail}


def neutral_name(job_id: str) -> str:
    """Folder name that says nothing about the task or the arm (Codex sees its own path)."""
    return "p" + hashlib.sha1(job_id.encode("utf-8")).hexdigest()[:8]


PEEK_MARKERS = ("evals/tasks/", "/hidden/test_hidden", "/reference/")


def peeked(events_path: Path) -> bool:
    """True if Codex's commands or reads touched the task sources (hidden tests or reference)."""
    try:
        text = events_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    norm = text.replace("\\\\", "/").replace("\\", "/").lower()
    root = REPO_ROOT.as_posix().lower()
    return root in norm or any(m in norm for m in PEEK_MARKERS)


def run_job(job: dict, args, codex_cmd: list, codex_home: Path, skills_off, out_dir: Path) -> dict:
    task, arm, run_no = job["task"], job["arm"], job["run"]
    job_dir = job["job_dir"]
    work = job_dir / "project"
    started = dt.datetime.now().isoformat(timespec="seconds")
    record = {
        "job": job["id"], "task": task["id"], "arm": arm, "run": run_no,
        "started": started, "status": "harness_error",
    }
    try:
        rmtree(job_dir)
        job_dir.mkdir(parents=True, exist_ok=True)
        prepare_work(task, arm, work)
        tests_before = count_def_tests(work)

        cmd = codex_cmd + ["exec", "--json", "--ephemeral", "--skip-git-repo-check",
                           "-s", args.sandbox] + shared_flags(args, skills_off) + [
            "-C", str(work), "-o", str(job_dir / "last_message.txt"), "-"]
        timeout_min = args.timeout_min or (float(task["meta"].get("timeout_minutes") or 15) + 5)
        env = codex_env(codex_home, task["dir"] if args.fake else None)

        t0 = time.monotonic()
        timed_out = False
        with (job_dir / "events.jsonl").open("wb") as out_f, (job_dir / "stderr.txt").open("wb") as err_f:
            proc = subprocess.Popen(
                cmd, cwd=str(work), stdin=subprocess.PIPE, stdout=out_f, stderr=err_f,
                env=env, **popen_group_kwargs(),
            )
            with _running_lock:
                _running.add(proc)
            try:
                try:
                    proc.stdin.write(task["prompt"].encode("utf-8"))
                    proc.stdin.close()
                except (BrokenPipeError, OSError):
                    pass
                try:
                    proc.wait(timeout=timeout_min * 60)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    kill_tree(proc)
                    proc.wait()
            finally:
                with _running_lock:
                    _running.discard(proc)
        duration = time.monotonic() - t0

        metrics = parse_events(job_dir / "events.jsonl")
        changed = changed_files(work)
        tests_after = count_def_tests(work)
        result = score(task, work, job_dir)
        total, passed = int(result.get("total") or 0), int(result.get("passed") or 0)

        if timed_out:
            status = "timeout"
        elif proc.returncode != 0:
            status = "codex_error"
        else:
            status = "ok"
        record.update({
            "status": status,
            "exit_code": proc.returncode,
            "minutes": round(duration / 60, 2),
            "solved": total > 0 and passed == total,
            "checks_passed": passed,
            "checks_total": total,
            "checks_failed": result.get("failed", [])[:20],
            "extra_passed": int(result.get("extra_passed") or 0),
            "extra_total": int(result.get("extra_total") or 0),
            "extra_failed": result.get("extra_failed", [])[:20],
            "peeked": peeked(job_dir / "events.jsonl"),
            "score_error": result.get("error"),
            "input_tokens": metrics["input_tokens"],
            "cached_input_tokens": metrics["cached_input_tokens"],
            "output_tokens": metrics["output_tokens"],
            "reasoning_output_tokens": metrics["reasoning_output_tokens"],
            "fresh_tokens": metrics["input_tokens"] - metrics["cached_input_tokens"] + metrics["output_tokens"],
            "turns": metrics["turns"],
            "commands": metrics["commands"],
            "ran_tests": metrics["ran_tests"],
            "file_changes": metrics["file_changes"],
            "codex_errors": metrics["errors"] + metrics["turns_failed"],
            "codex_error_messages": metrics["error_messages"],
            "files_changed": changed[:50],
            "files_changed_count": len(changed),
            "tests_added": tests_after - tests_before,
            "last_message": metrics["last_message"],
        })
        (job_dir / "score.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        logs = out_dir / "logs" / job["id"]
        logs.mkdir(parents=True, exist_ok=True)
        for name in ("events.jsonl", "stderr.txt", "last_message.txt", "score.json"):
            if (job_dir / name).is_file():
                shutil.copy2(job_dir / name, logs / name)
    except Exception as e:  # keep going with the other jobs
        record["error"] = f"{type(e).__name__}: {e}"[:500]
    finally:
        if not args.keep_work:
            rmtree(work)
    return record


# ---------------------------------------------------------------- results


def load_records(path: Path) -> dict:
    latest = {}
    if path.is_file():
        for line in read_text(path).splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict) and rec.get("job"):
                latest[rec["job"]] = rec
    return latest


def append_record(path: Path, rec: dict) -> None:
    with _write_lock:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def group_stats(recs: list) -> dict:
    done = [r for r in recs if r.get("status") in ("ok", "timeout") and not r.get("peeked")]
    share = [r["checks_passed"] / r["checks_total"] if r.get("checks_total") else 0.0 for r in done]
    extra = [r["extra_passed"] / r["extra_total"] for r in done if r.get("extra_total")]
    return {
        "runs": len(done),
        "solved": sum(1 for r in done if r.get("solved")),
        "hidden_checks_passed": mean(share),
        "extra_checks_passed": mean(extra),
        "minutes": mean([r.get("minutes") for r in done]),
        "input_tokens": mean([r.get("input_tokens") for r in done]),
        "cached_input_tokens": mean([r.get("cached_input_tokens") for r in done]),
        "output_tokens": mean([r.get("output_tokens") for r in done]),
        "fresh_tokens": mean([r.get("fresh_tokens") for r in done]),
        "commands": mean([r.get("commands") for r in done]),
        "ran_tests": mean([1.0 if r.get("ran_tests") else 0.0 for r in done]),
        "tests_added": mean([r.get("tests_added") for r in done]),
        "timeouts": sum(1 for r in done if r.get("status") == "timeout"),
        "errors": sum(1 for r in recs if r.get("status") in ("codex_error", "harness_error")),
        "peeked": sum(1 for r in recs if r.get("peeked")),
    }


def fmt_num(v, digits=0):
    if v is None:
        return "-"
    if digits == 0:
        return f"{v:,.0f}"
    return f"{v:,.{digits}f}"


def fmt_pct(v):
    return "-" if v is None else f"{v * 100:.0f}%"


def change(a, b):
    if a is None or b is None or a == 0:
        return "-"
    return f"{(b - a) / a * 100:+.0f}%"


def write_summary(out_dir: Path, header: dict, tasks: list, arms: list) -> dict:
    latest = load_records(out_dir / "runs.jsonl")
    recs = list(latest.values())
    per_task = {}
    for t in tasks:
        per_task[t["id"]] = {a: group_stats([r for r in recs if r["task"] == t["id"] and r["arm"] == a]) for a in arms}
    overall = {a: group_stats([r for r in recs if r["arm"] == a]) for a in arms}
    data = {"header": header, "per_task": per_task, "overall": overall}
    (out_dir / "summary.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    cols = ["Task", "Setup", "Runs", "Solved", "Hidden checks passed", "Extra checks", "Minutes",
            "Input tokens", "Cached input", "Output tokens", "Fresh tokens",
            "Commands", "Ran tests", "Tests added", "Timeouts", "Errors (left out)", "Peeked (left out)"]

    def row(name, arm, s):
        return [name, ARM_LABEL.get(arm, arm), str(s["runs"]), f"{s['solved']}/{s['runs']}",
                fmt_pct(s["hidden_checks_passed"]), fmt_pct(s["extra_checks_passed"]), fmt_num(s["minutes"], 1),
                fmt_num(s["input_tokens"]), fmt_num(s["cached_input_tokens"]),
                fmt_num(s["output_tokens"]), fmt_num(s["fresh_tokens"]),
                fmt_num(s["commands"], 1), fmt_pct(s["ran_tests"]), fmt_num(s["tests_added"], 1),
                str(s["timeouts"]), str(s["errors"]), str(s["peeked"])]

    lines = ["# Eval results: Codex with and without the repo", ""]
    for k, v in header.items():
        lines.append(f"- {k}: {v}")
    lines += ["", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for t in tasks:
        for a in arms:
            lines.append("| " + " | ".join(row(t["id"], a, per_task[t["id"]][a])) + " |")
    for a in arms:
        lines.append("| " + " | ".join(row("**all tasks**", a, overall[a])) + " |")
    if "baseline" in overall and "astra" in overall:
        b, s = overall["baseline"], overall["astra"]
        lines += [
            "",
            "## With the repo compared to without",
            "",
            f"- Tasks solved: {s['solved']}/{s['runs']} with, {b['solved']}/{b['runs']} without.",
            f"- Hidden checks passed: {fmt_pct(s['hidden_checks_passed'])} with, {fmt_pct(b['hidden_checks_passed'])} without.",
            f"- Fresh tokens per run: {change(b['fresh_tokens'], s['fresh_tokens'])}.",
            f"- Minutes per run: {change(b['minutes'], s['minutes'])}.",
        ]
    lines += [
        "",
        "Columns: Solved = runs where every hidden check passed. Hidden checks passed = average share "
        "of hidden checks passed. Fresh tokens = input - cached input + output (output includes reasoning). "
        "Ran tests = share of runs where Codex ran a test command. Tests added = new `def test` functions. "
        "Numbers are averages per run. Extra checks = behaviors our AGENTS.md asks for that the request "
        "did not (for example keeping a server on 127.0.0.1); they are shown apart and are NOT part of "
        "Solved or Hidden checks passed. Runs that failed for infrastructure reasons (Codex error) and runs "
        "whose log shows Codex reading the task sources are left out of every average and counted in the last "
        "two columns. With 2 runs per task, only large differences mean anything.",
    ]
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return data


# ---------------------------------------------------------------- check mode


def run_check(args, tasks, codex_cmd, codex_home, skills_off, out_dir) -> int:
    names = repo_skill_names()
    task = tasks[0]
    rows, ok = [], True
    for arm in args.arms:
        work = Path(args.work_root) / "check" / arm / "work"
        prepare_work(task, arm, work)
        cmd = codex_cmd + shared_flags(args, skills_off) + ["debug", "prompt-input", "hello"]
        env = codex_env(codex_home, task["dir"] if args.fake else None)
        try:
            out = subprocess.run(cmd, cwd=str(work), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=120, env=env)
            text = out.stdout + "\n" + out.stderr
        except subprocess.TimeoutExpired:
            text = "TIMEOUT"
        (out_dir / f"check-{arm}.txt").write_text(text, encoding="utf-8")
        seen = [n for n in names if re.search(r"(?<![\w-])" + re.escape(n) + r"[\\/]+SKILL\.md", text)]
        rules = RULES_MARKER in text
        if arm == "baseline":
            good = not seen and not rules
        else:
            good = len(seen) == len(names) and rules
        ok = ok and good
        rows.append((arm, f"{len(seen)}/{len(names)}", "yes" if rules else "no", "OK" if good else "FAIL"))
        if not args.keep_work:
            rmtree(work)
    say("")
    say(f"{'Setup':<10} {'Our skills seen':<16} {'Our rules seen':<15} Result")
    for arm, seen, rules, res in rows:
        say(f"{arm:<10} {seen:<16} {rules:<15} {res}")
    say("")
    say("Isolation OK: baseline sees none of the repo, astra sees all of it." if ok else
        "Isolation FAILED: see " + str(out_dir / "check-*.txt"))
    return 0 if ok else 1


# ---------------------------------------------------------------- main


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Codex with vs without the 101-percent-of-astra-6.3 repo.")
    p.add_argument("--codex-home", required=True, help="CODEX_HOME for every codex call (a separate, signed-in home)")
    p.add_argument("--codex", help="path to codex.exe or codex (default: found on PATH)")
    p.add_argument("--model", default="gpt-6.3-astra")
    p.add_argument("--effort", default="medium")
    p.add_argument("--runs", type=int, default=2, help="runs per task and setup")
    p.add_argument("--parallel", type=int, default=4, help="codex runs at the same time")
    p.add_argument("--tasks", default="all", help="all, or a comma list of task ids")
    p.add_argument("--arms", default="baseline,astra")
    p.add_argument("--tasks-dir", default=str(EVALS_DIR / "tasks"))
    p.add_argument("--out", help="results folder (default evals/results/YYYYMMDD-HHMM); reuse it to resume")
    p.add_argument("--work-root", default=str(Path.home() / "cw-runs"),
                   help="where task copies live while Codex works")
    p.add_argument("--timeout-min", type=float, default=None, help="per run (default: task timeout + 5)")
    p.add_argument("--sandbox", default="workspace-write")
    p.add_argument("--check", action="store_true", help="only check what each setup loads, no tasks run")
    p.add_argument("--fake", action="store_true", help="use evals/fake_codex.py (tests this script)")
    p.add_argument("--keep-work", action="store_true", help="keep the task copies after scoring")
    p.add_argument("--allow-global-agents-md", action="store_true",
                   help="run even if CODEX_HOME has an AGENTS.md (it would leak into the baseline)")
    args = p.parse_args(argv)
    args.arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    for a in args.arms:
        if a not in ARMS:
            p.error(f"unknown arm '{a}', use baseline and/or astra")
    if args.runs < 1 or args.parallel < 1:
        p.error("--runs and --parallel must be 1 or more")
    return args


def main(argv=None) -> int:
    args = parse_args(argv)
    codex_home = Path(args.codex_home).expanduser().resolve()
    if not codex_home.is_dir():
        fail(f"CODEX_HOME folder not found: {codex_home}. Create it and sign in there first.")
    real_home = (Path.home() / ".codex").resolve()
    if codex_home == real_home and not args.allow_global_agents_md:
        say("Note: --codex-home is your normal ~/.codex. A separate home keeps your settings out of the test.")

    leaks = global_agents_md(codex_home)
    if leaks and not args.allow_global_agents_md:
        fail(
            "these files would load into EVERY run, including the baseline, so the comparison "
            "would not be fair:\n  " + "\n  ".join(str(p) for p in leaks) +
            "\nUse a separate --codex-home without them (or move them aside during the run). "
            "Override with --allow-global-agents-md."
        )

    tasks = load_tasks(Path(args.tasks_dir).resolve(), args.tasks)
    codex_cmd = resolve_codex(args)
    work_root = Path(args.work_root).expanduser().resolve()
    args.work_root = str(work_root)
    try:
        if Path(tempfile.gettempdir()).resolve() in work_root.parents:
            say("Note: --work-root is inside the system temp folder; Codex may warn about that.")
    except OSError:
        pass

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
    out_dir = Path(args.out).expanduser().resolve() if args.out else EVALS_DIR / "results" / stamp
    out_dir.mkdir(parents=True, exist_ok=True)

    skill_files = user_skill_files(codex_home)
    skills_off = skills_off_override(skill_files)
    say(f"Your own skills switched off for the test: {len(skill_files)}")
    say(f"Tasks: {', '.join(t['id'] for t in tasks)}")

    if args.check:
        return run_check(args, tasks, codex_cmd, codex_home, skills_off, out_dir)

    header = {
        "date": dt.datetime.now().isoformat(timespec="seconds"),
        "codex": codex_version(codex_cmd, codex_env(codex_home)),
        "model": args.model,
        "effort": args.effort,
        "runs per task and setup": args.runs,
        "python": platform.python_version(),
        "os": platform.platform(),
        "repo commit": repo_commit(),
        "own skills switched off": len(skill_files),
    }

    runs_file = out_dir / "runs.jsonl"
    done = {k for k, r in load_records(runs_file).items() if r.get("status") in ("ok", "timeout")}
    jobs = []
    for task in tasks:
        for run_no in range(1, args.runs + 1):
            order = args.arms if run_no % 2 == 1 else list(reversed(args.arms))
            for arm in order:
                job_id = f"{task['id']}__{arm}__r{run_no}"
                if job_id in done:
                    continue
                jobs.append({"id": job_id, "task": task, "arm": arm, "run": run_no,
                             "job_dir": work_root / out_dir.name / neutral_name(job_id)})
    total = len(jobs)
    say(f"Jobs to run: {total} (already done: {len(done)}). Results: {out_dir}")
    if total:
        finished = 0
        pool = ThreadPoolExecutor(max_workers=args.parallel)
        futures = [pool.submit(run_job, j, args, codex_cmd, codex_home, skills_off, out_dir) for j in jobs]
        try:
            for fut in as_completed(futures):
                rec = fut.result()
                append_record(runs_file, rec)
                finished += 1
                if rec.get("status") == "harness_error":
                    say(f"[{finished}/{total}] {rec['job']}: harness error: {rec.get('error')}")
                else:
                    say(f"[{finished}/{total}] {rec['job']}: {rec['status']}, "
                        f"{'solved' if rec.get('solved') else 'not solved'} "
                        f"({rec.get('checks_passed')}/{rec.get('checks_total')} checks), "
                        f"{rec.get('minutes')} min, {rec.get('fresh_tokens'):,} fresh tokens")
        except KeyboardInterrupt:
            say("Stopping: killing running codex processes...")
            with _running_lock:
                for proc in list(_running):
                    kill_tree(proc)
            pool.shutdown(wait=False, cancel_futures=True)
            say(f"Stopped. Run again with --out {out_dir} to resume.")
            return 130
        pool.shutdown(wait=True)

    write_summary(out_dir, header, tasks, args.arms)
    say(f"Summary: {out_dir / 'summary.md'}")
    say(f"To resume or add runs later: --out {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
