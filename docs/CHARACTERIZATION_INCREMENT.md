# Flaw characterization (single surface flaw) — application 0.18.0

Application **0.18.0**, engine **0.11.0**, applicability register **0.8.0**, study report template **1.0.8**, coverage inventory **1.4.0**. SQLite schema 3 and study/archive envelopes are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## Purpose

Part 9 requires a measured flaw to be idealized before assessment (9.3.6). Until now the app took a and c as entered, with no recorded derivation. This increment adds a 9.3.6 characterization step for a **single surface flaw**. It converts measured dimensions into the assessment half-length c and depth a, records the derivation with the calculation, and reports whether the entered dimensions still follow it.

## Source

Supplied `API 579-ASME-FFS-1_2021.pdf` (SHA-256 `1935bc58…8545a66`, publication status unverified). Equations were checked against the rendered pages 463–464 and Figure 9.5 (PDF 492).

| Clause | PDF | Implemented |
|---|---|---|
| 9.3.6.2 length | 462–463 | Flaw normal to σ1: c = cm. **Option 1**: c = cm irrespective of orientation. **Option 2**: Eq. 9.1 (projection onto the σ1 plane) or Eq. 9.2 (σ2 plane) with B = σ2/σ1 (Eq. 9.3, σ1 ≥ σ2, 0 ≤ B ≤ 1). With σ2 ≤ 0, Eq. 9.1 with B = 0 (= Eq. 9.4) as (b)(2)(iv) requires; Eq. 9.2 is refused. |
| 9.3.6.3 depth | 463–464 | **Measured** normal to the surface: a = am. **Oblique**: a = W·am with W = max[W_θ, 1] (Eqs. 9.6/9.7, θ 0–90° from the through-thickness normal). **Default surface depth** a = min[t, c] (Eq. 9.5); the source allows less only with justified service experience, which is not offered. |
| 9.3.6.6(b)(2) | 466 | a/t > 0.8: reported for recategorization to a through-wall flaw, with ct = cs + (t − as) (Eq. 9.10). a ≥ t: through-wall (9.3.6.3(a)(1)). Neither can be applied, because through-wall solutions are not implemented and the surface solutions stop at a/t = 0.8. |

Figure 9.5 confirms the use of the maximum: W_θ peaks near 1.19 at about 33° and the plotted W stays at 1 beyond about 53°. My evaluation of Eq. 9.7 matches (1.1849 at 30°; W_θ drops below 1 after about 53°).

Not implemented: multiple-flaw alignment and combination (9.3.6.5, which depends on the Figure 9.8 criteria), branched networks (9.3.6.4; the user can enter the bounding rectangle as the measured flaw), embedded flaws and their recategorization, and the 9.3.6.6(b)(2)(ii) interpolation option.

## Behaviour

- **Assessment → Flaw characterization · 9.3.6** (not shown for the fixed outside templates). Enter 2cm, the length option (α, σ1, σ2, plane), the depth method (am, θ) and an inspection reference. **Preview dimensions** calls the read-only `POST /api/characterization`. **Apply to a and c** is enabled only for an applicable surface result; it sets the inputs and records the characterization in the request. **Remove record** clears it.
- The request gains an optional `characterization`. The engine recomputes it from the recorded inputs and stores the full record in `result.characterization`, with `matches_inputs` comparing it with the entered a and c (relative 1e-9). The SIF, reference stress and FAD use the entered dimensions exactly as before.
- New register row `characterization` (kind automatic):

| Situation | Status | Blocks? |
|---|---|---|
| No record | requires review: entered a and c are used without a recorded derivation | no |
| Record matches a and c | satisfied (measured values and inspection basis are user statements) | no |
| Record differs from a and c (for example after an edit or a study case) | requires review: stale, entered dimensions used | no |
| Invalid characterization (σ1 ≤ 0, σ2 > σ1, Eq. 9.2 with σ2 ≤ 0) | not satisfied | yes (the API returns the specific error) |
| Matches but outside surface solutions | not satisfied | yes |

- Lengths use the input unit system and σ1/σ2 the input stress unit; switching units converts a recorded characterization and the draft.
- Reports add "Recorded flaw characterization (9.3.6)": clauses, equations, inputs, B and c/cm or W, the resulting c and a, the category, the match status, the inspection reference (escaped) and notes. Older records have no section and nothing is inferred.

## Compatibility

The previous current fixture is preserved as `docs/fixtures/engine-0100-saved-study-response.json`; it reopens and prints without recalculation or a characterization section. Requests without a characterization calculate exactly as before. The only differences are the new register row and the versions and fingerprints.

## Inventory 1.4.0

- Clauses 9.3.6, 9.3.6.2, 9.3.6.3 and 9.3.6.6 are mapped to `backend/ffs/characterization.py`, each `partial` with its own remaining-work note.
- 9.3.6.1, 9.3.6.4 and 9.3.6.5 remain `not_implemented`.
- Equations 9.1–9.7 and 9.10 are `partial`.
- Counts: 863 not implemented, 73 partial, 688 mapping pending, 24 reference only, 4 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/characterization-0180.json](evidence/characterization-0180.json).

- **`tests/test_characterization.py` (7 tests):**
  - Hand values for Eqs. 9.1, 9.2 and 9.4; equal-biaxial identities; Eq. 9.2 refusal.
  - W against Figure 9.5 (0°, 30°, peak 1.18–1.20, flat at 1 from 55°).
  - All options and categories, including Eq. 9.5, Eq. 9.10, through-wall and zero equivalent length.
  - Input validation.
  - Request integration: satisfied, stale non-blocking, invalid blocking, identical numbers.
  - SI units.
  - Preview API, report content with escaping, and the preserved archive.
- **`tests/browser/characterization.spec.cjs`:** preview, apply, record, stale after a depth edit, and 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **262 tests, OK**. `npm run test:unit`: **56 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`, final run: start **2026-10-16T04:51:30.144Z**, 116.9 s, **74 passed**, 0 skipped/unexpected/flaky, **74 empty browser-error logs**.
- Earlier runs in this increment are kept in `.work/verification/characterization-0180/`:
  - Run 1 (04:43:27Z) found a **real UI defect**: the global control sync re-enabled **Apply to a and c** before any preview. Fixed in `syncControls`.
  - Run 2 (04:46:33Z) failed on a last-digit floating-point comparison inside the test; it now compares with the server's preview value.
  - Run 3 (04:48:58Z) passed 74/74. The recorded-summary wording was then corrected, and the final run covers it.

## Open

- Multiple-flaw interaction (9.3.6.5 with Figure 9.8), branched networks, embedded flaws and recategorization interpolation.
- Inspection sizing uncertainty (9.3.7) and the sensitivity analysis required by 9.3.1.2.
