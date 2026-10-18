# Materials library — application 0.86.0

Application **0.86.0**, **engine 0.37.0** (the request carries an optional material reference; records of earlier engines keep
their shape and values), **workspace schema 10**, coverage inventory 1.60.0. First increment of phase D of
[PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) (owner: "sounds good move forward").

## What changed

### Table 2E.7 / 2E.7M strength curves (backend/materials.py, backend/ffs/data/table_2e7.json; EDR-B19)

Minimum yield and tensile strength versus temperature for 27 material groups (WRC Bulletin 541, 3rd edition) in both unit
systems, evaluated as σ(T) = σrt·10^(C0 + C1T + … + C5T⁵). The transcription comes from the PDF text layer with one page
checked against the rendered page and a US-versus-SI cross-check for every group; it is marked unverified. The table prints no
temperature range: the product refuses an evaluated ratio outside 0.2–1.5.

### Library records (storage schema 10; EDR-H23)

- `library_items` holds materials and weld procedures as append-only revisions; the latest revision is current, a retire is a
  revision. Every record carries provenance and its author.
- A material: name, specification, product form, Table 2E.7 group (optional), Figure 9.19 note 2 class, unit system,
  specification minimum yield and tensile at room temperature (optional with a group), a constant modulus with its basis, notes.
- A weld procedure: process, Table 9D.1 bound or current / voltage / travel speed, PWHT and note, weld yield strength and basis.
- API: `GET /api/library/groups`; `GET/POST /api/library/materials`, `GET/POST /api/library/materials/{id}`,
  `POST …/{id}/retire`, `POST …/{id}/strength` (temperature and unit system → yield, tensile, modulus, provenance text; `?revision=`
  pins a revision); the same for `/api/library/weld-procedures`.

### Applying a material (EDR-D11)

The Material tab gains a *Materials library* card: choose a material, apply at the assessment temperature. The yield strength
input, the tensile strength and the Figure 9.19 cut-off class (with its source) are filled and a **material reference** is
recorded on the request (library id, revision, values, provenance). The engine records the reference beside the values used;
an edited yield or tensile strength is flagged `edited` with a limitation note and the entered value governs. STEP 3 of the
engineering report prints the material, its revision and provenance, and whether the library value was applied as entered or
edited. Engineering report template 2.16.0.

### Applying a weld procedure

The Annex 9D editor gains a procedure picker: applying fills the process and Table 9D.1 bound or the current, voltage and
travel speed, the PWHT condition and the weld yield strength (specified-minimum basis), and writes the procedure's provenance
into the profile source.

### Development → Materials

Lists both kinds with revisions and provenance; creates materials (the group pre-selects the class) and procedures; retires.
The demo seed adds one illustrative material (SA-516 Grade 70, medium carbon steel group) and one procedure, labelled demo.

## Checks (implementation verification — not an independent review)

- `tests/test_materials.py` (2): every group near unity at room temperature and US/SI agreement at 600 °F, specification
  minimums, the range guard; library records, revisions, retire, the strength query in both unit systems and pinned revisions,
  minimums-only materials, the material reference on a run (recorded, edited, unit mismatch refused), unchanged bare records,
  audit actions, append-only triggers.
- Browser `materials.spec.cjs`: material created under Development, applied on the Material tab, the run records the reference,
  the report prints STEP 3 provenance, an edited yield is recorded.
- Saved-study fixtures regenerated for engine 0.37.0 (hashes and engine version only).
- Python 651, JavaScript 62, contracts 9, browser 126 on the final tree. See `docs/evidence/materials-0860.json`.

## Next in the plan

0.87.0 multiple load cases per assessment with a governing-case table in the report.
