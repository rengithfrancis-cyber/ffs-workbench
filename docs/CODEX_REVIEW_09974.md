# Independent review — 0.99.74

Reviewed 2 November 2026 against immutable `1a09bd5`, using isolated runtime files and disposable browser databases. **Hold this increment for R-89.** No application code, shared ledger, deployment kit or AWS resource was changed.

## R-89 — P1: unit switches reinterpret staged membrane/bending loads and leave the recorded basis unconverted

Locations: `web/property-options.mjs:156–184` (`convertAssessmentExtras`), `web/app.js:1487` (`bindUnitsAndRest`), `web/app.js:3955–3971` (builder input/build/apply).

The new `primaryProfile.membrane_stress` and `bending_stress` are not converted by `convertAssessmentExtras`, which converts only profile points. The unit handler also leaves `state.profileBuilder` membrane/bending inputs and any computed result in their old units. The new builder then labels and applies those numbers in the selected units.

### Independent reproductions

1. **Applied basis:** enter 20000/5000 psi, build and apply, then switch US→SI. The applied coefficients correctly become approximately `[172.3689323, -68.94757293, 0, 0, 0]` MPa. The basis still says 20000/5000 **MPa**. A completed run reports `primary_profile.matches_inputs=false`. The run uses the converted coefficients, but the source record is false.
2. **Staged values:** enter 20000/5000 psi in the open builder, switch US→SI before applying, then Build and Apply. The fields remain 20000/5000 under MPa labels and apply `[25000,-10000,0,0,0]` MPa instead of the converted stresses.
3. **Unconservative direction, completed run:** enter equivalent SI values 137.89514586336722/34.473786465841805 MPa, switch to US before building, then Build, Apply and Run. The saved primary coefficients are approximately `[172.3689323,-68.94757293,0,0,0]` **psi**, rather than `[25000,-10000,0,0,0]` psi. On Ri=60 in, t=1 in, a=0.2 in, c=1.6 in, yield=38000 psi, Kmat=80 ksi√in, zero pressure and residual, the run gives:

| Quantity | Wrong unit-switch run | Correct physical loading |
|---|---:|---:|
| Lr | 0.0041347001 | 0.5996875551 |
| Deepest primary K, ksi√in | 0.1516138562 | 21.9897307157 |
| Deepest Kr | 0.0018951732 | 0.2748716339 |

The incorrect run says the basis **matches** because both basis and applied coefficients have been misinterpreted together. Both example runs are within the numerical envelope; no pass/fail reversal is claimed. The approximately 145-fold understatement of driving loads is itself a release-blocking error.

Repair direction: convert both stored membrane/bending basis fields and staged dimensional inputs in the shared unit transition. Convert a cached builder result consistently or invalidate it so an old-unit result cannot be applied. Cover both directions, before Build, between Build and Apply, after Apply, save/reopen, and round trips. Preserve x/t and provenance text. Do not solve this by merely suppressing the mismatch warning.

The three independent browser probes intentionally assert the current defect and all reproduce it. Evidence includes full actual/corrected run JSON, saved request, screenshots and probe source.

## Source and pairing answers

I rendered and inspected the supplied standard: physical PDF 527 (9B-3), 551 (9B-27), 775 (9C-3), 790 (9C-18), and the inside/outside table headings at 599/616. This is a source check of the representation and pairing, not a new qualification of all coefficients, geometries or EDR-H97.

- Substitution of σ0=σm+σb and σ1=−2σb into Eq. 9B.3 gives the stated linear profile. Eqs. 9B.4/5 and 9C.4/5 reduce exactly to Pm=σm and Pb=σb. Passing those values directly would not change the result.
- The precise references are **9B.5.11 KCSCLE2** and **9C.5.11 RCSCLE2**; the latter expressly uses 9C.5.10's reference stress. 9C.5.10.2(b) points through 9C.5.1.2(b) to 9C.2.2.3 for Pm/Pb. This supports retaining the polynomial pairing rather than inventing a new one.
- An independent Eq. 9C.85 numerical expression matched five accepted inside/outside cases (zero/positive bending inside; zero/positive/negative outside). The sixth case, negative inside bending, is still refused by the existing branch guard. The helper accepts its inputs, so do not imply all signed membrane/bending combinations now run. No domain widening is requested merely to bypass that guard.
- The new bending label explicitly specifies tension at the cracked surface. However the builder's generic introductory paragraph still says x is from the inside surface. Make that introduction method/surface-aware; on an outside crack it contradicts the new method-specific note. Outside influence coefficients are Table **9B.13**, not 9B.12.
- A matching membrane/bending run still receives the generic limitation saying it was built by a least-squares fourth-order fit from points or Lamé (engine `primary_profile_block`, around line 875). That is inaccurate provenance for the new exact first-order mapping; branch that message by method. These wording issues are non-blocking recommendations accompanying R-89.
- Keeping the circumferential convenience out is acceptable if the guide continues to distinguish its available routes. The author browser check passed; no automatic extension to a different pairing is warranted.

## Verification scope

Two author membrane/bending browser tests passed independently; the three reviewer unit-switch probes reproduced R-89. Ten targeted Python tests for 0.99.73/74 passed. Independent source/table checks and reference-stress calculations are recorded in `source-probes.json`. No full 315-test browser rerun, PostgreSQL sweep, complete growth/study/template audit or release-kit certification was performed. The basis conversion failure answers the downstream-consumer question with a concrete missed consumer.

Evidence: [probes, requests, complete run comparisons, screenshots and hashes](evidence/codex-review-09972-09974-20261102/). No deployment recommendation for 0.99.74 until R-89 is repaired and independently checked. PE applicability decisions remain separate.
