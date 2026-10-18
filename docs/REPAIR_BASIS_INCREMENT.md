# Shallow repairs and flaws opposite a repair (9D.12.1(a)) — application 0.32.0

Application **0.32.0**; engine **0.18.0**; coverage inventory **1.18.0** (notes only; status counts unchanged). The register (0.11.0), report template (1.0.11), SQLite schema and archives are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review. Decisions are recorded in the [engineering decisions register](ENGINEERING_DECISIONS_REGISTER.md) (EDR-E04, E07, E08, E10, E11).

## Choosing this increment

The two candidates after 0.31.0 were the 9D.4.2 pressure-test reduction and the shallow-repair case of 9D.12.1(a).

- **9D.4.2 (PDF 823)** allows a reduction only "if the effect can be quantified". It gives no method, refers to BS 7910 Annex O "with caution when applied to vessels", and requires test pressure and PWHT to be evaluated separately. Implementing it would mean inventing the quantification, so it is **not implemented** (EDR-E04).
- **9D.12.1(a) (PDF 833)** is specific: "For shallow repairs, or for flaws on the side of the section opposite of the repair, the original recommended stress distribution should be considered, modified by yield over the (shallow) repair depth." A web search (TWI, "Revised guidance on residual stresses in BS7910"; repair-weld studies) found no more specific superposition rule. One study reports the original girth stresses have little effect on repair stresses. So the source text is implemented with a recorded interpretation.

## What changed

The repair option gains **`repair_basis`**:

| Basis | Profile (inside-surface flaw, u = x/t from the inside) |
|---|---|
| `repair_dominant` (default, as in 0.31.0) | Eqs. 9D.64/9D.65 from the last repair pass, which must be the inside surface |
| `original_modified` | The original as-welded seam (Eq. 9D.22) or girth (Eqs. 9D.14–9D.19) profile, from its own reference side (9D.2.6, mirrored if outside). Inside the repair zone (u ≤ t_w/t for an inside repair, u ≥ 1 − t_w/t for an outside repair) it becomes **max(original, σʳ_ys)**. |

- **Interpretation (EDR-E10):** "modified by yield" is read as the upper envelope max(original, σʳ_ys), not a replacement by σʳ_ys. The seam profile exceeds yield at its reference surface (1.230σʳ_ys), and a replacement would lower it.
- A flaw opposite the repair (repair at the outside surface) is now assessed with this basis. The dominant basis still refuses that case, with a message pointing to the new one.
- **Crack-face representation (EDR-E07, generalised):** a least-squares quartic over 0 ≤ x ≤ a, exact when the profile is uniform or polynomial there, with the maximum deviation recorded relative to its peak. Or the **uniform maximum over the crack face**. For the dominant basis that maximum equals σʳ_ys, as before. The upper-bound record's fit range is now the crack depth instead of 1.
- **Attenuation:** by the original joint (9D.21/9D.24), applied to the whole combined profile.
- **UI:** a repair-basis selector. With the original-modified basis it shows the original joint (used for the profile and for attenuation) and its reference side, and a basis-specific note.
- **Applicability:** the `residual_profile_basis` reason names the basis and its user statements.
- **Engine 0.18.0:** the 0.17.0 fixture is archived as `docs/fixtures/engine-0170-saved-study-response.json` and current fixtures regenerated. A test reopens the archived study without recalculation.

## Verification (implementation verification)

Recorded in [evidence/repair-basis-0320.json](evidence/repair-basis-0320.json).

- **`tests/test_repair_weld.py` (+4, 11 total):**
  - Inside repair over a seam profile: the fit is checked against the exact envelope at 501 points, and the upper bound equals 1.230σʳ_ys.
  - Repair at the outside with a shallow inside flaw: the crack face sees only the girth profile, whose linear form is reproduced exactly (Eq. 9D.17 at t* = 25.4 mm). A deep flaw reaches the yield zone and has a nonzero fit deviation.
  - The dominant basis refuses the opposite side; the original-modified basis needs the original weld; repair fields are refused on seam profiles.
  - Engine run with the flaw opposite the repair.
- **Browser (`residual-9d.spec.cjs`):** the outside last pass is refused under the dominant basis. Switching to the original-modified basis defaults the original joint to the seam and calculates 9D.6.1; switching back works.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **348 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T14:51:59.000Z**, 136.9 s, **83 passed** on the first full run, 0 skipped/unexpected/flaky, **83 empty browser-error logs**.

## Open

- The pressure-test reduction (9D.4.2), which has no quantification in the source.
- A depth criterion for "shallow", which is not printed and is left to the engineer (EDR-E08).
- Repairs at other joints and components.
