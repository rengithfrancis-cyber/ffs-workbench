# Independent cross-check of the principal numerical findings

Baseline: `e374af9154a0f992927b7959a21456dc32836af6` (0.99.31), frozen snapshot. Reviewed the controls reviewer's `probe.mjs`, `probe.py`, `probe.json`, `numeric.json` and applicability reviewer's ring evidence, then ran narrow full-engine corroboration with `/usr/local/bin/python3 -B templates-navigation/crosscheck.py`. Results: `crosscheck.json`. Only pure model/engine imports; no application/server/database import or implementation edits.

## Units: confirmed numerical corruption, with a fixture caveat

The exact extracted UI conversion handler and `web/property-options.mjs:5–38` establish that several newly supported material modes retain unit-bearing numbers when the base inputs switch US→SI. `web/app.js:1215–1267` also leaves the FAD tensile strength unconverted. The peer's helper calculations are valid, including temperature semantics: material helpers receive internal °F in their `values` argument, and `fad.py:165` uses request-unit yield strength with the request-unit tensile strength.

Independent full `calculate()` calls for each affected mode reproduce toughness changes, expressed in the same MPa√m units before and after a nominal unit-only switch:

| Mode | Before | After | Consequence in corroboration |
|---|---:|---:|---|
| J test data | 196.1617 | 5645.1866 | Base-point Kr .0300095 → .00104278 |
| Upper-shelf Charpy estimate | 96.8850 | 958.7886 | Base-point Kr .0607598 → .00613974 |
| Austenitic table | 213.2480 | 2572.0390 | Base-point Kr .0276050 → .00228873 |
| Flow-stress FAD cutoff | 1.375 | 127.4080 | Full engine reproduces the inflated cutoff |

These establish numerical unit-invariance failures, without requiring a disputed source interpretation. The controls reviewer's combined `extra_after` fixture also includes a material-library reference that remains US: submitting that entire combined fixture would encounter the existing material-reference unit mismatch refusal (`engine.py:341–345`). Do not claim every retained field from that combined fixture simultaneously produces an accepted calculation. The independent full-engine corroboration isolates the affected material modes and FAD cutoff, with no material-reference object; those requests do complete. No actual change from a failed FAD result to a passing result was asserted for these particular material specimens.

## Plate load cases: confirmed silent mismatch between offered override and route load

`engine.py:227–239` applies load-case pressure and primary-stress overrides only to top-level inputs. A plate method reads `plate.stress`, which is unchanged. Repeated the peer request with generic `example_id='new-pressure'` to remove a legacy-example explanation: base, “Primary entered 5x,” and pressure 1000 all return Lr .72612693 / Kr .28153889 / `within_envelope`. Changing the actual route's `plate.stress` from 20,000 to 100,000 psi returns Lr 3.63063464 / Kr 1.40769443 / `outside_envelope`.

Precise claim: the generic load-case control accepts and reports a primary-stress override that does not affect the selected plate's driving stress. The engine did not ignore an override to `plate.stress`; that property was never changed. Pressure should be hidden/refused where unsupported, or mapped only through an explicit sourced loading definition; this finding does not justify inventing a pressure-to-plate-stress transformation.

## Non-cylinder Component add-on: confirmed invented geometry enters recorded results

`component_engine.py:1,12–23` expressly implements cylinder checks and always calls `cylinder(...)`. `engine.py:356–358` invokes it for any enabled component block. For a true flat-plate route, relevance permits blank radius/pressure; `relevance.py:78–101` inserts radius `60*t` and pressure 0. The generic `new-pressure` corroboration produces KPSCE2 / geometry `plate`, while its Component record contains radius 60 in and cylinder MAWP 330.0330 psi although the request radius is null.

The peer's `NEUTRAL_VARIANT=1` mutation is a useful invariance test, not a production default: do not report pressure 2466 psi as normally invented by the UI. The default variant already proves placeholder geometry leaks into a numerical record. Also distinguish true flat plates from the separately identified plate-to-shell approximation; an explicitly specified separate cylinder check might be intentional, but current blank/default inputs do not establish that intent or geometry.

## Ring loading: confirmed wrong guide compatibility, not a demonstrated pressure-equation error

Independently reran the peer's `ring_membrane` request: pressure 0, ID/OD axial stresses 3000/1500 psi, residual 0; primary K is 0, selection consistency is true, and the FAD status is `within_envelope`. `solution_guide.py:208–211` advertises membrane/bending, but `ring.py:122` drives primary K exclusively from pressure; entered axial stresses feed reference stress at `ring.py:93–106,131`.

The evidence supports removing the unsupported generic membrane/bending compatibility (or providing a separately sourced method). It does not establish an error in the implemented pressure formula or quantify the correct K for this alternate loading. The applicability reviewer separately inspected the supplied 2021 source pages and recorded the pressure-only, 360° circumferential applicability. This cross-check verified software paths and reproduced behavior; it did not independently reread those source pages or confer engineering acceptance. A FAD `within_envelope` result is not full FFS/code acceptance.

## Navigation wording corrections already incorporated

`findings.md` TN-01 now limits the parent's exact hole→Example9.5 browser reproduction to inconsistent route identity and an applicability-blocked run, not a successful wrong numerical result. TN-05 now specifies an outside example copied into a project draft before “Save as template…” is offered; a bare published example first offers “Copy these inputs into an assessment.” The initial bare-example button assumption was a corrected harness assumption, not another app defect.
