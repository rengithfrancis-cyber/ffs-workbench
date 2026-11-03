# Independent closure review — 0.99.75

Reviewed 2 November 2026 against immutable `eb2118b`, using isolated runtime files and disposable databases. **R-89 is Closed (Codex). R-90 (P2) is a new regression introduced by the repair; hold 0.99.75 for that repair.** Claude remains implementation owner. No application file, shared ledger, kit, AWS resource or deployment was changed.

## R-89 closure

All three author closure cases passed independently with the served health version and `app.js` version checked as 0.99.75. Four additional reviewer cases passed:

- Save the applied membrane/bending basis in SI, reload the page, reopen the draft, run in SI, switch/run in US and switch/run back in SI. Stored basis, coefficient fields and each run agree; `matches_inputs=true` and Lr remains 0.5996875551 within numerical tolerance.
- Convert a fitted point builder whose x column is a distance: both x and stress scale, Apply disappears, refitting and applying reproduce the same Lr.
- Repeat for x/t: x stays dimensionless, stress scales, and the run reproduces.
- Hold an old-unit fit response, switch units, then release the response. It cannot restore Apply; a fresh fit uses the converted inputs.

The original unconservative SI→US case now produces the correct loading and Lr. For precision, this was **MPa to psi**, not a ksi basis applied under MPa. Applied-basis conversion also remains consistent after save and reopen.

The complete JavaScript unit command passed 70/70. My first small archive omitted `docs/fixtures`, causing four test files to fail on missing fixture files (22 tests passed). I added that directory from the reviewed commit and reran clean; both logs are retained. No application bug is inferred from that setup error.

## R-90 — P2: converting the builder resets its unsaved-work baseline

Locations: `web/property-options.mjs:157` and `:187–196` (`structuredClone` and conversion of the newly included builder); `web/app.js:1494–1499` (replacement of `state.profileBuilder`); `web/app.js:138–142` (`ownerChanged` baseline keyed by object identity).

`convertAssessmentExtras` returns a cloned builder. The unit handler installs it as the new `state.profileBuilder`. `ownerChanged('profile')` sees a new object and records its already-edited, already-converted fields as the clean baseline. The repair also clears `result`, removing the profile owner's other reason to warn. Neither the staged-owner predicate nor the edit ledger then reports the unapplied entries.

### Independent reproduction

1. Start a new membrane/bending assessment; open the profile builder and type 20000 psi membrane and 5000 psi bending, without applying.
2. Simulate a new server version through the health response and foreground check. Before conversion, the update banner correctly lists the unapplied primary-stress profile and warns that it is lost on reload unless fitted and applied.
3. Switch US→SI. The fields correctly become 137.89514586336722 and 34.473786465841805 MPa, but the profile item disappears from the banner. It now lists only the new assessment as kept in the browser. Navigating away and back does not restore the warning.
4. Choose **Reload now**, then **Resume pending**. The assessment returns, but the builder is gone; reopening it shows empty membrane and bending entries. Thus the missing warning corresponds to real work lost, not a harmless display change.

The same desired-behavior test **passes on version-checked 0.99.74 (`1a09bd5`) and fails on version-checked 0.99.75**. The old version is only a notice regression control, not an endorsement of its broken numerical unit conversion. The failure was awaited through Playwright's assertion timeout; it is not a capture before a queued banner refresh.

Repair direction: carry the clean baseline through object replacement and unit conversion, or use a stable owner identity with an equivalently converted baseline. An edited builder must stay edited across a representational unit change. Preserve the R-89 protections: clear obsolete fits and prevent late old-unit responses from becoming applicable. Do not silently apply or save helper entries to suppress the warning. Include untouched-builder and apply/close controls so preserving dirty state does not create permanent false warnings.

## Answers to the outstanding questions

**Dropping versus converting a fit:** dropping is an acceptable and clear contract. The converted entries remain available and the visible note asks for a refit. The independent cached/delayed-result checks pass. Exact conversion of a completed fit could be an enhancement, but is not required for closure and must include every dimensional result field. R-90 concerns unsaved-work tracking, not the decision to drop a result.

**Other holders:** stored basis conversion, both point x conventions, dimensional staged fields, saved/reopened requests and a delayed fit were exercised. The main new missed holder is the profile owner's clean baseline. This is not a claim of exhaustive study/template/growth coverage.

**EDR-H99 sign and reference pairing:** answered in [the 0.99.74 review](CODEX_REVIEW_09974.md). The first-order mapping reduces to Pm=σm and Pb=σb under 9B.4/5 and 9C.4/5. KCSCLE2 is 9B.5.11; RCSCLE2 is 9C.5.11, referring to 9C.5.10. The source reading and five accepted independent numerical cases support that pairing within the checked scope. The existing inside negative-bending refusal remains. The contradictory generic “inside surface” builder introduction and generic least-squares provenance message remain non-blocking wording recommendations; this repair did not change them. EDR-H97's broader source/pairing review is not closed here.

**EDR-H98 PE applicability:** remains open as stated in [the 0.99.73 review](CODEX_REVIEW_09973.md). The rendered source distinguishes the Table 9.2 Level 1 equations from Eq. 9F.29, and the indexed procedure points to 9F.2.4.3. Software test results and an owner choice do not resolve that engineering applicability question. No additional PDF/source interpretation is claimed in this closure review.

## Evidence and limits

[Evidence directory](evidence/codex-review-09975-20261102/) contains probe source, full run captures, browser results with version attachments, the failed notice trace, the successful old-version control, screenshots, logs and SHA-256 hashes. Runtime `app.js` and `property-options.mjs` were hash-checked against `eb2118b` after testing.

Executed: 7/7 focused closure browser tests, 70/70 JavaScript tests after fixture setup, one desired notice assertion failing on .75 and passing on .74, and a separate successful reproduction asserting actual reload loss. No full Python/PostgreSQL or 318-test browser rerun, release-kit certification, preflight or deployment was performed. R-89's numerical defect is closed; the new R-90 needs repair before this increment is cleared.
