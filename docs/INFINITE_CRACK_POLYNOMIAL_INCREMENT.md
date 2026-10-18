# Infinite-length crack, polynomial stress (KCSCLL2 / RCSCLL2) — application 0.28.0

Application **0.28.0**; infinite-crack calculator **1.1.0**; coverage inventory **1.14.0**. The assessment engine (0.15.0), register (0.10.0), report template (1.0.10), SQLite schema and archives are **unchanged**, so no saved-study fixture was regenerated.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## Choosing this increment (owner asked for a web search, a pick and a record)

The 0.27.0 report offered three options: (1) general stress profiles for the infinite-length crack, (2) engine integration of KCSCLL1, (3) heavy-wall Tables 9C.3/9C.4. A web search on 2026-10-16 found:

- **Industry practice uses general stress distributions for this geometry.** The Becht Fracture Mechanics Workbook geometry list offers the infinite-length longitudinal surface crack as KCSCLL3/RCSCLL3 (arbitrary distribution), not as the pressure-only form ([ffs.becht.com/Help/Geometries.html](https://ffs.becht.com/Help/Geometries.html)). Weld residual stress and thermal gradients are non-uniform, so pressure alone covers few real cases.
- **The heavy-wall circumferential solutions are being revised.** Bouse and Altstadt (ASME PVP) report new thick-wall solutions for the 360° circumferential surface crack (KCSCCL1) with "significant differences for low ratios representing thick wall cylinders" (Ri/t ≤ 10), and propose new influence coefficients ([PVP abstract](https://pvp.secure-platform.com/a/solicitations/199/sessiongallery/14028/application/106355)). Implementing Tables 9C.3/9C.4 and their paired K solutions now risks building on values that may change.
- No published errata for Table 9B.10 or 9C.1 were found, so the 0.27.0 interpretations stay open.

The source makes option 1 low-risk. 9B.5.5 (KCSCLL2, Eq. 9B.178) reuses Table 9B.10, which is already transcribed and checked, and 9C.5.5 says the 9C.5.4 reference stress "can be used" with Pm/Pb from Eqs. 9C.4/9C.5 (PDF 548, 775, 787). It also corrects a 0.27.0 mapping slip: Eq. 9B.178 belongs to 9B.5.5, not 9B.5.4. **Decision: implement KCSCLL2/RCSCLL2.** Option 2 stays next in line. KCSCLL3 (weight function, 9B.14.5) and Tables 9C.3/9C.4 are deferred.

## What changed

The **Infinite crack** tab gains a **Primary loading** selector:

| Mode | K | Reference stress |
|---|---|---|
| Internal pressure · KCSCLL1 (unchanged) | Eqs. 9B.176/9B.177 | 9C.64 for t/Ri < 1; Eq. 9C.124 + Table 9C.1 for 1 ≤ t/Ri ≤ 3 |
| Polynomial stress · KCSCLL2 (new) | Eq. 9B.178: [G0(σ0 + pc) + G1σ1(a/t) + G2σ2(a/t)² + G3σ3(a/t)³ + G4σ4(a/t)⁴]·√(πa) | Eq. 9C.64 with Pm = σ0 + σ1/2 + σ2/3 + σ3/4 + σ4/5 (9C.4) and Pb = −σ1/2 − σ2/2 − 9σ3/20 − 6σ4/15 (9C.5) |

- σ0–σ4 act on (x/t)^i with x measured from the cracked surface. Fitting a general distribution (9B.2.2.3) is a user step.
- Residual stress can now be **uniform or a polynomial profile** in either mode: K_residual = Eq. 9B.178 without crack-face pressure. It enters the FAD point through Φ0 and the Table 9.3 ξ.
- Tab defaults come from the assessment: σ0–σ4 from its primary stress, and the residual profile from a polynomial residual profile when one is set.
- Refusals: polynomial mode without coefficients or with internal pressure > 0; coefficients or pc in pressure mode; both a uniform and a profile residual stress; negative K_P or K_residual (the tensile branch, as in the engine); Pm ≤ 0.

## Source interpretations (need engineering approval)

1. **No heavy-wall switch in polynomial mode.** The 9C.14 tables give σref = F_ref·p, which is defined for pressure only. RCSCLL2 therefore uses 9C.64 at every t/Ri in Table 9B.10's range (≤ 3), matching the engine's semi-elliptical polynomial modes. At t/Ri ≥ 1 the result says heavy-wall applicability is not established.
2. **Tensile branch only** (K_P ≥ 0, K_residual ≥ 0, Pm > 0), matching the engine.
3. Negative Pb is allowed: 9C.64 handles it, and the outside-pressure case already uses Pb = −p/2.

## Inventory 1.14.0

- 9B.5.5, 9B.5.5.1, 9B.5.5.2, 9C.5.5, 9C.5.5.1, 9C.5.5.2 and KCSCLL2/RCSCLL2 are `partial`.
- Equations 9C.4/9C.5 are `partial` (also used by the engine's polynomial modes).
- The 9B.5.4/9B.5.4.1 notes no longer attribute Eq. 9B.178 to KCSCLL1.
- Counts: 810 not implemented, 210 partial, 592 mapping pending, 24 reference only, 16 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/infinite-crack-poly-0280.json](evidence/infinite-crack-poly-0280.json).

- **`tests/test_infinite_crack.py` (+3, 11 total):**
  - Eq. 9B.178 and Eqs. 9C.4/9C.5 by hand, with crack-face pressure and a residual profile.
  - **Independent cross-check:** a least-squares fourth-order fit of the Lamé hoop stress (Ri/t = 10) with pc = p reproduces Eq. 9B.176 within 0.5 % at a/t = 0.2, 0.5 and 0.8. The fitted Pm equals pRi/t within 0.2 %.
  - Every refusal; the t/Ri ≥ 1 note.
- **Browser:** `infinite-crack.spec.cjs` switches to polynomial mode, enters σ0–σ4, pc and a residual profile, checks the solution label, Eq. 9B.178, Pm = 16,400 and Pb = 100, and checks the 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **322 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T07:53:05.704Z**, 133.2 s, **80 passed** on the first run, 0 skipped/unexpected/flaky, **80 empty browser-error logs**.

## Open

- Engine integration (KCSCLL1/KCSCLL2 selectable in a saved assessment and report): the next candidate.
- KCSCLL3 (arbitrary distribution by the 9B.14.5 weight function).
- Tables 9C.3/9C.4, pending the thick-wall revisions noted above.
- Engineering approval of the interpretations here and in 0.27.0.
