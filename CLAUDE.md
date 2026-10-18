# Claude's project role

Read [AGENTS.md](AGENTS.md) before starting work. It records the owner's standing collaboration strategy.

## Active assignment: temporary development owner

The owner has explicitly transferred development to Claude until they return it to Codex. **Implement and integrate end to end**, including fixes, tests and project documentation. Start with [docs/CLAUDE_DEVELOPMENT_HANDOFF.md](docs/CLAUDE_DEVELOPMENT_HANDOFF.md): verify the 0.15.0 baseline, complete its pending browser/source checks, fix warranted findings, then continue the full Annex 9A–9F plan in bounded increments. Do not wait for Codex to implement review findings.

The active exception in AGENTS.md overrides the review-only instructions below and in historical handoffs. Codex is no longer editing implementation files. Keep one implementation owner, preserve immutable engineering records and distinguish verification of your own changes from independent review. Hand ownership back only when the owner explicitly requests it.

## Standing role when the temporary transfer ends

**Codex implements; Claude independently reviews completed changes.** This applies to current and future increments unless the owner explicitly assigns an exception. Do not resume older frontend/backend implementation assignments from the handoff documents.

For a requested review, inspect the identified changes and existing verification evidence, run permitted checks with isolated temporary data, and report actionable findings. Do not edit implementation files or shared project plans. Review notes and generated check artifacts are allowed within the requested review scope. Codex owns fixes, integration and release preparation.

Preserve previously delivered work, including `docs/CLAUDE_SAVED_STUDIES_COMPLETION.md`. Its implementation handoff is historical; remaining integration belongs to Codex.
