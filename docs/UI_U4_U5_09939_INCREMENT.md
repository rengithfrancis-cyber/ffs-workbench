# UI review packages U4/U5: transitions and controls — application 0.99.39

Application **0.99.39**, engine 0.65.0 (unchanged), schema 14, coverage inventory **2.0.35**. Packages U4 and U5 of
[the UI remediation plan](CLAUDE_UI_REMEDIATION_PLAN.md); status in [UI_REMEDIATION_STATUS.md](UI_REMEDIATION_STATUS.md) — every P1 and P2
finding is now fixed; U6 (navigation, IA-01/IA-02) remains. Register rows EDR-H79 and EDR-H80. Implementation verification by the
implementing author, not independent review. The U4 browser tests fail against the 0.99.38 frontend and pass on 0.99.39.

## U4 — atomic transitions

| Finding | Change | Evidence |
|---|---|---|
| **UI-007** (P1) | Changing the flaw description or route in the start dialog detaches a template (the dialog says so; units unlock) instead of re-applying it at Start. `templates.build` derives the route from the declaration and calculation and refuses a mismatch or a different stated route; an incomplete calculation keeps its declaration | `tests/test_transitions_09939.py`; browser |
| **UI-008** (P1) | The example reset also clears the hole, arbitrary-stress and tee-junction blocks, Method B, the growth tool and the cached relevance and input checks | Browser: Example 9.5 after a hole route runs KCSCLE1, no hole options |
| **UI-009** (P1) | Every New-assessment entry uses the unsaved-work guard when a saved draft has edits, not only for a pending new assessment; Cancel keeps the edits | Browser |
| **UI-016** | An Annex 9I block retained on a route that does not support it is shown as a conflict with a removal action | Browser |
| **UI-024** | A worked sample is detached like a template when its description or route changes (0.99.37 already detached it on a unit change) | Same mechanism as UI-007 |

## U5 — controls equal their requests

| Finding | Change | Evidence (`tests/browser/controls-09939.spec.cjs`) |
|---|---|---|
| **UI-015** | Published-example ξ only on an unchanged published example on its own route; every other route defaults to Table 9.3; a stored mode the route cannot offer is replaced rather than hidden behind another option | Disable/re-enable shows and sends Table 9.3 |
| **UI-017** | The property-method preset only for the nine published examples that have one | Absent on a new assessment |
| **UI-018** | Eq. 9.23 disabled with the reason unless Lr,max = 1.0 without redundancy or Method B; a stored conflict offers "Use Eq. 9.22" | C-Mn cut-off disables it |
| **UI-019** | Walker exponent m shown for the Walker law, serialized and restored | m = 0 and 0.5 are sent and give different lives |
| **UI-022** | Outside-surface reproduction drafts say why they cannot be templates instead of offering the action | CD1-2 copy |
| **UI-023** | Loading, empty, failed and not-refreshed template states are distinct, with a retry; the start dialog states a load failure | Injected failure, then retry |

Two earlier tests built templates whose declarations did not match their calculations (one used a loading value the guide does not
have); they now declare the calculation's route.
