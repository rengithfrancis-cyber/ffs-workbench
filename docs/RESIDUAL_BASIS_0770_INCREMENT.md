# Annex 9D residual stress at every joint and report provenance — application 0.77.0

Application **0.77.0**, engine **0.33.0** (fillet calculator 1.1.0, ring calculator 1.3.0, engineering report template 2.12.0,
coverage inventory 1.51.0). Trigger: a reviewing PE read the fillet-weld tee-joint demo report and found Step 2 (residual
stress) and Step 4 (toughness wording) wrong; the investigation is in [REVIEW_RESIDUAL_TOUGHNESS_BASIS.md](REVIEW_RESIDUAL_TOUGHNESS_BASIS.md)
and the owner answered "go ahead and fix everything" (2026-10-17).

## What changed

### Annex 9D profiles (backend/ffs/residual_9d.py, models.py)

- **9D.11 tee joints** (PDF 831–832): main plate Eqs. 9D.49–9D.57 (two-piece line from σys,r at the toe; σm,r and σo,r by
  thickness band with t* from 9D.19) and stay plate Eqs. 9D.60–9D.63 (quartic with β by thickness); attenuation 9D.58/9D.59
  by distance from the plate face. The main-plate line is represented by a fourth-order **continuous least-squares fit over
  the whole thickness**, which preserves its equivalent membrane and bending exactly (Eqs. 9B.4/9B.5) with the maximum
  deviation recorded, or by a fit over the crack face for G0–G4 solutions.
- **9D.5.1** girth weld, stress perpendicular (circumferential flaw): Eqs. 9D.7/9D.8/9D.9 by the user's heat-input class
  (Table 9D.1 when unknown; low is the bound) with the 9D.10–9D.13 attenuation to 2√(rt), including the thin-section reversal.
- **9D.6.2** seam, stress parallel (circumferential flaw): uniform σys,r (Eq. 9D.25) with the 9D.26/9D.27 attenuation.
- **Spheres and heads** (9D.7/9D.8) and **storage tanks** (9D.9) read the same equations through a `shell` field; the clause
  printed on the record names the sphere or tank clause and the cylinder clause it points to.
- A `direction` field selects the stress direction at a butt weld; blank keeps the earlier longitudinal-flaw reading.

### Where each profile may be used (backend/ffs/properties.py, the engines)

The resolver refuses a clause that does not belong to the assessed joint (EDR-C90). Fillet-weld and ring-stiffener toe cracks
take the tee joint; plates take tee, butt and repair profiles; spheres take 9D.7/9D.8 and repairs; the circumferential option
takes 9D.5.1 and 9D.6.2; embedded cracks take full-thickness profiles of their parent joint with the cylinder orientation
matched; nozzle corner cracks take 9D.10; the cylinder templates keep seam ⊥, girth ∥, repair and corner profiles; bars and
bolts take none. The former blanket refusals in the fillet, ring, plate, sphere, circumferential, embedded and nozzle engines
are withdrawn.

- **Fillet-weld toe crack (KFWSCE1):** a through-thickness residual or secondary profile is reduced to equivalent membrane and
  bending (Eqs. 9B.4/9B.5, x from the toe) and applied through Mkm·Mm and Mkb·Mb, the Eq. 9B.250 operators (EDR-C87). A
  uniform value keeps the EDR-C67 path. The solution record carries `residual`, `residual_bending`, `secondary`,
  `secondary_bending`.
- **Ring-stiffener toe crack:** the profile enters through G0–G4 of the 360° circumferential crack (Table 9B.11), extending the
  uniform G0 treatment of EDR-C64 (EDR-C88); the record carries `g_residual` and the profiles.
- **Nozzle corner crack:** the 9D.10 distribution is mapped onto the bisector with x = s/√2 (EDR-C89): KNCC1 takes the maximum
  over the crack radius, KNCC2 a cubic fit over the crack radius; the mapping is recorded as `residual_mapping`.

### Reports (backend/engineering_report.py 2.12.0)

- **STEP 2** states the basis of every residual and secondary profile: clause and weld, equations, σys,r and its equation,
  condition, attenuation, coordinate and datum, coefficients, fit deviation, equivalent membrane and bending, source and
  applicability text, PDF pages. A supplied uniform residual at a welded joint, or zero, prints a review flag (9.3.4.3(c));
  bars and bolts are stated as unwelded.
- **STEP 4** prints the recorded *Material / toughness evidence* for a supplied Kmat, or a review flag naming the Annex 9F
  routes when the field is empty. The line "Kmat supplied by the user (basis in the assessment record)" is withdrawn.
- **STEP 9** shows the Eq. 9B.4/9B.5 reduction and both K terms for the fillet joint, the G0–G4 sum for the ring, and the
  bisector mapping note for nozzles.

### Web form (web/app.js)

The Annex 9D editor offers the tee joint (member, direction, fit), the shell (cylinder / sphere / storage tank), the stress
direction, the heat-input class and mean radius for 9D.5.1, and labels the datum for toe cracks; the default clause follows
the selected geometry, and the help text names the clause for the crack in hand.

### Demo workspace

`scripts/seed_demo_workspace.py` re-seeds the FW-1 and FW-2 fillet runs with the 9D.11.1 main-plate profile and a 9F.4.2 KIC
toughness basis (illustrative Tref, stated as such) and records the evidence fields; `data/demo-workspace.sqlite` was
regenerated. The two earlier FW records (zero residual, bare Kmat) are gone with it. `data/workbench.sqlite` is untouched in
content (see the increment log).

## Checks (implementation verification — not an independent review)

- `tests/test_residual_basis.py` (19 tests): the printed tee-joint values and band boundaries, continuity of the two-piece line,
  membrane/bending preservation of the fit, crack-face fit, attenuation and reflection, model refusals; 9D.5.1 by heat input
  with thick and thin attenuation, 9D.6.2, sphere and tank readings; each geometry's acceptance and refusals; the fillet
  membrane/bending path and the ring G0–G4 path reproduced numerically; STEP 2 and STEP 4 report text for fillet, cylinder and
  bar records, with the worked equations reproducing the record.
- Engine tests updated where a refusal became an acceptance (fillet, ring, plate, embedded, bar).
- Saved-study fixtures regenerated in a disposable database (engine version and coordinate text changed; no numerical change).
- Browser: a new Annex 9D.11 fillet-weld test (geometry default, record values, refusals, saved run and report text).
- Python 613, JavaScript 62, contracts 9, browser 117 (0 flaky) on the final tree. See `docs/evidence/residualbasis-0770.json`.

## Known limits and follow-ups

- The outside-surface report-reproduction templates (CD1-2, CD2-2, AB1-2, AB2-2) still take uniform residual stress only.
- Heat input for 9D.5.1 is a class chosen by the user; Eqs. 9D.5/9D.6 are not computed from welding parameters.
- STEP 3 still prints the tensile strength as not recorded and the Lr cut-off remains a user entry.
- Register entries EDR-C87 to C90 and H14 are open for engineering verification, as is every other entry.
