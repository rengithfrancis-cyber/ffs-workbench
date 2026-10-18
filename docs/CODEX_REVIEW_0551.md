# Independent Codex follow-up — 0.55.1

Target: [review-fix-0551.json](evidence/review-fix-0551.json), application 0.55.1 / engine 0.29.1. All **361 frozen file hashes** matched before and after review. The working files also matched at the initial check. Claude remains the developer; this pass adds review notes and isolated evidence only.

## R1 — closed

The multiple-flaw rows and fatigue-growth typed fields now install input handlers; selects retain change handlers. Independently executed the actual frozen binding functions with an isolated DOM fixture:

- Typing target cycles updates the numeric form value and invalidates the result immediately, with zero rerender calls.
- Typing flaw depth updates the row and invalidates the grouping immediately, with zero rerender calls.
- A growth dropdown still uses change and rerenders after selection.

The new browser regression explicitly uses sequential typing without blur and asserts the stale notice, retained focus and typed value for both groups. It passed in the archived run. The archive contains **108 passes**, no skipped/flaky/unexpected results or global/per-result errors, and **108 browser-error attachments decoding to empty arrays**. Start: **2026-10-17T06:28:37.337Z**; duration: **175.190 s**. This is verification of recorded browser evidence, not a new live browser run or fresh visual inspection.

The original F1/F3 fixes and five-tool F2 fix were independently checked in [the 0.54.1 review](CODEX_REVIEW_0541.md). R1 closes the remaining event-timing follow-up from that review.

## Separate finding N1 — Low: load-block source text is converted into a number

Frozen `web/app.js:272`, in `bindGrowth`, treats a value as text only when its element is a SELECT or its key is exactly `source`. The **Load block source** field is a text INPUT with key `block_source` (`blockEditor`, around line 262), so ordinary text goes through `Number(el.value)`.

**Reproduction:** select variable-amplitude block mode and type `Operating spectrum A` in Load block source. The displayed text is retained but `growthForm.block_source` becomes **NaN**. JSON serialization produces **null**. The Run growth handler forwards that field in block mode. The GrowthSettings schema (`backend/ffs/models.py:353`) requires a string and rejects null, so the resulting request fails validation rather than preserving the entered evidence.

Executed the actual frozen handler to confirm NaN/null, and separately verified that GrowthSettings accepts the original string but rejects null specifically at block_source. This is a **pre-existing conversion bug**, present in the 0.55.0 handler as well; the input-event timing fix did not introduce it. It does not reopen R1 or change calculated numerical results.

**Suggested fix:** preserve text fields based on their input type, or explicitly include block_source among text keys, while retaining numeric conversion for number inputs. Add a regression that types an ordinary text block source and verifies the submitted payload and resulting record keep it exactly.

## Verification limits

- App JavaScript syntax passes.
- The 68 numerical source/data files present under backend/ffs, excluding the coverage index/provider, are unchanged from 0.55.0. The new ring-stiffened calculator introduced in that preceding increment was **not** independently reviewed here.
- The author-recorded 522 Python tests, 59 JavaScript tests and nine API contracts were not rerun for this two-line UI event change. Their recorded results are separate from the independent handler/schema checks above.
- No live browser/server, generated-report PDF inspection or engineering qualification was performed. The externally published register was not inspected.

Artifacts and exact checks are in [the independent evidence](evidence/codex-review-0551.json) and `.work/verification/codex-review-0551/`. No implementation, tests, dependencies or shared plans were edited.
