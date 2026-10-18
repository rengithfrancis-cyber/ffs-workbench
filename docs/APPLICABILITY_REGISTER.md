# Applicability register and review workflow

Application 0.36.0 / engine 0.20.0. Register version 0.12.0 (through-wall mode requires crack surface and crack shape `through_wall`; geometry and coefficient rows check the Tables 9B.6/9B.7 domain; see [the engine through-wall/LBB increment](THROUGH_WALL_ENGINE_INCREMENT.md)). Register 0.11.0; application 0.31.0 adds a 9D.12 repair-weld variant of the existing `residual_profile_basis` row without changing the register structure ([repair weld increment](REPAIR_WELD_INCREMENT.md)). Register 0.11.0 (adds the `infinite_length` crack-shape declaration required by `crack_length = infinite`; an infinite crack is recorded as not meeting the literal Level 2 2c limit; see [the engine integration increment](INFINITE_ENGINE_INCREMENT.md)). Register 0.10.0 (material-family declaration also required for Master Curve toughness). Register 0.9.0 (adds `residual_profile_basis` for Annex 9D profiles; see [the 9D increment](RESIDUAL_9D_INCREMENT.md)). Register 0.8.0 adds the `characterization` row ([characterization increment](CHARACTERIZATION_INCREMENT.md)). Governing edition: API 579-1 / ASME FFS-1:2021. The supplied 1,478-page PDF is registered, but its committee-use footer and owner-confirmed unknown publication status leave qualification open. This is a partial register for the selected longitudinal cylinder branches and bounded outside report reproductions, not a complete transcription of Part 9 applicability requirements. See [the source mapping and findings](GOVERNING_SOURCE_INCREMENT.md).

Full inside-pressure selection requires A1. For t/Ri < 1 it includes pressure bending with 9C.85; for 1 ≤ t/Ri ≤ 3 it uses Eq. 9C.124 with Table 9C.2 and refuses a/t < 0.2 (see [the heavy-wall increment](HEAVY_WALL_INCREMENT.md)). It it cannot select an outside/polynomial template or neglect bending. The reference-stress evidence requirement identifies the selected 9C.5.10 net-section branch and unresolved heavy-wall alternatives. Changing the pressure mode makes existing reviews stale. These checks enforce the implemented scope and do not establish Level 2 eligibility. See [the pressure increment](PRESSURE_SOLUTION_INCREMENT.md).

## Part 9 eligibility (register 0.6.0)

Register 0.6.0 adds the 9.2.2(a)–(d) conditions as blocking declarations and checks the 9.2.2(e)(1) geometry limits that 9.4.3.1 cross-references, including a new optional Lmsd input. Literal-limit failures are a separate kind, `source_interpretation`: they are shown as not satisfied and keep the overall status not satisfied, but they do **not** block calculation and **cannot** be closed by a review, because the cross-reference's meaning for Level 2 is unresolved. See [the eligibility increment](ELIGIBILITY_INCREMENT.md).

## What the screen does

Open **Applicability**, declare the actual equipment/flaw conditions, and select **Check applicability**. The check endpoint is read-only; it creates no project revision or calculation run. **Use source-example conditions** copies the conditions represented by the selected template. It does not verify those conditions for an actual component or mark any engineering review satisfied.

Each result has one of three states:

| State | Meaning and behavior |
|---|---|
| Satisfied | The stated software condition passed, or a user-recorded engineering review has evidence and a current scope binding. The row identifies which kind of check it is. |
| Not satisfied | A known condition is outside the implemented scope or a review records an unresolved failure. Such pre-calculation failures block numerical calculation and saved runs, except `source_interpretation` rows (literal 9.4.3.1 limits), which stay visible but do not block. |
| Requires review | Information, a current review binding or source verification is missing. Partial numerical work may proceed; a complete FFS conclusion remains unavailable. |

The numerical FAD row is evaluated after calculation. An outside-envelope result is **not satisfied**, but the failed numerical result can still be saved for investigation. `calculation_allowed` indicates whether pre-calculation checks allow numerical work, not whether equipment is acceptable. Schema-invalid inputs return HTTP 422 before screening.

The overall result remains `assessment_complete: false` and `disposition: not_evaluated`. The full governing-source requirement cannot be closed by entering review notes or selecting “Satisfied.”

## Clause-to-software starting register

The source references below identify available worked examples or unresolved governing requirements. References marked pending do not assert that a full code rule has been implemented.

| Check / procedure | Available basis | Implemented behavior | Still required |
|---|---|---|---|
| Assessment level and geometry declarations | Selected Level 2 KCSCLE1/KCSCLE2 worked-example branches | Require declared Level 2, cylinder, semi-elliptical longitudinal flaw on the surface selected by the template; unknowns require review, explicit conflicts block calculation | Full Part 9 level/method eligibility and all solution limitations |
| Surface-flaw bounds | Supplied 2021, 9B.5.10.2(d)-(e), inherited by 9B.5.11.2(a), PDFs 550–551 | Coefficient provider enforces 0 < a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 1 and 0 < t/Ri ≤ 3, including manual rows | Wider aspect-ratio branch, long-flaw extension, deeper-flaw recharacterization and full assessment eligibility |
| Coefficient binding | PTB-14 p. 9-18; Demethanizer printed p. 18 / 65 | Fixed example geometry, automatic surface-bound Table 9B.12/13 lookup or manually bound geometry ratios; required vectors and positive finite endpoint G0/G1 | Independent transcription/interpolation review, exact-fraction convention and complete method/domain qualification |
| Primary reference stress | PTB-14 pp. 9-16–9-19; Demethanizer printed pp. 18–19 | Existing engine rejects unsupported negative membrane/bending branches and inappropriate small-bending neglect; reviewer records branch evidence | Full 9C applicability and collapse branch selection |
| Imported profiles | Demethanizer printed pp. 18–22 | Require declared inside-origin x/t coordinate; nonuniform profiles require KCSCLE2; existing engine rejects negative secondary/residual SIF | Outside-surface transformation and other sign/loading branches |
| Indexed toughness | 9F.4.2 / 9F.45 / 9F.47 as reproduced in supplied examples | Require ferritic declaration when indexed curves are active; numerical prerequisites checked | Full material eligibility, Table 9.2 selection, upper-shelf constraints and temperature-dependent property evidence |
| Selected weld method | PTB-14 pp. 9-16–9-17, selected 9D.3.3 / 9D.22 / 9D.24 use | Require no-PWHT full-penetration longitudinal seam with parallel flaw when this provider is active; distance/w from 1 to 2 | General weld/PWHT/repair conditions and complete profile domains |
| Numerical FAD | PTB-14 pp. 9-20–9-21 | Record enabled/completed interaction and selected envelope/cut-off result | Full governing FAD procedure, branch limitations and engineering acceptance basis |
| Governing source | Supplied December 2021 PDF, hash and publication caveat recorded in each current screening | Always requires review in register 0.4.0; cannot be overridden by request data | Verify issued status/corrections, reconcile all clauses and independently review implementation; source receipt alone does not close the gate |

Register 0.3.0 identifies source acquisition and selected numerical bounds, not complete code eligibility. The supplied 9.4.3.1 references 9.2.2(e)(1), including thickness/size/discontinuity conditions. Those references must be reconciled against issued text/corrections and the case basis. They are not silently relaxed to qualify the Demethanizer examples. Automatic Table 9.3 and the indexed default toughness cap remain numerical providers; neither can close the source, outside-coordinate or independent-review requirements.

The backend is the authority for declarations and evidence checks. Calling the calculation/save endpoints directly does not bypass explicit scope or review failures. Numerical provider errors retain their existing validation messages. Drafts may retain unsupported conditions so that analysts can record and resolve them; they cannot produce a run until blocking conditions are resolved.

## Engineering evidence inventory

Nine review records are provided:

- Inspection, flaw sizing, thickness and corrosion allowance basis.
- Flaw interaction and characterization.
- Structural discontinuities and validity of the selected cylinder solution at the location.
- Load cases, stress classification, coordinate convention and crack-face pressure.
- Material strength, toughness selection, reference temperature and upper-shelf basis.
- Coefficient and interaction data provenance and independent checking.
- Reference-stress/collapse branch, bending, constraint and FAD choices.
- Service conditions, damage mechanism, crack-growth requirements and assessment interval.
- Independent engineering review of the calculation/evidence package.

For “Satisfied,” enter a reviewer name and evidence reference, then select **Record review for current inputs**. The server supplies a fingerprint covering the complete calculation inputs, method options, declarations, standard/edition, engine version and register version. A missing or different binding makes the review **Requires review**. A recorded failure remains blocking even if stale or unbound, until it is reassessed explicitly.

Binding is deliberately conservative: changing units also requires reconfirmation, even though numerical US/SI equivalence is separately tested. Editing one review does not invalidate other reviews. Changing an unrelated declaration does invalidate bindings because all declarations belong to the reviewed scope. Changing basis notes outside the calculation request does not change this scope fingerprint; those notes retain separate draft revision history.

These records store names and statements; there is no authenticated reviewer identity, electronic signature, or approval authority in this local release. Record timestamps are the containing revision/run timestamps. Production identity and approval controls remain separate work.

## Persistence and release boundary

Requests add `applicability.declarations` and `applicability.reviews` with backward-compatible unknown/empty defaults. Results store the register version, scope fingerprint, every check/status/reason/source and the recorded evidence. The run fingerprint includes this evidence. Reports render archived checks without recalculation; older runs explicitly state that no structured register was recorded. Comparisons identify each run's recorded applicability status.

Closing the governing-source gate requires a reviewed change to the procedure register and rule implementation. The release record must state the exact validated method domain, source/errata versions, test evidence and independent review. Completing the initial cylinder scope does not imply complete Annex 9A–9F coverage or other ASME code families.

## Outside report templates in register 0.2.0

Crack surface and stress-coordinate requirements now depend on the selected template. The catalogue marks those declaration fields `supported_by_example`; use each example's `surface` and `stress_coordinate` instead of a global supported value. Outside cases use `source_report_polynomial`, which describes the reproduced substitutions and does not assert a verified physical origin. The added `outside_coordinate_source` row always requires review and cannot be supplied as a satisfied engineering-review key. The governing-source gate also stays open.

The API checks original outside geometry/primary polynomial, explicit outside manual-coefficient binding, uniform residual stress and no secondary stress. Changed geometry is blocked even with fresh manual rows. Unsupported properties appear in preflight and cannot produce a calculation or saved run. The full contract and outstanding engineering questions are in [OUTSIDE_SURFACE_INCREMENT.md](OUTSIDE_SURFACE_INCREMENT.md).

The [full A–F inventory](COVERAGE_INVENTORY.md) records the remaining scope. Automatic coefficients do not close any source, outside-coordinate, discontinuity or engineering acceptance gate. Register 0.4.0 uses the automatic provider’s source reference when that provider is selected.
