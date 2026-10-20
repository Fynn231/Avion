# Avion

Avion is a personal AI operating layer built on [Hermes Agent](https://github.com/NousResearch/hermes-agent). It combines durable project context, explicit authority boundaries, task-scoped model routing, verified tool execution, recovery checkpoints, and reusable skills.

This repository is the **sanitized, portable control plane**. It deliberately does not contain the live Hermes profile, credentials, session database, conversation transcripts, personal Obsidian vault, resumes, application records, or provider tokens.

## What is here

- `skills/` — reusable operating procedures for context retrieval, project handoff, verification, and controlled orchestration.
- `config/routing.example.yaml` — credential-free example of the current model-routing policy.
- `docs/architecture.md` — system boundaries and data flow.
- `docs/security.md` — authority, privacy, and publication rules.
- `docs/roadmap.md` — path from tool-using assistant toward a proactive, permission-aware personal agent.
- `patches/` — independently tested local fixes proposed for Hermes.
- `scripts/verify_repo.py` and `tests/` — checks that publication candidates exclude known private runtime artifacts.

## Current verified routing policy

- Routine foreground work: `openai-codex/gpt-6-luna`
- Complex coding, investigation, multi-step, and high-stakes foreground work: deterministic pre-call upgrade to `openai-codex/gpt-6.1-sol`
- Difficult delegated implementation/review: `openai-codex/gpt-6.1-sol`
- Native failure fallback: verified free OpenRouter models, in order
- External coding recovery: bounded OpenCode free-model task in an isolated worktree
- Copilot: native `gpt-4.1` authorization/inference verified as a manual reserve; not automatic until usage/overage policy is known
- Deterministic inspection, counting, hashing, and validation: scripts/tools rather than LLM calls

Hermes' built-in fallback remains failure-based. Avion's local Hermes patch adds a separate deterministic task-complexity router before the first model call; the patch and regression tests are preserved under `patches/`.

## Safety boundary

Never copy these into this repository:

- `.env`, `auth.json`, `state.db`, or session/log directories
- live `config.yaml`
- `USER.md`, `MEMORY.md`, or private vault notes
- credentials, cookies, browser profiles, resumes, or application history
- raw provider responses containing account or user data

Run the local gate before every commit:

```bash
python3 scripts/verify_repo.py
python3 -m unittest discover -s tests -v
```

## Status

Private development repository. This is a real operating-system layer and reliability harness, but not yet a fully autonomous JARVIS replacement. See `docs/roadmap.md` for the missing proactive and recovery loops.
