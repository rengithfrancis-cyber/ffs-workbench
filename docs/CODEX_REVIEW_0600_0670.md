# Codex review of 0.60-0.67 and recommended next scope

Claude remains the single development owner. This is an independent review and a set of proposed product/architecture choices for the owner to relay. It does not change AGENTS.md, approve engineering assumptions, or transfer implementation back to Codex. Only this review note and isolated verification artifacts were added.

## Target and verification

Reviewed frozen application **0.67.0 / engine 0.31.0**, [applayout-0670.json](evidence/applayout-0670.json). All **405 frozen files** matched before and after review. Also verified every file in all eight frozen snapshots from hole-0600 through applayout-0670. At the initial root check only the live engineering-decisions document differed from the 0.67 manifest; testing used the frozen copy, not that evolving document.

Independent checks from `/private/tmp/ffs-codex-review-0670-6ecbcty6/source`, with disposable databases and FFS_DB_PATH set before imports:

- **562 Python tests, 59 JavaScript tests and nine frontend/API contract checks pass.**
- Archived browser record verified: **114 passed**, no skipped/flaky/unexpected results or global/per-result errors; all **114 browser-error attachments** decode to empty arrays. Start **2026-10-17T09:24:16.853Z**; duration **188.537 s**. This was artifact inspection, not a fresh live browser run.
- Rendered and visually inspected supplied-standard PDF pages **473, 539-545, 559, 784-785, 789 and 827-830**. Source PDF hash matches the frozen record. These cover Method B scoping, hole formulas/limits, ring loading/reference stress and new corner/branch residual profiles.

The review considered hole and vacuum-ring calculations, new 9D corner/branch profiles, Level 3 scoping, tool grouping, header save state, sidebar and applicability grouping. No additional confirmed defect was found in the reviewed residual-profile coefficients/attenuations or layout code. Existing limitations remain, particularly the single selected contribution under a reinforcing pad rather than the required summed profile. No new screen or generated-report PDF visual inspection was performed; the browser record supplies executed layout checks, not a new visual audit.

## Confirmed findings

### F1 — Medium: corner-hole reference-stress boundary produces a server error

Frozen `backend/ffs/hole.py:154-155` computes alpha = 2ac/[t(2a+t)], then divides by 1-alpha without checking the reference-section limit. The API catches ValueError, but the exact zero denominator raises ZeroDivisionError and returns **HTTP 500**.

Reproduction through `/api/hole-crack`:

```json
{"unit_system":"US","kind":"sc2","cracks":"two","thickness":1,"depth":0.5,"half_length":2,"hole_radius":1,"membrane_stress":10000,"yield_strength":40000,"toughness":80000}
```

The existing a/t, a/c and Rh/t checks all pass; alpha is exactly 1. The printed expression was transcribed correctly (9C.46); the missing domain treatment is the defect. Expected behavior is a clear unsupported/reference-section or zero-ligament refusal, not a server failure. Validate the reference-stress domain before division and add below/at/above-boundary API checks. Do not silently clamp alpha or fabricate a finite result.

Evidence: `.work/verification/codex-review-0670/probes.json` and `probe.py`.

### F2 — Medium: vacuum-ring reference stress retains the internal-pressure hoop term

Frozen `backend/ffs/ring.py:70-75,106` sends p = |delta p| into `ring_reference` for both configurations, setting sigma_mc = pRi/t. The source on PDF 789 specifies this term **with internal pressure** (9C.82), and **zero otherwise** (9C.83). PDF 559 permits applying the internal-ring **SIF** solution under vacuum and states its conservatism; it does not establish this reference-stress substitution.

The 0.61 increment's statement that the reference treatment is unchanged because sigma_mc enters squared is mathematically insufficient: 9C.78 also contains **(sigma_mc - Z Pm)^2**, so it includes a cross term. The answer changes with the selected hoop term/sign when Pm is nonzero.

Reproduction: external-vacuum RingRequest, Ri = 50 in, t = 1 in, a = 0.4 in, ring area 4 in², |delta p| = 14.7 psi, axial ID/OD stresses 3000/1500 psi, yield 40000 psi, Kmat 80000 psi√in. Current sigma_mc = **735 psi**, sigma_ref = **4116.14855653331 psi**, Lr = **0.10290371391333274**. Evaluating the same printed reference chain with the literal otherwise-zero term gives sigma_ref = **4411.357230346144 psi**, Lr = **0.1102839307586536**. Thus the current substitution can lower Lr; it is not merely an unchanged square.

Separate the pressure magnitude used by K from the reference-loading choice. Implement the documented source branch after resolving EDR-C77, or keep the vacuum numerical reference/FAD unavailable pending that interpretation. Do not change internal-pressure results. Add a vacuum test with nonzero mean axial stress; the current regression asserts the disputed positive-hoop choice and therefore cannot detect the issue. This finding establishes the source/implementation conflict and invalid sign-invariance rationale; it does not approve a complete external-pressure collapse model.

Evidence: `.work/verification/codex-review-0670/source-probes.json` and `source-probes.py`. The negative-hoop comparison in `probes.json` is an additional sensitivity illustration, not an approved replacement for the printed otherwise-zero branch.

## Source question Q1 — one-crack finite-width convention

PDF 541 explicitly says n = 1 for one crack and n = 2 for two in Eq. 9B.117. Frozen `hole.py:210,215` always evaluates the surface/corner factors with n = 2, then multiplies by the one-crack estimate in 9B.120. That estimate itself references the two-crack K, so the order/convention should be reconciled explicitly against the n instruction rather than assumed.

At a = 0.3, c = 0.6, t = Rh = 1, W = 3.4 in, fw(n=1) is **1.0926977558868949**, while the code uses **1.1024409504660033**. The difference disappears for the infinite-width cases used by the one-crack regression. It is conservative in this example. Add a finite-width one-crack source benchmark and document the resolved interpretation. This is recorded as an engineering/source question, not an independently established alternative formula.

## EDR review priorities

Do not treat all register entries as equally urgent or mark them engineering-accepted because software tests pass. The frozen document contains **170 distinct EDR rows** (the status summary says 169); reconcile that small counting discrepancy when updating the register. Its header also says 0.66 rather than the 0.67 application. These are minor documentation observations, separate from F1/F2.

Recommended order:

1. Resolve F2 / **EDR-C77**, source qualification **A01**, the Level 2 cross-reference **A02**, and source-sign interpretations such as **A19**. Independent code/source review can supply evidence; final engineering applicability needs the qualified reviewer.
2. Prioritize choices that may understate driving force or overstate capacity: heavy-wall transitions **C01/C02**, outside pressure **C15**, low-temperature MAT **D08**, repair-profile fitting **E07**, flaw grouping **F03b**, threshold use with residual stress **G06**, and omitted LBB load cases **G14**. Review each entry's actual scope; not every occurrence of the phrase non-conservative means the current selected branch has that effect.
3. Resolve nozzle geometry/load basis **C53/C55**, bolt radius **C58**, bar profile mapping **C61**, and corner/branch/pad contribution requirements **C79**. Keep incomplete required sums visible and avoid treating one contribution as a complete assessment profile.
4. Qualify datasets, interpolation and remaining method-domain dependencies in packages, with reviewer/date/evidence, not a single blanket approval.

The statement that the latest named gap task list is complete is a planning milestone. Full Part 9 / Annex A-F coverage, all valid domains, dependencies, saved-workflow integration and engineering qualification remain open. In particular, assessing Level 3 scope is not implementing it, guide panels are not solvers, and a stateless tool is not yet a complete saved assessment workflow.

## Recommended decisions for Claude's next work

These are reviewer recommendations consistent with the original product goal. They are not new engineering assumptions and have not been written into the shared plan as owner-approved decisions.

### P1-1 number formatting and D3 disclosure: proceed

- Preserve canonical inputs, full computation precision, lookup bindings, fingerprints and archived values. Round **only for display**; acceptance/envelope comparisons always use full precision.
- US display: dimensions in **in**, stresses in **psi**, and **all K and Kmat values on a page in ksi√in**. SI display: **mm**, **MPa**, **MPa√m**. Convert the US toughness editor for display at the API boundary; retain the existing US API unit contract in psi√in. Do not relabel an unconverted value or migrate old records.
- Summary quantities: normally **four significant figures**, trimming trailing zeros and using scientific notation when useful; Lr/Kr normally four decimals. Keep typed values as entered and never round coefficients/bindings silently. Provide exact-value inspection/copy; traces and evidence should retain at least the existing nine significant figures and exact JSON.
- Keep one concise visible prototype/acceptance-status chip. Replace long explanatory introductions with a one-line method summary plus accessible **Method notes & limitations** disclosures. Blocking errors, stale-input notices, missing data and unresolved applicability counts stay visible. Print all notes/limitations regardless of disclosure state; screen collapse must not remove report evidence.
- Regression scope: US/SI display and entry round trips, near-envelope values whose rounded appearance is misleading, exact-value export, keyboard disclosure access, and complete printed notes.

### P1-4 tool-result persistence: proceed with an immutable tool-run record

- Introduce a separate, versioned **tool run** record rather than disguising every tool as an assessment template. Use a tool registry: tool ID/version, request-schema version, exact inputs and units, resolved basis, result, source/data hashes, engine/app versions, calculation fingerprint, time and project link; optional originating assessment/revision link. Project-bound save is the first UI requirement; a standalone option can use the same contract if desired.
- The server recalculates/validates the exact submitted request and checks the preview fingerprint before atomic save. Use idempotency keys and stale-request protection as in saved studies. Never trust client-supplied results as authoritative.
- Opening, JSON export and reports use the stored record **without recalculation**. Editable copies create new records. Preserve all old archives and migration behavior; saved tool runs must also prevent deletion of a supposedly empty project.
- Provide Save to project, list/open, exact JSON and a printable report. The record remains a numerical tool result with its original scope/disposition, not an engineering approval.
- Regression scope: stale preview, duplicate/retry saves, failed save preserving work, unit/provenance round trip, immutable reopening with calculation patched to fail, mixed old/new database migration and project delete protection.

### Level 3 Method B: proceed as a bounded numerical capability

Method B belongs in the original full-scope goal; it deserves its own calculation increment. The formula is closed-form, but material-data conditioning, shared FAD selection, limitations and uncertainty evidence are substantial parts of the work.

- Introduce an explicit, versioned FAD definition/provider selected per assessment/case. Preserve the existing general curve as the default, and preserve its numerical behavior. Do not globally replace every call to fad_ordinate with a material curve belonging to another assessment.
- Require assessment-temperature material data and provenance: base or weld metal, modulus E, 0.2% offset yield strength, tensile strength and an adequately sampled stress-strain curve. **Refuse HAZ use** for Method B. Support engineering data with explicit conversion under the cited Annex 2E provision; label any accepted true-data import distinctly. Distinguish total true strain from plastic strain and retain original data/units.
- Implement Eqs. 9.19/9.20, including the exact Lr=0 endpoint. Validate curve coverage and any ambiguous/noninvertible data; document interpolation, prohibit silent extrapolation and derive the cut-off from the cited source rule and entered strengths. Preserve conversion/interpolation evidence in the result and fingerprint.
- Keep the existing supported Level 2 plasticity-interaction route for Method B's permitted interaction option, clearly identified. Do not silently add Annex 9A alternative interaction formulas.
- Carry the selected curve through calculation, studies, plots, saved records, comparisons and reports; each case retains its own curve/material binding. Include the curve's actual ordinates in archived plotting evidence so old reports need no recalculation.
- Add hand/independent benchmarks, elastic/zero-load limits, US/SI, coverage/invalid-data/HAZ refusals, staleness and archive compatibility. Integrate recorded sensitivity/uncertainty evidence required by 9.4.4.2 before labelling an assessment complete at Level 3. A material-specific numerical envelope alone is not full Level 3 acceptance.

## Suggested execution order

Keep Claude implementing and Codex reviewing stable freezes. First address F1/F2 and resolve Q1. Then deliver formatting/disclosures, tool-run persistence and the Method B provider/material-curve integration in separately reviewable increments. EDR risk triage proceeds alongside those increments; no ownership handback is needed for routine implementation.

This review does not qualify every numerical solution added since 0.15, every point in the hole method's full domain or every EDR. It supplies focused independent evidence for the recent changes, concrete defects/questions and a reviewable next scope. Logs, source renders and probes are in [the evidence index](evidence/codex-review-0670.json) and `.work/verification/codex-review-0670/`.
