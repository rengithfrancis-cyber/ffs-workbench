# Independent closure review — FFS Workbench 0.99.52

Reviewed 28 October 2026 against application `48cad589f510fdf5e8e99959053b8a5d9acb50dd`; review request `13c936f201e97a33e04daf62acd325c9827f41b7`. The previous review/evidence commit is `626546587ef5cce20bc61ee3f9b9e21e7993c3e1`.

**R-79's stale-read defect and R-80 are repaired. R-72's software geometry closure can complete, with H94/H95 still pending PE acceptance.** One further P2 defect, R-81, remains in the neighboring asynchronous write path: a late comment-save response can erase the unsaved draft on a different record. I recommend repairing R-81 before deployment; this is not an unqualified clean release recommendation.

The review used an isolated archive and disposable databases. Claude remains the implementation owner. No application implementation, owner document, production database or AWS resource was changed. Review artifacts are left uncommitted.

## R-81 — P2: A late comment-save response for record A erases the draft on record B

**Location:** `web/app.js:1825`, the success callback after the comments POST. Compare the new read guards at `:1797–1803`.

The new guards correctly reject old GET responses. The POST completion still unconditionally assigns the global `state.commentDraft` from its captured old draft and calls `refreshCommentsCard()` for whichever record is now visible. Neither operation is bound to the record/host/draft that initiated the write.

**Deterministic browser reproduction:**

1. Open saved assessment A and submit a comment. Let the server save it, but hold its POST response.
2. While that response is pending, open saved assessment B and type a new, unsaved comment: `Unsaved material review for B`.
3. Release A's save response.
4. A's callback replaces `state.commentDraft` with A's cleared draft. Its refresh now targets B. Because that global draft belongs to A, B's card creates a new empty draft and replaces the text the user just typed.

The independent probe records B's field changing from the entered text to **an empty string**. A's comment is correctly persisted; B has no saved comment. This is loss of **unsaved work**, not corruption or deletion of a saved comment. The desired-behavior assertion fails (expected the B draft, received blank).

Advancing `commentsTurn` before the POST only invalidates reads already pending at that moment. It does not prevent the subsequent POST callback from changing another record's current draft. A guarded GET after that callback faithfully renders the wrong, newly cleared draft; another read-generation guard alone will not fix this.

**Repair:** capture the write's record, host and draft context and verify that context before changing the active editor or clearing its draft. A completed save on A must not replace B's editor state. Preserve edits made after submission as well. Audit the review/issuance success and failure callbacks for the same pattern: their GET guards do not, by themselves, bind asynchronous POST completion to the initiating record. Only the comments case is independently reproduced here.

**Evidence:** `codex-write-race-09952.spec.cjs`, `browser-independent-final.log`, `comment-write-race.json`, `comment-write-race.png`. The test holds the response with Playwright routing; it does not use a guessed long delay or alter the app. It also permits corrected code not to issue the unnecessary B refresh. This is a neighboring pre-existing path, not evidence that the 0.99.52 read guard introduced the defect.

## Closure of the requested findings

| Finding | Independent result | Decision |
|---|---|---|
| R-79, older GET hides saved reply/resolution | The original independent held-response probe now passes. The implementation checks turn, connected host and record identity before rendering or clearing a card from a failed read. The full suite includes the author's reply/resolve variants. | **Closed for the reported stale-read defect**; R-81 is the separate write-completion gap |
| R-80, embedded 360° misclassified as infinite | Component/orientation now identify KCECCL/KSECCL. The old small-shell request yields L = 2.5886723466 in, with its solution, radius, datum uncertainty and H95 warning recorded. Infinite plate/longitudinal cases remain distinct. | **Closed at the software level** |
| R-72 geometry closure | No placeholder or supplied-unused-c dependence; supported samples preview the calculated Kmat; ambiguous bolt/nozzle combinations are explicitly refused; interpreted lengths carry warnings. | **Software closure complete**, subject to H94/H95 engineering acceptance |
| R-73–R-78 | Earlier material-entry, preview, unit-guard, weld-note and bolt-refusal repairs retain their verified status in the regression runs. | **Remain closed** |

The original five owner-feedback UX points retain their software closure. This does not certify engineering applicability or all application behavior; R-81 remains actionable.

The comments intermittency is consistent with the race demonstrated in the previous review. The current original comments test passes. Neither a first-run pass nor the guard alone proves the exact ordering in the historical failed runs, so the stronger attribution in the handoff should remain “likely cause,” as the increment note itself says.

## Embedded-ring bound versus refusal

**My software-review preference is to retain the explicitly warned bound for PE evaluation rather than require refusal solely because the datum is missing.** This is a conditional conclusion about the two-datum ambiguity, not approval of the underlying crack-plane interpretation.

Under the proposed H95 interpretation, the two radii are `Ri + d1` and `Ri + t − d1`. Both lie within the wall for valid embedded geometry. Selecting their maximum selects the larger L. With the other inputs fixed, the implemented Master Curve equation has the form `constant + positive_coefficient × L^(-1/4)`, followed by an upper-shelf cap. It is non-increasing in L. Thus the chosen radius gives the lower or equal toughness of those **two alternatives**; it does not establish conservatism relative to every possible interpretation of Eq. 9F.83.

I independently checked 56 arithmetic/provenance cases across the two components, US/SI length conventions, capped/uncapped scales and seven datum positions. Every selected radius stays inside the wall, selects the longer of the two candidate lengths and gives the lower or equal toughness. These are bound checks, not a full physical US/SI equivalence study. The full calculation/API sweep separately checks the actual starter cases and the original small-shell reproduction.

For that small cylinder, the material record now reports **L = 2.5886723466 in** and **Kmat = 75.99019 ksi√in**. The prior 4 in assumption gave **70.03324 ksi√in**. The unchanged large cylinder/sphere examples remain at the cap and retain their former Kmat. The new basis and warning disclose why the selected radius is bounded rather than known.

Retaining this implementation for evaluation is reasonable because the uncertainty and its effect are bounded, identified and recorded. Before engineering use, the PE still needs to accept the crack-plane reading itself. Recording the actual datum would remove this particular uncertainty; it would not, on its own, settle the interpretation of Eq. 9F.83. H91, H92, H94 and H95 remain PE items. No PE approval is inferred from this review.

## Independent verification

| Check | Result |
|---|---|
| Immutable source manifest | All **1,213** hashes match the application archive |
| Python / SQLite | **1,227** run, passed with 8 skipped |
| Python / disposable PostgreSQL | **1,227** run, passed with 10 skipped |
| JavaScript unit tests | **69** passed |
| Frontend API contracts | Passed |
| Original full browser suite | **246/246 passed**, no retries, 10.8 minutes; includes both R-79 repair cases |
| Original starter calculations | **55/55** calculate unchanged |
| Independent material/route sweep | **440** combinations: 431 resolved with matching previews, 6 expected missing supplied-toughness refusals, 3 expected bolt/nozzle Master Curve refusals |
| Master Curve API sweep | 52 accepted configurations and 3 expected refusals; no request-check 500s, preview mismatches, neutral-value changes or hidden-c changes |
| Original embedded rows | Correct ring classification, uncapped small-shell length and H95 warning |
| Two-datum bound sweep | **56/56** checks passed |
| Public-tool yield guard matrix | **28/28** expected statuses |
| Annex 9H | Original request plus two residual-profile variants preview the calculated Kmat exactly |
| Additional independent browser probes | Original R-79 read-race probe passes; R-81 cross-record write-completion probe fails as described |

SQLite skips include PostgreSQL-only tests and two optional boto3 request-shape checks. PostgreSQL skips include SQLite-specific tests and those two boto3 checks. Local report rendering and available migration/restore tests ran. No live Bedrock call, AWS preflight, deployment or complete re-derivation of all engineering equations was performed.

## Deployment-kit spot check

The local `ffs-pe-eval-09952.tar.gz` hashes to **`2ba28b944a8defad861e97f7e004c63d054a071008cd84c4bb8ce04860b5c1b4`**, matching the build script. Its `backend/app.py`, `backend/ffs/master_curve.py`, `backend/ffs/properties.py` and `web/app.js` match the reviewed application commit byte-for-byte. Thus it contains the new runtime code, not merely documentation additions.

I counted **834 regular files**, rather than the handoff's 799. This is a metadata correction, not evidence of an incorrect runtime build. This was a targeted artifact check, not a repeat of the AWS upgrade rehearsal or a credentials audit. No runbook block was executed.

## Evidence and reproduction

Evidence is preserved in [codex-review-09952-20261028](evidence/codex-review-09952-20261028/), with `summary.json` and `SHA256SUMS.json`.

Run `closure_probe.py`, `embedded_probe.py`, `bound_probe.py` or `guard_probe.py` with `SOURCE OUTPUT_DIRECTORY` arguments against an archived checkout with the application's dependencies. Put `constraint-request.json` in the output directory before the closure probe. `independent_sweep.py` uses the review layout with `source/` and `evidence/` next to the script.

For browser reproduction, put the preserved `codex-*.spec.cjs` files in the isolated checkout's `tests/browser/`, with `constraint-request.json` in a writable sibling `evidence/` directory. Run them using the repository's Playwright configuration. The original read probe should pass; the cross-record save probe should fail on 0.99.52. Test databases are disposable.
