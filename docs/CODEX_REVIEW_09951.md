# Independent closure review — FFS Workbench 0.99.51

Reviewed 28 October 2026 against application `8133222fcf7362b637792dad46e6cb896a90495b`; review request `ca6efafd6af6b8a08b99f1388b548413494254e8`. Previous review/evidence was committed as `25b2752c7a60e163a526f01cc7a516dc2da7fd3b`.

**R-77 and R-78 are repaired. R-73 closes. The original R-72 placeholder/500 reproductions are repaired, but the broader geometry-length closure remains incomplete because of R-80 below.** There are two new P2 findings, R-79 and R-80. I recommend addressing them before deployment; this is not an unqualified clean closure of 0.99.51.

All checks used an isolated archive and disposable databases. Claude remains implementation owner. No application source, owner's document, production database or AWS resource was changed. Engineering approval of H91/H92/H94 remains separate from software verification.

## R-79 — P2: An older comments response can hide a successfully saved reply

**Location:** `web/app.js:1788–1798`, `refreshCommentsCard()`, and the overlapping refreshes started at `:1810–1815`.

The comments form starts a GET when Reply is selected and another GET after the reply is saved. Every response writes `host.innerHTML`; there is no request-generation or record-revision check. A slower pre-save response can therefore replace the newer display.

**Deterministic browser reproduction:** create a thread on a disposable saved assessment; click Reply; fetch but hold that GET's response; enter and submit a reply; allow the post-save GET to finish. The reply is visible. Now release the older response. The reply disappears from the screen, even though a fresh API read still returns that same saved reply.

The evidence records the visible before/after text and the persisted thread. The final desired-behavior assertion fails: the screen no longer contains “Basis checked and confirmed.” This is **not data loss**, but a stale review display. Users may reasonably believe their reply failed and submit it again. A similar ordering can make a review thread's displayed state stale.

The original comments test passed in the independent full run. This controlled reproduction demonstrates a product race with the same missing-reply symptom as the reported intermittency; it does **not** prove the exact ordering in Claude's earlier failed run. I did not find the cited `browser-run-first.log` in the current freeze directory. Do not dismiss the issue as merely insufficient test timeout, or fix it only by waiting longer in the test.

**Repair:** reject superseded responses before changing the comment card, bind the response to the active record/host, and invalidate pending reads after writes. Preserve the current edit draft and prevent stale refreshes from reverting newer state. Keep a controlled out-of-order-response regression test.

**Evidence:** `codex-comments-race-09951.spec.cjs`, `browser-comments-race-final.log`, `comments-race.json`, `comments-race.png`. The final probe uses a held response and a browser render cycle, not a guessed long sleep. This code predates 0.99.51; it was investigated because the closure request explicitly raised the intermittency.

## R-80 — P2: Embedded 360° cracks are classified as literally infinite and bypass the new interpretation warning

**Location:** `backend/ffs/master_curve.py:38–43`, the early `g in ('plate', 'embedded') and shape == 'infinite'` branch; compare `backend/ffs/embedded.py:27–29` and `backend/ffs/models.py:2350` onward.

The embedded model's `shape: 'infinite'` is an internal label shared by physically different geometries. It denotes an infinite crack for a plate or longitudinal cylinder, but it denotes a **360° circumferential crack** for a circumferential cylinder or sphere. The material helper ignores the component/orientation and returns `(cap, 'infinite-length crack: 2c beyond the 9F.83 cap', True)` for all of them. The `True` flag suppresses the EDR-H94 interpretation warning.

The supplied standard explicitly distinguishes them:

* **§9B.5.16**: embedded longitudinal cylinder crack, infinite length.
* **§9B.5.17**: embedded circumferential cylinder crack, 360 degrees (KCECCL), PDF page 553 / printed 9B-29.
* **§9B.6.8**: embedded sphere crack, 360 degrees (KSECCL), PDF page 557 / printed 9B-33.

Both the existing **sample-11** and **sample-42**, switched to Master Curve, reproduce the incorrect “infinite-length” basis, fixed 4 in length and absent EDR-H94 warning. Their large dimensions conceal the numerical difference under the cap, but do not make the interpretation literal.

To expose that assumption, scale sample-11's length dimensions by 0.02, preserving its dimensionless geometry and stresses: Ri = 0.4 in, t = 0.02 in, a = 0.002 in, embedded-centre depth = 0.012 in. The model accepts it and the calculation completes. Its **entire outer circumference is only 2.63894 in**, yet the material record still asserts that its flaw length is beyond the **4 in cap**, with no interpretation warning.

This review does not prescribe an unapproved embedded-flaw length or claim an unconservative result: using a larger L reduces Master Curve toughness. The confirmed defects are the wrong physical classification, unjustified assertion that the cap is necessarily reached, and omission of the review warning promised for interpreted 360° lengths. Embedded flaws also do not break a surface, so the new surface-length rationale cannot simply be copied to them without addressing that distinction.

**Repair:** dispatch on physical component, orientation and extent, rather than the shared enum name. Establish and record the supported 9F.83 basis for embedded circumferential fronts, with the H94 interpretation warning, or explicitly refuse the combination pending a supported basis. Test both KCECCL and KSECCL, including uncapped dimensions and the warning/provenance fields. Retain the literal infinite branch for the genuinely infinite plate/longitudinal cases.

**Evidence:** `embedded_probe.py`, `embedded-length.json`, `embedded-probe.log`, and source-page extracts/images. The problem was hidden by the existing samples' cap and tests that compare preview to the same resolver used by calculation.

## Closure decisions and the owner's feedback

| Item | Independent result | Decision |
|---|---|---|
| R-77, bolt circumference | All four original depths, including a/D = 0.5, now produce explicit Master Curve refusal; the same geometries calculate with supplied toughness. Both nozzle samples are also explicitly refused. | **Closed** |
| R-78, cleared yield | The full browser suite runs the original clear and unit-roundtrip probes successfully. Propagation now requires the recorded link. | **Closed** |
| R-73, independent ambient yield | Explicit numbers and blanks remain independent in the reported paths; same-value entry and unit roundtrip are covered. | **Closed for the reported defects** |
| R-72, missing/unused half-length | No old 500s; no neutral-placeholder or hidden-c dependence. However, physical length dispatch still has R-80. | **Original reproduction repaired; broader length closure partial** |
| R-74–R-76 | 9H preview agreement, tool guard and weld-provenance fixes retain their verified status. | **Remain closed** |

The owner's original material-entry point can close as a software UX repair. The earlier flaw-size layout, loading explanation, indexed-curve preview/evidence guidance and 9D declaration feedback remain repaired in the exercised flows. This does not constitute PE approval of the material floor, full-pressure adoption or H94 interpretations, nor a claim that the entire app is free of other defects.

Explicit refusal of ambiguous bolt/nozzle Master Curve combinations is an acceptable software response while the engineering basis is unresolved; it removes the invented front instead of silently substituting one. Treat the refusal text's suggestion of a round-bar route cautiously: choosing a different route is not, by itself, evidence that the bolt's thread effects can be discarded.

Two scope clarifications for the handoff:

* `RingOptions` used by saved assessments has no `external` field and forbids extra fields. Its current calculation path is internal; the helper's `getattr(opt, 'external', False)` outside branch is unreachable there. The standalone ring tool's `configuration='external_vacuum'` is a separate interface. Do not describe this as verified external-ring Master Curve support. No incorrect reachable internal-ring surface selection was found.
* A US/SI unit change preserves `yieldLinked`; it does not always start unlinked. An already explicit value stays unlinked and passes the unit-roundtrip test. Loading through `setCalculation` clears the flag. Clarify whether the release note's “converted assessment” means copying/loading an assessment rather than changing units.

## Independent verification

| Check | Result |
|---|---|
| Source manifest | All **1,173** hashes match the application archive |
| Python / SQLite | **1,222** run, passed with 8 skipped |
| Python / disposable PostgreSQL | **1,222** run, passed with 10 skipped |
| JavaScript | **69** passed |
| Frontend API contracts | Passed |
| Original browser suite | **244/244 passed**, no retries, 10.8 minutes; includes comments and all three 0.99.51 repair cases |
| Original starter calculations | **55/55** calculate unchanged |
| Independent material/route sweep | **440** cases: 431 resolved with matching previews, 6 expected missing supplied-toughness refusals, 3 expected bolt/nozzle Master Curve refusals |
| Master Curve API sweep | **55** configurations: 52 calculate and match preview, 3 explicit refusals; no request-check 500s |
| Neutral/hidden-input checks | No Kmat change under either neutral-value set or a supplied unused c on the accepted cases |
| H94 warning observations | 11 starter configurations warn; embedded 360° cases expose R-80's missing warning |
| Toughness-tool yield guard matrix | **28/28** expected statuses across seven paths, US/SI, valid/invalid yields |
| Annex 9H regressions | Original request and two additional profiles preview exactly the calculated Kmat |
| Independent delayed-comment probe | Reproduces R-79; final desired-behavior assertion fails |

SQLite skips include PostgreSQL-only checks and two optional boto3 request-shape tests. PostgreSQL skips include SQLite-specific checks and the two boto3 checks. Local PDF and database migration/restore checks ran where supported by these suites. No live Bedrock call, AWS change, deployment or comprehensive independent re-derivation of all engineering equations was performed.

## Evidence

Preserved in [codex-review-09951-20261028](evidence/codex-review-09951-20261028/), with `summary.json` and `SHA256SUMS.json`. Review artifacts are uncommitted; application sources and the owner's root feedback file are unchanged.

`closure_probe.py`, `embedded_probe.py` and `guard_probe.py` take `SOURCE OUTPUT_DIRECTORY` arguments. Put `constraint-request.json` in the output directory before running `closure_probe.py` to include the 9H comparisons. `independent_sweep.py` uses the review layout with `source/` and `evidence/` next to the script.

Place `codex-comments-race-09951.spec.cjs` in an isolated checkout's `tests/browser/` directory, with a writable sibling `evidence/` directory, and run it with the repository's Playwright configuration. It creates a disposable saved assessment and is expected to fail on this version. The original full-suite pass and the independent defect reproduction are separate evidence, not contradictory test counts.
