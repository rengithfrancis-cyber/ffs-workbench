# Review note — residual stress (STEP 2) and fracture toughness (STEP 4) basis

Date: 2026-10-17 · Application 0.76.0, engine 0.32.1 · Status: **findings; addressed by application 0.77.0** (see [RESIDUAL_BASIS_0770_INCREMENT.md](RESIDUAL_BASIS_0770_INCREMENT.md)). The owner answered "go ahead and fix everything".

Trigger: a reviewing PE read the fillet-weld tee-joint engineering report (demo workspace runs
`FW-1 shallow toe crack` and `FW-2 deep toe crack`) and replied that the residual stress in Step 2
must be fixed and that Step 4 wrongly reads as "user input needed". The owner asked for the code to be
investigated, then for the same check across all implemented logic.

Source references are to the supplied API 579-1/ASME FFS-1:2021 PDF (page numbers are PDF pages).

## 1. What the report shows

Regenerated from a disposable copy of `data/demo-workspace.sqlite` (records untouched):

| Report line (FW-1 and FW-2) | Printed text |
|---|---|
| Stress Profiles (STEP 2) → Residual Stress Profile | `Input type: Uniform` · `Uniform stress: 0 psi` |
| Step 4 → Material Toughness | `Kmat supplied by the user (basis in the assessment record)` · `53,523.10 psi√in` |

Both lines render the saved record faithfully. The defects are in what the record contains and in what
the application can produce, not in the report template.

## 2. Finding F1 — residual stress at a fillet-weld toe crack (Step 2)

**What the standard requires.** Part 9, 9.3.4.3(c) (PDF 461): residual stresses from welding *shall* be
included and their magnitude and distribution *shall* be determined using Annex 9D. For a surface crack
at the toe of a fillet weld on the main plate of a tee joint the governing clause is **Annex 9D.11.1**
(PDF 831): Eqs. 9D.49–9D.50 give a two-piece through-thickness distribution with `x` measured from the
weld toe (the cracked surface), using σ<sub>i</sub><sup>r</sup> = σ<sub>ys</sub><sup>r</sup> (9D.51),
σ<sub>m</sub><sup>r</sup> and σ<sub>o</sub><sup>r</sup> by thickness band (9D.52–9D.57, t* from 9D.19),
σ<sub>ys</sub><sup>r</sup> per 9D.3.3 (Eqs. 9D.1/9D.2: σ<sub>ys</sub> + 69 MPa / 10 ksi unless the actual
yield is known), and optional attenuation with distance from the plate face (9D.58/9D.59, Figure 9D.15).
The same distribution applies parallel and perpendicular to the weld (9D.11.1.2).

**What the application does.**

- `backend/ffs/fillet_engine.py:34-41` refuses every non-uniform residual profile ("enter the fillet-weld
  residual stress as a uniform value"), and `backend/ffs/residual_9d.py` has no tee-joint clause (it
  implements 9D.5.2, 9D.6.1, 9D.10, 9D.12 and the 9D.4.1 PWHT values only).
- The web form offers residual methods *Supplied uniform*, *Imported polynomial*, *Example 9.5* and
  *Annex 9D · cylinder weld profile*; the server rejects the last two for fillet joints.
- The demo runs were seeded with `residual_stress = 0` (`scripts/seed_demo_workspace.py:290-293`), so the
  record carries no residual stress at an as-welded fillet toe.
- EDR-C67 and EDR-C70 record the uniform-only treatment as a project choice with "Engineer confirms the
  residual basis" as the open action. The PE has now declined that basis.

**Effect.** Re-running the two demo records with the thin-plate bound of 9D.11.1 (uniform
σ<sub>ys</sub><sup>r</sup> = 38 + 10 = 48 ksi, Eqs. 9D.52/9D.55) through the existing Mkm·Mm path:

| Run | a / t | K<sub>r</sub> base, as recorded | K<sub>r</sub> base, 48 ksi uniform | K<sub>r</sub> edge, 48 ksi uniform |
|---|---|---|---|---|
| FW-1 | 0.05 | 0.149 | 0.732 | 0.595 |
| FW-2 | 0.30 | 0.249 | 1.314 | 2.490 |

For FW-1 the shallow crack sits entirely in the 9D.49 surface zone (48 ksi falling to ≈39 ksi at the crack
tip), so the bound is close to the real 9D.11.1 answer. For FW-2 the bound overstates (the 9D.49/9D.50
profile falls to σ<sub>m</sub><sup>r</sup> = 0 at x/t = 0.275 for t = 1 in) and the correct value needs the
actual profile. Either way the recorded 0 psi is not a defensible STEP 2 residual stress.

**Verdict.** The PE is right. Two things are missing: (1) the 9D.11.1 distribution itself, and (2) a way
for the KFWSCE1 solution to take a through-thickness residual profile. KFWSCE1 (Eq. 9B.250, PDF 747) is a
membrane-and-bending solution, so a through-thickness profile has to be reduced to equivalent membrane
and bending components (Eqs. 9B.4/9B.5, already used by the through-wall and plate engines) and applied
through M<sub>km</sub>·M<sub>m</sub> and M<sub>kb</sub>·M<sub>b</sub>. That reduction is a project choice to
be recorded in the register and confirmed by the PE; it extends EDR-C67 rather than contradicting it.

## 3. Finding F2 — "Kmat supplied by the user" (Step 4)

**Step numbering is correct.** 9.4.3.2 (PDF 464): STEP 3 is yield and tensile strength, STEP 4 is the
fracture toughness K<sub>mat</sub>, STEP 5 the flaw dimensions. The report's Step 4 heading is right.

**The wording and the missing basis are not.** STEP 4 permits actual toughness data for the component
and otherwise requires an Annex 9F estimate (9F.4.2 lower bound, 9F.4.3 transition, 9F.4.4 upper shelf,
9F.4.5 dynamic/arrest, 9F.4.12 austenitic). The application supports the 9F.4.2 K<sub>IC</sub>/K<sub>IR</sub>
curves and the 9F.4.3 Master Curve (used by other demo runs), but the FW runs used a bare number. The
report then prints "supplied by the user (basis in the assessment record)" while:

- `backend/engineering_report.py` never prints the record's *Material / toughness evidence* field
  (`material_source`); the only reference to it in the backend is the comparison view.
- In FW-1 and FW-2 that field is empty, so the promised basis does not exist.

A reader therefore sees a toughness with no provenance and a sentence that reads as a prompt for input.
`material_blocks()` is shared by every geometry, so the same line appears in every supplied-toughness
report.

**Verdict.** Replace the line with the recorded evidence ("Actual fracture toughness data, 9.4.3.2 STEP 4:
<material_source>") and, when the evidence field is empty, print an explicit review flag instead of a
claim that a basis exists. The demo FW runs should be re-seeded with a 9F.4.2 curve or a stated test basis.

## 4. Sweep of all implemented logic

### 4.1 Residual stress basis by geometry (saved assessments)

| Geometry / method | Annex 9D clause that applies | Residual profiles accepted today | Gap |
|---|---|---|---|
| Cylinder longitudinal surface, inside (KCSCLE1/2, Examples) | 9D.6.1 seam, 9D.5.2 girth, 9D.12 repair, 9D.10 corner joint, 9D.4.1 PWHT | uniform, polynomial, Example 9.5, Annex 9D | none in the engine; **Step 2 does not state the clause** (see 4.2) |
| Cylinder outside-surface templates (CD1-2, CD2-2, AB1-2, AB2-2) | same, reflected coordinate | uniform only (`properties.py:21`) | Annex 9D refused |
| Through-wall / infinite cylinder | same | residual + secondary summed | as above |
| Circumferential crack (KCSCCL*) | 9D.5.1 (girth, perpendicular), 9D.6.2 (seam, parallel) | uniform, polynomial | **9D.5.1 / 9D.6.2 not implemented**; Annex 9D refused |
| Sphere (KSSC*) | 9D.7, 9D.8 | uniform, polynomial | **9D.7 / 9D.8 not implemented** |
| Plate (KPSC*, KPTC*) | 9D.11.1 main plate, 9D.11.2 stay plate (tee joints); 9D.9 tanks | uniform, polynomial | **9D.11 not implemented** |
| Embedded (cylinder, sphere, plate) | parent-joint clause | uniform, polynomial | Annex 9D refused |
| Nozzle corner (KNCC1) | 9D.10 | uniform, polynomial | 9D.10 exists in `residual_9d.py` for the cylinder path but `nozzle_engine.py:34` refuses it |
| Ring-stiffened cylinder (KRCSCCL1/2, fillet-weld toes) | 9D.11.1 main plate is the closest clause (shell = main plate) | uniform only, through G0 (EDR-C64) | **not implemented**; same reasoning as F1 |
| Fillet-weld tee joint (KFWSCE1) | 9D.11.1 | uniform only (EDR-C67) | **F1** |
| Bar / bolt (KBSC*) | none (no weld); residual is the user's basis | uniform only | acceptable; the report should say "no weld, residual per recorded basis" |
| Hole cracks (tool only) | depends on the joint | uniform | tool calculator, no Part 9 step claims |
| Level 1 screening | not applicable | — | — |

The 16 standalone tool calculators each take a single uniform residual stress number. Their reports do
not claim Part 9 steps, so that is acceptable provided the basis is printed, which the tool report does.

### 4.2 Step 2 presentation, all geometries

Even where an Annex 9D profile *is* used, the Step 2 band prints only `Input type: Annex 9d` and the five
fitted coefficients. The clause (e.g. 9D.6.1), the equations (9D.22), σ<sub>ys</sub><sup>r</sup> and its
basis (9D.1/9D.2 or actual yield), the PWHT condition, the attenuation and the reference surface are all
in the record but not on the page. The Step 9 subtitle prints the user's free-text source instead. The
same applies to the Example 9.5 branch (`Weld 9 5`) and to polynomial profiles (no coordinate statement).

### 4.3 Step 3 observation

`Tensile strength: Not used by the selected chain; not recorded`. 9.4.3.2 STEP 3 asks for yield *and*
tensile strength; the FAD cut-off L<sub>r,max</sub> is a user entry (default 1.0) rather than derived from
the flow stress. Not raised by the PE; recorded here for completeness.

## 5. Recommended increments

**0.77.0 — fillet-weld residual basis and report provenance (addresses the PE's two points).**

1. `residual_9d.py`: add the 9D.11.1 main-plate distribution (new `weld = 'tee_joint'`, member main plate,
   x from the weld toe so no coordinate flip for the fillet solution; thickness bands 9D.52–9D.57 with
   t* from 9D.19; attenuation 9D.58/9D.59 by distance from the plate face). Polynomial fit of the two-piece
   profile with the recorded fit error, as the repair-weld path already does.
2. `fillet_engine.py` / `fillet.py`: accept a through-thickness residual (and secondary) profile; reduce it
   to equivalent membrane and bending (Eqs. 9B.4/9B.5) and apply through M<sub>km</sub>·M<sub>m</sub> and
   M<sub>kb</sub>·M<sub>b</sub>; keep the uniform path for backward compatibility. New EDR entry; EDR-C67
   and C70 cross-referenced, not edited.
3. `engineering_report.py`: Step 2 residual/secondary rows state the clause, equations,
   σ<sub>ys</sub><sup>r</sup> basis, condition, attenuation and coordinate for every profile mode; Step 4
   prints the recorded toughness evidence or a review flag; Step 9 for the fillet joint shows the
   membrane/bending reduction worked.
4. Web form: Annex 9D option enabled for the fillet joint with the tee-joint fields; label changed from
   "cylinder weld profile" to the list of implemented joints.
5. Demo workspace: re-seed FW-1 and FW-2 (new records; existing ones are immutable) with the 9D.11.1
   profile and a 9F.4.2 toughness basis.
6. Tests, EDR rows, README/NEXT_INCREMENT/DEMO_READINESS_TODO/roadmap, manifest freeze, register page.

**Later increments (same class of gap).** 9D.11 for plates and for ring-stiffener toes; 9D.10 enabled for
nozzle corner cracks; 9D.5.1/9D.6.2 for circumferential cracks; 9D.7/9D.8 for spheres; Annex 9D on the
outside-surface templates; tensile strength and the flow-stress cut-off at Step 3.
