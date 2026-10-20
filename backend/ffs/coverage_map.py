"""Coverage map: how each covered inventory item of Part 9 and Annexes 9A–9F is reproduced (0.98.3, EDR-H38).

The coverage inventory (backend/ffs/data/coverage_2021.json, built by scripts/build_coverage_inventory.py) lists every
clause, equation, table, figure and solution identifier of the source. This map declares, item by item, the **coverage
mode** — how the product reproduces the item — with the implementing files and the tests that verify it. The builder
applies these records; tests/test_coverage_map.py checks that every file and every named test exists.

Modes (docs/ANNEX_COVERAGE_PLAN.md):
  calculation   the item is computed, with tests against the printed form, hand calculations and source examples
  rule_check    a note, limit or applicability statement is checked from the inputs and refused or reported with its clause
  guidance      a general, scope, overview or data clause is stated at the point of use, with the engineer's declaration
                recorded where one is called for, and printed in the report
  data          a table is transcribed, hashed and checked, with its interpolation rule recorded
  verification  a limit or check equation is used as a test of transcribed data or of another equation
  figure        a figure is drawn by the product for the solution or workflow it describes
  reference     nomenclature, references and technical basis (nothing to compute)

Nothing here claims engineering qualification: every record keeps qualification_status 'not_qualified' and the
"remaining" text names what an independent reviewer still has to do.
"""
MODES = ('calculation', 'rule_check', 'guidance', 'data', 'verification', 'figure', 'reference')
COVERAGE = {}


def declare(kind, identifiers, mode, files, tests, remaining, status='implemented_pending_review'):
    if mode not in MODES:
        raise ValueError(mode)
    for identifier in identifiers:
        COVERAGE[f'{kind}:{identifier}'] = {'implementation_status': status, 'coverage_mode': mode, 'implementation_files': list(files),
                                            'validation_evidence': list(tests), 'remaining': remaining}


def default_mode(row):
    """Mode for rows the map does not name: by status and kind (tables as data, figures as figures, the rest as calculation)."""
    status = row['implementation_status']
    if status == 'reference_only':
        return 'reference'
    if status in ('implemented_pending_review', 'partial'):
        return {'table': 'data', 'figure': 'figure'}.get(row['kind'], 'calculation')
    return None


# ---------------------------------------------------------------------------------------------------------------------
# Annex 9E — crack opening areas (0.98.3: complete; docs/ANNEX9E_COVERAGE_0983_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_COA = ['backend/ffs/coa.py']
_REVIEW = 'Independent review of the implementation and of the Ri/t interpolation (EDR-B06–B08) remains.'
declare('clause', ['9E.1', '9E.1.1', '9E.1.2'], 'guidance', _COA,
        ['tests/test_coa.py::ConditionTests::test_scope_and_overview_are_stated_on_every_result'],
        'Scope (elastic and plastic COA for cylinders and spheres under membrane, bending and pressure, reference [1]) and the '
        'overview are stated on every result; the alternative methods of references [2]–[6] are not implemented. ' + _REVIEW)
declare('clause', ['9E.1.2.1', '9E.1.2.2'], 'guidance', _COA,
        ['tests/test_coa.py::ConditionTests::test_discontinuity_and_mean_property_declarations'],
        'Recorded as the engineer\'s declaration (remote from a structural discontinuity; mean material properties relevant to the '
        'expected condition) with the clause text; an unmet or missing declaration is reported, not refused. ' + _REVIEW)
declare('clause', ['9E.1.2.3'], 'rule_check', _COA,
        ['tests/test_coa.py::ConditionTests::test_taper_and_closure_check'],
        'The inside and outside COA give the crack taper; a non-positive elastic COA at a surface is reported as closure, '
        'and complete closure as "a LBB analysis cannot be justified". The reference [7] taper model is not implemented. ' + _REVIEW)
declare('clause', ['9E.1.2.4'], 'guidance', _COA,
        ['tests/test_coa.py::ConditionTests::test_residual_rotation_statement'],
        'Residual-stress crack-face rotation is not computed; the engineer\'s evaluation (reference [8]) is recorded as a statement '
        'on the result and the report says when none was given. ' + _REVIEW)
declare('clause', ['9E.1.2.5'], 'rule_check', _COA,
        ['tests/test_coa.py::ConditionTests::test_moment_orientation_check'],
        'The sign of the net-section moment states its orientation (positive opens the crack); a closing moment is checked for '
        'partial or complete closure at each surface. Asymmetric opening along the crack is not modelled (EDR-C21, C104). ' + _REVIEW)
declare('clause', ['9E.2.1', '9E.2.1.1', '9E.2.1.2'], 'calculation', _COA,
        ['tests/test_coa.py::CoaTests::test_pressure_coa_eq_9e_1_by_hand',
         'tests/test_coa.py::CoaTests::test_membrane_bending_eq_9e_5_superposition_and_closure',
         'tests/test_coa.py::StressDistributionTests::test_linear_form_equals_membrane_bending_form'],
        'Eqs. 9E.1, 9E.4 and 9E.5 with Tables 9E.1/9E.2 at both surfaces; σ0 and σ1 from the linear or fourth-order Annex 9B '
        'distribution (Eqs. 9B.4/9B.5). ' + _REVIEW)
declare('clause', ['9E.2.2', '9E.2.2.1', '9E.2.2.2', '9E.2.2.3'], 'calculation', _COA,
        ['tests/test_coa.py::CircumferentialTests::test_equations_by_hand',
         'tests/test_coa.py::ConditionTests::test_moment_orientation_check'],
        'Eqs. 9E.10, 9E.13, 9E.14 and 9E.19 with Tables 9E.3/9E.4 (row groups identified as H0, H1, H5 by their limits, EDR-A05); '
        'moment orientation per 9E.1.2.5. ' + _REVIEW)
declare('clause', ['9E.2.3', '9E.2.3.1', '9E.2.3.2'], 'calculation', _COA,
        ['tests/test_coa.py::SphereTests::test_polynomial_equations_and_project_lambda_limit'],
        'Eqs. 9E.22, 9E.25 and 9E.26 with the Table 9E.5/9E.6 polynomials; the λ ≤ 8 project limit (EDR-C10) remains a decision for the reviewer. ' + _REVIEW)
declare('clause', ['9E.2.4'], 'calculation', _COA,
        ['tests/test_coa.py::TableTests::test_plasticity_factor', 'tests/test_coa.py::LoadRatioTests::test_longitudinal_load_ratio_from_rctcl'],
        'Eqs. 9E.31/9E.32 for 0 ≤ Lr ≤ 1.2 with Lr entered with its basis or computed from the Part 9 through-wall reference stress '
        '(RCTCL, RCTCC1/2, RSTC) when a yield strength is given; Lr > 1.2 reports the elastic COA. ' + _REVIEW)
declare('clause', ['9E.2.7'], 'data', _COA, ['tests/test_coa.py::TableTests::test_c_to_zero_limits_match_the_printed_limit_equations'],
        'Index of Tables 9E.1–9E.6, all transcribed and checked. ' + _REVIEW)
declare('equation', ['9E.1'], 'calculation', _COA, ['tests/test_coa.py::CoaTests::test_pressure_coa_eq_9e_1_by_hand'], 'Internal-pressure COA, longitudinal crack. ' + _REVIEW)
declare('equation', ['9E.4', '9E.5'], 'calculation', _COA,
        ['tests/test_coa.py::CoaTests::test_membrane_bending_eq_9e_5_superposition_and_closure',
         'tests/test_coa.py::StressDistributionTests::test_linear_form_equals_membrane_bending_form'],
        'Linear-distribution and membrane/bending COA, longitudinal crack. ' + _REVIEW)
declare('equation', ['9E.10', '9E.13', '9E.14', '9E.19'], 'calculation', _COA,
        ['tests/test_coa.py::CircumferentialTests::test_equations_by_hand', 'tests/test_coa.py::StressDistributionTests::test_linear_form_equals_membrane_bending_form'],
        'Pressure, linear-distribution, membrane/bending and global-bending COA, circumferential crack. ' + _REVIEW)
declare('equation', ['9E.22', '9E.25', '9E.26'], 'calculation', _COA,
        ['tests/test_coa.py::SphereTests::test_polynomial_equations_and_project_lambda_limit', 'tests/test_coa.py::StressDistributionTests::test_linear_form_equals_membrane_bending_form'],
        'Pressure, linear-distribution and membrane/bending COA, meridional crack in a sphere. ' + _REVIEW)
declare('equation', ['9E.31', '9E.32'], 'calculation', _COA,
        ['tests/test_coa.py::TableTests::test_plasticity_factor', 'tests/test_coa.py::CoaTests::test_scaling_linearity_and_units'],
        'Plasticity correction γp for 0 ≤ Lr ≤ 1.2. ' + _REVIEW)
declare('equation', ['9E.2', '9E.3', '9E.6', '9E.7', '9E.8', '9E.9'], 'verification', _COA,
        ['tests/test_coa.py::TableTests::test_c_to_zero_limits_match_the_printed_limit_equations'],
        'c → 0 limits of Hp, H0 and H1, used as a check of every Table 9E.1/9E.2 row (fit scatter up to 2.5 %). ' + _REVIEW)
declare('equation', ['9E.11', '9E.12', '9E.15', '9E.16', '9E.17', '9E.18', '9E.20', '9E.21'], 'verification', _COA,
        ['tests/test_coa.py::CircumferentialTests::test_row_groups_are_h0_h1_h5_by_their_limits'],
        'c → 0 limits of H0, H1 and H5, used to identify the Table 9E.3/9E.4 row groups and check every row (EDR-A05). ' + _REVIEW)
declare('equation', ['9E.23', '9E.24', '9E.27', '9E.28', '9E.29', '9E.30'], 'verification', _COA,
        ['tests/test_coa.py::SphereTests::test_limits_and_confirmed_cells'],
        'c → 0 limits of Hp, H0 and H1, used as a check of every Table 9E.5/9E.6 row. ' + _REVIEW)


# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.1–9B.2 and 9C.1–9C.2 — stress analysis and surface correction (0.98.4; docs/STRESS_ANALYSIS_0984_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_SA = ['backend/ffs/stress_analysis.py']
_SA_REVIEW = 'Independent review of the implementation remains.'
_T_GUIDE = ['tests/test_stress_analysis.py::TableAndApiTests::test_guidance_covers_the_general_clauses']
declare('clause', ['9B.1', '9B.1.1', '9B.1.2', '9B.1.3', '9B.1.4', '9B.1.5'], 'guidance', _SA + ['backend/ffs/solution_guide.py'], _T_GUIDE,
        'Stated in the solution guide with the candidates (identifier scheme, Table 9B.1 summary, shell approximation only without a listed shell solution, '
        'alternate sources) and on every stress-analysis result. ' + _SA_REVIEW)
declare('clause', ['9C.1', '9C.1.1', '9C.1.2', '9C.1.3', '9C.1.4', '9C.1.5', '9C.1.6'], 'guidance', _SA + ['backend/ffs/solution_guide.py'], _T_GUIDE,
        'Stated in the solution guide and on every stress-analysis result; VIII-2 Part 5 remains an external dependency of the inventory. ' + _SA_REVIEW)
declare('clause', ['9B.2', '9B.2.1', '9B.2.1.1', '9B.2.1.2', '9B.2.1.3', '9B.2.2.1', '9B.2.2.2', '9B.2.2.5',
                   '9C.2', '9C.2.1', '9C.2.1.1', '9C.2.1.2', '9C.2.1.3', '9C.2.2.1', '9C.2.2.2', '9C.2.2.5'], 'guidance', _SA, _T_GUIDE,
        'Stress-analysis requirements stated on every stress-analysis result; multiple operating conditions are the product\'s load cases (0.87.0). ' + _SA_REVIEW)
declare('clause', ['9B.2.2', '9B.2.2.3', '9C.2.2', '9C.2.2.3'], 'calculation', _SA + ['backend/ffs/primary_profile.py', 'backend/ffs/engine.py'],
        ['tests/test_stress_analysis.py::DistributionTests::test_eqs_9b_1_and_9b_2_integrate_a_linear_profile_exactly',
         'tests/test_stress_analysis.py::DistributionTests::test_eqs_9b_4_and_9b_5_equal_the_analytical_integrals_of_eq_9b_3',
         'tests/test_stress_analysis.py::DistributionTests::test_profile_block_points_fit_and_polynomial'],
        'Membrane and bending from entered points (Eqs. 9B.1/9B.2, piecewise-linear σ(x), EDR-C108), the fourth-order fit (Eq. 9B.3, EDR-E12) and its '
        'equivalents (Eqs. 9B.4/9B.5 = 9C.4/9C.5), also used by the assessment engine and the infinite-crack and COA tools. ' + _SA_REVIEW)
declare('clause', ['9B.2.2.4', '9C.2.2.4'], 'calculation', _SA, ['tests/test_stress_analysis.py::DistributionTests::test_eq_9b_6_and_eq_9b_7'],
        'Eq. 9B.6 (= 9C.6) evaluated at an entered position; the circumferential solutions take the net-section terms through their own inputs. ' + _SA_REVIEW)
declare('clause', ['9B.2.3', '9B.2.3.1', '9B.2.3.2', '9C.2.3', '9C.2.3.1'], 'guidance', _SA, _T_GUIDE,
        'Surface correction definitions stated; the factors themselves are 9C.2.3.2/9C.2.3.3. ' + _SA_REVIEW)
declare('clause', ['9C.2.3.2'], 'calculation', _SA + ['backend/ffs/through_wall.py', 'backend/ffs/sphere.py'],
        ['tests/test_stress_analysis.py::SurfaceCorrectionTests::test_through_wall_factors_against_the_printed_forms',
         'tests/test_stress_analysis.py::SurfaceCorrectionTests::test_shell_block_matches_the_engine_and_sphere_inline_forms'],
        'λ (9C.7); longitudinal Mt by Eqs. 9C.8–9C.11, circumferential by 9C.14, sphere by 9C.15/9C.16; the general G0/Gp form (9C.12/9C.13) from the '
        'through-wall tables where transcribed (Gp is not tabulated for the circumferential family). ' + _SA_REVIEW)
declare('clause', ['9C.2.3.3'], 'calculation', _SA + ['backend/ffs/engine.py', 'backend/ffs/sphere.py'],
        ['tests/test_stress_analysis.py::SurfaceCorrectionTests::test_surface_crack_factors',
         'tests/test_stress_analysis.py::SurfaceCorrectionTests::test_shell_block_matches_the_engine_and_sphere_inline_forms'],
        'Ms^L (9C.17 with C), Ms^NS (9C.18 with λa 9C.19; 9C.20 elliptical; 9C.21 areas) and the 9C.22/9C.23 choice; the assessment engine and sphere '
        'solutions use the net-section form. ' + _SA_REVIEW)
declare('clause', ['9C.2.4', '9C.2.4.1'], 'calculation', _SA + ['backend/ffs/fad.py'], ['tests/test_stress_analysis.py::CollapseTests::test_load_ratio_equations'],
        'Lr from the reference stress or from loads (Eqs. 9C.24–9C.26); every solution tool and the assessment compute Lr this way. ' + _SA_REVIEW)
declare('clause', ['9C.2.4.2'], 'guidance', _SA, _T_GUIDE, 'Yield-load and limit-load (flow stress, Annex 2E) conversion stated with the load-ratio block. ' + _SA_REVIEW)
declare('clause', ['9C.2.5', '9C.2.5.1'], 'rule_check', _SA, ['tests/test_stress_analysis.py::CollapseTests::test_figure_9c_1_zones'],
        'The Figure 9C.1 failure region of an assessment point and the plasticity enhancement 1 − Kr; zone boundaries read from the figure (EDR-C106). ' + _SA_REVIEW)
declare('clause', ['9C.2.5.2'], 'rule_check', _SA + ['backend/ffs/fad.py'], ['tests/test_stress_analysis.py::CollapseTests::test_collapse_type_and_structural_cutoff'],
        'Collapse type of every reference-stress solution in the product (EDR-C107); the redundant-structure cut-off extension is the Figure 9.19 note 3 option of '
        '0.89.0 (fad.assessment_cutoff); recategorization is Part 9. ' + _SA_REVIEW)
declare('clause', ['9C.2.5.3', '9C.2.5.4'], 'guidance', _SA, _T_GUIDE + ['tests/test_stress_analysis.py::CollapseTests::test_collapse_type_and_structural_cutoff'],
        'Single-flaw basis and gross-collapse assessment stated; the 9C.2.5.4(b) structural cut-off is computed from entered collapse loads. ' + _SA_REVIEW)
declare('equation', ['9B.1', '9B.2', '9C.1', '9C.2'], 'calculation', _SA,
        ['tests/test_stress_analysis.py::DistributionTests::test_eqs_9b_1_and_9b_2_integrate_a_linear_profile_exactly'],
        'Statically equivalent membrane and bending of a general distribution (piecewise-linear integration, EDR-C108). ' + _SA_REVIEW)
declare('equation', ['9B.3', '9B.4', '9B.5', '9C.3', '9C.4', '9C.5'], 'calculation', _SA + ['backend/ffs/primary_profile.py'],
        ['tests/test_stress_analysis.py::DistributionTests::test_eqs_9b_4_and_9b_5_equal_the_analytical_integrals_of_eq_9b_3'],
        'Fourth-order polynomial and its equivalent membrane and bending stresses. ' + _SA_REVIEW)
declare('equation', ['9B.6', '9C.6', '9B.7'], 'calculation', _SA, ['tests/test_stress_analysis.py::DistributionTests::test_eq_9b_6_and_eq_9b_7'],
        'Net-section bending terms and misalignment bending (Rb from Part 8). ' + _SA_REVIEW)
declare('equation', ['9C.7', '9C.8', '9C.9', '9C.10', '9C.11', '9C.14', '9C.15', '9C.16', '9C.19'], 'calculation', _SA,
        ['tests/test_stress_analysis.py::SurfaceCorrectionTests::test_through_wall_factors_against_the_printed_forms'],
        'Shell parameters and through-wall surface correction fits. ' + _SA_REVIEW)
declare('equation', ['9C.12', '9C.13'], 'calculation', _SA + ['backend/ffs/through_wall.py', 'backend/ffs/sphere.py'],
        ['tests/test_stress_analysis.py::SurfaceCorrectionTests::test_shell_block_matches_the_engine_and_sphere_inline_forms'],
        'Mt = G0 / Gp from the transcribed through-wall tables (Gp not tabulated for the circumferential family). ' + _SA_REVIEW)
declare('equation', ['9C.17', '9C.18', '9C.20', '9C.21', '9C.22', '9C.23'], 'calculation', _SA,
        ['tests/test_stress_analysis.py::SurfaceCorrectionTests::test_surface_crack_factors'],
        'Surface-crack correction factors and the local/net-section choice. ' + _SA_REVIEW)
declare('equation', ['9C.24', '9C.25', '9C.26'], 'calculation', _SA, ['tests/test_stress_analysis.py::CollapseTests::test_load_ratio_equations'],
        'Load ratio and reference stress from loads. ' + _SA_REVIEW)
declare('table', ['9B.1'], 'data', ['backend/ffs/data/table_9b_1_2021.json', 'backend/ffs/stress_analysis.py'],
        ['tests/test_stress_analysis.py::TableAndApiTests::test_table_9b_1_matches_the_inventory_pairs_and_clauses'],
        'Transcribed (55 rows, text layer of PDF 578–581), hashed and cross-checked with the inventory\'s solution codes, pairs and clauses; the printed '
        'RPSCL for both 9C.3.2 and 9C.3.3 is read as RPSCL1/RPSCL2. Independent review remains.')
declare('figure', ['9C.1'], 'figure', _SA, ['tests/test_stress_analysis.py::CollapseTests::test_figure_9c_1_zones'],
        'Failure regions on the FAD: the zone of an assessment point is reported from boundaries read from the figure (EDR-C106); the FAD charts of the '
        'tools draw the curve and the cut-off. Independent review of the reading remains.')
