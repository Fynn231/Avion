# Roadmap

## Verified foundation

- Persistent identity and scoped long-term project handoffs
- Tool execution with evidence-based completion reporting
- Bounded subagents and external coding workers
- Routine/difficult Codex split plus free failure fallbacks
- GitHub, database, browser, and local-file workflows
- Source preservation and recovery checks
- Notification retry storm repair
- Deterministic task-aware Luna-to-Sol foreground routing with explicit-override protection

## Why it still feels like “a better GPT”

The system is mostly reactive: it waits for a request, reasons inside a conversation, then uses tools. That is more capable than chat, but it does not yet maintain a continuously prioritized world model or independently close long-running goals.

## Milestones toward a JARVIS-like system

1. **Task-aware model router hardening**
   - measure false-positive and false-negative routing on real tasks
   - persist sanitized route decisions for aggregate telemetry
   - add bounded policy versions and rollback controls
   - retain the current guarantees: pre-call classification, cache-preserving upgrade-only behavior, and no unapproved paid route

2. **Durable execution supervisor**
   - checkpoint work before provider exhaustion
   - resume after cooldowns
   - route external coding tasks through isolated worktrees
   - enforce a global concurrency and resource lock policy

3. **Event intake and prioritization**
   - consume approved calendar, inbox, repository, and task events
   - deduplicate and rank by user goals, deadlines, and authority
   - distinguish notification from permission to act

4. **Closed-loop verification**
   - define acceptance before execution
   - observe deployed or remote behavior rather than trusting local output
   - measure completed outcomes, retries, cost, and human intervention

5. **Natural interface**
   - voice input/output and desktop presence
   - concise proactive briefs
   - transparent action history and one-click approval gates

6. **Portable installation**
   - bootstrap script and profile template
   - private-data adapters rather than embedded personal facts
   - reproducible tests and recovery exercises
