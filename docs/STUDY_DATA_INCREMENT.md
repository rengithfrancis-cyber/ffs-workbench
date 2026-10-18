# Manual study-case data — application 0.11.0

Working study cases now accept manual A0/A1 rows and interaction ξ directly from **Enter manual data**. Previously these changes required opening the case in the assessment editor and explicitly replacing it afterward. Both workflows remain available. The dialog uses the selected case's inputs and catalogue method/surface, independent of the current assessment editor.

Application **0.11.0** retains numerical engine **0.6.0**, applicability register **0.2.0**, study contract **0.1.0**, archive contract **1.0.0** and SQLite schema **3**. No engineering equation, coefficient dataset, provider eligibility rule, API request model or archive payload changed. Study report template **1.0.1** identifies the report wording changes below.

## Workflow and data boundaries

1. Open **Enter manual data** for a working case. Inspect its identity, method, surface, input dimensions and exact geometry ratios. A saved immutable study has no editor; create an editable copy first.
2. Enter seven finite A0 numbers and, for KCSCLE2, seven A1 numbers, plus source and entered-by records. **Apply coefficients to this case** binds the supplied rows to this case's full-precision geometry ratios. No source rows are invented, interpolated or copied automatically from another case. Existing rows are prefilled only when their method, surface and exact ratios match; mismatched bindings are displayed but need re-entry.
3. Run a new study preview. Applying coefficients invalidates all displayed study results and any in-flight preview. Unchanged source-example coefficients can be left alone when only ξ needs updating.
4. Reopen the case dialog. Enter ξ and a source for each eligible crack tip using the preview's full-precision Lr/X. Results are matched by case ID. Published values are not copied into manual fields. Existing manual entries are prefilled only for exactly matching coordinates; stale entries are displayed with their old binding and source.
5. **Apply ξ to this case** sets manual interaction mode and explicitly replaces eligible entries. A blank value plus blank source clears that tip's entry, leaving it pending. A partial value/source pair is rejected; at least one complete manual lookup is required. Zero combined secondary/residual driving force needs no lookup; an unavailable X remains unsupported. Entries for ineligible tips are retained unchanged and ignored by their existing engine branch.
6. Preview again, then save. The normal server recalculation, fingerprint check, idempotency and immutable archive/report behavior apply.

Each Apply preserves the case ID/label, all other cases, project/source links, main assessment state, constraints, material/profile options and existing applicability-review bindings. It changes only the targeted coefficient or FAD section. A study edit clears preview/export/save readiness. Opening/cancelling the dialog changes no inputs. Unapplied coefficient fields block ξ application so an old preview cannot bind a lookup for new rows. Applying coefficients closes the dialog; any uncommitted ξ fields must be re-entered after the new preview.

Generation and snapshot guards reject obsolete dialogs. Applying rows while a preview is in flight invalidates that response. Applying ξ while an archive save is in flight leaves the old request's archive intact and the newer case unsaved. Dialog code cancels delayed archive opens before editing a working case. New dialogs have their own input state and never reuse the main editor's geometry or result.

Outside cases remain bounded report reproductions: changed geometry stays blocked even with manually supplied rows. The selected outside table remains 9B.13, crack-face pressure remains zero and the unverified physical stress-coordinate requirement remains open. This workflow adds no broader Part 9 method coverage or engineering acceptance.

## 0.10.0 independent review and follow-up

[Claude's review](CLAUDE_REVIEW_0100.md) found no confirmed numerical/integration defects. The official desktop run passed **45/45** with 45 empty browser-error logs; every one of the 79 manifest source hashes matched. Claude inspected all pages of four reports and confirmed the outside diagram at 1440px. Codex verified the source/run data and archived the standard reports under `.work/verification/browser-0100-20261015T150105Z/`, indexed by [browser-0100-20261015.json](evidence/browser-0100-20261015.json). The original review note is unchanged.

The three suggestions are addressed here:

- **S1:** both report routes use the same restrictive CSP and `nosniff` headers from one shared constant. The API regression checks both routes.
- **S2:** blocked cases label pressure **Recorded assessment pressure (crack-face pressure not inferred)**. This wording applies to all blocked cases and depends only on the absence of an archived result. It deliberately avoids reinterpreting an old archive using today's catalogue. Calculated outside cases retain their explicit context-only/zero-face-pressure label.
- **S3:** empty settings containers show **None recorded**; missing scalar values remain **Not supplied**, and real zeros remain zero.

Report presentation changes do not modify any saved values. The prior browser pass qualifies 0.10.0; it does not qualify the changed reports or new dialog.

## Verification

**176 Python and 43 JavaScript tests pass.** Syntax checks pass. **51 Playwright scenarios collect**, including six new manual-data scenarios. The subsequent independent desktop run passed **51/51**, with no errors/skips/flakes and 51 empty browser-error logs. All 85 source hashes matched. See [the independent review](CLAUDE_REVIEW_0110.md) and [archived run](evidence/browser-0110-20261015.json). Codex did not launch a browser/server or use an alternate route.

`npm run test:study-data-api` passes a cross-language contract check: the actual frontend helpers generate requests that go through FastAPI TestClient, without a socket or browser. Checks cover inside blocked→incomplete→calculated progression, exact standalone equality, manual evidence in save/reopen/report, US/SI Kr parity, retained review bindings, KCSCLE2 A1 and outside table binding, zero outside crack-face pressure and blocked changed outside geometry. Temporary databases are created with `FFS_DB_PATH` set before any application import. Synthetic test rows/lookups are explicitly labelled software fixtures and are not engineering benchmarks.

The new browser scenarios cover completed case saves/reports, editable-copy isolation and stale ξ fields, invalid/cancelled input and partial ξ, outside restrictions with a different main-editor template, late previews and late saves. They add desktop/narrow dialog screenshots. The [review handoff](CLAUDE_REVIEW_0110_HANDOFF.md) identifies the remaining execution and visual checks. Logs, source copies and integration evidence are indexed by [study-data-0110.json](evidence/study-data-0110.json).

Implementation began in `.work/development/study-data-0110` while Claude reviewed 0.10.0, preserving that source snapshot. Integration follows completion of the review and a base-hash comparison. Existing fixtures, numerical modules, storage modules, dependencies, normal database and older verification archives remain unchanged. Codex remains the sole implementation owner; Claude's role remains independent review.


## Review finding F1 — dialog error visibility

Claude confirmed the three report changes from 0.10.0 and found no numerical, binding or integration defects. F1 identified a usability problem: Apply errors were appended below Cancel and could remain outside the scrolling dialog's visible area.

The shared error presenter now inserts its alert immediately after the dialog heading (or at the start of the form if there is no heading), updates it, and calls `scrollIntoView` with nearest alignment. Repeated errors reuse the same alert. Text remains assigned with `textContent`, and `role="alert"` is retained. No focus is moved and no form data, calculation state or binding is changed.

The existing invalid-entry browser scenario now checks the whole banner against the dialog and browser viewport at both 1440px and 390px, without scrolling to it from the test. It also checks the repeated unapplied-coefficient and negative-ξ errors. The completed-depth-case scenario adds a viewport screenshot of the title, case ID and geometry and prints `manual-study-report.pdf` containing the manual A0/ξ evidence. These additions address the review's two remaining visual-evidence gaps. The suite still has 51 scenarios.

After this presentation fix, **43 JavaScript tests**, syntax and full/focused browser collection pass. The backend, numerical helpers, stored records, report renderers, version metadata and original review note are unchanged. Python/contract checks were not repeated for unchanged code. The subsequent focused run passed **2/2** at **2026-10-15T16:29:27.282Z** in **5.808 seconds**, with no errors/skips/flakes/retries and two empty browser-error logs. All 86 post-fix source hashes matched. Codex verified and archived the JSON/HTML reports and artifacts; Claude’s [review §7](CLAUDE_REVIEW_0110.md#7-f1-follow-up-focused-verification) confirms **F1 is resolved**, the desktop title/case/geometry is visible, and all 19 pages of the manual-data report are readable. The report’s synthetic case is correctly outside the numerical envelope. Claude independently recalculated it from the same inputs and matched all results to nine printed significant figures; the test separately verifies exact archive round-trip but does not attach the archived JSON.

The software review follow-up and these visual checks are **closed**. This focused result qualifies the F1 fix and added evidence; it is **not** a new full 51-test run. Both runs remain archived separately in [the full-run index](evidence/browser-0110-20261015.json) and [the focused index](evidence/browser-0110-focused-20261015.json). The [post-fix source manifest](evidence/study-data-0110-f1.json) retains the tested hashes. No application/test code or numerical behavior changed while recording the closure. Exact float tails remain as reviewed; no cosmetic change was requested. Engineering acceptance, governing applicability and table validation remain open.
