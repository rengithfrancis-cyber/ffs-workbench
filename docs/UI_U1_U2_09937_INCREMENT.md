# UI review packages U1/U2 — application 0.99.37

Application **0.99.37**, engine **0.64.0**, schema 14, coverage inventory **2.0.33**. First increment of
[the UI remediation plan](CLAUDE_UI_REMEDIATION_PLAN.md); status of every finding in [UI_REMEDIATION_STATUS.md](UI_REMEDIATION_STATUS.md).
Register rows EDR-H76 (units, library) and EDR-H77 (load cases, component check). Implementation verification by the implementing author,
not independent review. Stored records are not recalculated.

| Finding | Change | Evidence |
|---|---|---|
| **UI-001** (P1) | `convertAssessmentUnits` now converts every material provider (test data J/CTOD/E/test yield/tensile, upper-shelf Charpy energy and E, austenitic E, ASME VIII and indexed-curve specified yield and Charpy energy, Master Curve K-rates, hydrogen shift interval and 9H stresses) and the Annex 9D girth radius, heat input and travel speed; `convertAssessmentExtras` converts the FAD tensile strength, the library material record (with its unit tag), load cases, Method D, LBB and the primary-profile basis. Leak rates keep the user's unit | `tests/test_property_options.mjs` (round trip of every provider with every dimensional field changed in SI; the review's J, E, tensile, load-case values); browser: the J-test and flow cut-off case gives the same Lr, Kr and cut-off before and after US → SI and the request carries J = 175.127 kJ/m² — fails on 0.99.36 (J stays 1000) |
| **UI-002** (P1) | A worked sample starts locked to its stored units, like a template; a later unit change detaches the sample guidance (the entered values convert); the fill-in refuses another unit system | Browser: the start dialog's units are disabled for sample-01 — fails on 0.99.36 |
| **UI-021** (P2) | Library E is the assessment-temperature E: applied to the methods that use it (upper-shelf Option A, austenitic table, Method B/C/D, LBB), never to a test-temperature E (test data, Master Curve tests). The card compares every claimed value | Browser: library 25e6 replaces the upper-shelf 28e6; a test-data 30e6 stays; the card says which |
| **UI-003** (P1) | Load-case primary stress goes to the route's own polynomial (plate/sphere/embedded `stress`, circumferential `axial_stress`) when it loads by polynomial. Each override is checked by perturbation; one that changes no reported quantity is refused with the reason. `/api/load-case-fields` gives the form the same answer; unused fields are disabled and the card says where each value goes. Each case records `applied_to` | `tests/test_load_cases_09937.py`: the review's plate case (100 ksi) equals the direct 100 ksi run (Lr 3.630635, outside), pressure/temperature on a plate and mixed cases are refused, a membrane/bending plate refuses a polynomial case, cylinder cases unchanged; browser: plate pressure field disabled |
| **UI-004** (P1) | The Annex 2C / Part 3 component check needs a route with a cylindrical shell (inside radius and pressure in use): refused by the engine otherwise; the checkbox is unavailable with the reason, and a block left from another route shows a removal action | Plate with a blank radius refused; cylinder check unchanged; browser checkbox disabled |
| **UI-020** (P2) | Busy is an additional lock: only controls the busy lock disabled are released afterwards (needed so UI-003's disabled fields stay disabled) | Browser suite |

Perturbation measures whether the solver consumes a field; it is not a source rule. Leak rates, arc current and voltage are not converted
(their own units). U3–U6 follow.
