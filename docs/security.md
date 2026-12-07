# Security and authority model

## Principles

- Settings belong in configuration; secrets belong in the runtime secret store and never in Git.
- A connected service is not blanket permission to write, submit, purchase, deploy, or message.
- Local commit, remote push, repository visibility, deployment, and credential mutation are separate gates.
- User data remains outside the portable repository.
- Every external side effect requires exact target readback before success is claimed.
- Free or subscription-included routes must never be silently replaced with metered routes.

## Repository denylist

The verification script rejects known live-runtime artifacts, including `.env`, `auth.json`, `state.db`, session/log directories, and personal memory files. It also scans text for common credential formats and machine-specific private paths.

The scanner is a guardrail, not proof that no secret exists. Review the staged diff and Git history before every push.

## Model routing constraints

- Task classification must be deterministic or use a bounded low-cost classifier.
- The selected route and reason must be logged without storing private prompt bodies.
- A route may only use providers already authorized under the current spending policy.
- Failure fallback must respect provider cooldowns and stop permanent-model-retirement retries.
- High-risk actions remain approval-gated regardless of model strength.
