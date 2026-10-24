# UI review package U3: capability contract — application 0.99.38

Application **0.99.38**, engine **0.65.0**, solution guide **1.4.0**, schema 14, coverage inventory **2.0.34**. Package U3 of
[the UI remediation plan](CLAUDE_UI_REMEDIATION_PLAN.md); finding status in [UI_REMEDIATION_STATUS.md](UI_REMEDIATION_STATUS.md). Register
row EDR-H78. Implementation verification by the implementing author, not independent review.

The guide's candidate list is the single capability source: the start dialog and the finder read it, and the server refuses a recorded
selection the guide does not offer for its declaration (`selection_record`). Correcting the candidates therefore corrects the UI, the
finder and the server's consistency claim together.

| Finding | Change | Evidence (`tests/test_capability_09938.py` unless stated) |
|---|---|---|
| **UI-005** (P1) | Ring routes only for orientation circumferential, extent 360°, surface inside (9B.9.1/9B.9.2, PDF 559–560; internal ring and pressure, 9B.9.1.2(e)); otherwise a not-implemented row saying what to declare. The start dialog sets orientation and extent for a ring | Each of orientation, extent and surface changed alone loses the route; the review's contradictory selection is refused by the server; browser |
| **UI-006** (P1) | Ring routes take pressure only; their note says the ring surface stresses enter the reference stress only | Membrane/bending, polynomial and force/moment are `loading_not_supported`; browser |
| **UI-010** | Surface crack in the bore → KPHSC1; corner crack at the hole → KPHSC2 (9B.4.3/9B.4.4, PDF 542); corner label corrected | Guide; browser |
| **UI-011** | Every 9B.8.3 / 9B.12.2 listed method is an assessment route: the 9B.14 families (KPSCE3, KPSCL2, KCSC*3, KSSC*3) through the arbitrary-stress route with σ(x) of the uncracked connection, KCTCC1/KCTCC2 through the circumferential through-wall route | No `tool_only` row over every nozzle position and tee attachment |
| **UI-012** | Circumferential through-wall offers force and moment (pressure may be zero, 9B.5.3); longitudinal force/moment still refused | Guide |
| **UI-013** | Listed methods filtered by the extent their shape implies and the orientation their code fixes; nozzle A/B and tee attachments set the orientation in the dialog; the fillet 9B.12.2 general route follows its attachment's orientation; a filtered-out list explains what to declare | Sweep over positions, attachments, orientations, extents and loadings |
| **UI-014** | `annex_9d_choices` derives the accepted weld/shell/direction/fit per route from `check_annex_9d_target` itself and reaches the form through `/api/input-relevance`; refused options are disabled with the reason and a saved refused value is flagged, not changed. Ring and fillet start-dialog joints are the tee | The review's ten refused combinations are not offered; browser (plate: corner/branch disabled) |
| **UI-025** | Objectives per route from the engines' actual support: remaining life on surface cracks in cylinders, plates, spheres, at holes and the arbitrary families; not for bars, bolts, rings, nozzle corners, fillet toes, embedded or through-wall cracks | Every worked sample run with remaining life agrees with its route's stated objectives |
| **UI-026** | A tool tab is an exact identifier only as `tool:<id>`; ordinary words rank normally | "ring" returns the ring routes; `tool:ring` the tool; ring + remaining life none |

Three worked samples declared a different geometry from the method they run (sample-16/17 ring as longitudinal finite, sample-33 KPHSC2 as
surface); `scripts/build_samples.py` derives declarations from the guide and now records their real geometry. Stored records keep what they
were saved with; a new run of a contradictory selection is refused with the reason. The finder's search-only evaluation is unchanged (10/10,
10/10, 10/10, 9/9, 5/5, no critical failure).
