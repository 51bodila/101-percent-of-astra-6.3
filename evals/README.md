# Evals: Codex with and without this repo

The same coding tasks, run through `codex exec` twice:

- **without the repo** (`baseline`): plain Codex.
- **with the repo** (`astra`): this repo's `AGENTS.md` and `skills/`.

Same model, same effort, same prompt. Each task has hidden tests that Codex never sees. After Codex finishes, `score.py` runs them on what it left behind.

## Why project level is the same thing

`install.sh` puts the rules in `~/.codex/AGENTS.md` and the skills in `~/.agents/skills/`. For the test, `run.py` puts the same files into each task copy instead: `AGENTS.md` in the project root and the skills in `.agents/skills/`. Codex reads a project `AGENTS.md` and project skills the same way, so the model gets the same text. This way both setups can run at the same time on one machine without touching your own Codex.

## Keeping the baseline clean

Anything in your own Codex setup would load into both setups and blur the result. So:

1. **Use a separate Codex home** (`--codex-home`) with its own sign-in, and no `AGENTS.md` in it. `run.py` refuses to start if that home has a non-empty `AGENTS.md` or `AGENTS.override.md`.
2. **Your own skills are switched off.** Codex finds `~/.agents/skills` through your user profile, so a separate home doesn't hide them. `run.py` switches off every `SKILL.md` it finds there (and in `CODEX_HOME/skills`) on every call, with `-c skills.config=[{path='...SKILL.md', enabled=false}, ...]`. Codex's built-in skills stay on in both setups.
3. Plugins, apps and memories are off (`--disable plugins --disable apps --disable memories`), and every run is `--ephemeral`.

`--check` proves it before you spend tokens: it asks Codex what it would load (`codex debug prompt-input`) in both setups and fails unless the baseline sees none of our skills or rules and the other setup sees all of them.

Never copy `auth.json`. Sign in to the separate home instead.

## Run it

Windows (PowerShell), from the repo root. Use the real `codex.exe`, not the npm `codex.cmd` wrapper:

```powershell
$env:CODEX_HOME = "$HOME\astra-evals\codex-home"; codex login; Remove-Item Env:CODEX_HOME
$codex = "$env:APPDATA\npm\node_modules\@openai\codex\node_modules\@openai\codex-win32-x64\vendor\x86_64-pc-windows-msvc\bin\codex.exe"
python evals\run.py --check --codex-home "$HOME\astra-evals\codex-home" --codex $codex
python evals\run.py --codex-home "$HOME\astra-evals\codex-home" --codex $codex --runs 2 --parallel 4
```

macOS / Linux:

```bash
CODEX_HOME=~/astra-evals/codex-home codex login
python3 evals/run.py --check --codex-home ~/astra-evals/codex-home
python3 evals/run.py --codex-home ~/astra-evals/codex-home --runs 2 --parallel 4
```

Useful options: `--tasks a,b` (some tasks only), `--arms baseline` (one setup), `--out FOLDER` (reuse it to resume: finished runs are skipped, failed ones run again), `--keep-work` (keep the task copies), `--fake` (tests this script with a stand-in for Codex, no tokens).

It uses your Codex plan's limits: every task runs `runs x 2` times.

## What you get

`evals/results/DATE/`:

- `runs.jsonl`: one line per run.
- `summary.md` and `summary.json`: averages per task and setup.
- `logs/`: Codex's JSON events, its last message and the test results for each run.

| Column | Meaning |
| --- | --- |
| Solved | Runs where every hidden check passed. |
| Hidden checks passed | Average share of hidden checks passed. |
| Minutes | Wall-clock time per run. |
| Input tokens / Cached input / Output tokens | From Codex's own usage report. Output includes reasoning. |
| Fresh tokens | Input minus cached input, plus output. The tokens that cost the most. |
| Commands | Commands Codex ran. |
| Ran tests | Share of runs where Codex ran unittest, pytest or python on a test file. |
| Tests added | New `def test` functions in the project after the run. |
| Timeouts / Errors | Runs stopped by the time limit, or where Codex exited with an error. |

## Task format

`evals/tasks/ID/`: `prompt.md` (what Codex is asked), `repo/` (the starting project), `hidden/` (`test_hidden_*.py`, copied in only after Codex is done), `reference/` (a known good solution, used to check the task itself; `_delete.txt` lists files it removes) and `meta.json`.

## Fairness notes (read before you quote a number)

- We wrote both the repo and these tasks. Each task sits in an area one of our skills covers (`related_skill` in `meta.json`), so the set is not neutral. The prompts and hidden checks were written before any real run and are not changed after seeing results.
- The score only counts what the request asks for, plus behavior a careful engineer keeps working. Behaviors that only our AGENTS.md asks for (for example "keep servers on 127.0.0.1") live in `hidden/extra*.py`. They are shown in their own column and are never part of Solved or Hidden checks passed.
- Codex can read files outside its folder, so the runner keeps each work folder outside the repo clone, gives it a neutral name (no task or arm in the path), and marks a run as "peeked" if its log shows a read of the task sources. Peeked runs and runs that failed for infrastructure reasons (Codex error, rate limit) are left out of every average and counted apart. Rerunning with the same `--out` retries failed runs.
- 2 runs per task is a small sample. Only large differences mean anything; small ones can be noise.
