---
name: avion-core
description: "Use when persistent personal context and verified execution are required."
version: 1.0.0
author: Avion
license: MIT
metadata:
  hermes:
    tags: [personal-ai, context, verification, handoff]
---

# Avion Core

## Context retrieval

1. Resolve the active Hermes home and external vault path; never hardcode a user's home directory.
2. Read compact built-in memory first.
3. Read the vault index, then only the two to five notes relevant to the task.
4. Treat newer explicit corrections as superseding older notes.
5. Ask only when required context cannot be retrieved safely.

## Execution

- Prefer deterministic tools for counting, arithmetic, hashing, file inventory, state inspection, and validation.
- Separate proposals from approved actions.
- Preserve uncommitted source before dispatching a writer.
- Give every worker an objective, exclusive resource scope, acceptance commands, and evidence destination.
- Never let independent writers edit the same tree concurrently.
- Verify external writes by exact readback.

## Handoff

After meaningful work, update the relevant project overview with:

- objective and constraints;
- exact files and execution handles;
- verified progress and tests;
- failed approaches;
- blockers;
- one concrete next action.

Keep private facts in the external vault, not in this skill.

## Completion

“Done” requires a working artifact or observed result, not a plan. Report what changed, what was verified, what remains, and which files were touched.
