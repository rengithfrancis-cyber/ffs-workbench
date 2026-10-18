# Project working agreement

## Active temporary ownership transfer

The owner explicitly requested: “I want to hand of development to claude till we have enough tokens.” **Claude is now the single implementation owner**, starting from application 0.15.0, until the owner explicitly returns development to Codex. This exception takes precedence over the standing strategy and review-only restrictions below and in older handoffs.

- Claude owns architecture, calculation engine, backend/API, storage/migrations, frontend, tests, documentation, integration, fixes and release preparation within the existing authorized project scope. Claude may implement fixes found while verifying 0.15.0 and continue subsequent increments without waiting for Codex.
- Codex stops implementation after preparing this transfer. Do not edit implementation files concurrently or resume Codex work automatically based on an assumed token reset.
- Keep one implementation owner. This transfer does not automatically authorize split implementation or implementation subagents.
- Claude's review of unchanged Codex work can be independent review. Validation of Claude-authored changes is implementation verification, not independent review. Record that distinction; later independent review and engineering acceptance remain separate.
- Follow [the development handoff](docs/CLAUDE_DEVELOPMENT_HANDOFF.md). Preserve existing work, immutable records, source evidence and historical verification results. Routine implementation and fixes within scope need no additional permission.
- When the owner returns development to Codex, record the latest stable revision/manifest, checks, outstanding work and in-flight edits before changing this active exception. The standing strategy below then resumes.

## Implementation and review ownership

The owner has explicitly chosen **Codex as the single implementation owner, with Claude as an independent reviewer**. This is the default for the current work and all future increments unless the owner explicitly changes it.

- **Codex owns implementation end to end:** architecture, calculation-engine implementation, backend/API, database and migrations, frontend, tests, documentation, integration, fixes and release preparation within the authorized task scope.
- **Claude reviews completed changes:** correctness, consistency with supplied engineering sources, usability, regressions, missing tests and maintainability. Claude reports findings and proposed fixes; Codex implements the fixes and verifies them.
- Do not automatically split implementation between assistants, assign frontend/backend file ownership to different assistants, or launch implementation subagents. An exception requires an explicit request from the owner for that task.
- Claude's review role does not authorize editing application code, tests, dependencies, configuration, shared plans or engineering records. Review notes and generated verification artifacts may be written for a requested review. Use isolated temporary data for checks and respect execution restrictions.
- Independent review is useful evidence, not an automatic permission gate. Codex continues authorized implementation and verification without waiting for Claude unless the owner explicitly requests a review hold or a concrete blocker requires input.
- Assistant code review does not establish engineering acceptance or full code applicability.

## Shared workspace and existing work

Both assistants may access the same project folder. Preserve contributions already present; inspect and integrate them rather than replacing or reverting them because ownership changed. Do not edit the same implementation files concurrently. If an older implementation assignment is still in flight, coordinate a stop before taking over those files.

The split-implementation assignments in `docs/CLAUDE_HANDOFF.md`, `docs/CLAUDE_SAVED_STUDIES_HANDOFF.md` and historical ownership tables are superseded by this agreement. Their technical requirements and completion notes remain useful evidence. Codex owns integration and subsequent changes to saved studies; Claude's delivered frontend work remains intact.

## Review handoff

For a requested Claude review, Codex identifies the completed scope, files or stable revision, expected behavior, checks run and known limitations. Claude returns actionable findings with severity, file/line references, observed versus expected behavior and reproduction or test evidence where available. Distinguish confirmed defects from suggestions and questions. Do not claim checks passed unless they ran; state explicitly when no actionable findings were found.

Codex evaluates findings, implements warranted changes, runs relevant verification and updates the project record. No additional approval is needed for routine fixes already within the owner's authorized scope.
