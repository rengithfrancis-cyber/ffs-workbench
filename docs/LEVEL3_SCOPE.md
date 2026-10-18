# Level 3 Assessment (9.4.4) — scope assessment, application 0.63.0

**Owner request (2026-10-17):** "finish the gap first" — this is the last named gap item: establish what a Level 3 Assessment requires, what the workbench could implement, and what is recorded as out of scope. Source: supplied 2021 PDF 473–474 (9.4.4.1–9.4.4.3), read as extracted text.

Assessed by Claude as the temporary development owner. This is a scoping record, not an implementation; see EDR-C80.

## What 9.4.4 requires

Level 3 gives the best estimate of structural integrity and is **required when subcritical crack growth is possible during future operation**. Five methods are permitted, and **9.4.4.2 requires a sensitivity analysis, partial safety factors or a probabilistic analysis** to evaluate input uncertainties in every method; **9.4.4.3** places responsibility for limitations and documentation on the Engineer.

| Method | Basis | Workbench status and reasoning |
|---|---|---|
| **A** | The Level 2 procedure (9.4.3.2) with the Figure 9.19 FAD | The computational chain is implemented (it is the chain every tool and saved assessment runs). What makes it *Level 3* is not a new calculation but the 9.4.4.2 uncertainty treatment and the eligibility context (9.4.3.1 screening does not limit Level 3). The **Studies** feature already provides one-variable sensitivity series; partial safety factors and probabilistic analysis are not implemented. No result is ever labelled Level 3: disposition stays not evaluated. |
| **B** | Material-specific FAD from a true stress–strain curve, Eqs. 9.19/9.20, base/weld metal only (not HAZ) | **Closed-form and implementable**: Kr(Lr) = [Eεref/(Lrσys) + Lr³σys/(2Eεref)]^(−1/2) with εref the true strain at σ = Lr·σys from an entered curve. Deferred: `fad_ordinate` is the single FAD authority used by every calculator and engine; swapping it per-assessment is an app-wide change that deserves its own increment with its own verification plan (entered-curve validation, Lr,max from the curve, record format). Recorded as the natural next Level 3 increment if the owner wants one. |
| **C** | Geometry- and load-specific FAD per Annex 9G (J-analysis) | Out of scope: requires elastic–plastic J results for the cracked geometry, which the workbench does not compute. |
| **D** | Ductile tearing analysis with a J-R curve (Figure 9.20, instability at FAD tangency) | Out of scope for now: needs J-R curve input, Annex 9F J→K conversion and a growth-increment driver; the "fishhook" locus and tangency check are implementable in principle but depend on Method A/B FAD plumbing and 9F J-conversion clauses not yet transcribed. |
| **E** | Recognized external procedures (BS 7910, R6, SSM 2008:01, WES 2805, DPFAD, EPFM J-integral, J-T modulus) | Out of scope by nature: these are other documents' procedures. |

## What this means for the workbench

1. **No "Level 3" label is produced anywhere.** The applicability register already reports Level 2 limits; nothing changes in results or dispositions.
2. The inventory marks 9.4.4.1 Method A's computational basis as served by the existing Level 2 chain while the clause itself stays **not implemented** (the uncertainty-analysis requirement of 9.4.4.2 and engineering responsibility of 9.4.4.3 are not software features the workbench claims).
3. **If Level 3 work is requested later**, the recommended order is: Method B material-specific FAD (closed-form, bounded, EDR-C80 sketches the design), then Method D tearing on top of it.

## Checks

Documentation and inventory annotations only; the full suite re-run confirms no behavioural change. See `docs/evidence/level3-0630.json`.
