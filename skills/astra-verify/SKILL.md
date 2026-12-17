---
name: astra-verify
description: Final check before saying a Codex task is done. Runs the relevant checks, compares the result to the Done when, reviews the diff, and reports what was not covered. Use at the end of a task. Not for adding features.
---

# Verify before done

OpenAI's advice: "Don't stop at asking Codex to make a change." Create tests when needed, run the relevant checks, confirm the result, and review the work before you accept it.

## Procedure

1. Find the Done when for this task (from the brief, the prompt, or AGENTS.md "What done means and how to verify work"). If none exists, write one line yourself.
2. Check in the real target, not a stand-in: run the proof command from the brief or AGENTS.md. Then run the checks that apply to the files you changed: tests, build, lint, type check, or a manual run. Use the commands from AGENTS.md first.
3. If a check will not run, investigate and fix the cause. Do not skip it silently.
4. Compare the actual result to the Done when, item by item. Say met or not met for each.
5. Review the diff (`git diff`, or `/review` in Codex). Look for changes outside the task scope and remove or flag them.
6. Report in this order: the check commands and their output, then a short summary.
7. End with one line on what the checks did not cover (for example: not tested in a real browser, not tested on other OSes).

## Findings

When a review or a tool reports a problem, confirm it yourself before you act on it. Don't fix what you haven't reproduced.

For a high-impact diagnosis, get a second opinion first. OpenAI's Performance Factory team "added an adversarial review: a separate Codex session that tries to disprove the proposed diagnosis."

For a visual bug, record how you triggered it. OpenAI's Afterlight write-up: "Then ask it to save the view and repeat the same movement after the fix."

## Don't

- Don't add new features or refactors while verifying.
- Don't claim done without showing the check output.
- Don't hide a failing or skipped check.
- Don't take actions beyond the task. Launch notes say Astra may "continue past warnings or take actions beyond what the user had asked".
- Don't mock, skip or weaken a test just to make it pass. If the test itself is wrong, say so and fix it openly.
