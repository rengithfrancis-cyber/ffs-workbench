# Round bars and bolts in saved assessments and reports — application 0.54.0

Application **0.54.0**; engine **0.29.0**; applicability register **0.18.0**; engineering report template **2.7.0**; coverage inventory **1.40.0**. The bar crack calculator 1.0.0 gives unchanged results; it now also accepts an optional uniform secondary stress (engine use). SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "go ahead with next", following the 0.53.0 bar and bolt tool.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. The assessment option

**Method & coefficients:** the **Component** selector adds **Round bar or bolt · 9B.11**. Selecting it shows these options:

| Option | Values |
|---|---|
| Crack and component | Round bar straight front (KBSCS), semi-circular (KBSCC), 360° (KBSCL), or bolt at the thread root (KBSC) |
| Loading entered as | σm and outer-fibre σb, or the axial force F and bending moment M (σm = F/πR², σb = 4M/πR³) |
| Stress source | Required |

**Inputs from the assessment (EDR-C61):**
- The **thickness is the bar diameter** D = 2Ro, or 2Rth at the thread root for a bolt, so no separate radius is entered.
- The depth is the crack depth a.
- Also taken from the assessment: σys, Kmat and the FAD options.
- Residual and secondary stresses must be **uniform** and enter through Mm.
- **Not used:** the inside radius, the half-length c (the template check a ≤ c still applies) and the pressure.

**Point reported:** one point, the deepest point, as the base.

**Reset or refused:**
- The UI resets the cylinder-only options and remaining life, and switches published ξ to automatic Table 9.3.
- The engine refuses:
  - other crack geometries;
  - the through-wall and infinite-length options;
  - LBB;
  - remaining life;
  - manual A0/A1;
  - Eq. 9B.187;
  - neglected pressure bending;
  - the primary-profile builder;
  - the Annex 9D weld profiles;
  - non-uniform profiles.

**Applicability (register 0.18.0):**
- New declarations:
  - component = **Round bar** or **Bolt**;
  - crack shape = **Straight front (bar)** or **Semi-circular (bar)**; a 360° crack uses "full circumference".
- A bolt needs no crack-shape declaration, because KBSC covers both fronts.
- The domain check runs the bar solution.
- The 9.2.2(e)(1) limits are written for shells and plates. One row records this as requiring review.

**Other places:**
- The flaw figure is Figure 9B.30, 9B.31 or 9B.32.
- Switching units converts the stresses, F (lbf ↔ N) and M (lbf·in ↔ N·mm).
- Compare runs shows "bar or bolt".
- **Studies** work unchanged.

## 2. Reports

**Engineering report: worked equations for every branch.**
- **Radius:** R = D/2. Pm and Pbg are either entered, or computed from F and M with R.
- **RBSCL:** Nr, Mr and σref (Eqs. 9C.116–9C.118).
- **RBSCS, RBSCC, RBSC:** β, ω and σref (Eqs. 9C.121–9C.123).
- **K:** ζ, the solution's Mm and Mb (with ψ and g for KBSCC), then K.
- **Residual and secondary K:** through Mm.
- As elsewhere, every substituted value must match the record (relative 1e-6), or only the recorded values are shown.

**Details band.** It shows:
- the bar diameter;
- the crack geometry and "Transverse, round bar" or "UNF bolt";
- F and M, when they were entered.

It drops the pressure, the inside diameter, the crack length and the nominal thickness.

**Calculation record.** It adds a "Round bar or bolt crack solution" section and marks the radius, c and pressure inputs as unused.

## 3. Demo

The demo seed has a new project, **Round bars and bolts · illustrative cracks**:
- **BR-1:** a straight-front crack in a 2 in bar.
- **BR-2:** a crack at the thread root of a 1.5 in stud, from F and M.

The inputs are illustrative; no published worked example exists.

## Checks (implementation verification)

- **Python:** `tests/test_bar_engine.py`, 7 tests.
  - **Engine equals calculator:** for all four branches, the bolt from F and M, to 1e-10 in Kr.
  - **US/SI equivalence:** including force and moment.
  - **Profiles:** a uniform secondary stress raises Kr; a non-uniform profile is refused.
  - **Applicability:** component and crack-shape declarations for a bar and a bolt; the 9.2.2(e)(1) row requires review.
  - **Refused combinations,** the ζ limit, and published ξ not used.
  - **Study preview:** Kr increases with a.
  - **Saved runs:** all branches saved, with worked equations reproduced, the right figure and the record section.
  - **Integrity:** a tampered record withholds the equations; records without the block are unchanged.
- **Demo seed test:** updated for the new project.
- **Browser:** `tests/browser/bar-engine.spec.cjs` checks:
  - the component selector, the reset options and the labels;
  - KBSCS with Figure 9B.31;
  - the bolt from F and M, saved, with the engineering report (9C.121, Figure 9B.32, worked equations);
  - the SI switch (Kr unchanged);
  - reopening the saved run, switching to nozzle and cylinder, and the 390 px layout.
- **Fixtures:** the 0.28.0 saved-study fixture is archived as `engine-0280`.
- **Full counts and freeze:** see `docs/evidence/bar-engine-0540.json`.

## Known limits

- **Not implemented:** remaining-life growth in bars and bolts.
- **Bolts:** the bending solution excludes the thread effect (source).
- **Level 2 limits:** the 9.2.2(e)(1) limits have no established meaning for bars.
- **No published worked example.**
- **Disposition:** stays not evaluated.
