# Nozzle corner cracks — application 0.51.0

Application **0.51.0**; nozzle crack calculator **1.0.0** (`backend/ffs/nozzle.py`); flaw figures **2.4.0**; coverage inventory **1.37.0**. Engine 0.27.0, applicability register 0.16.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "go ahead with nozzles", item 5 of [the gap analysis](PART9_GAP_ANALYSIS.md).

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

There is a new tool tab, **Nozzle crack**, which calls `POST /api/nozzle-crack`. It covers crack G of Figure 9B.26: a quarter-circular crack of radius a at the inside corner of a nozzle (Figure 9B.27).

| Solution | Stress at the corner | K | Points | Reference stress |
|---|---|---|---|---|
| KNCC1 (9B.8.1) | Nominal membrane stress σnom with the theoretical stress concentration factor ktn = σmax/σnom (Eq. 9B.223) | Eq. 9B.216 with Mf (9B.217), Mb (9B.218), kta (9B.219) and B by shell type (Eqs. 9B.220–9B.222) | Bisector φ = π/4 (base) and wall surfaces φ = 0, π/2 (edge) | RNCC1, Eqs. 9C.111–9C.113 |
| KNCC2 (9B.8.2) | Cubic σ0 + σ1x + σ2x² + σ3x³ along the bisector, x in length units (Eq. 9B.225) | Eq. 9B.224 | Bisector only (φ = π/4) | RNCC2, via 9C.8.1 with an equivalent membrane stress |

**Inputs:**
- The shell type (cylinder, sphere or plate) sets B.
- Geometry: t, tn, dn and a.
- Crack-face pressure pc is optional.
- An optional entered Pm replaces the default Pm basis.
- Residual stress: uniform for KNCC1, cubic for KNCC2.
- US and SI units. In KNCC2 the coefficients carry stress/lengthⁱ, and the SI switch converts them accordingly.

**Output:** the FAD for every point and Figure 9B.27 drawn with the entered dimensions.

**Guide for cracks A–F (9B.8.3 / 9C.8.3):** a table lists the solutions the code names for each crack location and the workbench tab that implements each. The weight-function forms (KCSCCL3, KCSCCE3, KCSCLL3, KCSCLE3, KPSCE3) are not implemented.

**Disposition:** stays **not evaluated**. The stress at the corner must come from a stress analysis of the uncracked nozzle; the workbench does not compute it.

## 2. Decisions recorded

- **EDR-C53:** dn is the diameter between the nozzle wall mid-planes, as Figure 9B.27 dimensions it. So dn − tn is the inside diameter and rn the inside radius. The text does not define dn in words.
- **EDR-C54:** the KNCC1 points.
  - The wall surfaces govern because Mf and kta are largest there.
  - Residual stress is taken as the local corner stress, without kta.
  - pc is in K only.
- **EDR-C55:** Pm.
  - RNCC1 uses σnom, since the stress concentration is neglected per 9C.8.1.2(b).
  - RNCC2 uses Eq. 9C.4 averaged over the shell thickness t; the averaging length is not stated in the source.
  - Either can be replaced by an entered Pm.
- **EDR-C56:** the limits.
  - KNCC2: a/t and a/tn ≤ 0.5.
  - KNCC1: no source limits. The workbench requires a < min(t, tn), tn < dn and ktn ≥ 1, and adds a note when a exceeds the KNCC2 limits.
  - Tensile branch only.

## Checks (implementation verification)

- **No published worked example.** The checks are hand calculations and a cross-check between two independent solutions.
- **Python:** `tests/test_nozzle.py`, 6 tests.
  - **KNCC1 by hand:** at both points, with pc; the wall surfaces exceed the bisector; B for all three shell types; kta → ktn as a → 0, and kta falls as a grows.
  - **KNCC1 against KNCC2:** uniform stress with ktn = 1 at a small crack gives a ratio of 2(1.43 − 0.24√2)/π / 0.706 = 0.983, so the two solutions agree within 1.7 %.
  - **KNCC2 by hand:** cubic stress with pc and residual stress. RNCC2 by hand with Eq. 9C.4, both branches of q, and an entered Pm.
  - **Refusals:** tn ≥ dn, a ≥ min(t, tn), the KNCC2 a/t limit, ktn < 1, compressive σnom and mixed inputs. KNCC1 adds a note beyond the KNCC2 limits.
  - **US/SI equivalence:** for both forms, including the dimensional cubic coefficients.
  - **API:** Figure 9B.27, the FAD, the disposition, the guide, a refusal, and `/api/flaw-figure` for the nozzle.
- **Browser:** `tests/browser/nozzle.spec.cjs` checks:
  - KNCC1 (two points, Figure 9B.27, FAD, guide);
  - KNCC2 (stress/length units, Pm from 9C.4, the a/t refusal);
  - the SI switch (same Kr) and the 390 px layout.
- **Full counts and freeze:** see `docs/evidence/nozzle-0510.json`.

## Known limits

- **Not in the engine yet:** nozzle corner cracks are a stateless tool. They are not yet part of saved assessments, reports or studies.
- **No published worked example.**
- **Not implemented:**
  - the Annex 9D.10 corner-joint residual stress profile;
  - the weight-function forms for cracks A–F;
  - KNCC (the reference-only general form).
- **Branch:** only the tensile interaction branch is implemented.
