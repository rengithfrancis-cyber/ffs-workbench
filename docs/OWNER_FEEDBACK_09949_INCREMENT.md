# 0.99.49 — Owner feedback: one place for each input (EDR-H90–H92)

The owner's feedback document of 28 October 2026 (`docs/evidence/owner-feedback-20261028/`, copied unchanged with its eight figures)
raised five points from using the workbench on a new cylinder assessment. This increment answers each. Its Python tests fail on 0.99.48
(6 failures, 59 errors). This is the author's own implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09949.md](CODEX_REVIEW_REQUEST_09949.md)).
No calculation changed: engine 0.68.1, inventory 2.0.45 (versions only), templates 1.1.0, finder 1.0.1.

## 1. Material properties asked for twice (Figures 1 and 2)

**Checked.** The Assessment tab takes the yield strength at the assessment temperature (for Lr) and the Material & stress tab's 9F methods
take the specified minimum yield strength σmsys at ambient (for the exemption-curve transition, Eqs. 9F.22–9F.29, 9F.40–9F.43, 9F.54–9F.75).
They are different quantities, but the form made the engineer type a yield twice, and Figure 2 shows the second one typed as **36** in the
psi field.

**Repair.**
- σmsys is **prefilled from the Assessment yield strength** when a method that uses it is chosen (indexed curve with Tref from the
  exemption curve, ASME VIII, Master Curve options A–C), follows a later change of the Assessment yield until it is edited, and its note
  says where it came from.
- **Unit guard (EDR-H91).** A σmsys below 10 ksi / 69 MPa is below any structural steel, so it is a unit mistake. On 0.99.48 the entry of
  Figure 2 (36 psi, read as 0.036 ksi) was accepted and gave Tref = −78 °F instead of +74 °F, and Kmat = 100 ksi√in (the cap) instead of
  46 ksi√in: unconservative by more than a factor of two. It is now refused where it is typed: "Specified minimum yield strength 36 psi
  is below any structural steel; the field takes psi (a 36 ksi steel is 36000 psi)." The same guard covers every method that reads σmsys.
- The Assessment tab's material section shows the toughness the entered inputs give (point 3), so the two tabs read as one material.

## 2. Flaw size asked for twice (Figures 3 and 4)

**Checked.** a and c are the assessment dimensions the solution uses; Flaw characterization 9.3.6 derives them from what was measured
(2cm, am, orientation, depth method) and writes them into a and c. It sat in a second card as if it were a second entry.

**Repair.** The 9.3.6 derivation now sits **under the a and c fields** in section 1, folded ("Derive a and c from measured dimensions ·
Flaw characterization 9.3.6 · NOT RECORDED") until it is used; it opens when a characterization is previewed or recorded, and a recorded
one is stated above it ("a and c from the 9.3.6 characterization: measured 2cm = 4 in, am = 0.25 in … (recorded)"). Nothing else
changed: the same fields, preview, apply, multiple-flaw grouping and staleness rule.

## 3. Indexed ferritic-material curve: "not able to run gives error"; Kmat should be calculated and shown (Figure 2)

**Checked.** With the numbers of Figure 2 the run was refused because the two evidence texts ("Tref source", "Material condition and
curve applicability evidence") were blank: the request model requires them, the refusal named them only in the "Before you can run" list
on the Assessment tab, and nothing on the Material & stress tab said they were required. Kmat was computed only by a run.

**Repair.**
- The request check now **resolves the toughness** from the inputs entered so far (`request_check` → `material`, `material_error`),
  standing in for the evidence texts still to be written and setting the stress profiles aside, so only the toughness route can fail.
  Kmat is shown **before any run**: on the Assessment tab with the material inputs ("Kmat = 46.13 ksi√in from the indexed KIC curve
  (T = 0 °F, Tref = 73.74 °F) · Material & stress") and on the Material & stress tab above the method. When it cannot be calculated the
  reason is shown in both places and listed as an item to fix, instead of surfacing as an applicability failure after Run.
- The Material & stress tab has its own "Still needed on this tab" strip (the request-check items of that tab, each a link to its field),
  and the two evidence texts are marked "required to run" while blank.

## 4. Loading: "I see the option in the drop down but it says not offered" (Figure 5)

**Checked.** For a cylinder, longitudinal, semi-elliptical surface crack the Table 9B.12 route takes pressure or a stress polynomial;
membrane and bending is taken by the arbitrary-stress (weight-function) route only, and force and moment by no route. The Loading list
offered all four words and the explanation was a chip on the route.

**Repair.** The solution guide returns the loadings some offered route takes (`offered_loadings`). The Loading list, in the start dialog
and in the Method & coefficients guide, marks the others "· not offered for this flaw", and when a route does not take the declared
loading a note under the declaration says which route takes it and which loadings the other route takes, with one-click switches
("Use pressure", "Use stress polynomial"). The start dialog's automatic switch (0.99.3x) and the LOADING NOT OFFERED chip are unchanged.

## 5. Residual stress: "Annex 9D does not seem to work … gives multiple other inputs … should be very similar to the initial selection of flaw" (Figures 6–8)

**Checked.** Three things: (a) the declaration said *No weld* while an Annex 9D (weld) distribution was chosen, and the 9D form started
from the route's typical weld rather than the declared one; (b) the run was refused at applicability because the assessment was on the
KCSCLE1 pressure route with Example 9.5's G0 approximation, which cannot carry a through-wall profile (Figure 8's "Nonuniform
secondary/residual profiles require KCSCLE2 or full Eq. 9B.187 with A0 and A1"); (c) the 9D form showed every optional input (weld width,
distance, procedure library, process, heat-input rate, current, voltage, travel speed) beside the required ones.

**Repair (EDR-H92).**
- **The weld follows the declaration.** Choosing Annex 9D starts the profile from the weld joint declared in the solution guide
  (seam, girth, tee fillet, nozzle corner, branch, repair; the direction follows the flaw orientation), when the route accepts that
  weld, and says so ("Weld from the solution guide: Circumferential girth"). With *No weld* declared it says that an Annex 9D
  distribution is the residual stress at a weld, and to declare the joint in the solution guide or record a sourced uniform value
  (9.3.4.3). The base-material yield is prefilled from the Assessment yield strength (as before).
- **The pressure method follows the profile.** Choosing a through-wall residual or secondary profile (Annex 9D, the Example 9.5 weld
  branch, a polynomial with higher terms) on the KCSCLE1 pressure route sets the pressure stress-intensity method to full Eq. 9B.187 when
  the coefficients carry both rows (automatic Table 9B.12, or manual/example data with A1), with a status message and a note with the
  profile; otherwise the note states the fix (select the automatic table or enter the A1 row). Switching back to the G0 approximation
  is still allowed; the note then warns that the run is refused, with a one-click return. The engine's refusal is unchanged.
- **Optional inputs are folded** into "Optional: the flaw away from the weld (attenuation with distance, 9D.2.5)" and "Optional: heat
  input from the welding procedure (replaces the class above)", open only when one of them holds a value.

## Tests

New `tests/test_owner_feedback_09949.py` (9 tests): the σmsys guard in psi and MPa for every method that reads it, with the 36 psi case
refused and 36000 psi giving Tref 73.7 °F; the toughness preview before the evidence texts are written, a toughness error as an item
on the Material & stress tab, every worked sample still complete with its toughness previewed, and the profile prerequisite kept out of
the toughness preview; the offered loadings per component in declaration order.

New `tests/browser/owner-feedback-09949.spec.cjs` (4 tests): a new cylinder assessment with the yield prefilled into 9F, Kmat shown on
both tabs, 36 refused where typed and listed on the tab, the texts marked required; the 9.3.6 derivation folded under a and c, applied,
stated and open after a reload; the loading marks and the one-click switch in the guide and the start dialog; Annex 9D with *No weld*
declared, the pressure method adopted, the optional inputs folded, then a declared girth weld followed by the profile and run.

Updated: `residual-9d.spec.cjs` (the profile adopts full Eq. 9B.187; the G0 refusal is still exercised by switching back);
`characterization.spec.cjs`, `through-wall.spec.cjs`, `multiple-flaws.spec.cjs`, `tool-staleness.spec.cjs` (open the folded derivation
first; the last of these was found by the first full browser run, kept as `browser-run-first.log`).

## Versions

Application 0.99.49; engine 0.68.1 (unchanged); templates 1.1.0 (unchanged); finder 1.0.1 (unchanged); inventory 2.0.45 (statuses
unchanged). No schema change (14).
