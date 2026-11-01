# 0.99.58 — Shared bounded walk for the step-guide tests

[Codex's review of 0.99.57](CODEX_REVIEW_09957.md) accepted the caught-click diagnostic with no finding. A local multi-agent code review the
owner ran on 0.99.57 the same day raised test-only points on the diagnostic; the owner asked for them as one increment. This increment
changes two browser tests and their shared fixtures and no application logic (version strings and the inventory hash only); this is the
author's own implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09958.md](CODEX_REVIEW_REQUEST_09958.md)).
Engine 0.68.1 unchanged; inventory 2.0.54 (versions only). No engineering assumption is added, so there is no new register entry.

## What changed

`walkToRun(page, name, {stopAt, passes, clickTimeout})` in `tests/browser/fixtures.cjs` is now the one walk through the step guide:

- **Every click is bounded** (10 s): the sample-fill button, Next and, new, **Run**. The 0.99.57 diagnostic covered Next only, so a Run
  control detaching between its count and its click would have died as a bare test timeout with no history.
- **A caught click records what Playwright knew and what the page then showed:** the first five lines of the error (the call log says
  whether the control was detached, hidden or covered) and the controls visible afterwards (`now visible: run`, for instance), as a
  `caught-click` annotation and in the walk's history. Codex's suggestion to record the control visible after the failure is taken.
- **Any failure inside the loop rethrows with the history appended**, so a visibility or busy-state failure on a later pass still names
  the clicks that were caught before it; the list reporter does not print annotations.
- **The same click failure on two consecutive passes ends the walk**, since nothing is changing; the early failure then arrives after two
  bounded clicks rather than twelve.
- **Sample names appear once**: in the annotation (where the test title does not identify the sample) and at the head of the failure
  message, not in every joined line.
- `own-workflow.spec.cjs` used a near-verbatim copy of the old walk with an unbounded Next click; it now calls the shared walk with
  `stopAt: ['company', 'run']` and keeps its own assertions.

The twelve-pass guard, the sample verdict and the persistence assertions are unchanged; no waiting was added. Other specs that click Run
once after a single count (`crack-front`, `new-assessment`, `outside-family`, `transitions-09939`) are not loops and are left alone.

**Fault injection (scratch copies, not committed):** a forced stale Run observation on sample 39 passes with one annotation
(`pass 5: Next click failed: … waiting for locator … ; now visible: run`); a Run click rejected once passes with a `Run click failed`
annotation and recovery on the next pass; Run hidden and every Next click rejected fails in about two seconds after two identical
failures, with both in the message. The probe filter was anchored to the spec file after a bare `probe` filter matched the scratch
directory name and selected the full suite, the same slip Codex recorded in its 0.99.54 review.

The 0.99.57 increment note's "no application file" is corrected to "no application logic" (Codex and the code review both called it
too literal).

## Versions

Application 0.99.58; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.54 (statuses unchanged). No schema change (14).
No deployment kit was built: nothing in the runtime changed except version strings, and 0.99.56 is the live PE-evaluation release
([AWS_DEPLOYMENT_09956.md](AWS_DEPLOYMENT_09956.md)).
