# 101% of Astra 6.3

Seven Codex skills, an AGENTS.md and a Codex profile that set up GPT-6.3 Astra the way OpenAI's own docs describe. Every rule links back to an OpenAI page in [SOURCES.md](SOURCES.md).

Tested on Codex CLI 0.177.4 with `gpt-6.3-astra`: all seven skills load, and a test task used `$astra-task` and `$astra-verify` end to end.

## Install

Needs Codex CLI 0.177.1 or newer (`codex --version`).

macOS / Linux:
```bash
git clone https://github.com/51bodila/101-percent-of-astra-6.3 && cd 101-percent-of-astra-6.3 && ./install.sh
```

Windows (PowerShell):
```powershell
git clone https://github.com/51bodila/101-percent-of-astra-6.3; cd 101-percent-of-astra-6.3; .\install.ps1
```

This copies the skills to `~/.agents/skills`, the profile to `~/.codex/astra.config.toml`, and adds the rules to `~/.codex/AGENTS.md` as one marked block. Your own lines stay. Every file it changes is backed up first, and running it twice is safe.

Codex lists skills by name only, so call them by name: `$astra-task ...`.

Start Codex with the profile:
```bash
codex -p astra
```

## Start here

Fix the instructions you already have:
```
$astra-tune-instructions
```
It backs up your AGENTS.md and prompts, removes broad rules one at a time, rebuilds the rest around Goal, Context, Constraints and Done when, and shows you a diff before anything changes.

## The skills

| Skill | Use it when |
|---|---|
| `$astra-tune-instructions` | Your AGENTS.md or prompts were written for older models |
| `$astra-task` | You start a real task: turns a rough request into Goal, Context, Constraints, Done when |
| `$astra-spec` | A bigger build: interview, short spec, HTML mockup, then piece by piece |
| `$astra-persistent` | A long, hard task that can check its own progress (tests, a target number) |
| `$astra-verify` | Before you call a task done: checks, diff review, what wasn't covered |
| `$astra-retro` | Codex made the same mistake twice: adds one line to AGENTS.md |
| `$astra-effort` | Picking reasoning effort: medium by default, more only when tests show it helps |

## What's inside

```
AGENTS.md                    short global AGENTS.md for Astra 6.3
config/astra.config.toml     Codex profile: gpt-6.3-astra, medium effort
skills/                      the seven skills
install.sh / install.ps1     installers with backups
scripts/validate.py          format checks (python scripts/validate.py)
SOURCES.md                   every OpenAI page the rules come from
```

## Uninstall

Delete the `astra-*` folders in `~/.agents/skills`, `~/.codex/astra.config.toml`, and the block between the `gpt-6.3-astra-skills` markers in `~/.codex/AGENTS.md`. Backups are next to each file as `*.bak-gpt-6.3-astra-skills-<date>`.
