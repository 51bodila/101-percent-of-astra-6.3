#!/usr/bin/env python3
"""Stand-in for codex, used by `run.py --fake` to test the runner itself.

exec: reads the prompt from stdin, lays the task's reference/ over the -C folder
(the "agent" solves the task), prints codex-style JSON events and writes -o.
debug prompt-input: prints the cwd's AGENTS.md and the skill names it would see.
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path


def arg_after(argv, flag):
    if flag in argv:
        i = argv.index(flag)
        if i + 1 < len(argv):
            return argv[i + 1]
    return None


def emit(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def do_exec(argv):
    prompt = sys.stdin.read()
    work = Path(arg_after(argv, "-C") or os.getcwd())
    last = arg_after(argv, "-o")
    sys.stderr.write(f"fake codex: {len(prompt)} prompt chars, args: {json.dumps(argv)}\n")
    if os.environ.get("FAKE_CODEX_SLEEP"):
        time.sleep(float(os.environ["FAKE_CODEX_SLEEP"]))

    emit({"type": "thread.started", "thread_id": "fake-thread"})
    emit({"type": "turn.started"})
    task_dir = os.environ.get("ASTRA_EVAL_TASK_DIR")
    changes = []
    if task_dir and os.environ.get("FAKE_CODEX_NO_SOLVE") != "1":
        ref = Path(task_dir) / "reference"
        if ref.is_dir():
            for src in ref.rglob("*"):
                if src.is_dir() or src.name == "_delete.txt" or "__pycache__" in src.parts:
                    continue
                dst = work / src.relative_to(ref)
                dst.parent.mkdir(parents=True, exist_ok=True)
                kind = "update" if dst.exists() else "add"
                shutil.copyfile(src, dst)
                changes.append({"path": str(dst), "kind": kind})
            dele = ref / "_delete.txt"
            if dele.is_file():
                for line in dele.read_text(encoding="utf-8").splitlines():
                    rel = line.strip()
                    if rel and (work / rel).exists():
                        (work / rel).unlink()
                        changes.append({"path": str(work / rel), "kind": "delete"})
    emit({"type": "item.completed", "item": {
        "id": "item_0", "type": "command_execution", "command": "python -m unittest discover -s tests",
        "aggregated_output": "OK", "exit_code": 0, "status": "completed"}})
    emit({"type": "item.completed", "item": {
        "id": "item_1", "type": "command_execution", "command": "cat tests/test_x.py",
        "aggregated_output": "", "exit_code": 0, "status": "completed"}})
    if changes:
        emit({"type": "item.completed", "item": {"id": "item_2", "type": "file_change",
                                                  "changes": changes, "status": "completed"}})
    message = "Done (fake codex)."
    emit({"type": "item.completed", "item": {"id": "item_3", "type": "agent_message", "text": message}})
    with_rules = (work / "AGENTS.md").is_file()
    emit({"type": "turn.completed", "usage": {
        "input_tokens": 52000 if with_rules else 48000,
        "cached_input_tokens": 30000,
        "output_tokens": 2600 if with_rules else 2400,
        "reasoning_output_tokens": 900,
    }})
    if last:
        Path(last).write_text(message, encoding="utf-8")
    return int(os.environ.get("FAKE_CODEX_EXIT", "0"))


def do_prompt_input(argv):
    cwd = Path(os.getcwd())
    agents = cwd / "AGENTS.md"
    if agents.is_file():
        print("# AGENTS.md instructions for " + str(cwd))
        print(agents.read_text(encoding="utf-8"))
    skills_root = cwd / ".agents" / "skills"
    print("## Skills")
    for name in ["imagegen", "openai-docs", "skill-creator", "skill-installer"]:
        print(f"- {name}: (built-in)")
    if skills_root.is_dir():
        for d in sorted(p for p in skills_root.iterdir() if (p / "SKILL.md").is_file()):
            print(f"- {d.name}: (file: {d / 'SKILL.md'})")
    sys.stderr.write(f"fake codex args: {json.dumps(argv)}\n")
    return 0


def main():
    argv = sys.argv[1:]
    if "--version" in argv:
        print("codex-cli 0.0.0-fake")
        return 0
    if "debug" in argv and "prompt-input" in argv:
        return do_prompt_input(argv)
    if "exec" in argv:
        return do_exec(argv)
    sys.stderr.write("fake codex: unsupported command\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
