# Circumferential through-wall crack (KCTCC1/2, RCTCC1/2) and circumferential LBB — application 0.35.0

Application **0.35.0**; through-wall calculator **1.1.0**; LBB calculator **1.1.0**; coverage inventory **1.21.0**. The engine (0.19.0), register (0.11.0), report template (1.0.11), SQLite schema and archives are **unchanged**.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review. New decisions are recorded in the [engineering decisions register](ENGINEERING_DECISIONS_REGISTER.md) (EDR-A14, A15, B11, C17–C21, G15).

## Source (supplied 2021 PDF; all equations checked on the rendered pages)

| Item | Source | Implemented |
|---|---|---|
| K, membrane and bending (KCTCC1) | Eq. 9B.162 (PDF 546) | [(σm + pc)G0 + σb(G0 − 2G1)]√(πc) |
| K, pressure (KCTCC1) | Eq. 9B.164 | pRo²/(Ro² − Ri²)·G0·√(πc), crack-face pressure included. With an axial force, σm = pRi²/(Ro² − Ri²) + F/(π(Ro² − Ri²)) (9B.167) plus pc = p |
| K, pressure and net-section moment (KCTCC2) | Eqs. 9B.169/9B.170, 9B.173, 9B.175 (547) | adds σgb·G5, σgb = M·Ro/(0.25π(Ro⁴ − Ri⁴)) |
| G0, G1, G5 | Eqs. 9B.165/9B.171; Tables 9B.8/9B.9 (593–594) | Same rational form as the longitudinal tables; 7 t/Ri rows |
| σref (RCTCC1) | Eqs. 9C.51–9C.56 (785–786) | [Pb + (Pb² + 9(Z·Pm·(1 − α)²)²)^0.5]/(3(1 − α)²), with Z, τ, ψ, θ = c/Rm, α = c/(πRm) |
| Pressure Pm | 9C.5.2.2(c), Eqs. 9C.57–9C.60 | Pm = U·Pm,eq, Pm,eq from the hoop and axial membrane stresses, Pb = 0 |
| U | Eqs. 9C.99/9C.100 (791) | Evaluated at **a/t = 1**; Ri/t > 20 uses 20; 1 < Ri/t < 2 interpolated |
| σref with moment (RCTCC2) | Eqs. 9C.61–9C.63 (786–787) | M·σys/[2σys·Rm²·t(2cosβ − sinθ) − 2p·Rm³·cosβ] + σref(9C.5.2); zero moment uses 9C.5.2 (9C.5.3.2(b)) |

The **Through-wall cracks** tab gains a crack-orientation selector, and in pressure mode for circumferential cracks, the axial force F and moment M. **Leak-before-break** gains the same options:
- The critical length scan uses the circumferential limits (per-row λ, and c < πRm).
- The leak area uses the Annex 9E.2.2 COA with the moment, and F as membrane stress F/(π(Ro² − Ri²)).

Longitudinal behaviour is unchanged.

## Transcription and checks

- **Dataset:** `table_9b_8_9_2021.json` (SHA-256 `94ca8a99…4bab`), 294 values. 278 matched OCR; 16 in three rows that OCR missed were confirmed on the rendered pages.
- **Limits as λ → 0:**
  - Outside G1 → 0.99 and inside G1 → 0.03, so G0 − 2G1 → ±1.
  - G0 and G5 → 1 for thin shells.
  - Inside G0 → 0.684 at t/Ri = 1, recorded as printed.
- **Z → 1 as θ → 0:** checked analytically and in a test.
- **Independent check against the source's own bulging factor.** Eq. 9C.12 states Mt = G0, and Eq. 9C.14 gives the circumferential Mt. The surface-average G0 is within 10 % of Eq. 9C.14 for λ ≤ 2 (tested). It then **exceeds** it increasingly: about 1.2 at λ = 4 and 1.3–1.8 at λ = 6. The tables give the higher K and are used as printed (EDR-C20).

## Decisions and observations (need engineering approval)

- **EDR-B11:** Gi are interpolated linearly in t/Ri.
- **EDR-C17, per-row λ limits.** Each row's limit is the first λ ≥ 2 where G0/G5 stop increasing or any G is invalid, floored to 0.5 and capped at 11.5. The outside t/Ri = 1 row is limited to λ ≤ 6 (G0 turns down at λ = 6.9; the G5 pole is at 8.5). Interpolation uses the smaller limit of its two bracketing rows.
- **EDR-C18, U at a/t = 1.** U is printed for surface cracks (9C.5.13.1); 9C.5.2.2(c) calls for it here, and a through-wall crack has a = t.
- **EDR-C19, scope of moment and axial force.** They are accepted with the pressure loading only, which is the RCTCC2 form. In membrane/bending mode they belong in σm.
- **EDR-C20:** G0 versus the Eq. 9C.14 Mt divergence above λ ≈ 2 (see above).
- **EDR-C21, magnitude-only moment.** M ≥ 0 is the opening magnitude; the moment's orientation relative to the crack (9E.1.2.5) is not modelled.
- **EDR-A14, probable duplicated row.** The Table 9B.9 outside G0 row at t/Ri = 1/100 equals the Table 9B.7 outside Gp row to rounding; used as printed.
- **EDR-A15:** the notes name constants A1 → A6, but the tables and equations use seven.
- **EDR-G15, circumferential LBB COA.** F enters as membrane stress; 9.5.2.2(b) excludes LBB for non-PWHT circumferential welds unless justified. The limitation is listed, not evaluated.

## Inventory 1.21.0

- 9B.5.2, 9B.5.2.1, 9B.5.2.2, 9B.5.3, 9B.5.3.1, 9B.5.3.2, 9C.5.2, 9C.5.2.1, 9C.5.2.2, 9C.5.3, 9C.5.3.1 and KCTCC1/2 and RCTCC1/2 are `partial`.
- Eqs. 9B.162–9B.175 (except 9B.163), 9C.51–9C.63, 9C.99 and 9C.100 are `partial`.
- Tables 9B.8/9B.9 are `implemented_pending_review`.
- Counts: 772 not implemented, 280 partial, 556 mapping pending, 24 reference only, 20 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/circ-through-wall-0350.json](evidence/circ-through-wall-0350.json).

- **`tests/test_through_wall.py` (+7, 15 total):**
  - Dataset rows, per-row limits and notes.
  - U at Ri/t = 1, 10, 60 (capped) and 1.5 (interpolated); Z → 1.
  - K by hand for pressure (9B.164), axial force (9B.167) and moment (9B.170, 9B.175).
  - σref by hand for 9C.51 (pressure, and membrane/bending) and 9C.61.
  - **The Eq. 9C.14 Mt cross-check.**
  - Refusals; the moment term is linear in M.
  - **Circumferential LBB:** at the critical length Kr lies on the FAD curve within 1e-6, and the leak area equals the directly computed 9E.2.2 COA with moment and axial membrane.
- **Browser:**
  - `through-wall.spec.cjs` adds a circumferential pressure-plus-moment case: KCTCC2/RCTCC2, Eq. 9B.170, U = 1.3918, 9C.61 in the summary.
  - `lbb.spec.cjs` adds a circumferential LBB case: critical length determined, 9E.2.2 in the basis.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **369 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T15:48:03.006Z**, 202.2 s, **85 passed** on the first full run, 0 skipped/unexpected/flaky, **85 empty browser-error logs**.
- No separate screenshot of the circumferential form was taken. The new fields reuse the existing field grid, and the 390 px no-overflow assertion passed.

## Open

- Engine integration of through-wall and LBB results (saved runs, reports).
- Moment orientation effects (9E.1.2.5).
- A source check of the duplicated row (EDR-A14) and engineering resolution of the λ limits and the U reading.
