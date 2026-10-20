# Architecture

## Layers

1. **Hermes runtime** — conversation loop, tools, gateway, cron, delegation, provider adapters, and session storage.
2. **Avion control plane** — skills, authority rules, routing policy, task registry, source-preservation procedure, and verification standards.
3. **Private knowledge plane** — user profile, project handoffs, and personal records in an external vault. This repository contains interfaces and templates, not the records themselves.
4. **Execution plane** — local file tools, browser automation, GitHub, external coding agents, databases, calendars, and other explicitly connected services.
5. **Evidence plane** — tests, exact execution handles, commit SHAs, remote readback, and dated handoffs.

## Request flow

```text
user request
  -> retrieve only relevant durable context
  -> classify authority and side-effect gates
  -> choose deterministic tool or model route
  -> preserve source and claim exclusive edit scope
  -> execute bounded task
  -> independently verify artifact/external state
  -> record evidence, blockers, and next action
```

## Model routing

The current implementation uses three mechanisms:

- **Foreground task routing:** a deterministic local classifier upgrades coding, investigation, multi-step, and high-stakes prompts from Luna to Sol before the agent is built. Explicit model picks, rewinds, hidden widget intents, and hosted-room turns are excluded. Once upgraded, a session is not automatically downgraded, preserving cache locality.
- **Delegation routing:** difficult isolated implementation/review can be explicitly delegated to Sol with a global concurrency cap.
- **Failure fallback:** Hermes tries an ordered list of independently verified free providers when the primary route fails.

These are not equivalent. The foreground router is deterministic and auditable; it does not spend a model call to choose a model and cannot select a route absent from explicit configuration. Future work should add durable route telemetry and measured threshold tuning rather than an opaque LLM classifier.

## Continuity

- Task-scoped sessions reduce inherited context and compaction overhead.
- Checkpoints preserve source before external workers edit.
- OpenCode is an external recovery worker, not a native provider fallback.
- Long provider cooldowns checkpoint and stop instead of retrying early.
- External writes are verified by exact readback before being reported complete.
