---
name: astra-tune-instructions
description: Audit and trim AGENTS.md, custom instructions and prompts for GPT-6.3 Astra, one rule at a time, with backups and a diff. Use when instructions were written for older models. Skip for writing a new task brief.
---

# Tune instructions for Astra 6.3

OpenAI: "Try removing broad instructions about formatting, coding style, and frontend design one at a time."
OpenAI also says: "Keep the conventions, design requirements, and output formats your application relies on."
And: "A short, accurate `AGENTS.md` is more useful than a long file full of vague rules."

Eric Lim (OpenAI) said the same on X: revisit your AGENTS.md and prompts and remove instructions accumulated from older models (X post, not an OpenAI doc).

Scope: edit only the instruction files the user names (AGENTS.md, custom instructions, prompt files). Touch no code.

## Procedure

1. Find the instruction files: global `~/.codex/AGENTS.md`, repo root `AGENTS.md`, nested ones. Files closer to the working directory override earlier ones. The default size limit is 32 KiB (`project_doc_max_bytes`).
2. Back up every file first (for example `AGENTS.md.bak`). Never edit without a backup.
3. Sort each rule into one of two piles.
   - Cut candidates: broad formatting rules, generic coding style, frontend-design advice (OpenAI 6.3 guide).
   - Also cut nags written for older models (Eric Provencher, OpenAI blog, Sep 2026): "always run the tests" reminders, "stop for review after the first implementation", "read all docs or a repo map before every edit".
   - Keep: repo layout, how to run, build/test/lint commands, conventions the project relies on, output formats the app parses, do-not rules, security rules, what done means and how to verify.
4. Remove cut candidates one at a time. After each removal, re-run the same task with the same reasoning settings and compare. OpenAI: "Compare each change on the same tasks with the reasoning settings you use in production." If quality drops, put the rule back.
5. Rebuild the remaining text around four parts: Goal, Context, Constraints, Done when. Describe the result, not every step.
6. Add what is missing:
   - Verification: what done means and how to check it.
   - Blocker rule: "change your approach within the task scope and continue" unless a real blocker requires stopping.
   - Scope limits. OpenAI notes Astra may "continue past warnings or take actions beyond what the user had asked it to do", so keep explicit limits on files, actions and sandbox.
7. Keep the root file short. For long material, link to task-specific markdown files (planning, review, architecture).
8. Show a unified diff of every changed file. Wait for the user to accept it.

## Structure to aim for

```md
# AGENTS.md
## Layout and commands
<repo map, run, build, test, lint>
## Conventions
<only what the project really relies on>
## Do not
<scope limits, security, files never to touch>
## Done means
<how to verify, what to report>
## If blocked
<change approach within scope and continue; ask only before substituting a different result>
```

## Model string

To move API code to Astra 6.3, run `$openai-docs migrate this project to gpt-6.3-astra` in Codex. OpenAI's upgrade guide says: "Do not perform a blind model-string replacement."

## Evals

OpenAI advises "leaning on robust evals in your application to test the performance of new models". Pick 3 to 5 real tasks, run them before and after the edit, same reasoning settings, and compare the results.

## Don't

- Don't delete rules in bulk. One at a time, with a re-test.
- Don't cut conventions or output formats the project relies on.
- Don't add "always run the tests" or "run the tests before finishing". Astra runs tests on its own.
- Don't add "stop and ask after the first step" rules.
- Don't change files outside the instruction files.
- Don't edit without a backup and a diff.
- Don't raise reasoning effort to fix a bad prompt. OpenAI: treat effort as "a tuning knob, not the primary way to recover quality".
