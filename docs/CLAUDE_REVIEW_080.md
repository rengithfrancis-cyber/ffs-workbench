# Claude review — 0.8.0 Demethanizer CD2-1 / AB2-1

Requested in [CLAUDE_REVIEW_080_HANDOFF.md](CLAUDE_REVIEW_080_HANDOFF.md). Reviewer role per [AGENTS.md](../AGENTS.md). No implementation, tests, fixtures or shared records were edited. Checks used temporary databases and my session scratchpad. Reviewed working tree as of 2026-10-15 ~07:40 UTC.

**Summary:** No confirmed numerical or integration defects. I found one confirmed documentation error (low), two low-severity suggestions and several engineering questions that remain open as documented. Desktop browser run: **32/32 passed**.

## 1. Desktop browser verification

`bash scripts/verify-browser.sh` (default reporters), Node 20.0.0, Playwright 1.56.1, Chromium 1194.

- Start **2026-10-15T07:36:23.200Z**, duration 50.9 s.
- **32 passed**, 0 skipped, 0 unexpected, 0 flaky, exit 0.
- All 32 `browser-errors` attachments are empty (`[]`).
- Evidence: `test-results/results.json`, `playwright-report/`. The previous 0.7.0 reports were copied to my scratchpad before the run.

Visual review:

- **CD2-1 assessment screen:** Kp 17.846 / 7.943 ksi√in, Lr 0.7607, Kmat 28,510.570 psi√in supplied, KSR 5.0215 / 2.2194. FAD within envelope; legend **Base 0.8394 / Edge 0.3713**. The source's 0.3714 is correctly not copied into the output. Applicability: requires review; complete FFS assessment not established.
- **AB2-1:** the browser test asserts 20.728 / 10.217 and 0.7503 / 0.3698. The API check below gives the same values.
- **Reference library:** "4 / 8 NUMERICAL CASES", eight rows, four outside cases Pending. The sidebar offers only the 5 selectable templates.
- **Printed report** (project/report scenario, 10 A4 pages, rendered with `.work/verification/render-report.swift`): same pagination as 0.7.0. Engine 0.5.0, inline °F units on the reference and assessment temperatures, no numerical values split. No layout regression.

## 2. Source data and interpretation

I independently extracted text from physical PDF pages 38–46, 83–89 and 27/49/73/92, and rendered pages with PDFKit. Source SHA-256 matches `c68a71e5…189c`.

**Confirmed matching `backend/ffs/examples.py`:**

| Item | CD2-1 (PDF) | AB2-1 (PDF) |
|---|---|---|
| Ri = ID/2 + FCA | 240/2 + 0.0625 = 120.0625 (38) | 8/2 + 0.0625 = 4.0625 (83) |
| t = tnom − FCA | 2.68 − 0.0625 = 2.6175 (38) | 2.2813 − 0.0625 = 2.2188 displayed (83, 85) |
| a, c = 2cm/2 | 0.07, 0.7962/2 = 0.3981 (38) | 0.07, 0.7/2 = 0.35 (83) |
| T, P | −150 °F, 500 psi | −200 °F, 500 psi |
| σ0…σ4 | all five match (38) | all five match (83) |
| Residual | uniform 10,000 psi (38) | no residual section on PDF 83 → 0 |
| Yield | 40,000 (40, 41) | 37,500 from Step 7 (85); heading "MYS = 38 ksi" (84) |
| Kmat / Tref | 28,510.57 / −13.3 °F (40) | 27,626.95 / −12.82 °F (84) |
| A0, A1 (7 + 7) | all 14 match (41) | all 14 match (86) |
| Crack-tip conditions | Eq. 9.14 plane stress, both (45) | plane stress, both (88) |
| Published ξ | 1.1905 / 1.1906 (45) = `fad.py:14` | KSR = 0 → ζ = 1, no lookup (88–89) |
| Kr(max) at Lr | 0.8428 (46); Eq. 9.22 → 0.842848 | 0.8376 (89); Eq. 9.22 → 0.837629 |

- **Benchmark targets** in `tests/test_demethanizer.py`: Pm, Pb, σref, Lr, Q, Ms and all 20 Gi values match the printed values on PDF 41–43 and 85–87.
- **Coverage inventory**: `examples.py demethanizer_inventory()` ranges were checked against each flaw's title page and FAD page: CD1-1 16–24, CD1-2 27–35, CD2-1 38–46, CD2-2 49–57, AB1-1 63–70, AB1-2 73–80, AB2-1 83–89, AB2-2 92–99. All correct. PDF 27, 49, 73 and 92 each state "Crack Surface Outside".
- **Preset page references**: printed p. 39 (CD2-1) and p. 83 (AB2-1) are PDF 40 and 84, consistent with printed = PDF − 1.

**CD2-1 edge rounding** (`DEMETHANIZER_INCREMENT.md:51`). I checked the interval argument independently.
- The engine's Φ0,edge is 1.000615, which gives Φ = 1.1906 × 1.000615 = 1.191332. The report prints 1.1914, while its own displayed product 1.1906 × 1.0006 = 1.19131 would round to 1.1913.
- For printed Φ ≥ 1.19135, ξ ≥ 1.190618, which lies inside the rounding interval [1.19055, 1.19065).
- For printed Kr ≥ 0.37135 with KSR = 2,219.4 and Kmat = 28,510.57, Φ ≥ 1.191335. That is consistent with the same ξ.

So the rounding explanation holds. The derived Kr tolerance, 0.00005 + Φ0 × 0.00005 × KSR/Kmat ≈ 0.0000539, is sound. The observed difference is 0.0000504, leaving a margin of only 3.5 × 10⁻⁶. That is acceptable because the tolerance is derived, not fitted. Showing the calculated 0.3713 is the right choice.

### Finding R1 — confirmed documentation error, low

`docs/DEMETHANIZER_INCREMENT.md:53` says PDF 43's substituted G2-edge line "prints a minus before the N3 term".

- **Observed:** the rendered PDF 43 shows `G2Edge = (1.0832^1/2 / π)*(4 / 5 + (2 / 3)*-1.3435 + (4 / 7)*-0.5089 + (1 / 2)*0.8524) = 0.0132`, with a **plus** before the N3 term. The extracted text agrees. Eq. 9B.278's general line also uses plus. AB2-1's PDF 87 does the same.
- **Expected:** the record should not report a sign discrepancy that isn't in the source.
- **Impact:** none on calculations. The implementation already uses plus and reproduces 0.0132.
- **Proposed fix:** delete the bullet, or replace it with "PDF 43 substitution is consistent with Eq. 9B.278 (plus sign)". If the minus was seen on a different page, cite that page instead.
- **Reproduce:** render PDF page 43 (e.g. PDFKit thumbnail) and inspect the G2Edge substitution row.

## 3. Integration

Checked through `/api/catalog` and `/api/calculate` with a temporary database. All results have disposition `not_evaluated` and applicability `requires_review`.

| Request | Result |
|---|---|
| CD2-1 original | Lr 0.760715, Kr 0.839364 / 0.371350, within envelope |
| AB2-1 original | Lr 0.767498, Kr 0.750282 / 0.369809, within envelope |
| CD2-1 pressure 510 | incomplete; both points ask for manual ξ (X changes with K_P; Lr unchanged because crack-face pressure is excluded from Pm, as in the source) |
| CD2-1 yield 39,000 | incomplete, published ξ refused |
| CD2-1 temperature −100 °F, supplied Kmat | unchanged Kr (X independent of Kmat), correct |
| CD2-1 / AB2-1 depth 0.08 | 422, geometry differs; manual coefficients required |
| AB2-1 pressure 510 | complete (KSR = 0, no lookup), correct |
| AB2-1 residual 5,000 | incomplete, ξ required, correct |
| `example_id: demethanizer-cd2-2` | 422 at schema level |
| CD2-1 declared outside surface | 422, applicability check not satisfied |

The catalogue inventory flags exactly CD1-1, CD2-1, AB1-1 and AB2-1 as `calculation_available`.

### Suggestion R2 — low: base-only constraint change also invalidates edge ξ

`backend/ffs/fad.py:45` compares the `(base, edge)` constraint tuple as a whole. Changing only the base to plane strain makes **both** points incomplete. X at the edge depends only on the edge's Φ0 (edge constraint), K_SR, K_P and Lr, none of which change, so the edge's published ξ is arguably still valid. This is conservative, not wrong. Either document it as intentional, or check constraints per position (`published['constraints'][index] == constraint`). If changed, add a regression where base changes and the edge stays complete.

### Suggestion R3 — cosmetic

`web/app.js:36` renders "4 outside-surface flaws pending`<br>`source and coordinate review". At sidebar width this wraps as three uneven lines ("…flaws / pending / source and coordinate review"). Dropping the `<br>` lets it wrap naturally.

## 4. Regression evidence

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests`: **Ran 147 tests, OK**.
- `npm run test:unit`: **33 pass**.
- Browser: 32/32 as above. It includes both new display tests, both KIR preset US→SI tests (Kr equal to 12 decimals; source page strings checked) and the coverage test.
- I did not separately diff the regenerated `docs/fixtures/*study*.json` against their predecessors. They are covered by the Python suite and the saved-study browser scenarios, which passed.

## 5. Engineering questions (open; not software defects)

- **CD2-1 Lmsd = 0 in** (PDF 38) and "Near Weld Seam: Circumferential" with a supplied uniform 10 ksi residual. The applicability of the near-discontinuity assessment and the residual-stress basis need engineering review (already noted in the increment).
- **AB2-1 yield:** the heading "MYS = 38 ksi" (PDF 84) versus 37,500 psi used in Step 7 (PDF 85). The code follows Step 7, which is the value the report actually computes with. The material basis should still be confirmed.
- **AB2-1 Part 3:** PDF 84 concludes that no brittle-fracture analysis is needed, from a primary membrane stress of 1,147 psi under pressure only. The imported σ0 is 42,821 psi. Whether the Part 3 screening should consider the imported stress field is an engineering question; the app makes no Part 3 claim.
- **Design pressure basis:** PDF 83 lists the internal design pressure at −150 °F, while AB2-1 is assessed at −200 °F. This is contextual only.

A passing browser run and these reproductions do not establish engineering acceptance or full Part 9 applicability.
