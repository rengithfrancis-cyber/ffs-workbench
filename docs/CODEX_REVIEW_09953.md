# Independent closure review — FFS Workbench 0.99.53

Reviewed 28 October 2026 against application `8f6a9f24f5ca1306614c13ac69497f27e3012afb`; review request `d66cea34b53bfd233f382072571f2094a263af3b`. Previous review/evidence commit: `3fe2190321bac9a39fa40bf505cb0806c17faa13`.

**R-81's reported cross-record draft loss is repaired. One related P2 defect remains: R-82, edits made on the same record during a review or issuance save are erased when that save completes.** Repair R-82 before deployment; this is not an unqualified clean-release recommendation.

Review used an isolated archive and disposable databases. Claude remains implementation owner. No application implementation, owner document, production database or AWS resource was changed. Review artifacts are uncommitted.

## R-82 — P2: Review and issuance completion erase edits made after Submit on the same record

**Locations:** `web/app.js:1754` and `web/app.js:1790`; the corresponding input handlers mutate the captured draft at `:1745–1748` and `:1782–1785`.

Both completion handlers check object identity before clearing the entire draft. That protects a different record's replacement draft, but the current form edits the same object in place. Its identity therefore remains unchanged even after the user types new, unsent text. The completed save clears that object from state and refreshes the form from an empty default.

**Deterministic independent reproductions:**

1. On saved assessment A, submit a review with notes `First submitted review`. Let the real server save the event, but hold its response in the browser.
2. Without navigating, replace the notes with `Second review typed during save`.
3. Release the saved response. The first review is correctly stored and the card shows SUBMITTED, but the notes field becomes **empty**. The second text was neither submitted nor retained.
4. Repeat on an accepted assessment's issuance form: submit `First issued conclusion`, hold its response, type `Second conclusion typed during save`, then release. The package is issued, but the newly typed conclusion becomes **empty**.

Both desired-behavior assertions fail against the immutable 0.99.53 source, after the actual server write and refreshed card are observed. No arbitrary sleep or app modification is involved. This is loss of unsaved work; it does not demonstrate corruption of stored reviews or issued package bytes. The same object-identity logic covers other mutable fields, but notes and conclusion text are the two independently reproduced cases.

**Repair direction:** distinguish the submitted version of a draft from later edits. Clear only fields still equal to their submitted values, or retain the draft if its edit generation changed. Keep the record/host binding and stale-GET guards. Add same-record late-edit cases for review and issuance; the new author suite covers this scenario only for comments. A whole-object identity check is not an edit-version check.

**Evidence:** [probe](evidence/codex-review-09953-20261028/codex-late-edits-09953.spec.cjs), [failure log](evidence/codex-review-09953-20261028/late-edits-verified.log), `review-late-edit.png`, `issuance-late-edit.png`, and the two Playwright failure contexts in the evidence folder. The initial attempt could not bind its local server inside the sandbox; the reported failures are from the subsequent authorized run, where both tests reached their final content assertions.

This is an adjacent pre-existing draft-loss behavior, not evidence that the cross-record fix introduced it.

## R-81 closure and neighboring paths

The original independent A-to-B held-comment-save reproduction now passes unchanged: B's unsaved text survives, A's comment is stored, and B has no saved comment. The original R-79 held-GET reproduction also passes unchanged.

An additional independent six-case matrix covers successful and rejected POST completions after navigating from A to B for **comments, review and issuance**. All six pass: B retains its entered name and text, receives no stale error, and is not re-read by A's completion. Failed A saves appear in the global status line. Success cases use real server writes; failure cases deliberately return a held HTTP 422 response. These are local disposable records.

The reported R-81 cross-record defect can close. Its broader instruction to preserve post-submit edits is only partly implemented: comments have a submitted-field comparison; review and issuance still have R-82.

The navigation behavior is reasonable: completion reports status without replacing the current record's card, and reopening the originating record fetches its stored state. A further `cardShows` check after review's awaited `refreshWorkspace()` would avoid a redundant refresh if navigation happens during that await. Static inspection shows that the existing final GET and draft-selection guards still protect the current record; this observation is not a separately reproduced data-loss finding.

## Independent verification

| Check | Result |
|---|---|
| Immutable manifest | All 1,254 recorded hashes match |
| Python / SQLite | 1,227 run, passed; 8 skipped |
| Python / disposable PostgreSQL | 1,227 run, passed; 10 skipped |
| JavaScript | 69 passed |
| Frontend API contracts | Passed |
| Original full browser suite | 249/249 passed on the first run, no retries or flaky results; 11.0 minutes |
| Original R-79 and R-81 independent browser probes | 2 passed unchanged |
| Cross-record success/error matrix | 6 passed |
| New same-record review/issuance preservation probes | 2 failed at the expected-value assertions: R-82 |
| Original starter calculations | 55/55 calculate |
| Independent material/route sweep | 440 combinations; 431 resolved with matching previews, 6 expected missing supplied-toughness refusals, 3 expected bolt/nozzle Master Curve refusals |
| Master Curve API sweep | 52 accepted and 3 expected refusals; no request-check 500s, unexpected results, hidden-c changes or neutral-value changes |
| Public-tool yield guards | 28 expected-status checks passed |
| Embedded-ring bound | 56 checks passed |

The existing owner-feedback and calculation repairs retain their software closure under these regression checks. H91, H92, H94 and H95 remain PE items. This review does not establish engineering acceptance or prove the absence of all application defects. Historical comments intermittency remains attributed to R-79 as a likely cause, not a proven explanation of every past run.

## Deployment artifact check

Read-only local checks confirm:

- Application archive SHA-256: `51ca0537d343e2bc63b4e83d73e8e2de8ff5ab10aabe336e7723577d982a9dd3`; **871 regular files**.
- Operators archive SHA-256: `7bb1a4ccdbd390a0f61d9d504e5595d2115b714bee0406a499ddc0bf0a7838c1`; **6 regular files**.
- All **148** matched runtime files under backend, web and scripts agree byte-for-byte with application commit `8f6a9f2`.
- No archive filenames match the checked database, PDF, private-key or credential patterns. This is a filename screening, not a comprehensive secret-content audit.

The hashes and count agree with the handoff. AWS preflight, image publication, schema migration and the claimed 0.99.25 upgrade rehearsal were not independently rerun in this review. Nothing was deployed.

Evidence is under [docs/evidence/codex-review-09953-20261028](evidence/codex-review-09953-20261028/). Source/probes ran in `.work/codex-review-09953/`; the shared implementation and its tests were left unchanged.
