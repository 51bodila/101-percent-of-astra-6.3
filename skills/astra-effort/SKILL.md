---
name: astra-effort
description: Choose the reasoning effort for GPT-6.3 Astra in Codex or the API. Use when picking or changing effort, or when quality or cost looks wrong. Not for writing prompts or for Persistent mode setup.
---

# Choose reasoning effort

OpenAI: "Treat `reasoning.effort` as a tuning knob, not the primary way to recover quality." Fix the prompt and context first (Goal, Context, Constraints, Done when), then tune effort.

## Procedure

1. Start at medium for everyday work. Launch page: "At medium effort, a setting people more commonly use for day-to-day work, GPT-6.3 Astra achieves the highest scores and the lowest cost per task across key benchmarks."
2. Use low for trivial edits. Note: the Codex best-practices line "start with **Light**" was written for GPT-6 Astra (6.0). For 6.3, OpenAI's launch page points to medium.
3. Move to high, xhigh or max only when your evals show a clear benefit. OpenAI: "Only use when your evals show a clear benefit that justifies the extra latency and cost."
4. To compare, run the same tasks with the same reasoning settings and note score, time and cost.
5. If a task is a long run that can check its own progress, consider Persistent mode instead (see astra-persistent). You can use "a fixed reasoning effort or persistent reasoning, but not both in the same request." In the API, leave effort unset for Persistent mode.
6. In the API, leave room for output. OpenAI recommends "reserving at least 25,000 tokens for reasoning and outputs".
7. Codex config key: `model_reasoning_effort` in `~/.codex/config.toml` or a profile file. Codex docs: levels such as `low`, `medium`, `high`, `xhigh`, `max`; "Available levels depend on the model and client."

## OpenAI's examples per level

From OpenAI's model selection guide:
- Low: "Turning a clear brief into polished work that follows your existing style and conventions."
- Medium: "Revising an app to match a mockup while keeping its existing features working."
- Extra high: "Comparing conflicting studies and testing which assumptions could change your decision."

## Astra or Sol

OpenAI's Codex prompting guide: "Start with GPT-6.2 Sol for everyday coding. For a bug that spans several services, try GPT-6.3 Astra and ask it to trace the failure, fix it, and verify the result." Use Astra for the hard, multi-step work; routine edits can go to Sol.

## Fast and Ultrafast

OpenAI help center: "On personal plans, Fast generally costs 2x the Standard credit rate, including for GPT-6.3 Astra. GPT-6.3 Astra doesn't support Ultrafast."

## Don't

- Don't raise effort to cover a vague prompt.
- Don't default to xhigh or max without evals.
- Don't combine a fixed effort with Persistent mode in one request.
- Don't change effort mid-comparison. Keep settings equal across runs.
