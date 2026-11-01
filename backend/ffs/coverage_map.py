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


# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.3 and 9C.3 — plates (0.98.5; docs/PLATES_0985_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_PL = ['backend/ffs/plate.py', 'backend/ffs/plate_engine.py']
_EM = ['backend/ffs/embedded.py', 'backend/ffs/embedded_engine.py']
_WF = ['backend/ffs/weight_function.py']
_PL_REVIEW = 'Independent review of the implementation remains.'
_T_LIMITS = ['tests/test_plate_coverage.py::KPSCE1Tests::test_limits_recorded_for_every_plate_solution']
declare('clause', ['9B.3', '9C.3'], 'guidance', _PL + _EM + _WF, _T_LIMITS,
        'The plate families: four surface and three embedded stress intensity solutions with their reference stresses, as a tool, in saved assessments and in the solution guide. ' + _PL_REVIEW)
declare('clause', ['9B.3.1', '9B.3.1.1'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_kptc_griffith_limit_width_factor_and_rptc'],
        'KPTC, Eqs. 9B.8–9B.11 (closed-form Mb, fw for a finite width). ' + _PL_REVIEW)
declare('clause', ['9B.3.1.2'], 'rule_check', _PL, _T_LIMITS, 'c/W < 1 refused; the strength-of-materials stress basis stated with the limits. ' + _PL_REVIEW)
declare('clause', ['9B.3.2', '9B.3.2.1'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_table_9b_2_equation_form_and_edge_crack_limit'],
        'KPSCL1, Eq. 9B.12 with the Table 9B.2 equation form (Eq. 9B.13). ' + _PL_REVIEW)
declare('clause', ['9B.3.2.2'], 'rule_check', _PL, _T_LIMITS, 'a/t ≤ 0.8 refused beyond; the no-end-restraint condition stated with the limits. ' + _PL_REVIEW)
declare('clause', ['9B.3.3', '9B.3.3.1', '9B.3.3.2'], 'calculation', _WF, ['tests/test_arbitrary_route.py::ArbitraryRouteTests::test_every_family_reproduces_the_weight_function_calculator', 'tests/test_weight_function.py::WeightFunctionIdentityTest::test_uniform_and_linear_identities_every_family'],
        'KPSCL2 by the 9B.14.3 weight function with G0/G1 from 9B.3.2.2(c); limits as 9B.3.2.2. ' + _PL_REVIEW)
declare('clause', ['9B.3.4', '9B.3.4.1'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_newman_raju_against_table_9b12_flat_plate', 'tests/test_plate_options.py::PlateOptionTests::test_assessment_options_reproduce_the_plate_tool'],
        'KPSCE1, Eqs. 9B.14–9B.40 (Newman–Raju Mm, Mb at the deepest and surface points). ' + _PL_REVIEW)
declare('clause', ['9B.3.4.2'], 'rule_check', _PL, _T_LIMITS + ['tests/test_plate_coverage.py::KPSCE1Tests::test_eqs_9b_41_and_9b_42_width_factor',
                                                           'tests/test_plate_coverage.py::KPSCE1Tests::test_shell_modification_9b_3_4_2_d'],
        'Limits (b)(1)–(5) evaluated and listed (the product evaluates a/t ≤ 0.8, EDR-C43); (c) stated; (d) shell modification with Ms, fw = 1 and crack-face '
        'pressure in σm as an option (EDR-C111); (e) the Eq. 9B.41/9B.42 finite-width factor as an option (EDR-C110); (f) stated. ' + _PL_REVIEW)
declare('clause', ['9B.3.5', '9B.3.5.1'], 'calculation', _PL, ['tests/test_plate_coverage.py::Table9B3Tests::test_kpsce2_routes_and_eqs_9b_46_9b_47', 'tests/test_plate_options.py::PlateOptionTests::test_assessment_options_reproduce_the_plate_tool'],
        'KPSCE2, Eq. 9B.43 with G0–G4 from the Table 9B.3 fits (Eqs. 9B.44/9B.45) or, by note (h), Table 9B.12 at t/Ri = 0 (EDR-C109). ' + _PL_REVIEW)
declare('clause', ['9B.3.5.2'], 'rule_check', _PL, _T_LIMITS + ['tests/test_plate_coverage.py::Table9B3Tests::test_kpsce2_routes_and_eqs_9b_46_9b_47'],
        'Table 9B.3 route (c), Eqs. 9B.46/9B.47 below a/c = 0.2 (d), the limits (f) listed, Ms per (g) through the shell option, note (h) route kept. ' + _PL_REVIEW)
declare('clause', ['9B.3.6', '9B.3.6.1'], 'calculation', _WF, ['tests/test_arbitrary_route.py::ArbitraryRouteTests::test_every_family_reproduces_the_weight_function_calculator', 'tests/test_plate_coverage.py::ClosedFormWeightFunctionTests::test_eqs_9b_49_to_9b_70_by_hand',
                                                               'tests/test_plate_coverage.py::ClosedFormWeightFunctionTests::test_closed_form_route_in_the_calculator'],
        'KPSCE3, Eq. 9B.48 with the printed weight function (Eqs. 9B.49–9B.70) or the 9B.14.3 route with Table 9B.12 (EDR-C112). ' + _PL_REVIEW)
declare('clause', ['9B.3.6.2'], 'rule_check', _WF, ['tests/test_plate_coverage.py::ClosedFormWeightFunctionTests::test_closed_form_route_in_the_calculator'],
        'a/t ≤ 0.8 and 0.1 < a/c ≤ 1.0 refused beyond for the closed form; c/W < 1 by the width factor. ' + _PL_REVIEW)
declare('clause', ['9B.3.7', '9B.3.7.1'], 'calculation', _EM, ['tests/test_embedded.py::EmbeddedTablesTest::test_transcription_and_symmetry'],
        'KPECL, Eq. 9B.71 with Table 9B.4 at points A and B. ' + _PL_REVIEW)
declare('clause', ['9B.3.7.2', '9B.3.8.2', '9B.3.9.2'], 'rule_check', _EM, ['tests/test_plate_coverage.py::EmbeddedCoverageTests::test_limits_and_reversed_field'],
        'Limits refused beyond and listed with every result; the d1/t > 0.5 reversal (Figure 9B.4) and the datum; shells at Ri/t ≥ 5 with fw = 1. ' + _PL_REVIEW)
declare('clause', ['9B.3.8', '9B.3.8.1'], 'calculation', _EM, ['tests/test_embedded.py::EmbeddedSolutionTest::test_kpece1_against_kpece2_and_the_bending_sign'],
        'KPECE1, Eqs. 9B.72–9B.89 at A, B and C (the Eq. 9B.86 sign per EDR-A19). ' + _PL_REVIEW)
declare('clause', ['9B.3.9', '9B.3.9.1'], 'calculation', _EM, ['tests/test_embedded.py::EmbeddedSolutionTest::test_kpece1_against_kpece2_and_the_bending_sign'],
        'KPECE2, Eqs. 9B.90–9B.96 with Table 9B.5. ' + _PL_REVIEW)
declare('clause', ['9C.3.1', '9C.3.1.1', '9C.3.1.2'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_kptc_griffith_limit_width_factor_and_rptc'],
        'RPTC, Eqs. 9C.27/9C.28. ' + _PL_REVIEW)
declare('clause', ['9C.3.2', '9C.3.2.1', '9C.3.2.2', '9C.3.3', '9C.3.3.1', '9C.3.3.2'], 'calculation', _PL + _WF,
        ['tests/test_plate.py::PlateTest::test_table_9b_2_equation_form_and_edge_crack_limit', 'tests/test_weight_function.py::WeightFunctionIdentityTest::test_pm_pb_exact'],
        'RPSCL1/RPSCL2, Eq. 9C.31 with α = a/t (Eq. 9C.29); Pm, Pb per 9C.2.2 (the weight-function route integrates the entered stress). ' + _PL_REVIEW)
declare('clause', ['9C.3.4', '9C.3.4.1', '9C.3.5', '9C.3.5.1', '9C.3.5.2', '9C.3.6', '9C.3.6.1', '9C.3.6.2'], 'calculation', _PL + _WF,
        ['tests/test_plate.py::PlateTest::test_rpsce_restraint_options_and_alpha'],
        'RPSCE1/2/3, Eqs. 9C.30–9C.34 with the bending-restraint, pin-jointed and normal-restraint options. ' + _PL_REVIEW)
declare('clause', ['9C.3.4.2'], 'rule_check', _PL, _T_LIMITS,
        'Notes (c)–(e): g = 1 for normal restraint, g at a/2c = 0.5 when a > c, the restraint guidance evaluated (a < t/2) and listed with every result. ' + _PL_REVIEW)
declare('clause', ['9C.3.7', '9C.3.7.1', '9C.3.7.2', '9C.3.8', '9C.3.8.1', '9C.3.8.2', '9C.3.9', '9C.3.9.1', '9C.3.9.2'], 'calculation', _EM,
        ['tests/test_embedded.py::EmbeddedSolutionTest::test_reference_stress_9c35'],
        'RPECL/RPECE1/RPECE2, Eq. 9C.35 with Eqs. 9C.36/9C.37 or 9C.38–9C.40 (nearer-surface ligament, EDR-C50). ' + _PL_REVIEW)
declare('equation', ['9B.8', '9B.9', '9B.10', '9B.11'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_kptc_griffith_limit_width_factor_and_rptc'], 'KPTC. ' + _PL_REVIEW)
declare('equation', ['9B.12', '9B.13'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_table_9b_2_equation_form_and_edge_crack_limit'], 'KPSCL1 and the Table 9B.2 equation form. ' + _PL_REVIEW)
declare('equation', [f'9B.{n}' for n in range(14, 41)], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_newman_raju_against_table_9b12_flat_plate'],
        'KPSCE1 Newman–Raju factors (Q, Mm, Mb, fw, H). ' + _PL_REVIEW)
declare('equation', ['9B.41', '9B.42'], 'calculation', _PL, ['tests/test_plate_coverage.py::KPSCE1Tests::test_eqs_9b_41_and_9b_42_width_factor'],
        'Finite-width factor for the membrane term (option, EDR-C110). ' + _PL_REVIEW)
declare('equation', ['9B.43'], 'calculation', _PL, ['tests/test_plate_coverage.py::Table9B3Tests::test_kpsce2_routes_and_eqs_9b_46_9b_47'], 'KPSCE2. ' + _PL_REVIEW)
declare('equation', ['9B.44', '9B.45'], 'calculation', _PL, ['tests/test_plate_coverage.py::Table9B3Tests::test_eq_9b_44_and_9b_45_by_hand',
                                                             'tests/test_plate_coverage.py::Table9B3Tests::test_table_9b_3_agrees_with_table_9b_12_at_t_over_ri_zero'],
        'Table 9B.3 fits at φ = 0° and 90°, cross-checked with Table 9B.12 at t/Ri = 0 (EDR-C109). ' + _PL_REVIEW)
declare('equation', ['9B.46', '9B.47'], 'calculation', _PL, ['tests/test_plate_coverage.py::Table9B3Tests::test_kpsce2_routes_and_eqs_9b_46_9b_47'],
        'G0/G1 from the KPSCE1 factors for a/c < 0.2. ' + _PL_REVIEW)
declare('equation', ['9B.48'], 'calculation', _WF, ['tests/test_weight_function.py::WeightFunctionIdentityTest::test_uniform_and_linear_identities_every_family'], 'KPSCE3 integral with fw. ' + _PL_REVIEW)
declare('equation', [f'9B.{n}' for n in range(49, 71)], 'calculation', _WF, ['tests/test_plate_coverage.py::ClosedFormWeightFunctionTests::test_eqs_9b_49_to_9b_70_by_hand'],
        'The 9B.3.6 closed-form weight function (M1–M3 from Y0/Y1, N1–N3 from F0/F1). ' + _PL_REVIEW)
declare('equation', ['9B.71'], 'calculation', _EM, ['tests/test_embedded.py::EmbeddedTablesTest::test_transcription_and_symmetry'], 'KPECL. ' + _PL_REVIEW)
declare('equation', [f'9B.{n}' for n in range(72, 90)], 'calculation', _EM, ['tests/test_embedded.py::EmbeddedSolutionTest::test_kpece1_against_kpece2_and_the_bending_sign'],
        'KPECE1 (σme, σbe, Mm, Mb at φ; the Eq. 9B.86 sign per EDR-A19). ' + _PL_REVIEW)
declare('equation', [f'9B.{n}' for n in range(90, 97)], 'calculation', _EM, ['tests/test_embedded.py::EmbeddedSolutionTest::test_kpece1_against_kpece2_and_the_bending_sign'],
        'KPECE2 with the Table 9B.5 coefficients. ' + _PL_REVIEW)
declare('equation', ['9C.27', '9C.28'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_kptc_griffith_limit_width_factor_and_rptc'], 'RPTC. ' + _PL_REVIEW)
declare('equation', ['9C.29', '9C.31'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_table_9b_2_equation_form_and_edge_crack_limit',
                                                             'tests/test_plate.py::PlateTest::test_rpsce_restraint_options_and_alpha'], 'RPSCL1 and the pin-jointed RPSCE form. ' + _PL_REVIEW)
declare('equation', ['9C.30', '9C.32', '9C.33', '9C.34'], 'calculation', _PL, ['tests/test_plate.py::PlateTest::test_rpsce_restraint_options_and_alpha'],
        'RPSCE1 with bending restraint, g and α. ' + _PL_REVIEW)
declare('equation', ['9C.35', '9C.36', '9C.37', '9C.38', '9C.39', '9C.40'], 'calculation', _EM, ['tests/test_embedded.py::EmbeddedSolutionTest::test_reference_stress_9c35'],
        'RPECL/RPECE1 reference stress with d and α. ' + _PL_REVIEW)
declare('table', ['9B.3'], 'data', _PL, ['tests/test_plate_coverage.py::Table9B3Tests::test_eq_9b_44_and_9b_45_by_hand',
                                         'tests/test_plate_coverage.py::Table9B3Tests::test_table_9b_3_agrees_with_table_9b_12_at_t_over_ri_zero'],
        'Transcribed (110 constants, text layer and render) and cross-checked with Table 9B.12 at t/Ri = 0 (EDR-C109). Independent review remains.')
declare('figure', ['9B.1', '9B.2'], 'figure', ['backend/figures.py'], ['tests/test_plate.py::PlateTest::test_api_figures_and_fad'],
        'Drawn for the plate tool and saved assessments (9B.1 through-wall; 9B.2(a) finite and 9B.2(b) infinite surface cracks). Independent review remains.')
declare('figure', ['9B.3', '9B.4', '9B.5', '9B.6'], 'figure', ['backend/figures.py'], ['tests/test_plate_coverage.py::EmbeddedCoverageTests::test_api_figures_9b_4_9b_5_9b_6'],
        'Drawn for the embedded tool: 9B.3(a)/(b) geometry; 9B.4 when the field is reversed (d1/t > 0.5); the 9B.5 stress definition and 9B.6 sign convention as an inset for KPECE1. '
        'Independent review remains.')


# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.4 and 9C.4 — plates with holes (0.98.6; docs/HOLES_0986_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_PH = ['backend/ffs/hole.py']
_PH_REVIEW = 'Independent review of the implementation remains.'
declare('clause', ['9B.4', '9C.4'], 'guidance', _PH, ['tests/test_hole_coverage.py::HoleLimitsTests::test_api_lists_limits'],
        'The four hole solutions (two through-wall, a bore surface crack and a corner crack) with their reference stresses as a tool. ' + _PH_REVIEW)
declare('clause', ['9B.4.1', '9B.4.1.1', '9B.4.2', '9B.4.2.1'], 'calculation', _PH, ['tests/test_hole_route.py::HoleRouteTests::test_the_route_reproduces_the_hole_calculator', 'tests/test_hole.py::ThroughWallTest::test_bowie_limits_and_k_by_hand'],
        'KPHTC1/KPHTC2, Eqs. 9B.97–9B.108 (Bowie-type F1, F2 with the biaxiality ratio B; the 0.4·rational bending factor). ' + _PH_REVIEW)
declare('clause', ['9B.4.1.2', '9B.4.2.2'], 'rule_check', _PH, ['tests/test_hole_coverage.py::HoleLimitsTests::test_through_wall_limits', 'tests/test_hole.py::ThroughWallTest::test_tc_refusals'],
        'ζ ≥ 0 evaluated; "Rh ≪ plate width" recorded as the infinite-plate basis (W refused); B per Figures 9B.7(b)/9B.8(b); the stress basis stated. ' + _PH_REVIEW)
declare('clause', ['9B.4.3', '9B.4.3.1'], 'calculation', _PH, ['tests/test_hole_route.py::HoleRouteTests::test_the_route_reproduces_the_hole_calculator', 'tests/test_hole.py::SurfaceCrackTest::test_sc1_by_hand_and_bore_concentration'],
        'KPHSC1, Eqs. 9B.109–9B.119 (membrane; bore concentration g2 and fw per Eq. 9B.117). ' + _PH_REVIEW)
declare('clause', ['9B.4.3.2', '9B.4.4.2'], 'rule_check', _PH, ['tests/test_hole_coverage.py::HoleLimitsTests::test_surface_and_corner_limits', 'tests/test_hole.py::SurfaceCrackTest::test_sc_refusals',
                                                          'tests/test_hole.py::SurfaceCrackTest::test_one_crack_finite_width_n_convention'],
        'Limits refused beyond and listed with every result (a/t, a/c, Rh/t, (Rh + c)/W, φ); the one-crack estimate (Eq. 9B.120, EDR-C75) and the stress basis. ' + _PH_REVIEW)
declare('clause', ['9B.4.4', '9B.4.4.1'], 'calculation', _PH, ['tests/test_hole_route.py::HoleRouteTests::test_the_route_reproduces_the_hole_calculator', 'tests/test_hole.py::SurfaceCrackTest::test_sc2_newman_raju_pedigree_and_h'],
        'KPHSC2, Eqs. 9B.121–9B.156 (membrane and bending, Mb = Mm(μ)·H). ' + _PH_REVIEW)
declare('clause', ['9C.4.1', '9C.4.1.1', '9C.4.1.2', '9C.4.2', '9C.4.2.1', '9C.4.2.2', '9C.4.4', '9C.4.4.1', '9C.4.4.2'], 'calculation', _PH,
        ['tests/test_hole.py::ThroughWallTest::test_bowie_limits_and_k_by_hand', 'tests/test_hole.py::SurfaceCrackTest::test_sc2_reference_section_boundary'],
        'RPHTC1/RPHTC2/RPHSC2 by Eq. 9C.27 with α from Eqs. 9C.41, 9C.42 and 9C.46 (a fully cracked section refused, EDR-C81). ' + _PH_REVIEW)
declare('clause', ['9C.4.3', '9C.4.3.1', '9C.4.3.2'], 'calculation', _PH, ['tests/test_hole.py::SurfaceCrackTest::test_sc1_by_hand_and_bore_concentration'],
        'RPHSC1, Eqs. 9C.43–9C.45 (membrane, c < t). ' + _PH_REVIEW)
declare('equation', [f'9B.{n}' for n in range(97, 109)], 'calculation', _PH, ['tests/test_hole.py::ThroughWallTest::test_bowie_limits_and_k_by_hand'], 'KPHTC1/KPHTC2. ' + _PH_REVIEW)
declare('equation', [f'9B.{n}' for n in range(109, 120)], 'calculation', _PH, ['tests/test_hole.py::SurfaceCrackTest::test_sc1_by_hand_and_bore_concentration'], 'KPHSC1. ' + _PH_REVIEW)
declare('equation', ['9B.120'], 'calculation', _PH, ['tests/test_hole.py::SurfaceCrackTest::test_one_crack_finite_width_n_convention'], 'One-crack estimate (EDR-C75). ' + _PH_REVIEW)
declare('equation', [f'9B.{n}' for n in range(121, 157)], 'calculation', _PH, ['tests/test_hole.py::SurfaceCrackTest::test_sc2_newman_raju_pedigree_and_h'], 'KPHSC2. ' + _PH_REVIEW)
declare('equation', ['9C.41', '9C.42', '9C.46'], 'calculation', _PH, ['tests/test_hole.py::ThroughWallTest::test_bowie_limits_and_k_by_hand', 'tests/test_hole.py::SurfaceCrackTest::test_sc2_reference_section_boundary'],
        'α of the hole reference sections for Eq. 9C.27. ' + _PH_REVIEW)
declare('equation', ['9C.43', '9C.44', '9C.45'], 'calculation', _PH, ['tests/test_hole.py::SurfaceCrackTest::test_sc1_by_hand_and_bore_concentration'], 'RPHSC1. ' + _PH_REVIEW)
declare('figure', ['9B.7', '9B.8', '9B.9', '9B.10'], 'figure', ['backend/figures.py'], ['tests/test_hole.py::HoleApiTest::test_api_and_figures'],
        'Drawn for the hole tool (single and double edge through-wall cracks, bore surface crack, corner crack). Independent review remains.')


# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.5.1–9B.5.6 and 9C.5.1–9C.5.6 — cylinders I: through-wall and infinite-length (0.98.7; docs/CYLINDERS1_0987_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_TW = ['backend/ffs/through_wall.py', 'backend/ffs/through_wall_engine.py']
_INF = ['backend/ffs/infinite_crack.py', 'backend/ffs/engine.py']
_CY_REVIEW = 'Independent review of the implementation remains.'
_T_TW_LIMITS = ['tests/test_cylinders1_coverage.py::ThroughWallLimitsTests::test_longitudinal_limits_and_forms',
                'tests/test_cylinders1_coverage.py::ThroughWallLimitsTests::test_circumferential_limits_and_eq_9b_163']
declare('clause', ['9B.5', '9C.5'], 'guidance', _TW + _INF + ['backend/ffs/engine.py', 'backend/ffs/circumferential.py', 'backend/ffs/embedded.py', 'backend/ffs/weight_function.py'],
        ['tests/test_cylinders1_coverage.py::InfiniteCrackLimitsTests::test_api_versions_and_figures'],
        'The cylinder families: through-wall, infinite-length, 360°, semi-elliptical and embedded solutions as tools and in saved assessments. ' + _CY_REVIEW)
declare('clause', ['9B.5.1', '9B.5.1.1'], 'calculation', _TW, ['tests/test_through_wall.py::CalculatorTests::test_pressure_k_and_reference_stress_by_hand',
                                                           'tests/test_through_wall.py::CalculatorTests::test_membrane_bending_eq_9b157_and_sign',
                                                           'tests/test_cylinders1_coverage.py::ThroughWallLimitsTests::test_eq_9b_158_linear_form_equals_eq_9b_157'],
        'KCTCL: Eqs. 9B.157 (membrane/bending), 9B.158 (linear form, entered as σ0, σ1; EDR-C103) and 9B.159 (pressure) with Tables 9B.6/9B.7. ' + _CY_REVIEW)
declare('clause', ['9B.5.1.2'], 'rule_check', _TW, _T_TW_LIMITS + ['tests/test_through_wall.py::TableTests::test_interpolation_and_limits'],
        'Eqs. 9B.160/9B.161 with the Table 9B.6/9B.7 constants (seven constants as printed, EDR-C29); the λ project limit refused beyond and listed. ' + _CY_REVIEW)
declare('clause', ['9B.5.2', '9B.5.2.1', '9B.5.3', '9B.5.3.1'], 'calculation', _TW, ['tests/test_circ_through_wall.py::CircThroughWallTests::test_the_route_reproduces_the_through_wall_calculator', 'tests/test_through_wall.py::CircumferentialTests::test_pressure_axial_force_and_moment_k_by_hand',
                                                                                 'tests/test_cylinders1_coverage.py::ThroughWallLimitsTests::test_circumferential_limits_and_eq_9b_163'],
        'KCTCC1/KCTCC2: Eqs. 9B.162 (membrane/bending), 9B.163 (linear form), 9B.164 (pressure), 9B.169/9B.170 (with net-section bending) and Tables 9B.8/9B.9. ' + _CY_REVIEW)
declare('clause', ['9B.5.2.2', '9B.5.3.2'], 'rule_check', _TW, _T_TW_LIMITS + ['tests/test_through_wall.py::CircumferentialTests::test_dataset_rows_limits_and_notes'],
        'Eqs. 9B.165–9B.168 and 9B.171–9B.175 (σm with the end-cap and axial-force terms, σb = 0, σgb); the per-row λ project limits and θ < π refused beyond and listed. ' + _CY_REVIEW)
declare('clause', ['9B.5.4', '9B.5.4.1', '9B.5.5', '9B.5.5.1'], 'calculation', _INF, ['tests/test_outside_family.py::OutsideFamilyAgreementTests::test_infinite_length_families_equal_the_infinite_crack_tool_outside_column', 'tests/test_infinite_crack.py::CalculatorTests::test_inside_k_reference_stress_and_fad_by_hand',
                                                                                  'tests/test_infinite_crack.py::CalculatorTests::test_outside_surface_and_negative_bending',
                                                                                  'tests/test_infinite_crack.py::CalculatorTests::test_polynomial_mode_eq_9b178_and_9c4_9c5_by_hand'],
        'KCSCLL1/KCSCLL2: Eqs. 9B.176/9B.177 (pressure, inside and outside) and 9B.178 (polynomial) with Table 9B.10. ' + _CY_REVIEW)
declare('clause', ['9B.5.4.2', '9B.5.5.2'], 'rule_check', _INF, ['tests/test_cylinders1_coverage.py::InfiniteCrackLimitsTests::test_limits_for_pressure_and_polynomial',
                                                             'tests/test_infinite_crack.py::CalculatorTests::test_thin_wall_shallow_limit'],
        'a/t ≤ 0.8 and the Table 9B.10 t/Ri range refused beyond and listed; the polynomial coefficients per 9B.2.2.3 are supplied. ' + _CY_REVIEW)
declare('clause', ['9B.5.6', '9B.5.6.1', '9B.5.6.2'], 'calculation', ['backend/ffs/weight_function.py'],
        ['tests/test_arbitrary_route.py::ArbitraryRouteTests::test_every_family_reproduces_the_weight_function_calculator', 'tests/test_weight_function.py::WeightFunctionIdentityTest::test_uniform_and_linear_identities_every_family'],
        'KCSCLL3 by the 9B.14.5 weight function with G0/G1 from Table 9B.10 (inside surface); limits as 9B.5.4.2. ' + _CY_REVIEW)
declare('clause', ['9C.5.1', '9C.5.1.1'], 'calculation', _TW, ['tests/test_through_wall.py::CalculatorTests::test_pressure_k_and_reference_stress_by_hand'],
        'RCTCL, Eq. 9C.47 with Mt (Eq. 9C.8). ' + _CY_REVIEW)
declare('clause', ['9C.5.1.2'], 'rule_check', _TW, _T_TW_LIMITS, 'Pm = pRi/t and Pb = p/2 (Eqs. 9C.48/9C.49; the −p/2 external reading of 9C.50 noted) and Mt per 9C.2.3, listed. ' + _CY_REVIEW)
declare('clause', ['9C.5.2', '9C.5.2.1', '9C.5.3', '9C.5.3.1'], 'calculation', _TW, ['tests/test_through_wall.py::CircumferentialTests::test_reference_stress_9c51_and_9c61_by_hand', 'tests/test_circ_through_wall.py::CircThroughWallTests::test_the_route_reproduces_the_through_wall_calculator'],
        'RCTCC1/RCTCC2, Eqs. 9C.51–9C.56 and 9C.61–9C.63. ' + _CY_REVIEW)
declare('clause', ['9C.5.2.2', '9C.5.3.2'], 'rule_check', _TW, _T_TW_LIMITS + ['tests/test_through_wall.py::CircumferentialTests::test_u_factor_and_z_limit'],
        'Pm = U·Pm,eq (Eqs. 9C.57–9C.60, U at a/t = 1 per EDR-C30) and the zero-moment rule of 9C.5.3.2(b), listed. ' + _CY_REVIEW)
declare('clause', ['9C.5.4', '9C.5.4.1', '9C.5.5', '9C.5.5.1', '9C.5.5.2', '9C.5.6', '9C.5.6.1', '9C.5.6.2'], 'calculation', _INF + ['backend/ffs/weight_function.py'],
        ['tests/test_infinite_crack.py::CalculatorTests::test_inside_k_reference_stress_and_fad_by_hand', 'tests/test_infinite_crack.py::CalculatorTests::test_heavy_wall_branch_and_limits'],
        'RCSCLL1/2/3, Eqs. 9C.64–9C.66 (shell) and the heavy-wall Table 9C.1 route for 1 ≤ t/Ri ≤ 3 under pressure (EDR-C27). ' + _CY_REVIEW)
declare('clause', ['9C.5.4.2'], 'rule_check', _INF, ['tests/test_cylinders1_coverage.py::InfiniteCrackLimitsTests::test_limits_for_pressure_and_polynomial'],
        'The Pm/Pb basis and the shell/heavy-wall split listed with every result. ' + _CY_REVIEW)
declare('equation', ['9B.157', '9B.159', '9B.160', '9B.161'], 'calculation', _TW, ['tests/test_through_wall.py::CalculatorTests::test_pressure_k_and_reference_stress_by_hand',
                                                                                  'tests/test_through_wall.py::CalculatorTests::test_membrane_bending_eq_9b157_and_sign'], 'KCTCL. ' + _CY_REVIEW)
declare('equation', ['9B.158'], 'calculation', _TW, ['tests/test_cylinders1_coverage.py::ThroughWallLimitsTests::test_eq_9b_158_linear_form_equals_eq_9b_157'],
        'Linear form, entered as σ0 and σ1 and identical to Eq. 9B.157 with σm = σ0 + σ1/2, σb = −σ1/2 (EDR-C103). ' + _CY_REVIEW)
declare('equation', ['9B.163'], 'calculation', _TW, ['tests/test_cylinders1_coverage.py::ThroughWallLimitsTests::test_circumferential_limits_and_eq_9b_163'],
        'Linear form for the circumferential crack (as 9B.158). ' + _CY_REVIEW)
declare('equation', [f'9B.{n}' for n in (162, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175)], 'calculation', _TW,
        ['tests/test_through_wall.py::CircumferentialTests::test_pressure_axial_force_and_moment_k_by_hand'], 'KCTCC1/KCTCC2. ' + _CY_REVIEW)
declare('equation', ['9B.176', '9B.177', '9B.178'], 'calculation', _INF, ['tests/test_infinite_crack.py::CalculatorTests::test_inside_k_reference_stress_and_fad_by_hand',
                                                                        'tests/test_infinite_crack.py::CalculatorTests::test_polynomial_mode_eq_9b178_and_9c4_9c5_by_hand'], 'KCSCLL1/KCSCLL2. ' + _CY_REVIEW)
declare('equation', ['9C.47', '9C.48', '9C.49'], 'calculation', _TW + _INF, ['tests/test_through_wall.py::CalculatorTests::test_pressure_k_and_reference_stress_by_hand',
                                                                           'tests/test_infinite_crack.py::CalculatorTests::test_inside_k_reference_stress_and_fad_by_hand'], 'RCTCL and the pressure Pm/Pb. ' + _CY_REVIEW)
declare('equation', ['9C.50'], 'calculation', _INF, ['tests/test_infinite_crack.py::CalculatorTests::test_outside_surface_and_negative_bending'], 'Pb = −p/2 for an external crack. ' + _CY_REVIEW)
declare('equation', [f'9C.{n}' for n in range(51, 64)], 'calculation', _TW, ['tests/test_through_wall.py::CircumferentialTests::test_reference_stress_9c51_and_9c61_by_hand'], 'RCTCC1/RCTCC2. ' + _CY_REVIEW)
declare('equation', ['9C.64', '9C.65', '9C.66'], 'calculation', _INF, ['tests/test_infinite_crack.py::CalculatorTests::test_inside_k_reference_stress_and_fad_by_hand'], 'RCSCLL1. ' + _CY_REVIEW)
declare('figure', ['9B.11', '9B.12', '9B.13'], 'figure', ['backend/figures.py'], ['tests/test_cylinders1_coverage.py::InfiniteCrackLimitsTests::test_api_versions_and_figures'],
        'Drawn for the through-wall and infinite-crack tools and saved assessments. Independent review remains.')


# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.5.7–9B.5.9, 9B.5.13–9B.5.15, 9C.5.7–9C.5.9, 9C.5.13–9C.5.15 and the 9C.14 circumferential tables — cylinders II-a (0.98.8;
# docs/CYLINDERS2A_0988_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_CC = ['backend/ffs/circumferential.py', 'backend/ffs/circumferential_engine.py']
_HW = ['backend/ffs/heavy_wall.py']
_CC_REVIEW = 'Independent review of the implementation remains.'
declare('clause', ['9B.5.7', '9B.5.7.1', '9B.5.8', '9B.5.8.1'], 'calculation', _CC, ['tests/test_circumferential.py::ExampleTests::test_ptb14_example_9_6_360_degree_outside_crack',
                                                                                 'tests/test_circumferential.py::SolutionTests::test_360_stress_split_and_inside_crack_face_pressure'],
        'KCSCCL1/KCSCCL2, Eqs. 9B.179–9B.186 with Table 9B.11 (PTB-14 Example 9.6 reproduced). ' + _CC_REVIEW)
declare('clause', ['9B.5.7.2', '9B.5.8.2', '9B.5.9.2'], 'rule_check', _CC, ['tests/test_cylinders2_coverage.py::LimitsAndApiTests::test_limits_listed_and_api'],
        'a/t ≤ 0.8 and the Table 9B.11 t/Ri range refused beyond and listed; the maximum-bending-location statement and the 9B.2.2.3 coefficients stated. ' + _CC_REVIEW)
declare('clause', ['9B.5.9', '9B.5.9.1', '9B.5.15', '9B.5.15.1', '9B.5.15.2'], 'calculation', ['backend/ffs/weight_function.py'],
        ['tests/test_arbitrary_route.py::ArbitraryRouteTests::test_every_family_reproduces_the_weight_function_calculator', 'tests/test_weight_function.py::WeightFunctionIdentityTest::test_uniform_and_linear_identities_every_family'],
        'KCSCCL3/KCSCCE3 by the 9B.14.5 weight function with G0/G1 from Tables 9B.11 and 9B.14/9B.15. ' + _CC_REVIEW)
declare('clause', ['9B.5.13', '9B.5.13.1', '9B.5.14', '9B.5.14.1'], 'calculation', _CC, ['tests/test_circumferential.py::ExampleTests::test_ptb14_example_9_7_semi_elliptical_outside_crack',
                                                                                     'tests/test_cylinders2_coverage.py::LongCrackBlendTests::test_eqs_9b_191_9b_192_blend_is_continuous_and_tends_to_the_long_flaw'],
        'KCSCCE1/KCSCCE2, Eqs. 9B.194–9B.202 with Tables 9B.14/9B.15 and the long-crack blend of note (e) (PTB-14 Example 9.7 reproduced). ' + _CC_REVIEW)
declare('clause', ['9B.5.13.2', '9B.5.14.2'], 'rule_check', _CC, ['tests/test_cylinders2_coverage.py::LimitsAndApiTests::test_limits_listed_and_api',
                                                               'tests/test_cylinders2_coverage.py::LongCrackBlendTests::test_eqs_9b_191_9b_192_blend_is_continuous_and_tends_to_the_long_flaw'],
        'Limits (d) refused beyond and listed; the long-crack interpolation (e) (EDR-C116); σ5/σ6 and the (h) omission stated; the tip symmetry (EDR-C28). ' + _CC_REVIEW)
declare('clause', ['9C.5.7', '9C.5.7.1'], 'calculation', _CC + _HW, ['tests/test_circumferential.py::ExampleTests::test_ptb14_example_9_6_360_degree_outside_crack',
                                                                     'tests/test_cylinders2_coverage.py::HeavyWallRouteTests::test_360_pressure_heavy_wall_and_interpolation'],
        'RCSCCL1, Eqs. 9C.67–9C.73 with U (9C.69) and, under pressure, the heavy-wall Table 9C.3 for Ri/t ≤ 1 and the 1 < Ri/t < 2 interpolation (EDR-C117). ' + _CC_REVIEW)
declare('clause', ['9C.5.7.2', '9C.5.8.2', '9C.5.9.2'], 'rule_check', _CC, ['tests/test_cylinders2_coverage.py::LimitsAndApiTests::test_limits_listed_and_api'],
        'σml, σmc, Pbg by Eqs. 9C.74–9C.76; the 9C.14 heavy-wall route stated and listed. ' + _CC_REVIEW)
declare('clause', ['9C.5.8', '9C.5.8.1', '9C.5.9', '9C.5.9.1'], 'calculation', _CC + ['backend/ffs/weight_function.py'],
        ['tests/test_circumferential.py::SolutionTests::test_reference_stress_options_and_limits'],
        'RCSCCL2/RCSCCL3, Eqs. 9C.77–9C.84 with the Ri/t = 1 and 1 < Ri/t < 2 bullets (EDR-C27). ' + _CC_REVIEW)
declare('clause', ['9C.5.13', '9C.5.13.1', '9C.5.15', '9C.5.15.1'], 'calculation', _CC + _HW + ['backend/ffs/weight_function.py'],
        ['tests/test_circumferential.py::ExampleTests::test_ptb14_example_9_7_semi_elliptical_outside_crack',
         'tests/test_cylinders2_coverage.py::HeavyWallRouteTests::test_semi_elliptical_pressure_heavy_wall'],
        'RCSCCE1/RCSCCE3, Eqs. 9C.87–9C.100 with the U interpolation and, under pressure, the heavy-wall Table 9C.4 for Ri/t < 1. ' + _CC_REVIEW)
declare('clause', ['9C.5.13.2', '9C.5.14.2', '9C.5.15.2'], 'rule_check', _CC, ['tests/test_cylinders2_coverage.py::LimitsAndApiTests::test_limits_listed_and_api',
                                                                            'tests/test_cylinders2_coverage.py::HeavyWallRouteTests::test_semi_elliptical_pressure_heavy_wall'],
        'The equivalent-membrane basis, the zero-moment rule and the 9C.14 route listed with every result. ' + _CC_REVIEW)
declare('clause', ['9C.5.14', '9C.5.14.1'], 'calculation', _CC, ['tests/test_circumferential.py::SolutionTests::test_reference_stress_options_and_limits'],
        'RCSCCE2, Eqs. 9C.101–9C.106 with the resultant net-section moment (EDR-C26). ' + _CC_REVIEW)
declare('clause', ['9C.14.2'], 'rule_check', _HW + _CC + ['backend/ffs/infinite_crack.py', 'backend/ffs/engine.py'],
        ['tests/test_cylinders2_coverage.py::HeavyWallTableTests::test_lookup_interpolation_and_na_refusal'],
        'Tables 9C.1–9C.4 and their figures identified per crack type and orientation; the circumferential tables used by the circumferential tool, Tables 9C.1/9C.2 by the '
        'infinite-crack tool and the assessment engine. ' + _CC_REVIEW)
declare('equation', [f'9B.{n}' for n in range(179, 187)], 'calculation', _CC, ['tests/test_circumferential.py::SolutionTests::test_360_stress_split_and_inside_crack_face_pressure',
                                                                              'tests/test_circumferential.py::ExampleTests::test_ptb14_example_9_6_360_degree_outside_crack'], 'KCSCCL1/KCSCCL2. ' + _CC_REVIEW)
declare('equation', ['9B.194', '9B.195', '9B.196', '9B.197', '9B.198', '9B.199', '9B.200', '9B.201', '9B.202'], 'calculation', _CC,
        ['tests/test_circumferential.py::ExampleTests::test_ptb14_example_9_7_semi_elliptical_outside_crack', 'tests/test_circumferential.py::SolutionTests::test_reference_stress_options_and_limits'],
        'KCSCCE1/KCSCCE2 with the Table 9B.14/9B.15 polynomials in β and σ5/σ6. ' + _CC_REVIEW)
declare('equation', [f'9C.{n}' for n in range(67, 77)], 'calculation', _CC + _HW, ['tests/test_circumferential.py::ExampleTests::test_ptb14_example_9_6_360_degree_outside_crack',
                                                                                  'tests/test_cylinders2_coverage.py::HeavyWallRouteTests::test_360_pressure_heavy_wall_and_interpolation'], 'RCSCCL1. ' + _CC_REVIEW)
declare('equation', [f'9C.{n}' for n in range(77, 85)], 'calculation', _CC, ['tests/test_circumferential.py::SolutionTests::test_reference_stress_options_and_limits'], 'RCSCCL2. ' + _CC_REVIEW)
declare('equation', [f'9C.{n}' for n in range(87, 99)], 'calculation', _CC, ['tests/test_circumferential.py::ExampleTests::test_ptb14_example_9_7_semi_elliptical_outside_crack'], 'RCSCCE1. ' + _CC_REVIEW)
declare('equation', [f'9C.{n}' for n in range(101, 107)], 'calculation', _CC, ['tests/test_circumferential.py::SolutionTests::test_reference_stress_options_and_limits'], 'RCSCCE2 moment term. ' + _CC_REVIEW)
declare('table', ['9C.3'], 'data', _HW + ['backend/ffs/data/table_9c_3_2021.json'], ['tests/test_cylinders2_coverage.py::HeavyWallTableTests::test_tables_9c3_and_9c4_structure_and_printed_values'],
        'Transcribed from the text layer of PDF 811 (20 rows) and hashed; bilinear interpolation is a project choice. Independent review remains.')
declare('table', ['9C.4'], 'data', _HW + ['backend/ffs/data/table_9c_4_2021.json'], ['tests/test_cylinders2_coverage.py::HeavyWallTableTests::test_tables_9c3_and_9c4_structure_and_printed_values'],
        'Transcribed from the text layer of PDF 812–816 (140 rows, 117 "NA" entries kept as missing) and hashed; trilinear interpolation across available nodes only. Independent review remains.')
declare('figure', ['9B.14', '9B.16'], 'figure', ['backend/figures.py'], ['tests/test_circumferential.py::SolutionTests::test_api_returns_figure_and_fad'],
        'Drawn for the circumferential tool and saved assessments. Independent review remains.')

# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.5.10–9B.5.12, 9B.5.16–9B.5.19, 9C.5.10–9C.5.12, 9C.5.16–9C.5.19 and 9C.14 — cylinders II-b (0.98.9;
# docs/CYLINDERS2B_0989_INCREMENT.md). The longitudinal semi-elliptical tool (backend/ffs/longitudinal.py) covers both surfaces; since 0.99.5
# the assessment workflow reaches the outside surface through the outside families (EDR-C132/H44), checked against the tool.
# ---------------------------------------------------------------------------------------------------------------------
_LC = ['backend/ffs/longitudinal.py', 'backend/ffs/cylinder_tables.py', 'backend/ffs/pressure.py', 'backend/ffs/engine.py']
_T2B = 'tests/test_cylinders2b_coverage.py::'
_OF = 'tests/test_outside_family.py::OutsideFamilyAgreementTests::'
_LC_REVIEW = 'Independent review of the implementation remains.'
_EM = ['backend/ffs/embedded.py', 'backend/ffs/embedded_engine.py']
declare('clause', ['9B.5.10', '9B.5.10.1', '9B.5.11', '9B.5.11.1'], 'calculation', _LC,
        [_T2B + 'EngineAgreementTests::test_inside_pressure_equals_the_engine_full_eq_9b_187_route', _T2B + 'OutsideSurfaceTests::test_eq_9b_188_by_hand_with_table_9b_13',
         _T2B + 'OutsideSurfaceTests::test_thin_wall_limit_inside_and_outside_pressure_agree', _T2B + 'PolynomialAndLongCrackTests::test_eq_9b_193_uniform_stress_with_crack_face_pressure',
         'tests/test_pressure_solution.py::FullPressureTests::test_pressure_agrees_with_independent_weight_integrals_at_both_tips',
         _OF + 'test_pressure_family_equals_the_tool_eq_9b_188_thin_and_heavy_wall', _OF + 'test_polynomial_family_equals_the_tool_eq_9b_193_with_x_from_the_outside_surface'],
        'KCSCLE1 inside (Eq. 9B.187, the same route as the main assessment, checked against independent weight-function integrals) and outside (Eq. 9B.188), '
        'KCSCLE2 (Eq. 9B.193) on both surfaces with Tables 9B.12/9B.13, G2–G4 by 9B.14.3, Q by 9B.15/9B.16, a/c to 2.0 (EDR-C118); the assessment workflow reaches the outside surface '
        'through the new-pressure-outside / new-stress-outside families, which reproduce the tool (0.99.5, EDR-C132), and since 0.99.60 (EDR-H97, plan P3) takes the printed a/c domain to 2.0 with the note (e) long-crack blend, paired with Eq. 9C.85 or Table 9C.2 and checked against the tool cell by cell. ' + _LC_REVIEW)
declare('clause', ['9B.5.10.2', '9B.5.11.2', '9B.5.12.2'], 'rule_check', _LC,
        [_T2B + 'LimitsAndApiTests::test_limits_listed_ms_local_option_and_api', _T2B + 'PolynomialAndLongCrackTests::test_a_over_c_to_2_with_eq_9b_16_and_the_printed_refusals',
         _T2B + 'PolynomialAndLongCrackTests::test_long_crack_blend_with_table_9b_10_and_continuity'],
        'Notes (a)–(e) listed with every result: the figure, the tables and 9B.14.3, Q, the four dimensional limits (refused beyond) and the long-crack interpolation (applied below a/c = 0.03125). ' + _LC_REVIEW)
declare('clause', ['9B.5.12', '9B.5.12.1'], 'calculation', ['backend/ffs/weight_function.py', 'backend/ffs/cylinder_tables.py'],
        ['tests/test_arbitrary_route.py::ArbitraryRouteTests::test_every_family_reproduces_the_weight_function_calculator', _T2B + 'WeightFunctionOutsideTests::test_longitudinal_families_on_the_outside_surface', 'tests/test_weight_function.py::WeightFunctionIdentityTest::test_uniform_and_linear_identities_every_family',
         'tests/test_weight_function.py::WeightFunctionOracleTest::test_quartic_against_the_tabulated_g2_g4_families'],
        'KCSCLE3 by the 9B.14.5 weight function with G0/G1 from Table 9B.12 (inside) or 9B.13 (outside, 0.98.9, EDR-C120). ' + _LC_REVIEW)
declare('clause', ['9B.5.16', '9B.5.16.1', '9B.5.17', '9B.5.17.1', '9B.5.18', '9B.5.18.1', '9B.5.19', '9B.5.19.1'], 'calculation', _EM,
        ['tests/test_embedded.py::EmbeddedSolutionTest::test_shell_identifiers_and_limits', _T2B + 'EmbeddedCylinderFigureTests::test_figures_9b17_to_9b20_and_the_cylinder_limit'],
        'KCECLL/KCECCL (9B.3.7, Table 9B.4) and KCECLE/KCECCE (9B.3.9, Table 9B.5) with fw = 1 for Ri/t ≥ 5, as the clauses direct; the Ri/t limit is refused below 5. ' + _LC_REVIEW)
declare('clause', ['9B.5.16.2', '9B.5.17.2', '9B.5.18.2', '9B.5.19.2'], 'rule_check', _EM + ['backend/figures.py'],
        [_T2B + 'EmbeddedCylinderFigureTests::test_figures_9b17_to_9b20_and_the_cylinder_limit'],
        'Note (a): Figures 9B.17–9B.20 drawn with the result (0.98.9); note (b): the 9B.3.7/9B.3.9.2 notes listed and refused as for the plate. ' + _LC_REVIEW)
declare('clause', ['9C.5.10', '9C.5.10.1', '9C.5.11', '9C.5.11.1'], 'calculation', _LC + ['backend/ffs/stress_analysis.py', 'backend/ffs/heavy_wall.py'],
        [_T2B + 'EngineAgreementTests::test_inside_pressure_equals_the_engine_full_eq_9b_187_route', _T2B + 'LimitsAndApiTests::test_limits_listed_ms_local_option_and_api',
         _T2B + 'OutsideSurfaceTests::test_heavy_wall_outside_uses_the_external_column_of_table_9c2', 'tests/test_pressure_solution.py::FullPressureTests::test_matched_reference_branch_includes_bending_at_original_geometry',
         _OF + 'test_pressure_family_equals_the_tool_eq_9b_188_thin_and_heavy_wall'],
        'Eq. 9C.85 with α (9C.86), g (9C.32), Pm/Pb per 9C.5.1.2(b) (pressure; Pb = -p/2 outside by 9C.50) or 9C.4/9C.5 (polynomial) and Ms by 9C.18 (recommended) or 9C.17; for 1 ≤ t/Ri ≤ 3 under pressure the 9C.14 branch (EDR-C119); '
        'in saved assessments on both surfaces since 0.99.5 (EDR-C132). ' + _LC_REVIEW)
declare('clause', ['9C.5.10.2', '9C.5.11.2', '9C.5.12.2'], 'rule_check', _LC,
        [_T2B + 'LimitsAndApiTests::test_limits_listed_ms_local_option_and_api', _T2B + 'OutsideSurfaceTests::test_heavy_wall_outside_uses_the_external_column_of_table_9c2'],
        'Notes (a)–(c) listed with every result: the figure, the Pm/Pb basis used and the Ms method, with the heavy-wall branch stated when applied. ' + _LC_REVIEW)
declare('clause', ['9C.5.12', '9C.5.12.1'], 'calculation', ['backend/ffs/weight_function.py'],
        [_T2B + 'WeightFunctionOutsideTests::test_longitudinal_families_on_the_outside_surface', 'tests/test_weight_function.py::WeightFunctionOracleTest::test_quartic_against_the_tabulated_g2_g4_families'],
        'RCSCLE3 by Eq. 9C.85 with Pm/Pb from Eqs. 9C.1/9C.2 of the entered distribution, both surfaces. ' + _LC_REVIEW)
declare('clause', ['9C.5.16', '9C.5.16.1', '9C.5.17', '9C.5.17.1', '9C.5.18', '9C.5.18.1', '9C.5.19', '9C.5.19.1'], 'calculation', _EM,
        ['tests/test_embedded.py::EmbeddedSolutionTest::test_reference_stress_9c35', 'tests/test_embedded.py::EmbeddedSolutionTest::test_shell_identifiers_and_limits'],
        'RCECLL/RCECCL by 9C.3.7.1 (Eq. 9C.35 with 9C.36/9C.37) and RCECLE/RCECCE by Eq. 9C.35 with d = d1 − a (9C.107) and α = (2a/t)/(1 + t/c) (9C.108), the ligament to the nearer surface (EDR-C50). ' + _LC_REVIEW)
declare('clause', ['9C.5.16.2', '9C.5.17.2', '9C.5.18.2', '9C.5.19.2'], 'rule_check', _EM + ['backend/figures.py'],
        [_T2B + 'EmbeddedCylinderFigureTests::test_figures_9b17_to_9b20_and_the_cylinder_limit', 'tests/test_embedded.py::EmbeddedSolutionTest::test_reference_stress_9c35'],
        'Notes (a) figures and (b) Pm/Pb per 9C.2.2.3 listed; the net-section axial force of note (c) (9C.5.2.2(c)) enters through the entered membrane stress. ' + _LC_REVIEW)
declare('clause', ['9C.14', '9C.14.1'], 'calculation', ['backend/ffs/heavy_wall.py', 'backend/ffs/longitudinal.py', 'backend/ffs/circumferential.py', 'backend/ffs/infinite_crack.py', 'backend/ffs/engine.py'],
        [_T2B + 'OutsideSurfaceTests::test_heavy_wall_outside_uses_the_external_column_of_table_9c2', _T2B + 'EngineAgreementTests::test_heavy_wall_inside_equals_the_engine_table_9c2_branch',
         'tests/test_heavy_wall.py::EngineTests::test_reference_stress_is_f_ref_times_pressure_and_sif_is_unchanged', 'tests/test_cylinders2_coverage.py::HeavyWallRouteTests::test_semi_elliptical_pressure_heavy_wall',
         'tests/test_cylinders2_coverage.py::HeavyWallRouteTests::test_360_pressure_heavy_wall_and_interpolation', 'tests/test_infinite_crack.py::CalculatorTests::test_heavy_wall_branch_and_limits'],
        'Eq. 9C.124 σref = F_ref·p with Tables 9C.1–9C.4, inside and outside columns, for every surface-crack type of 9C.14.2(a) under internal pressure '
        '(infinite, longitudinal and circumferential tools; the main assessment for the inside longitudinal crack). F_ref includes the crack-face pressure as 9C.14.1 states. ' + _LC_REVIEW)
declare('equation', ['9B.187'], 'calculation', _LC, [_T2B + 'EngineAgreementTests::test_inside_pressure_equals_the_engine_full_eq_9b_187_route',
                                                     'tests/test_pressure_solution.py::FullPressureTests::test_pressure_agrees_with_independent_weight_integrals_at_both_tips'],
        'Inside pressure K at the deepest and surface points (both tools); checked against 50-digit weight-function integrals. ' + _LC_REVIEW)
declare('equation', ['9B.188'], 'calculation', _LC, [_T2B + 'OutsideSurfaceTests::test_eq_9b_188_by_hand_with_table_9b_13', _T2B + 'OutsideSurfaceTests::test_thin_wall_limit_inside_and_outside_pressure_agree'],
        'Outside pressure K at the deepest and surface points (0.98.9); by hand and by the thin-wall limit against Eq. 9B.187. ' + _LC_REVIEW)
declare('equation', ['9B.189', '9B.190'], 'calculation', _LC, [_T2B + 'OutsideSurfaceTests::test_eq_9b_188_by_hand_with_table_9b_13'],
        'G0, G1 as the Table 9B.12/9B.13 polynomials in β at β = 1 (deepest) and β = 0 (surface). ' + _LC_REVIEW)
declare('equation', ['9B.191', '9B.192'], 'calculation', _LC + ['backend/ffs/infinite_crack.py'], [_T2B + 'PolynomialAndLongCrackTests::test_long_crack_blend_with_table_9b_10_and_continuity'],
        'Long-flaw values G^L·(2φ/π)^6 from Table 9B.10 blended linearly in a/c below 0.03125 (the EDR-C116 reading). ' + _LC_REVIEW)
declare('equation', ['9B.193'], 'calculation', _LC, [_T2B + 'PolynomialAndLongCrackTests::test_eq_9b_193_uniform_stress_with_crack_face_pressure'],
        'KCSCLE2 polynomial K with pc for an inside crack, both surfaces. ' + _LC_REVIEW)
declare('equation', ['9C.85', '9C.86'], 'calculation', _LC + ['backend/ffs/stress_analysis.py'],
        [_T2B + 'EngineAgreementTests::test_inside_pressure_equals_the_engine_full_eq_9b_187_route', _T2B + 'LimitsAndApiTests::test_limits_listed_ms_local_option_and_api',
         'tests/test_pressure_solution.py::FullPressureTests::test_matched_reference_branch_includes_bending_at_original_geometry'],
        'RCSCLE1/RCSCLE2 with Ms by Eq. 9C.18 or 9C.17 and Pb = −p/2 for an outside crack under pressure. ' + _LC_REVIEW)
declare('equation', ['9C.107', '9C.108'], 'calculation', _EM, ['tests/test_embedded.py::EmbeddedSolutionTest::test_reference_stress_9c35'],
        'd = d1 − a and α = (2a/t)/(1 + t/c) for the embedded elliptical crack in a cylinder (the plate 9C.38/9C.39 forms without the width term). ' + _LC_REVIEW)
declare('equation', ['9C.124'], 'calculation', ['backend/ffs/heavy_wall.py', 'backend/ffs/longitudinal.py', 'backend/ffs/circumferential.py', 'backend/ffs/infinite_crack.py', 'backend/ffs/engine.py'],
        [_T2B + 'OutsideSurfaceTests::test_heavy_wall_outside_uses_the_external_column_of_table_9c2', 'tests/test_heavy_wall.py::EngineTests::test_reference_stress_is_f_ref_times_pressure_and_sif_is_unchanged',
         'tests/test_cylinders2_coverage.py::HeavyWallRouteTests::test_semi_elliptical_pressure_heavy_wall'],
        'σref = F_ref·p with every Table 9C.1–9C.4 column. ' + _LC_REVIEW)
declare('table', ['9B.12', '9B.13'], 'data', ['backend/ffs/cylinder_tables.py', 'backend/ffs/data/table_9b_12_2021.json', 'backend/ffs/data/table_9b_13_2021.json'],
        ['tests/test_cylinder_tables.py::CylinderDatasetTests::test_both_complete_grids_and_source_identity', 'tests/test_cylinder_tables.py::CylinderDatasetTests::test_every_node_returns_original_values_and_one_corner',
         _T2B + 'OutsideSurfaceTests::test_thin_wall_limit_inside_and_outside_pressure_agree'],
        'Transcribed (420 nodes each), hashed and trilinearly interpolated with exact-fraction axes; the two tables share the flat-plate row at t/Ri = 0. Independent review of the transcription remains.')
declare('table', ['9C.2'], 'data', ['backend/ffs/heavy_wall.py', 'backend/ffs/data/table_9c_2_2021.json'],
        ['tests/test_heavy_wall.py::TableTests::test_dataset_structure_and_printed_values', 'tests/test_heavy_wall.py::TableTests::test_trilinear_midpoint_is_the_mean_of_eight_printed_corners',
         _T2B + 'OutsideSurfaceTests::test_heavy_wall_outside_uses_the_external_column_of_table_9c2'],
        'Transcribed (140 nodes, internal and external columns, OCR cross-checked), hashed and trilinearly interpolated; both columns used since 0.98.9. Independent review remains.')
declare('figure', ['9B.15'], 'figure', ['backend/figures.py'], [_T2B + 'LimitsAndApiTests::test_limits_listed_ms_local_option_and_api'],
        'Drawn for the longitudinal tool and saved assessments. ' + _LC_REVIEW)
declare('figure', ['9B.17', '9B.18', '9B.19', '9B.20'], 'figure', ['backend/figures.py'], [_T2B + 'EmbeddedCylinderFigureTests::test_figures_9b17_to_9b20_and_the_cylinder_limit'],
        'Drawn for the embedded-crack tool when the component is a cylinder (0.98.9); the reversed-field re-characterization of Figure 9B.4 is stated in the drawing. ' + _LC_REVIEW)

# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.6 and 9C.6 — spheres (0.98.10; docs/SPHERES_09810_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_SP = ['backend/ffs/sphere.py', 'backend/ffs/sphere_engine.py']
_TSP = 'tests/test_spheres_coverage.py::'
_SP_REVIEW = 'Independent review of the implementation remains.'
_SP_API = 'tests/test_sphere.py::SphereSolutionTest::test_api_figures_and_fad'
declare('clause', ['9B.6.1', '9B.6.1.1'], 'calculation', _SP, ['tests/test_sphere.py::SphereSolutionTest::test_kstc_and_rstc', _TSP + 'PrintedFormTests::test_kstc_linear_form_eq_9b_204_and_polynomial_forms'],
        'KSTC by Eqs. 9B.203 (membrane and bending), 9B.204 (σ0 + σ1·x/t, the 0.92.0 adapter) and 9B.205 (pressure) with the Table 9B.16/9B.17 fits at both surfaces. ' + _SP_REVIEW)
declare('clause', ['9B.6.1.2'], 'rule_check', _SP, [_TSP + 'LimitsTests::test_limits_listed_for_every_shape', 'tests/test_sphere.py::SphereSolutionTest::test_kstc_and_rstc'],
        'Notes (a) figure and (b) Eqs. 9B.206/9B.207 listed; the per-row project λ limit (EDR-C36) is refused beyond. ' + _SP_REVIEW)
declare('clause', ['9B.6.2', '9B.6.2.1', '9B.6.3', '9B.6.3.1'], 'calculation', _SP, ['tests/test_sphere.py::SphereSolutionTest::test_pressure_forms_reproduce_the_lame_stress', _TSP + 'PrintedFormTests::test_pressure_brackets_and_prefactors_by_hand'],
        'KSSCCL1 (Eqs. 9B.208/9B.209, re-evaluated by hand and against a fitted Lamé stress) and KSSCCL2 (Eq. 9B.210) with Table 9B.18. ' + _SP_REVIEW)
declare('clause', ['9B.6.2.2', '9B.6.3.2'], 'rule_check', _SP, [_TSP + 'LimitsTests::test_limits_listed_for_every_shape', 'tests/test_sphere.py::SphereSolutionTest::test_domain_refusals'],
        'Notes (a)–(c) listed with every result; a/t ≤ 0.8 and 0.001 < t/Ri ≤ 0.3333 refused beyond. ' + _SP_REVIEW)
declare('clause', ['9B.6.4', '9B.6.4.1', '9B.6.4.2', '9B.6.7', '9B.6.7.1', '9B.6.7.2'], 'calculation', ['backend/ffs/weight_function.py', 'backend/ffs/sphere.py'],
        ['tests/test_arbitrary_route.py::ArbitraryRouteTests::test_every_family_reproduces_the_weight_function_calculator', 'tests/test_weight_function.py::WeightFunctionOracleTest::test_quartic_matches_the_plate_circ_and_sphere_calculators', 'tests/test_weight_function.py::WeightFunctionIdentityTest::test_uniform_and_linear_identities_every_family'],
        'KSSCCL3/KSSCCE3 by the 9B.14.5 weight function with G0/G1 from Tables 9B.18–9B.20 (both surfaces); the notes are those of 9B.6.2.2/9B.6.5.2. ' + _SP_REVIEW)
declare('clause', ['9B.6.5', '9B.6.5.1', '9B.6.6', '9B.6.6.1'], 'calculation', _SP, ['tests/test_sphere.py::SphereSolutionTest::test_pressure_forms_reproduce_the_lame_stress', _TSP + 'PrintedFormTests::test_pressure_brackets_and_prefactors_by_hand',
                                                                                  _TSP + 'PrintedFormTests::test_kstc_linear_form_eq_9b_204_and_polynomial_forms'],
        'KSSCCE1 (Eqs. 9B.211/9B.212) and KSSCCE2 (Eq. 9B.215) with Tables 9B.19/9B.20, G2–G4 by 9B.14.3, Q by 9B.15/9B.16 to a/c = 2.0. ' + _SP_REVIEW)
declare('clause', ['9B.6.5.2', '9B.6.6.2'], 'rule_check', _SP, [_TSP + 'LimitsTests::test_limits_listed_for_every_shape', _TSP + 'LongCrackTests::test_eqs_9b_191_9b_192_blend_with_table_9b_18_and_continuity'],
        'Notes (a)–(e) listed with every result: the figure, the tables and 9B.14.3, Q, the dimensional limits (refused beyond) and the long-crack interpolation below a/c = 0.03125 (EDR-C121). ' + _SP_REVIEW)
declare('clause', ['9B.6.8', '9B.6.8.1', '9B.6.9', '9B.6.9.1'], 'calculation', ['backend/ffs/embedded.py', 'backend/ffs/embedded_engine.py'],
        ['tests/test_embedded.py::EmbeddedSolutionTest::test_shell_identifiers_and_limits', _TSP + 'ApiAndFigureTests::test_embedded_sphere_figures_9b24_9b25_and_versions'],
        'KSECCL (9B.3.7, Table 9B.4) and KSECCE (9B.3.9, Table 9B.5) with fw = 1 for Ri/t ≥ 5, as the clauses direct. ' + _SP_REVIEW)
declare('clause', ['9B.6.8.2', '9B.6.9.2'], 'rule_check', ['backend/ffs/embedded.py', 'backend/figures.py'], [_TSP + 'ApiAndFigureTests::test_embedded_sphere_figures_9b24_9b25_and_versions'],
        'Note (a): Figures 9B.24/9B.25 drawn with the result (0.98.10); note (b): the 9B.3.7.2/9B.3.9.2 notes listed and refused as for the plate. ' + _SP_REVIEW)
declare('clause', ['9C.6.1', '9C.6.1.1'], 'calculation', _SP, ['tests/test_sphere.py::SphereSolutionTest::test_kstc_and_rstc'],
        'RSTC by Eq. 9C.47 (9C.5.1.1) with Mt from Eq. 9C.15 (EDR-C38). ' + _SP_REVIEW)
declare('clause', ['9C.6.1.2'], 'rule_check', _SP, [_TSP + 'LimitsTests::test_limits_listed_for_every_shape', _TSP + 'PrintedFormTests::test_pressure_brackets_and_prefactors_by_hand'],
        'Notes (a)–(c) listed: Pm/Pb by Eqs. 9C.109/9C.110 for pressure (by hand), Mt per 9C.2.3.2 with the λ ≤ 40 project range. ' + _SP_REVIEW)
declare('clause', ['9C.6.2', '9C.6.2.1', '9C.6.3', '9C.6.3.1'], 'calculation', _SP, ['tests/test_sphere.py::SphereSolutionTest::test_reference_stress_forms'],
        'RSSCCL1/RSSCCL2 by Eq. 9C.64 of 9C.5.4.1 with Ms = 1/(1 − a/t) (Eq. 9C.65, EDR-C37). ' + _SP_REVIEW)
declare('clause', ['9C.6.2.2', '9C.6.3.2'], 'rule_check', _SP, [_TSP + 'LimitsTests::test_limits_listed_for_every_shape'],
        'Notes (a)–(c) listed: Pm/Pb per 9C.2.2.3 (Eqs. 9C.109/9C.110 under pressure, EDR-C39) and the Ms reading of EDR-C37. ' + _SP_REVIEW)
declare('clause', ['9C.6.4', '9C.6.4.1', '9C.6.4.2', '9C.6.7', '9C.6.7.1', '9C.6.7.2'], 'calculation', ['backend/ffs/weight_function.py'],
        ['tests/test_weight_function.py::WeightFunctionOracleTest::test_quartic_matches_the_plate_circ_and_sphere_calculators'],
        'RSSCCL3 by Eq. 9C.64 and RSSCCE3 by Eq. 9C.85 with Pm/Pb from Eqs. 9C.1/9C.2 of the entered distribution. ' + _SP_REVIEW)
declare('clause', ['9C.6.5', '9C.6.5.1', '9C.6.6', '9C.6.6.1'], 'calculation', _SP, ['tests/test_sphere.py::SphereSolutionTest::test_reference_stress_forms'],
        'RSSCCE1/RSSCCE2 by Eq. 9C.85 of 9C.5.10.1 with Ms from Eq. 9C.18 and Mt(λa) from Eq. 9C.15 (EDR-C38). ' + _SP_REVIEW)
declare('clause', ['9C.6.5.2', '9C.6.6.2'], 'rule_check', _SP, [_TSP + 'LimitsTests::test_limits_listed_for_every_shape'],
        'Notes (a)–(c) listed: Pm/Pb per 9C.6.1.2(b) (EDR-C39) and Ms per 9C.2.3.3. ' + _SP_REVIEW)
declare('clause', ['9C.6.8', '9C.6.8.1', '9C.6.9', '9C.6.9.1'], 'calculation', ['backend/ffs/embedded.py', 'backend/ffs/embedded_engine.py'],
        ['tests/test_embedded.py::EmbeddedSolutionTest::test_reference_stress_9c35', 'tests/test_embedded.py::EmbeddedSolutionTest::test_shell_identifiers_and_limits'],
        'RSECCL by 9C.3.7.1 and RSECCE by 9C.3.8.1 (Eq. 9C.35 with the nearer-surface ligament, EDR-C50). ' + _SP_REVIEW)
declare('clause', ['9C.6.8.2', '9C.6.9.2'], 'rule_check', ['backend/ffs/embedded.py', 'backend/figures.py'], [_TSP + 'ApiAndFigureTests::test_embedded_sphere_figures_9b24_9b25_and_versions'],
        'Notes (a) figures and (b) Pm/Pb per 9C.2.2.3 listed. ' + _SP_REVIEW)
declare('equation', ['9B.203', '9B.204', '9B.205', '9B.206', '9B.207'], 'calculation', _SP, ['tests/test_sphere.py::SphereSolutionTest::test_kstc_and_rstc', _TSP + 'PrintedFormTests::test_kstc_linear_form_eq_9b_204_and_polynomial_forms'],
        'KSTC with the Table 9B.16/9B.17 fits (9B.206) in λ (9B.207). ' + _SP_REVIEW)
declare('equation', ['9B.208', '9B.209', '9B.211', '9B.212'], 'calculation', _SP, [_TSP + 'PrintedFormTests::test_pressure_brackets_and_prefactors_by_hand', 'tests/test_sphere.py::SphereSolutionTest::test_pressure_forms_reproduce_the_lame_stress'],
        'Pressure forms re-evaluated by hand from the printed coefficients and against a fitted Lamé hoop stress. ' + _SP_REVIEW)
declare('equation', ['9B.210', '9B.215'], 'calculation', _SP, [_TSP + 'PrintedFormTests::test_kstc_linear_form_eq_9b_204_and_polynomial_forms'],
        'Polynomial forms with pc for an inside crack. ' + _SP_REVIEW)
declare('equation', ['9B.213', '9B.214'], 'calculation', _SP, [_TSP + 'LongCrackTests::test_eqs_9b_191_9b_192_blend_with_table_9b_18_and_continuity'],
        'G0, G1 as the Table 9B.19/9B.20 polynomials in β at β = 1 and β = 0, with the long-crack blend below a/c = 0.03125. ' + _SP_REVIEW)
declare('equation', ['9C.109', '9C.110'], 'calculation', _SP, [_TSP + 'PrintedFormTests::test_pressure_brackets_and_prefactors_by_hand', 'tests/test_sphere.py::SphereSolutionTest::test_kstc_and_rstc'],
        'Pm and Pb for internal pressure in a sphere, by hand (EDR-C39). ' + _SP_REVIEW)
declare('table', ['9B.16', '9B.17', '9B.18', '9B.19', '9B.20'], 'data', ['backend/ffs/sphere.py', 'backend/ffs/data/table_9b_16_17_2021.json', 'backend/ffs/data/table_9b_18_2021.json', 'backend/ffs/data/table_9b_19_2021.json', 'backend/ffs/data/table_9b_20_2021.json'],
        ['tests/test_sphere.py::SphereTablesTest::test_transcription_counts_and_printed_values', 'tests/test_sphere.py::SphereTablesTest::test_dataset_integrity_is_enforced'],
        'Transcribed from PDF word positions with independent column reads (EDR-B14), hashed and interpolated (λ fits; bilinear; trilinear); the t/Ri = 0 and a/t = 0 rows equal the cylinder tables. Independent review remains.')
declare('figure', ['9B.21', '9B.22', '9B.23'], 'figure', ['backend/figures.py'], [_SP_API], 'Drawn for the sphere tool and saved assessments. ' + _SP_REVIEW)
declare('figure', ['9B.24', '9B.25'], 'figure', ['backend/figures.py'], [_TSP + 'ApiAndFigureTests::test_embedded_sphere_figures_9b24_9b25_and_versions'],
        'Drawn for the embedded-crack tool when the component is a sphere (0.98.10); the Figure 9B.4 re-characterization is stated in the drawing. ' + _SP_REVIEW)

# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.7–9B.13 and 9C.7–9C.13 — nozzles, ring-stiffened cylinders, bars and bolts, fillet welds, elbows, sleeves and clad
# (0.98.11; docs/ATTACHMENTS_09811_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_NZ = ['backend/ffs/nozzle.py', 'backend/ffs/nozzle_engine.py']
_RG = ['backend/ffs/ring.py', 'backend/ffs/ring_engine.py']
_BR = ['backend/ffs/bar.py', 'backend/ffs/bar_engine.py']
_FW = ['backend/ffs/fillet.py', 'backend/ffs/fillet_engine.py']
_GS = ['backend/ffs/general_solutions.py', 'backend/ffs/solution_guide.py']
_TAT = 'tests/test_attachments_coverage.py::'
_AT_REVIEW = 'Independent review of the implementation remains.'
_GS_TESTS = [_TAT + 'GeneralClausesTests::test_every_listed_identifier_is_in_table_9b_1_and_the_pairs_match', _TAT + 'GeneralClausesTests::test_guide_states_the_general_clauses_and_the_api_versions']
declare('clause', ['9B.7', '9C.7'], 'guidance', _GS, _GS_TESTS,
        'Stated in the solution guide: the cylinder solutions apply to elbows and pipe bends with the stress at the crack from the bend geometry and loads; no elbow-specific solution (references [48]/[23]) is built in (EDR-C122). ' + _AT_REVIEW)
declare('clause', ['9B.8.3', '9C.8.3'], 'guidance', _GS + ['backend/ffs/nozzle.py'], _GS_TESTS + [_TAT + 'LimitsTests::test_nozzle_limits_for_both_forms'],
        'The crack A–G lists of Figure 9B.26 stated with the nozzle result and the solution guide; every listed identifier is in Table 9B.1 and implemented (EDR-C122). ' + _AT_REVIEW)
declare('clause', ['9B.10', '9C.10'], 'guidance', _GS, _GS_TESTS,
        'The crack A/B lists for sleeve-reinforced cylinders (Figure 9B.29) stated in the solution guide; every listed identifier is implemented (EDR-C122). ' + _AT_REVIEW)
declare('clause', ['9B.12.2', '9C.12.1.3'], 'guidance', _GS + ['backend/ffs/fillet.py', 'backend/ffs/engine.py'], _GS_TESTS + [_TAT + 'LimitsTests::test_fillet_limits_and_general_lists',
        'tests/test_solution_guide.py::GuideTests::test_fillet_tee_joint_lists_both_routes_side_by_side'],
        'The tee-junction lists stated with the fillet-weld result and the solution guide, and offered as assessment routes (tee_junction declarations, 9B.12.2(a)–(d)); every listed identifier is implemented (EDR-C122). ' + _AT_REVIEW)
declare('clause', ['9B.13', '9C.13'], 'guidance', _GS + ['backend/ffs/weight_function.py'], _GS_TESTS,
        'Stated in the solution guide: the 25 % modulus condition, the numerical route beyond it and the weight-function solutions for the thermal interface gradient; the listed KPSCE3/KCSCLL3/KCSCLE3/KSSCCL3/KSSCCE3 are the weight-function tool families (EDR-C122). ' + _AT_REVIEW)
declare('clause', ['9B.8.1', '9B.8.1.1', '9B.8.2', '9B.8.2.1'], 'calculation', _NZ, ['tests/test_nozzle.py::NozzleTest::test_kncc1_by_hand', 'tests/test_nozzle.py::NozzleTest::test_kncc1_against_kncc2',
                                                                               'tests/test_nozzle.py::NozzleTest::test_kncc2_by_hand_and_reference_stress'],
        'KNCC1 (Eqs. 9B.216–9B.223 at the bisector and the wall surfaces) and KNCC2 (Eqs. 9B.224/9B.225) for the corner crack G, by hand (EDR-C53–C56). ' + _AT_REVIEW)
declare('clause', ['9B.8.1.2', '9B.8.2.2'], 'rule_check', _NZ, [_TAT + 'LimitsTests::test_nozzle_limits_for_both_forms', 'tests/test_nozzle.py::NozzleTest::test_limits_and_refusals'],
        'Notes listed with every result: the figures, ktn (Eq. 9B.223), the KNCC2 limits a/t, a/tn ≤ 0.5 and φ = π/4 (refused beyond) and the cubic stress form; KNCC1 prints no limits and the KNCC2 range is reported for information. ' + _AT_REVIEW)
declare('clause', ['9B.9.1', '9B.9.1.1', '9B.9.2', '9B.9.2.1'], 'calculation', _RG, ['tests/test_ring.py::RingSolutionTest::test_k_and_reference_by_hand', 'tests/test_ring.py::RingTableTest::test_interpolation',
                                                                               'tests/test_ring.py::RingSolutionTest::test_external_ring_vacuum'],
        'KRCSCCL1/KRCSCCL2 (Eqs. 9B.226/9B.227) with Table 9B.21 Mp, internal ring under pressure and the 9B.9.1.2(f) external-ring vacuum reading (EDR-C63, EDR-C77). ' + _AT_REVIEW)
declare('clause', ['9B.9.1.2', '9B.9.2.2'], 'rule_check', _RG, [_TAT + 'LimitsTests::test_ring_limits_internal_and_external', 'tests/test_ring.py::RingSolutionTest::test_refusals_and_notes'],
        'Notes (a)–(f) listed with every result: a/t and Ar/t² refused beyond, Ri/t clamped to 10–300 as printed, the fillet-weld effect included, the internal and external configurations. ' + _AT_REVIEW)
declare('clause', ['9B.11.1', '9B.11.1.1', '9B.11.2', '9B.11.2.1', '9B.11.3', '9B.11.3.1', '9B.11.4', '9B.11.4.1'], 'calculation', _BR,
        ['tests/test_bar.py::BarTest::test_factors_by_hand', 'tests/test_bar.py::BarTest::test_limits_against_known_solutions', 'tests/test_bar.py::BarTest::test_force_moment_and_limits'],
        'KBSCL (Eqs. 9B.228–9B.233), KBSCS (9B.234–9B.239), KBSCC (9B.240–9B.246) and KBSC (9B.247–9B.249), by hand and against known limits (EDR-C58–C60). ' + _AT_REVIEW)
declare('clause', ['9B.11.1.2', '9B.11.2.2', '9B.11.3.2', '9B.11.4.2'], 'rule_check', _BR, [_TAT + 'LimitsTests::test_bar_and_bolt_limits', 'tests/test_bar.py::BarTest::test_force_moment_and_limits'],
        'Notes listed with every result: the figures, the ζ ranges (refused beyond), the F/M stress equations and the bolt notes (UNF, thread effect, bar use). ' + _AT_REVIEW)
declare('clause', ['9B.12.1', '9B.12.1.1'], 'calculation', _FW, ['tests/test_fillet.py::FilletSolutionTest::test_mk_by_hand', 'tests/test_fillet.py::FilletSolutionTest::test_k_equation_and_physics'],
        'KFWSCE1 (Eq. 9B.250 with the Mk factors of Eqs. 9B.251–9B.260 and Table 9B.22 at both points), by hand (EDR-B18, EDR-C67–C69). ' + _AT_REVIEW)
declare('clause', ['9B.12.1.2'], 'rule_check', _FW, [_TAT + 'LimitsTests::test_fillet_limits_and_general_lists', 'tests/test_fillet.py::FilletSolutionTest::test_limits_and_refusals'],
        'Notes (a)–(c) listed with every result; a/c, rw/t, α and L/t refused beyond as printed and a/t ≤ 0.8 as the paired plate solution (EDR-C69). ' + _AT_REVIEW)
declare('clause', ['9C.8.1', '9C.8.1.1', '9C.8.2', '9C.8.2.1'], 'calculation', _NZ, ['tests/test_nozzle.py::NozzleTest::test_kncc2_by_hand_and_reference_stress'],
        'RNCC1/RNCC2 by Eqs. 9C.111–9C.113 with Pm entered or the Eq. 9C.4 equivalent membrane of the cubic stress (EDR-C55). ' + _AT_REVIEW)
declare('clause', ['9C.8.1.2', '9C.8.2.2'], 'rule_check', _NZ, [_TAT + 'LimitsTests::test_nozzle_limits_for_both_forms'],
        'Notes listed: the figures and the Pm basis with the stress concentration neglected in σref. ' + _AT_REVIEW)
declare('clause', ['9C.9.1', '9C.9.1.1', '9C.9.2', '9C.9.2.1'], 'calculation', _RG, ['tests/test_ring.py::RingSolutionTest::test_k_and_reference_by_hand', 'tests/test_ring.py::RingSolutionTest::test_vacuum_reference_zero_hoop_with_nonzero_mean_axial_stress'],
        'RRCSCCL1/RRCSCCL2 by the 9C.5.8.1 reference stress with the equivalent Pm/Pb of Eqs. 9C.114/9C.115 (EDR-C77 for the vacuum configuration). ' + _AT_REVIEW)
declare('clause', ['9C.9.1.2', '9C.9.2.2'], 'rule_check', _RG, [_TAT + 'LimitsTests::test_ring_limits_internal_and_external'],
        'Notes listed: the figure and the surface-stress basis of Pm and Pb. ' + _AT_REVIEW)
declare('clause', ['9C.11.1', '9C.11.1.1', '9C.11.2', '9C.11.2.1', '9C.11.3', '9C.11.3.1', '9C.11.4', '9C.11.4.1'], 'calculation', _BR, ['tests/test_bar.py::BarTest::test_reference_stress_by_hand'],
        'RBSCL (Eqs. 9C.116–9C.120), RBSCS (9C.121–9C.123), RBSCC as the equivalent straight-front crack and RBSC with Rth, by hand. ' + _AT_REVIEW)
declare('clause', ['9C.11.1.2', '9C.11.2.2', '9C.11.3.2', '9C.11.4.2'], 'rule_check', _BR, [_TAT + 'LimitsTests::test_bar_and_bolt_limits'],
        'Notes listed: the figures, the F/M stress equations and the equivalent-flaw statements. ' + _AT_REVIEW)
declare('clause', ['9C.12.1', '9C.12.1.1'], 'calculation', _FW, ['tests/test_fillet.py::FilletSolutionTest::test_k_equation_and_physics'],
        'RFWSCE1 by the 9C.3.4.1 reference stress with the entered Pm and Pb; the weld-toe concentration is not applied to σref (EDR-C68). ' + _AT_REVIEW)
declare('clause', ['9C.12.1.2'], 'rule_check', _FW, [_TAT + 'LimitsTests::test_fillet_limits_and_general_lists'], 'Notes listed: the figure and the Pm/Pb basis. ' + _AT_REVIEW)
declare('equation', [f'9B.{n}' for n in range(216, 224)], 'calculation', _NZ, ['tests/test_nozzle.py::NozzleTest::test_kncc1_by_hand', 'tests/test_nozzle.py::NozzleTest::test_kncc1_against_kncc2'],
        'KNCC1: Mf, Mb, kta with B by shell type and ktn, by hand. ' + _AT_REVIEW)
declare('equation', ['9B.224', '9B.225'], 'calculation', _NZ, ['tests/test_nozzle.py::NozzleTest::test_kncc2_by_hand_and_reference_stress'], 'KNCC2 cubic form, by hand. ' + _AT_REVIEW)
declare('equation', ['9B.226', '9B.227'], 'calculation', _RG, ['tests/test_ring.py::RingSolutionTest::test_k_and_reference_by_hand'], 'K = p·Mp·√(πa) with Table 9B.21. ' + _AT_REVIEW)
declare('equation', [f'9B.{n}' for n in range(228, 250)], 'calculation', _BR, ['tests/test_bar.py::BarTest::test_factors_by_hand', 'tests/test_bar.py::BarTest::test_force_moment_and_limits'],
        'Bar and bolt Mm/Mb factors, ζ definitions and the F/M stress equations, by hand. ' + _AT_REVIEW)
declare('equation', [f'9B.{n}' for n in range(250, 261)], 'calculation', _FW, ['tests/test_fillet.py::FilletSolutionTest::test_mk_by_hand', 'tests/test_fillet.py::FilletSolutionTest::test_k_equation_and_physics'],
        'KFWSCE1 with the Mkm/Mkb factors of Table 9B.22 at both points, by hand. ' + _AT_REVIEW)
declare('equation', ['9C.111', '9C.112', '9C.113'], 'calculation', _NZ, ['tests/test_nozzle.py::NozzleTest::test_kncc2_by_hand_and_reference_stress'], 'RNCC1/RNCC2 reference stress, by hand. ' + _AT_REVIEW)
declare('equation', ['9C.114', '9C.115'], 'calculation', _RG, ['tests/test_ring.py::RingSolutionTest::test_k_and_reference_by_hand'], 'Equivalent Pm and Pb of the ring surface stresses. ' + _AT_REVIEW)
declare('equation', [f'9C.{n}' for n in range(116, 124)], 'calculation', _BR, ['tests/test_bar.py::BarTest::test_reference_stress_by_hand'], 'RBSCL and RBSCS reference stresses, by hand. ' + _AT_REVIEW)
declare('table', ['9B.21'], 'data', ['backend/ffs/ring.py', 'backend/ffs/data/table_9b_21_2021.json'], ['tests/test_ring.py::RingTableTest::test_transcription', 'tests/test_ring.py::RingTableTest::test_interpolation'],
        'Transcribed (PDF 741–747), hashed and trilinearly interpolated; the Ar/t column read as Ar/t² (EDR-C63). Independent review remains.')
declare('table', ['9B.22'], 'data', ['backend/ffs/fillet.py', 'backend/ffs/data/table_9b_22_2021.json'], ['tests/test_fillet.py::FilletTableTest::test_transcription'],
        'Transcribed (PDF 748) and hashed (EDR-B18). Independent review remains.')
declare('figure', ['9B.27'], 'figure', ['backend/figures.py'], ['tests/test_nozzle.py::NozzleTest::test_api'], 'Drawn for the nozzle tool and saved assessments. ' + _AT_REVIEW)
declare('figure', ['9B.28'], 'figure', ['backend/figures.py'], ['tests/test_ring.py::RingSolutionTest::test_api'], 'Drawn for the ring tool (internal and external configurations) and saved assessments. ' + _AT_REVIEW)
declare('figure', ['9B.30', '9B.31', '9B.32'], 'figure', ['backend/figures.py'], ['tests/test_bar.py::BarTest::test_api'], 'Drawn for the bar/bolt tool and saved assessments. ' + _AT_REVIEW)
declare('figure', ['9B.33'], 'figure', ['backend/figures.py'], ['tests/test_fillet.py::FilletSolutionTest::test_api'], 'Drawn for the fillet-weld tool and saved assessments. ' + _AT_REVIEW)
declare('figure', ['9B.26', '9B.29'], 'guidance', _GS + ['backend/ffs/nozzle.py'], _GS_TESTS,
        'Not drawn: the crack labels of these location figures (A–G at nozzles, A/B at sleeves) are listed with the general-solution clauses that cite them (EDR-C122). ' + _AT_REVIEW)
declare('clause', ['9B.6', '9C.6'], 'guidance', ['backend/ffs/sphere.py', 'backend/ffs/embedded.py', 'backend/ffs/weight_function.py'],
        ['tests/test_spheres_coverage.py::ApiAndFigureTests::test_embedded_sphere_figures_9b24_9b25_and_versions'],
        'The sphere families: through-wall, 360°, semi-elliptical and embedded solutions as tools and in saved assessments (0.98.10). ' + _AT_REVIEW)
declare('clause', ['9B.8', '9C.8'], 'guidance', _NZ + _GS, [_TAT + 'LimitsTests::test_nozzle_limits_for_both_forms', 'tests/test_nozzle.py::NozzleTest::test_api'],
        'Nozzles and piping tees: the corner-crack solutions as a tool and in saved assessments, the other locations by the 9B.8.3 lists. ' + _AT_REVIEW)
declare('clause', ['9B.9', '9C.9'], 'guidance', _RG, ['tests/test_ring.py::RingSolutionTest::test_api'],
        'Ring-stiffened cylinders: the one- and two-toe solutions as a tool and in saved assessments. ' + _AT_REVIEW)
declare('clause', ['9B.11', '9C.11'], 'guidance', _BR, ['tests/test_bar.py::BarTest::test_api'],
        'Round bars and bolts: the four solutions as a tool and in saved assessments. ' + _AT_REVIEW)
declare('clause', ['9B.12', '9C.12'], 'guidance', _FW + _GS, ['tests/test_fillet.py::FilletSolutionTest::test_api'],
        'Cracks at fillet welds: KFWSCE1 as a tool and in saved assessments, the tee-junction general solution as assessment routes. ' + _AT_REVIEW)

# ---------------------------------------------------------------------------------------------------------------------
# Annex 9B.14 — the weight-function method (0.98.12; docs/WEIGHTFN_09812_INCREMENT.md). The 9B.14.4 / 9B.14.5(c) crack-front forms were a
# diagnostic as printed (EDR-C123); since 0.99.35 they are evaluated with the kernel adopted by owner decision (EDR-H74).
# ---------------------------------------------------------------------------------------------------------------------
_WF = ['backend/ffs/weight_function.py']
_TWF = 'tests/test_weightfn_coverage.py::'
_WF_REVIEW = 'Independent review of the implementation remains.'
declare('clause', ['9B.14', '9B.14.1', '9B.14.2', '9B.14.3', '9B.14.5'], 'calculation', _WF,
        [_TWF + 'EndpointIdentityTests::test_eqs_9b_264_9b_266_identities_and_9b_14_3_closed_forms', 'tests/test_weight_function.py::WeightFunctionIdentityTest::test_uniform_and_linear_identities_every_family',
         'tests/test_weight_function.py::WeightFunctionOracleTest::test_quartic_matches_the_plate_circ_and_sphere_calculators'],
        'K = ∫h(x,a)σ(x)dx (9B.261) with the endpoint weight functions (9B.262/9B.263), M/N from G0/G1 (9B.267–9B.272), the polynomial superposition (9B.273/9B.274) and the '
        'G2–G4 closed forms (9B.275–9B.280) for the eight …3 families; the uniform and linear identities (9B.264–9B.266) hold to 1e-10 and the closed forms equal the integrals. ' + _WF_REVIEW)
_TK = 'tests/test_crack_front_kernel_09935.py::AdoptedKernelTests::'
_KERNEL_TESTS = [_TK + 'test_moments_reproduce_g0_g1_and_equal_g2_g4', _TK + 'test_stable_near_both_ends_against_60_digit_values',
                 _TK + 'test_g4_diverges_at_the_deepest_point_with_the_printed_909', _TK + 'test_ptb14_example_9_7_at_45_degrees',
                 _TWF + 'CrackFrontTests::test_adopted_kernel_and_the_printed_forms_beside_it', _TWF + 'CrackFrontTests::test_integrator_against_an_independent_quadrature']
_KERNEL_NOTE = ('Adopted by owner decision of 24 Oct 2026 (EDR-H72/H74, not an issued correction): M2 = (3 − M1)/3 in Eq. 9B.291 and 910 for the ηz coefficient of '
                'Eq. 9B.288, after an independent symbolic derivation (the printed M1/M3 solve the G0/G1 moment conditions only with that M2; G4 equals the exact '
                'moment, and stays finite at φ = π/2, only with 910). G2–G4 are evaluated in an algebraically equivalent form free of cancellation near π/2 '
                '(agreement with 60-digit arithmetic to 4e-16). Checked against exact moments at 0.5°–89.5°, PTB-14 Example 9.7 at 45° and the 9B.300 quadrature; '
                'the 2021 printed forms are evaluated beside it for comparison. The interior forms do not converge to the 9B.14.3 endpoint values (different '
                'weight-function shapes); the endpoints keep 9B.14.3. ' + _WF_REVIEW)
declare('clause', ['9B.14.4'], 'calculation', _WF, _KERNEL_TESTS, 'K at any 0 < φ < π/2 by Eqs. 9B.281–9B.300. ' + _KERNEL_NOTE)
declare('clause', ['9B.14.6'], 'guidance', _WF, [_TWF + 'EndpointIdentityTests::test_eqs_9b_264_9b_266_identities_and_9b_14_3_closed_forms'],
        'Stated: numerical integration methods are in the cited references [42]/[43]; this product integrates the entered piecewise-linear σ(x) in closed form segment by segment, '
        'which the quadrature check and the identities confirm (EDR-C71). ' + _WF_REVIEW)
declare('equation', ['9B.261', '9B.262', '9B.263', '9B.264', '9B.265', '9B.266'], 'calculation', _WF,
        [_TWF + 'EndpointIdentityTests::test_eqs_9b_264_9b_266_identities_and_9b_14_3_closed_forms', 'tests/test_weight_function.py::WeightFunctionIdentityTest::test_uniform_and_linear_identities_every_family'],
        'The weight-function integral, the endpoint weight functions and the uniform/linear reference solutions (identities to 1e-10). ' + _WF_REVIEW)
declare('equation', [f'9B.{n}' for n in range(267, 281)], 'calculation', _WF, [_TWF + 'EndpointIdentityTests::test_eqs_9b_264_9b_266_identities_and_9b_14_3_closed_forms',
                                                                             'tests/test_weight_function.py::WeightFunctionOracleTest::test_quartic_matches_the_plate_circ_and_sphere_calculators'],
        'M/N from G0/G1, the polynomial superposition and the G2–G4 closed forms, checked against the weight-function integrals and the tabulated-family calculators. ' + _WF_REVIEW)
declare('equation', [f'9B.{n}' for n in range(281, 301)], 'calculation', _WF, _KERNEL_TESTS, _KERNEL_NOTE)

# ---------------------------------------------------------------------------------------------------------------------
# Annex 9D.1–9D.6 — residual stress: scope, applicability, data, modifying factors, girth and seam welds (0.98.13; docs/ANNEX9D1_09813_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_R9D = ['backend/ffs/residual_9d.py', 'backend/ffs/properties.py', 'backend/ffs/models.py']
_T9D = 'tests/test_annex9d1_coverage.py::'
_9D_REVIEW = 'Independent review of the implementation remains.'
declare('clause', ['9D.1', '9D.1.1', '9D.1.2'], 'guidance', _R9D + ['backend/engineering_report.py'], ['tests/test_residual_9d.py::EngineTests::test_report_lists_the_annex_9d_record', 'tests/test_residual_9d.py::EngineTests::test_sif_equals_the_equivalent_polynomial_profile'],
        'Scope stated at the point of use: the Annex 9D distribution is the residual-stress input of the Part 9 assessment and feeds the plasticity interaction factor Φ through the residual K (9.4.3.2). ' + _9D_REVIEW)
declare('clause', ['9D.2', '9D.2.1'], 'guidance', _R9D, ['tests/test_residual_9d.py::ProfileTests::test_longitudinal_seam_eq_9d_22_with_effective_yield', 'tests/test_residual_9d.py::CornerJointTests::test_engine_and_report'],
        'The six joint configurations of 9D.2.1 (cylinder, sphere/head, storage tank, corner, tee, repair) are the selectable welds of the Annex 9D profile (9D.5–9D.12), for in-service and new joints alike. ' + _9D_REVIEW)
declare('clause', ['9D.2.3', '9D.2.4', '9D.2.5'], 'guidance', _R9D, [_T9D + 'DataAndHeatInputTests::test_eqs_9d_5_9d_6_classes_at_the_printed_thresholds', 'tests/test_residual_9d.py::ProfileTests::test_attenuation_with_distance_from_the_weld'],
        'Ferritic and stainless weldments (the weld material selects the heat-input reading of 9D.5.1(b)); single and double V joints without distinction; through-wall distributions with the in-plane attenuation of each clause applied by distance from the weld. ' + _9D_REVIEW)
declare('clause', ['9D.2.6'], 'calculation', _R9D, ['tests/test_residual_9d.py::ProfileTests::test_outside_reference_surface_mirrors_the_profile', 'tests/test_residual_9d.py::CornerJointTests::test_branch_connection_frames'],
        'The clause coordinate starts opposite the last pass (reference_surface) and is reflected through the wall into the assessment frame when needed; branch connections and tee welds from the weld toe. ' + _9D_REVIEW)
declare('clause', ['9D.2.7', '9D.2.8'], 'guidance', _R9D + ['backend/engineering_report.py'], [_T9D + 'AlternativeRouteTests::test_polynomial_residual_records_the_9d_2_7_or_9d_2_8_route'],
        'An alternative residual stress distribution (literature, measurement, experimental or numerical analysis) or a welding simulation is entered as a polynomial profile with its source and its route recorded; the clause conditions (documented assumptions, confirmation of a single literature source, conservative interpretation of a simulation) are printed with the record (EDR-C124). ' + _9D_REVIEW)
declare('clause', ['9D.3', '9D.3.1', '9D.3.2'], 'guidance', _R9D, [_T9D + 'DataAndHeatInputTests::test_eqs_9d_5_9d_6_classes_at_the_printed_thresholds', 'tests/test_cutoff_basis.py::HeatInputTests::test_table_9d_1_by_process'],
        'Required data (material, yield, thickness, weld type and joint configuration) are the inputs of the Annex 9D profile; the optional data (heat input, PWHT, pressure test) refine it when entered. ' + _9D_REVIEW)
declare('clause', ['9D.3.3'], 'calculation', _R9D, [_T9D + 'DistributionTests::test_effective_yield_pwht_and_seam_equations', 'tests/test_residual_9d.py::EngineTests::test_us_si_equivalence_with_actual_yield'],
        'σys_r = σys + 69 MPa / 10 ksi (Eqs. 9D.1/9D.2) from the specified minimum, or the actual yield when supplied. ' + _9D_REVIEW)
declare('clause', ['9D.4', '9D.4.1'], 'calculation', _R9D, [_T9D + 'DistributionTests::test_effective_yield_pwht_and_seam_equations', 'tests/test_residual_9d.py::ProfileTests::test_pwht_uniform_values'],
        'Uniform PWHT values 0.2σys_r (perpendicular, 9D.3) and 0.3σys_r (parallel, 9D.4) for every joint; as-welded unless PWHT is established; PWHT and pressure test never combined. ' + _9D_REVIEW)
declare('clause', ['9D.4.2'], 'calculation', _R9D, ['tests/test_levers_0890.py::ResidualAndCutoffTests::test_pressure_test_reduction'],
        'A quantified pressure-test reduction (factor and basis) applied to the as-welded distribution for a flaw that formed after the test; refused in combination with PWHT (EDR-E05). ' + _9D_REVIEW)
declare('clause', ['9D.5', '9D.5.1'], 'calculation', _R9D, [_T9D + 'DataAndHeatInputTests::test_eqs_9d_5_9d_6_classes_at_the_printed_thresholds', _T9D + 'DistributionTests::test_girth_parallel_by_thickness_and_perpendicular_attenuation_branches',
                                                        'tests/test_cutoff_basis.py::HeatInputTests::test_class_from_parameters_us_and_si'],
        'Girth weld, stress perpendicular to the seam: the heat-input class from q = I·V/u (9D.5/9D.6), q entered or Table 9D.1, the three distributions (9D.7–9D.9) and the attenuation of 9D.5.1(c) with the thin-wall reversal (9D.10–9D.13). ' + _9D_REVIEW)
declare('clause', ['9D.5.2'], 'calculation', _R9D, [_T9D + 'DistributionTests::test_girth_parallel_by_thickness_and_perpendicular_attenuation_branches', 'tests/test_residual_9d.py::ProfileTests::test_girth_weld_inside_value_by_thickness'],
        'Girth weld, stress parallel to the seam: Eqs. 9D.14–9D.19 by thickness with the 9D.20/9D.21 attenuation. ' + _9D_REVIEW)
declare('clause', ['9D.6', '9D.6.1', '9D.6.2'], 'calculation', _R9D, [_T9D + 'DistributionTests::test_effective_yield_pwht_and_seam_equations', 'tests/test_residual_9d.py::ProfileTests::test_longitudinal_seam_eq_9d_22_with_effective_yield',
                                                              'tests/test_residual_9d.py::ProfileTests::test_attenuation_with_distance_from_the_weld'],
        'Longitudinal seam: Eq. 9D.22 perpendicular with the 9D.23/9D.24 attenuation, Eq. 9D.25 parallel with 9D.26/9D.27. ' + _9D_REVIEW)
declare('equation', ['9D.1', '9D.2'], 'calculation', _R9D, [_T9D + 'DistributionTests::test_effective_yield_pwht_and_seam_equations'], 'Effective yield in SI and US. ' + _9D_REVIEW)
declare('equation', ['9D.3', '9D.4'], 'calculation', _R9D, [_T9D + 'DistributionTests::test_effective_yield_pwht_and_seam_equations'], 'Uniform PWHT values. ' + _9D_REVIEW)
declare('equation', ['9D.5', '9D.6'], 'calculation', _R9D, [_T9D + 'DataAndHeatInputTests::test_eqs_9d_5_9d_6_classes_at_the_printed_thresholds', 'tests/test_cutoff_basis.py::HeatInputTests::test_class_from_parameters_us_and_si'],
        'Linear heat input in SI (J/mm with mm/s) and US (kJ/in with in/min), by hand, with the class thresholds. ' + _9D_REVIEW)
declare('equation', ['9D.7', '9D.8', '9D.9'], 'calculation', _R9D, [_T9D + 'DataAndHeatInputTests::test_eqs_9d_5_9d_6_classes_at_the_printed_thresholds', 'tests/test_cutoff_basis.py::HeatInputTests::test_class_from_parameters_us_and_si'],
        'The high, medium and low heat-input distributions as printed. ' + _9D_REVIEW)
declare('equation', ['9D.10', '9D.11', '9D.12', '9D.13'], 'calculation', _R9D, [_T9D + 'DistributionTests::test_girth_parallel_by_thickness_and_perpendicular_attenuation_branches'],
        'The 9D.5.1(c) attenuation: full to w, linear to zero at 2√(rt) for t > 9.525 mm, or to −0.5σ at 2w and then to zero for thinner walls. ' + _9D_REVIEW)
declare('equation', [f'9D.{n}' for n in range(14, 22)], 'calculation', _R9D, [_T9D + 'DistributionTests::test_girth_parallel_by_thickness_and_perpendicular_attenuation_branches', 'tests/test_residual_9d.py::ProfileTests::test_girth_weld_inside_value_by_thickness'],
        'Girth weld parallel distribution by t* = t·Cul with its attenuation. ' + _9D_REVIEW)
declare('equation', ['9D.22', '9D.23', '9D.24', '9D.25', '9D.26', '9D.27'], 'calculation', _R9D, [_T9D + 'DistributionTests::test_effective_yield_pwht_and_seam_equations', 'tests/test_residual_9d.py::ProfileTests::test_attenuation_with_distance_from_the_weld'],
        'Seam distributions and attenuation. ' + _9D_REVIEW)
declare('table', ['9D.1', '9D.1M'], 'data', _R9D, [_T9D + 'DataAndHeatInputTests::test_table_9d_1_and_9d_1m_match_the_printed_tables', 'tests/test_cutoff_basis.py::HeatInputTests::test_table_9d_1_by_process'],
        'Heat input by welding process (SMAW, SAW, GTAW, GMAW; ferritic and stainless; average and upper bound) in kJ/in and J/mm, every printed value asserted; used when the procedure is unknown (9D.5.1(a)). Independent review remains.')

# ---------------------------------------------------------------------------------------------------------------------
# Annex 9D.7–9D.13, Tables and Figures — spheres and heads, storage tanks, corner joints, tee joints, repair welds, welding simulation
# (0.98.14; docs/ANNEX9D2_09814_INCREMENT.md)
# ---------------------------------------------------------------------------------------------------------------------
_T9D2 = 'tests/test_annex9d2_coverage.py::'
_RB = 'tests/test_residual_basis.py::'
declare('clause', ['9D.7', '9D.7.1', '9D.7.2', '9D.8', '9D.8.1', '9D.8.2'], 'calculation', _R9D, [_T9D2 + 'SphereTankTests::test_sphere_and_tank_readings_use_the_cylinder_equations', _RB + 'ButtWeldTests::test_sphere_and_tank_clause_readings'],
        'Spheres and heads: the girth equations (9D.5.1/9D.5.2) for circumferential welds with the chord radius rc in the 9D.5.1(c) attenuation, the seam equations (9D.6.1/9D.6.2) for meridional welds, each clause labelled with its cylinder source. ' + _9D_REVIEW)
declare('clause', ['9D.9'], 'calculation', _R9D, [_T9D2 + 'SphereTankTests::test_sphere_and_tank_readings_use_the_cylinder_equations', _RB + 'ButtWeldTests::test_sphere_and_tank_clause_readings'],
        'Storage tanks: the 9D.6 seam distributions for every course weld, vertical and horizontal. ' + _9D_REVIEW)
declare('clause', ['9D.10', '9D.10.1', '9D.10.1.1', '9D.10.1.2', '9D.10.2', '9D.10.2.1', '9D.10.2.2', '9D.10.3', '9D.10.3.1', '9D.10.3.2'], 'calculation', _R9D,
        [_T9D2 + 'CornerJointTests::test_eqs_9d_28_to_9d_44_by_hand', 'tests/test_residual_9d.py::CornerJointTests::test_eq_9d_28_shape', 'tests/test_residual_9d.py::CornerJointTests::test_attenuations'],
        'Corner joints at nozzles: Eq. 9D.28 (perpendicular) and 9D.36 (parallel) with the set-in, set-on and reinforcing-pad attenuations (9D.29–9D.44, Ls by 9D.31–9D.33); the pad sum rule of 9D.10.3.1(b) stated; the 9D.11 alternative for thick shells not applied (EDR-C53 family). ' + _9D_REVIEW)
declare('clause', ['9D.10.4', '9D.10.4.1', '9D.10.4.2'], 'calculation', _R9D, [_T9D2 + 'CornerJointTests::test_branch_connection_eqs_9d_45_to_9d_48', 'tests/test_residual_9d.py::CornerJointTests::test_branch_connection_frames'],
        'Piping branch connections: the ferritic quartics 9D.45/9D.47 printed from the fillet toe and re-expressed from the inside, the austenitic uniform 9D.46/9D.48, attenuation per 9D.10.1.1(b)/9D.10.2.1(b). ' + _9D_REVIEW)
declare('clause', ['9D.11', '9D.11.1', '9D.11.1.1', '9D.11.1.2', '9D.11.2', '9D.11.2.1', '9D.11.2.2'], 'calculation', _R9D,
        [_T9D2 + 'TeeAndRepairTests::test_tee_values_beta_and_attenuation_by_hand', _RB + 'TeeJointTests::test_two_piece_distribution_is_continuous_and_hits_the_printed_values', _RB + 'TeeJointTests::test_main_plate_values_by_thickness'],
        'Tee joints: main plate Eqs. 9D.49–9D.57 (two-piece, fitted over the thickness or the crack face) and stay plate 9D.60–9D.63 by thickness, the same distribution parallel to the weld, attenuation 9D.58/9D.59. ' + _9D_REVIEW)
declare('clause', ['9D.12', '9D.12.1', '9D.12.2'], 'calculation', _R9D, [_T9D2 + 'TeeAndRepairTests::test_repair_eqs_9d_64_9d_65', 'tests/test_repair_weld.py::RepairProfileTests::test_equations_9d64_9d65',
                                                                   'tests/test_repair_weld.py::OriginalModifiedTests::test_flaw_opposite_the_repair_and_girth_original'],
        'Repair welds: Eqs. 9D.64/9D.65 from the last repair pass for a dominant repair, the original distribution modified by yield over the repair depth otherwise, attenuation of the original joint; the same distribution parallel to the weld. ' + _9D_REVIEW)
declare('clause', ['9D.13', '9D.13.1', '9D.13.2'], 'guidance', _R9D + ['backend/engineering_report.py'], [_T9D2 + 'SimulationGuidanceTests::test_simulation_based_profile_carries_the_9d_13_conditions'],
        'The verification, validation and simplified-method conditions of 9D.13 are stated with every simulation-based residual profile (basis welding_simulation) and printed in the report; the product performs no simulation (EDR-C125). ' + _9D_REVIEW)
declare('clause', ['9D.16', '9D.17'], 'reference', _R9D, [_T9D2 + 'SimulationGuidanceTests::test_simulation_based_profile_carries_the_9d_13_conditions'],
        'Section headings for the Annex tables and figures (covered under their own identifiers).', status='reference_only')
declare('equation', ['9D.28', '9D.36'], 'calculation', _R9D, [_T9D2 + 'CornerJointTests::test_eqs_9d_28_to_9d_44_by_hand', 'tests/test_residual_9d.py::CornerJointTests::test_eq_9d_28_shape'],
        'Corner-joint distributions perpendicular (quartic) and parallel (uniform). ' + _9D_REVIEW)
declare('equation', [f'9D.{n}' for n in (29, 30, 31, 32, 33, 34, 35, 37, 38, 39, 40, 41, 42, 43, 44)], 'calculation', _R9D, [_T9D2 + 'CornerJointTests::test_eqs_9d_28_to_9d_44_by_hand', 'tests/test_residual_9d.py::CornerJointTests::test_attenuations'],
        'Corner-joint attenuations with Ls by rs/ts. ' + _9D_REVIEW)
declare('equation', ['9D.45', '9D.46', '9D.47', '9D.48'], 'calculation', _R9D, [_T9D2 + 'CornerJointTests::test_branch_connection_eqs_9d_45_to_9d_48', 'tests/test_residual_9d.py::CornerJointTests::test_branch_connection_frames'],
        'Branch-connection distributions, ferritic quartics and austenitic uniform. ' + _9D_REVIEW)
declare('equation', [f'9D.{n}' for n in range(49, 60)], 'calculation', _R9D, [_T9D2 + 'TeeAndRepairTests::test_tee_values_beta_and_attenuation_by_hand', _RB + 'TeeJointTests::test_two_piece_distribution_is_continuous_and_hits_the_printed_values'],
        'Tee-joint main-plate distribution, values by thickness and attenuation. ' + _9D_REVIEW)
declare('equation', ['9D.60', '9D.61', '9D.62', '9D.63'], 'calculation', _R9D, [_T9D2 + 'TeeAndRepairTests::test_tee_values_beta_and_attenuation_by_hand', _RB + 'TeeJointTests::test_profile_record_and_clause_labels'],
        'Stay-plate quartic with β by thickness. ' + _9D_REVIEW)
declare('equation', ['9D.64', '9D.65'], 'calculation', _R9D, [_T9D2 + 'TeeAndRepairTests::test_repair_eqs_9d_64_9d_65', 'tests/test_repair_weld.py::RepairProfileTests::test_equations_9d64_9d65'],
        'Repair-weld distribution from the last pass. ' + _9D_REVIEW)
declare('figure', ['9D.2', '9D.4', '9D.9', '9D.11', '9D.13', '9D.14', '9D.16'], 'figure', _R9D + ['web/app.js'],
        [_T9D2 + 'CornerJointTests::test_eqs_9d_28_to_9d_44_by_hand', 'tests/test_residual_9d.py::EngineTests::test_report_lists_the_annex_9d_record'],
        'The through-wall distributions these figures plot are drawn by the product as the resolved residual profile chart of the Material & stress view and listed in the report for every Annex 9D record (EDR-C125). ' + _9D_REVIEW)
declare('figure', ['9D.1', '9D.3', '9D.5', '9D.6', '9D.7', '9D.8', '9D.10', '9D.12', '9D.15'], 'guidance', _R9D,
        [_T9D2 + 'SphereTankTests::test_sphere_and_tank_readings_use_the_cylinder_equations', _T9D2 + 'CornerJointTests::test_eqs_9d_28_to_9d_44_by_hand', _T9D2 + 'TeeAndRepairTests::test_tee_values_beta_and_attenuation_by_hand'],
        'Weld-location, stress-direction and attenuation figures: their content is the weld, member and direction choices and the attenuation rules of the Annex 9D record, stated with every result; not drawn (EDR-C125). ' + _9D_REVIEW)

# ---------------------------------------------------------------------------------------------------------------------
# 0.98.15 — Annex 9F part I: Charpy V-notch data and fracture toughness parameters (9F.1–9F.3; EDR-C126)
# ---------------------------------------------------------------------------------------------------------------------
_CH = ['backend/ffs/charpy_9f.py', 'backend/ffs/toughness_9f.py', 'backend/ffs/models.py']
_TCH = 'tests/test_annex9f1_coverage.py::'
declare('clause', ['9F.1', '9F.2.1', '9F.3.1', '9F.3.3', '9F.3.3.1', '9F.3.3.2', '9F.3.3.3', '9F.3.4'], 'guidance', _CH, [_TCH + 'GuidanceTests::test_statements_cover_the_scope_definition_sampling_testing_and_estimation_clauses'],
        remaining='Statements recorded with every Charpy & toughness result; the Master Curve fit of more than ten results is Annex 9F.4 (0.98.16).')
declare('clause', ['9F.2'], 'guidance', _CH, [_TCH + 'GuidanceTests::test_statements_cover_the_scope_definition_sampling_testing_and_estimation_clauses'],
        remaining='Section heading; the 9F.2.1–9F.2.4 items are declared separately.')
declare('clause', ['9F.2.2'], 'calculation', _CH, [_TCH + 'SubsizeTests::test_plate_corrections_with_the_errata_sign', _TCH + 'SubsizeTests::test_pipeline_procedure_steps_1_to_6_by_hand',
                                                 _TCH + 'SubsizeTests::test_pipeline_procedure_derives_the_missing_quantities', 'tests/test_workbook_options.py::ToughnessTests::test_subsize_with_the_errata_sign'],
        remaining='(a) stated, (b) with the 9F.3/9F.4 sign of errata 23-879 item 16 (0.99.33; Eq. 9F.1 unchanged, EDR-D14 open), (c) the pipeline correlation in ft·lb, in and °F with the lower-shelf condition read as recorded in EDR-C126.')
declare('equation', ['9F.1', '9F.2', '9F.3', '9F.4'], 'calculation', _CH, [_TCH + 'SubsizeTests::test_plate_corrections_with_the_errata_sign', 'tests/test_workbook_options.py::ToughnessTests::test_subsize_with_the_errata_sign', 'tests/test_errata_09933.py::Errata23879Tests::test_subsize_shift_is_positive'], remaining='9F.3/9F.4 carry the errata 23-879 item 16 sign (0.99.33); independent review of the forms against the rendered pages; nothing here evaluates acceptance.')
declare('equation', [f'9F.{n}' for n in range(5, 14)], 'calculation', _CH, [_TCH + 'SubsizeTests::test_pipeline_procedure_steps_1_to_6_by_hand', _TCH + 'SubsizeTests::test_pipeline_procedure_derives_the_missing_quantities'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('clause', ['9F.2.3'], 'calculation', _CH + ['web/app.js'], [_TCH + 'TransitionCurveTests::test_fit_recovers_an_exact_tanh_curve', _TCH + 'TransitionCurveTests::test_inverse_temperatures_9f_19_to_9f_21'],
        remaining='Least-squares fit is the project method (the annex names no fitting procedure, EDR-C126).')
declare('equation', [f'9F.{n}' for n in range(14, 22)], 'calculation', _CH, [_TCH + 'TransitionCurveTests::test_fit_recovers_an_exact_tanh_curve', _TCH + 'TransitionCurveTests::test_inverse_temperatures_9f_19_to_9f_21'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('figure', ['9F.1'], 'figure', _CH + ['web/app.js'], [_TCH + 'TransitionCurveTests::test_fit_recovers_an_exact_tanh_curve'],
        remaining='Drawn as the fitted curve with the entered points and the D marker (Figure 9F.1 convention).')
declare('clause', ['9F.2.4', '9F.2.4.1'], 'guidance', _CH, [_TCH + 'GuidanceTests::test_statements_cover_the_scope_definition_sampling_testing_and_estimation_clauses', _TCH + 'ExemptionTests::test_tref_and_the_printed_level1_and_part12_forms'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('clause', ['9F.2.4.2', '9F.2.4.3'], 'calculation', _CH, [_TCH + 'ExemptionTests::test_tref_and_the_printed_level1_and_part12_forms', 'tests/test_workbook_options.py::ToughnessTests::test_charpy_transition_and_tref'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('clause', ['9F.2.4.4', '9F.2.4.5'], 'calculation', _CH + ['backend/ffs/level1.py'], [_TCH + 'ExemptionTests::test_tref_and_the_printed_level1_and_part12_forms', _TCH + 'ExemptionTests::test_table_9_2_is_reproduced_by_the_recorded_combination'],
        remaining='Printed form (shelves by 9F.61 and 9F.64–9F.67) does not reproduce Part 9 Table 9.2; the combination that does is recorded beside it (EDR-C126) for independent review.')
declare('equation', [f'9F.{n}' for n in range(22, 36)], 'calculation', _CH, [_TCH + 'ExemptionTests::test_tref_and_the_printed_level1_and_part12_forms', _TCH + 'ExemptionTests::test_table_9_2_is_reproduced_by_the_recorded_combination'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('clause', ['9F.3', '9F.3.2'], 'calculation', _CH, [_TCH + 'ParameterTests::test_k_from_j_and_ctod_9f_36_to_9f_39', _TCH + 'GuidanceTests::test_statements_cover_the_scope_definition_sampling_testing_and_estimation_clauses'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('equation', ['9F.36', '9F.37', '9F.38', '9F.39'], 'calculation', _CH, [_TCH + 'ParameterTests::test_k_from_j_and_ctod_9f_36_to_9f_39'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('clause', ['9F.3.5'], 'calculation', _CH, [_TCH + 'ParameterTests::test_viii_toughness_9f_40_to_9f_43', 'tests/test_workbook_options.py::ToughnessTests::test_asme_viii_test_data_and_upper_shelf_b'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('equation', ['9F.40', '9F.41', '9F.42', '9F.43'], 'calculation', _CH, [_TCH + 'ParameterTests::test_viii_toughness_9f_40_to_9f_43', 'tests/test_workbook_options.py::ToughnessTests::test_asme_viii_test_data_and_upper_shelf_b'], remaining='Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.')
declare('table', ['9F.1'], 'rule_check', _CH, [_TCH + 'ParameterTests::test_table_9f_1_equivalent_minimum_of_three'],
        remaining='Selection by count and the note 2 scatter check for three tests; similarity of the results (note 1) is the engineer\'s judgement.')
declare('table', ['9F.3', '9F.3M'], 'data', _CH + ['backend/ffs/tearing.py'], [_TCH + 'ParameterTests::test_table_9f_3_listing_matches_the_tearing_module', 'tests/test_level3.py::TableTests::test_table_9f3_us_and_si_rows_agree'],
        remaining='Typical values; actual J-R data are entered on the tearing tool when available.')

# ---------------------------------------------------------------------------------------------------------------------
# 0.98.16 — Annex 9F part II: fracture toughness estimation (9F.4; EDR-C127)
# ---------------------------------------------------------------------------------------------------------------------
_TE = ['backend/ffs/toughness_9f4.py', 'backend/ffs/master_curve.py', 'backend/ffs/t0_shifts.py', 'backend/ffs/properties.py', 'backend/ffs/models.py']
_TTE = 'tests/test_annex9f2_coverage.py::'
_TMC = 'tests/test_master_curve.py::'
_TLV = 'tests/test_levers_0890.py::'
_TE_REVIEW = 'Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.'
declare('clause', ['9F.4', '9F.4.1', '9F.4.2.1', '9F.4.3.1', '9F.4.3.4', '9F.4.4.1', '9F.4.5.1', '9F.4.6', '9F.4.6.1', '9F.4.6.3', '9F.4.7.1', '9F.4.10', '9F.4.10.1', '9F.4.10.2', '9F.4.10.4', '9F.4.11'],
        'guidance', _TE, [_TTE + 'GuidanceTests::test_statements_and_the_endpoint'],
        remaining='Statements recorded with every toughness-estimation result; the 9F.4.10.4 conditions are confirmed by the engineer.')
declare('clause', ['9F.4.2', '9F.4.2.2'], 'calculation', _TE, [_TTE + 'AsmeXiTests::test_curves_by_hand_truncation_and_reference_routes'],
        remaining='STEPs 1–4 with the 9F.4.2.1(e) truncation; the assessment route (properties.py, 9F.45/9F.47) is unchanged.')
declare('equation', ['9F.44', '9F.45', '9F.46', '9F.47'], 'calculation', _TE, [_TTE + 'AsmeXiTests::test_curves_by_hand_truncation_and_reference_routes'], remaining=_TE_REVIEW)
declare('figure', ['9F.3', '9F.3M'], 'figure', _TE + ['web/app.js'], [_TTE + 'AsmeXiTests::test_curves_by_hand_truncation_and_reference_routes'],
        remaining='Drawn as the truncated K_IC and K_IR curves against T − T_ref (Figure 9F.3 convention).')
declare('figure', ['9F.2'], 'guidance', _TE, [_TTE + 'GuidanceTests::test_statements_and_the_endpoint'],
        remaining='The indexing approach is stated (9F.4.2.1(a)); the schematic is not drawn.')
declare('clause', ['9F.4.3', '9F.4.3.2', '9F.4.3.3'], 'calculation', _TE, [_TTE + 'MasterCurveTests::test_weibull_median_and_prediction_consistency', _TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool',
                                                                          _TMC + 'EquationTests::test_kjc_by_hand_and_the_median_notes', _TMC + 'CharpyOptionTests::test_option_b_us_by_hand_both_beta_branches', _TMC + 'CharpyOptionTests::test_option_d_k_j_ctod_and_size_adjustment'],
        remaining='Options A–D and the prediction at P_f; the ASTM E1921 fit of more than ten results is outside the product (T0 is entered).')
declare('equation', ['9F.48', '9F.49', '9F.50', '9F.51', '9F.52', '9F.53'], 'calculation', _TE, [_TTE + 'MasterCurveTests::test_weibull_median_and_prediction_consistency'],
        remaining='Weibull forms evaluated as the consistency check of the 9F.84/9F.85 prediction (EDR-C127).')
declare('equation', [f'9F.{n}' for n in range(54, 60)], 'calculation', _TE, [_TMC + 'EquationTests::test_option_a_t0_constants_and_unit_consistency', _TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'], remaining=_TE_REVIEW)
declare('equation', [f'9F.{n}' for n in range(60, 76)], 'calculation', _TE, [_TMC + 'CharpyOptionTests::test_option_b_us_by_hand_both_beta_branches', _TMC + 'CharpyOptionTests::test_option_b_si_shear_area_duplex_and_upper_shelf_only',
                                                                             _TMC + 'CharpyOptionTests::test_option_b_recovers_an_exact_tanh_curve_when_c_is_known', _TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'],
        remaining='Option B/C forms; the printed β condition is read as C_V ≥ 28 J (20 ft·lb) (recorded in master_curve.py).')
declare('equation', [f'9F.{n}' for n in range(76, 83)], 'calculation', _TE, [_TMC + 'CharpyOptionTests::test_option_d_k_j_ctod_and_size_adjustment', _TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'], remaining=_TE_REVIEW)
declare('equation', ['9F.83', '9F.84', '9F.85'], 'calculation', _TE, [_TMC + 'EquationTests::test_kjc_by_hand_and_the_median_notes', _TMC + 'EquationTests::test_length_cap_probability_and_temperature_trends', _TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'], remaining=_TE_REVIEW)
declare('figure', ['9F.4'], 'figure', _TE + ['web/app.js'], [_TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'],
        remaining='Drawn as the median, 5 % and 95 % curves about T0 for the entered crack-front length (Figure 9F.4 convention).')
declare('clause', ['9F.4.4', '9F.4.4.2', '9F.4.9'], 'calculation', _TE, [_TTE + 'UpperShelfAndCapTests::test_options_a_b_and_eq_9f_126'],
        remaining='Options A and B and the 9F.126 cap; the assessment route (properties.py) keeps its own cap.')
declare('equation', [f'9F.{n}' for n in range(86, 93)] + ['9F.126'], 'calculation', _TE, [_TTE + 'UpperShelfAndCapTests::test_options_a_b_and_eq_9f_126'],
        remaining='Option B prints X̄ ≤ 15 / J ≤ 150 where 9F.4.2.1(e) prints X̄ ≤ 12 / J ≤ 120; both limits are recorded (EDR-C127).')
declare('clause', ['9F.4.5', '9F.4.5.2', '9F.4.5.3'], 'calculation', _TE, [_TLV + 'EquationTests::test_dynamic_and_arrest_shifts_agree_between_unit_systems', _TLV + 'MasterCurveTests::test_adjustments_lower_the_toughness_and_are_recorded', _TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'],
        remaining='T0 shifts for dynamic loading and crack arrest (EDR-D12 order of adjustments).')
declare('equation', [f'9F.{n}' for n in range(93, 103)], 'calculation', _TE, [_TLV + 'EquationTests::test_dynamic_and_arrest_shifts_agree_between_unit_systems', _TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'], remaining=_TE_REVIEW)
declare('figure', ['9F.5'], 'figure', _TE + ['web/app.js'], [_TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'],
        remaining='Drawn as the static and shifted (dynamic or arrest) 5 % curves when an adjustment is selected (Figure 9F.5 convention).')
declare('clause', ['9F.4.6.2'], 'calculation', _TE, [_TLV + 'MasterCurveTests::test_hydrogen_rules', _TTE + 'GuidanceTests::test_statements_and_the_endpoint'],
        remaining='Hydrogen shift or arrest toughness by material; the flaw-assessment cautions (b) are stated.')
declare('equation', ['9F.103', '9F.104', '9F.105', '9F.106'], 'calculation', _TE, [_TLV + 'MasterCurveTests::test_hydrogen_rules'], remaining=_TE_REVIEW)
declare('clause', ['9F.4.7', '9F.4.7.2', '9F.4.7.3'], 'calculation', _TE, [_TLV + 'EquationTests::test_temper_embrittlement_correlations', _TTE + 'MasterCurveTests::test_t0_options_and_adjustments_through_the_tool'],
        remaining='T0 from the chemistry parameters with the 9F.4.7.1 rule (the lower toughness governs).')
declare('equation', [f'9F.{n}' for n in range(107, 122)], 'calculation', _TE, [_TLV + 'EquationTests::test_temper_embrittlement_correlations'], remaining=_TE_REVIEW)
declare('clause', ['9F.4.8'], 'calculation', _TE, [_TTE + 'OtherBlockTests::test_electroslag_9f_122_to_9f_125'],
        remaining='T_54J = FATT − 7 °C assumed and compared with the reported 170 °C limit; T0 by 9F.74/9F.75 with the Level 2 ΔT0.')
declare('equation', ['9F.122', '9F.123', '9F.124', '9F.125'], 'calculation', _TE, [_TTE + 'OtherBlockTests::test_electroslag_9f_122_to_9f_125'], remaining=_TE_REVIEW)
declare('clause', ['9F.4.10.3'], 'calculation', _TE, [_TTE + 'OtherBlockTests::test_warm_prestress_9f_127_to_9f_129'],
        remaining='K_f from K_1-WPS, K_2 and K_mat as printed; the stress intensity factors are entered, not computed here.')
declare('equation', ['9F.127', '9F.128', '9F.129'], 'calculation', _TE, [_TTE + 'OtherBlockTests::test_warm_prestress_9f_127_to_9f_129'], remaining=_TE_REVIEW)
declare('figure', ['9F.6'], 'guidance', _TE, [_TTE + 'GuidanceTests::test_statements_and_the_endpoint'],
        remaining='The LCF and LUCF transients are stated (9F.4.10.1/9F.4.10.2); the schematic is not drawn.')
declare('clause', ['9F.4.12'], 'calculation', _TE, [_TTE + 'OtherBlockTests::test_table_9f_2_values_interpolation_and_conversion'],
        remaining='Table 9F.2 values with the note 3 interpolation and the 9F.36 conversion; the assessment route (properties.py) keeps its own lookup.')
declare('table', ['9F.2', '9F.2M'], 'data', _TE, [_TTE + 'OtherBlockTests::test_table_9f_2_values_interpolation_and_conversion'],
        remaining='J_c and dJ/da columns transcribed from the rendered page (PDF 917); independent transcription check remains.')
declare('clause', ['9F.4.13'], 'calculation', _TE + ['backend/ffs/tearing.py'], [_TTE + 'OtherBlockTests::test_jr_curve_9f_130_to_9f_133'],
        remaining='Charpy-based J-R curve; Table 9F.3 data are listed on the Charpy tool and used on the tearing tool.')
declare('equation', ['9F.130', '9F.131', '9F.132', '9F.133'], 'calculation', _TE, [_TTE + 'OtherBlockTests::test_jr_curve_9f_130_to_9f_133'], remaining=_TE_REVIEW)

# ---------------------------------------------------------------------------------------------------------------------
# 0.98.17 — Annex 9F part III: crack growth laws and material data (9F.5; EDR-C128)
# ---------------------------------------------------------------------------------------------------------------------
_GL = ['backend/ffs/growth_laws_9f5.py', 'backend/ffs/crack_growth.py', 'backend/ffs/remaining_life.py', 'backend/ffs/models.py']
_TGL = 'tests/test_annex9f3_coverage.py::'
_TCG = 'tests/test_crack_growth.py::'
_TRL = 'tests/test_remaining_life.py::RemainingLifeTest::'
_GL_REVIEW = 'Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance.'
declare('clause', ['9F.5', '9F.5.1', '9F.5.1.1', '9F.5.1.2', '9F.5.1.3', '9F.5.1.4', '9F.5.2.1', '9F.5.2.9', '9F.5.3', '9F.5.3.1', '9F.5.3.2', '9F.5.3.3', '9F.5.3.4', '9F.5.3.10', '9F.5.4.2', '9F.5.6'],
        'guidance', _GL, [_TGL + 'TimeConversionAndGuidanceTests::test_sweep_statements_and_endpoint'],
        remaining='Statements recorded with every crack-growth-law result; the VIII-3, XI, RSE-M and NASGRO data sets are stated, not reproduced.')
declare('clause', ['9F.5.2', '9F.5.2.2', '9F.5.2.3', '9F.5.2.4'], 'calculation', _GL, [_TGL + 'ParisFamilyTests::test_paris_threshold_temperature_and_welded_forms_by_hand', _TGL + 'ParisFamilyTests::test_walker_forms_agree', _TCG + 'LawTests::test_rates_and_thresholds'],
        remaining='Since 0.99.11 the growth and remaining-life forms also take the temperature-adjusted and further printed laws through annex_law (EDR-H50); data selection and review remain.')
declare('equation', ['9F.134', '9F.135', '9F.136', '9F.137', '9F.138', '9F.139', '9F.140', '9F.141', '9F.142', '9F.143'], 'calculation', _GL,
        [_TGL + 'ParisFamilyTests::test_paris_threshold_temperature_and_welded_forms_by_hand', _TCG + 'LawTests::test_rates_and_thresholds'], remaining=_GL_REVIEW)
declare('equation', ['9F.144', '9F.145', '9F.146', '9F.147', '9F.148'], 'calculation', _GL, [_TGL + 'ParisFamilyTests::test_walker_forms_agree', _TCG + 'LawTests::test_rates_and_thresholds'],
        remaining='The three printed ΔK_eff forms are reported together and agree for K_max = ΔK/(1 − R).')
declare('clause', ['9F.5.2.5', '9F.5.2.6', '9F.5.2.7', '9F.5.2.8'], 'calculation', _GL, ['tests/test_annex_growth_law.py::AnnexGrowthLawTests::test_every_further_law_grows_with_the_laws_tool_rate', _TGL + 'ParisFamilyTests::test_bilinear_and_trilinear_stages', _TGL + 'ParisFamilyTests::test_forman_nasgro_and_collipriest_by_hand'],
        remaining='Evaluated at an entered ΔK in the helper tool and, since 0.99.11, at every step of the growth and remaining-life integrations (EDR-H50); NASGRO closure f entered; the Collipriest factor a is an input (EDR-C128).')
declare('equation', ['9F.149', '9F.150', '9F.151'], 'calculation', _GL, [_TGL + 'ParisFamilyTests::test_bilinear_and_trilinear_stages'], remaining=_GL_REVIEW)
declare('equation', ['9F.152', '9F.153', '9F.154', '9F.155'], 'calculation', _GL, [_TGL + 'ParisFamilyTests::test_forman_nasgro_and_collipriest_by_hand'],
        remaining='Collipriest 9F.155 as printed with its undefined factor a (input, default 1); recorded for review (EDR-C128).')
declare('clause', ['9F.5.3.5', '9F.5.3.6'], 'data', _GL, [_TCG + 'LawTests::test_presets_match_printed_tables_and_convert_consistently', _TGL + 'DataAndEnvironmentTests::test_tables_9f_6_to_9f_9_and_the_existing_presets'], remaining=_GL_REVIEW)
declare('clause', ['9F.5.3.7', '9F.5.3.8'], 'data', _GL, [_TGL + 'DataAndEnvironmentTests::test_tables_9f_6_to_9f_9_and_the_existing_presets'],
        remaining='Tables 9F.6–9F.8 listed; the Table 9F.6 US/SI comment difference is recorded (EDR-C128).')
declare('clause', ['9F.5.3.9'], 'calculation', _GL, [_TGL + 'DataAndEnvironmentTests::test_pipeline_crude_oil_9f_156_to_9f_169', _TGL + 'DataAndEnvironmentTests::test_tables_9f_6_to_9f_9_and_the_existing_presets'],
        remaining='Printed in SI only; refused in US units; Table 9F.9 listed with the 1.51-11 misprint read as 1.51E-11.')
declare('equation', [f'9F.{n}' for n in range(156, 170)], 'calculation', _GL, [_TGL + 'DataAndEnvironmentTests::test_pipeline_crude_oil_9f_156_to_9f_169'], remaining=_GL_REVIEW)
declare('clause', ['9F.5.4', '9F.5.4.1'], 'calculation', _GL, [_TGL + 'DataAndEnvironmentTests::test_b31_12_hydrogen_9f_170_and_table_9f_10'], remaining='R < 0.5 applicability warned, not enforced.')
declare('equation', ['9F.170'], 'calculation', _GL, [_TGL + 'DataAndEnvironmentTests::test_b31_12_hydrogen_9f_170_and_table_9f_10'], remaining=_GL_REVIEW)
declare('clause', ['9F.5.5'], 'calculation', _GL, [_TGL + 'TimeConversionAndGuidanceTests::test_time_dependent_laws_9f_171_to_9f_174', _TRL + 'test_eq_9f172_matches_the_closed_form', _TRL + 'test_hac_stops_at_kic_h'],
        remaining='Helper evaluation at an entered K; the remaining-life engine integrates the same laws (EDR-C32 to EDR-C35).')
declare('equation', ['9F.171', '9F.172', '9F.173', '9F.174'], 'calculation', _GL, [_TGL + 'TimeConversionAndGuidanceTests::test_time_dependent_laws_9f_171_to_9f_174', _TRL + 'test_eq_9f172_matches_the_closed_form',
                                                                                 _TRL + 'test_eq_9f173_constant_rate_and_threshold', _TRL + 'test_eq_9f171_with_n_zero_equals_9f173', _TRL + 'test_hac_stops_at_kic_h'], remaining=_GL_REVIEW)
declare('clause', ['9F.5.7', '9F.5.7.1', '9F.5.7.2'], 'calculation', _GL, [_TGL + 'TimeConversionAndGuidanceTests::test_unit_conversion_reproduces_the_printed_table_pairs'],
        remaining='F_A = 25.4 and F_B = 1.0988 between the US and SI systems; other unit pairs are not offered.')
declare('equation', ['9F.175', '9F.176', '9F.177', '9F.178'], 'calculation', _GL, [_TGL + 'TimeConversionAndGuidanceTests::test_unit_conversion_reproduces_the_printed_table_pairs'], remaining=_GL_REVIEW)
declare('table', ['9F.6', '9F.6M', '9F.7', '9F.7M', '9F.8', '9F.8M', '9F.9', '9F.9M', '9F.10', '9F.10M'], 'data', _GL, [_TGL + 'DataAndEnvironmentTests::test_tables_9f_6_to_9f_9_and_the_existing_presets', _TGL + 'DataAndEnvironmentTests::test_b31_12_hydrogen_9f_170_and_table_9f_10'],
        remaining='Transcribed from the rendered pages (PDF 921–928) and checked US ↔ SI through Eq. 9F.176; independent transcription check remains.')
declare('figure', ['9F.7'], 'figure', _GL + ['web/app.js'], [_TGL + 'TimeConversionAndGuidanceTests::test_sweep_statements_and_endpoint'],
        remaining='Drawn as da/dN against ΔK (log-log) for the entered law and R (Figure 9F.7 convention).')
declare('figure', ['9F.8', '9F.9'], 'guidance', _GL, [_TGL + 'TimeConversionAndGuidanceTests::test_sweep_statements_and_endpoint'],
        remaining='The SCC/HAC and corrosion-fatigue behaviours are stated (9F.5.1.2–9F.5.1.4); the schematics are not drawn.')

# ---------------------------------------------------------------------------------------------------------------------
# 0.98.18 — Annex 9A validation records and the annex index headings; closure of the annex coverage plan (EDR-C129)
# ---------------------------------------------------------------------------------------------------------------------
_VR = ['scripts/build_validation_records.py', 'docs/ANNEX9A_VALIDATION_RECORDS.md']
_TVR = 'tests/test_validation_records.py::ValidationRecordsTests::'
declare('clause', ['9A.1'], 'reference', _VR, [_TVR + 'test_records_are_current_and_cover_every_package'],
        remaining='The source\'s FAD validation statement is quoted in the generated record; the product\'s per-method validation is implementation verification pending independent review (EDR-C129).', status='reference_only')
declare('clause', ['9A.2'], 'reference', _VR, [_TVR + 'test_records_are_current_and_cover_every_package'],
        remaining='Annex 9A references listed by the source; linked from the validation record, not reproduced.', status='reference_only')
declare('clause', ['9B.17', '9C.17', '9F.8'], 'reference', _VR, [_TVR + 'test_annex_index_headings_are_reference_entries_and_nothing_is_open'],
        remaining='"Tables" index heading: every table of the annex is declared individually (data mode); the heading itself carries no procedure.', status='reference_only')
declare('clause', ['9B.18', '9C.18', '9F.9'], 'reference', _VR, [_TVR + 'test_annex_index_headings_are_reference_entries_and_nothing_is_open'],
        remaining='"Figures" index heading: every figure of the annex is declared individually (figure or guidance mode); the heading itself carries no procedure.', status='reference_only')


# ---------------------------------------------------------------------------------------------------------------------
# Part 9 (0.99.14, EDR-H53; docs/PART9_COMPLETION_PLAN.md): the Level 2 and FAD equations mapped to the code, the Figure 9.19 note 4
# curve, the Figure 9.20 locus and the headings. The procedure clauses follow in 0.99.15–0.99.21.
# ---------------------------------------------------------------------------------------------------------------------
_P9_REVIEW = 'Independent review and engineering qualification remain.'
_P9_EQ = 'tests/test_part9_equations.py::'
declare('equation', ['9.11', '9.12', '9.13', '9.14', '9.15', '9.16', '9.17', '9.18'], 'calculation', ['backend/ffs/fad.py', 'backend/ffs/engine.py'],
        [_P9_EQ + 'LevelTwoEquationTests::test_eqs_9_11_to_9_18_by_hand_at_both_points'],
        'STEPs 7–11 of 9.4.3.2 at the deepest point and the surface point with the plane-strain/plane-stress choice per point and Table 9.3 ξ; '
        'checked by hand from the printed forms. STEPs 8/9: a negative K_I^P or combined K_I^SR is set to zero for the FAD in every route (0.99.23, EDR-H62). ' + _P9_REVIEW)
declare('equation', ['9.19', '9.20'], 'calculation', ['backend/ffs/material_fad.py', 'backend/ffs/fad.py'],
        ['tests/test_material_fad.py::CurveMathTests::test_kr_reproduces_equation_9_19_assembled_independently',
         'tests/test_material_fad.py::CurveMathTests::test_endpoints_cutoff_and_coverage'],
        'Level 3 Method B material-specific FAD from the entered engineering stress–strain curve converted to true values (Annex 2E). ' + _P9_REVIEW)
declare('equation', ['9.22'], 'calculation', ['backend/ffs/fad.py'], [_P9_EQ + 'LevelTwoEquationTests::test_eq_9_22_printed_form'],
        'The general FAD curve used by every route and tool, with the Figure 9.19 note 2 cut-off menu and note 3 redundancy extension. ' + _P9_REVIEW)
declare('equation', ['9.23'], 'calculation', ['backend/ffs/fad.py', 'backend/engineering_report.py'],
        [_P9_EQ + 'AlternativeCurveTests::test_eq_9_23_with_lr_max_one', _P9_EQ + 'AlternativeCurveTests::test_eq_9_23_refusals'],
        'Figure 9.19 note 4 alternative, selectable only with Lr,max = 1.0 and not with the Method B curve; the envelope, status, load-case utilisation '
        'and report use it. ' + _P9_REVIEW)
declare('figure', ['9.19'], 'figure', ['backend/figures.py', 'backend/engineering_report.py'],
        [_P9_EQ + 'AlternativeCurveTests::test_eq_9_23_in_the_engineering_report'],
        'The FAD is drawn for every run (Eq. 9.22, Eq. 9.23 or the archived Method B curve) with the cut-off and the assessment points. ' + _P9_REVIEW)
declare('figure', ['9.20'], 'figure', ['backend/engineering_report.py', 'backend/ffs/tearing.py'],
        [_P9_EQ + 'TearingLocusTests::test_figure_9_20_locus_is_drawn'],
        'Figure 9.20(a): the Method D assessment points numbered by crack extension on the FAD of the run; the outcome is classified per Figure 9.20(b). ' + _P9_REVIEW)
declare('clause', ['9.1', '9.2', '9.3', '9.3.1', '9.3.2', '9.3.3', '9.3.4', '9.3.5', '9.3.7', '9.4', '9.4.1', '9.5', '9.5.1', '9.6', '9.7', '9.11', '9.12'],
        'reference', ['backend/ffs/coverage_map.py'], [_P9_EQ + 'HeadingTests::test_part9_headings_are_references_to_mapped_sub_items'],
        'Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually.', status='reference_only')

# Part 9 scope (0.99.15, EDR-H54): 9.1 and 9.2.
_SC = 'tests/test_part9_scope.py::ScopeTests::'
_AP = ['backend/ffs/applicability.py', 'backend/engineering_report.py']
declare('clause', ['9.1.1', '9.1.2', '9.1.5', '9.4.1.2'], 'guidance', _AP, [_SC + 'test_basis_statements_and_report'],
        'Stated with every assessment (applicability record and engineering report). 9.1.5: the Annex 9J Level 2 MAT procedure is not implemented; '
        'the Part 3 brittle fracture check of the component tool is separate. ' + _P9_REVIEW)
declare('clause', ['9.1.3', '9.1.4'], 'rule_check', _AP, [_SC + 'test_declared_scope_and_mechanism_consistency', _SC + 'test_exclusions_block_calculation'],
        'Flaw type declared (crack, lack of fusion or penetration, groove-like corrosion, branched environmental cracking, volumetric flaw treated as planar); '
        'the evidence is the engineer\'s. ' + _P9_REVIEW)
declare('clause', ['9.1.6'], 'rule_check', _AP, [_SC + 'test_declared_scope_and_mechanism_consistency', _SC + 'test_exclusions_block_calculation'],
        'Damage mechanism (Annex 2B categories) with the five consequences of 9.1.6(b); a growing mechanism declared with no growth is flagged; '
        'environmental cracking needs a predominant crack, and none identifiable blocks (9.1.6(c)). Annex 2B itself is not reproduced. ' + _P9_REVIEW)
declare('clause', ['9.2.1', '9.2.4'], 'rule_check', _AP, [_SC + 'test_exclusions_block_calculation'],
        'A component not designed to a recognized code (9.2.1) and a notch at the base of a groove-like flaw (9.2.4, Part 12) are declared exclusions that block calculation. ' + _P9_REVIEW)
declare('clause', ['9.2.2'], 'rule_check', ['backend/ffs/applicability.py', 'backend/ffs/level1.py'],
        ['tests/test_eligibility.py::Part9ConditionTests::test_unknown_met_and_failed_declarations', _SC + 'test_growing_flaw_goes_to_level_3_with_remaining_life'],
        '(a)–(d) are blocking declarations, (d) satisfied for a growing flaw only with the 9.5.1 remaining-life evaluation and the Level 3 record; (e)(1) is '
        'checked literally (9.4.3.1 cross-reference, applied by owner policy EDR-H73); the Level 1 tool checks (e)(1)–(3) numerically where its inputs '
        'allow. ' + _P9_REVIEW)
# 0.99.34 (EDR-H73): the 9.4.3.1 cross-reference applied literally by owner policy; one verdict drives the checks, summary and level outcome.
declare('clause', ['9.4.3.1'], 'rule_check', ['backend/ffs/applicability.py', 'backend/ffs/engine.py', 'backend/reports.py'],
        ['tests/test_eligibility.py::LiteralLevel2PolicyTests::test_each_limit_on_both_sides_decides_the_verdict',
         'tests/test_eligibility.py::LiteralLevel2PolicyTests::test_si_and_us_agree_away_from_the_printed_rounding',
         'tests/test_eligibility.py::LiteralLevel2PolicyTests::test_unrecorded_lmsd_is_indeterminate_not_eligible',
         'tests/test_eligibility.py::LiteralLevel2PolicyTests::test_level_3_record_or_level_1_declaration_takes_the_level_2_verdict_out',
         'tests/test_eligibility.py::LiteralCrossReferenceTests::test_literal_failure_is_visible_but_does_not_block_or_change_numbers'],
        'The 9.2.2(e)(1) limits apply to Level 2 literally (owner policy 24 Oct 2026, EDR-H73, pending PE confirmation; not an issued '
        'interpretation): eligible, not eligible (Level 3 Assessment required, the Level 2 FAD shown for information) or indeterminate '
        '(a limit not recorded); a Level 3 record or a Level 1 declaration takes the Level 2 verdict out. ' + _P9_REVIEW)
declare('clause', ['9.2.3'], 'rule_check', _AP, [_SC + 'test_level_3_indicated_by_gradients', _SC + 'test_growing_flaw_goes_to_level_3_with_remaining_life'],
        'Level 3 is indicated by growth or a remaining-life evaluation (b), declared gradients (c) or a failed 9.2.2(a)–(c) condition, and is satisfied by the '
        'Level 3 record; (a) advanced stress analysis is the engineer\'s judgement. ' + _P9_REVIEW)

# Data requirements and the Table 9.1 datasheet (0.99.16, EDR-H55): 9.3.1–9.3.5.
_DS = 'tests/test_datasheet.py::'
_DSF = ['backend/datasheet.py', 'backend/workspace_models.py', 'backend/engineering_report.py']
declare('table', ['9.1'], 'data', _DSF, [_DS + 'DatasheetModelTests::test_basis_shape_and_validation', _DS + 'DatasheetWorkflowTests::test_api_draft_run_and_report'],
        'The Level 1 and Level 2 items are recorded with the assessment basis; values the calculation carries are shown from it; completeness by level '
        'in the API, the Basis tab and the engineering report. ' + _P9_REVIEW)
declare('clause', ['9.3.1.1', '9.3.1.2', '9.3.1.3'], 'rule_check', _DSF,
        [_DS + 'DatasheetModelTests::test_completeness_by_level_and_conditions', _DS + 'DatasheetWorkflowTests::test_api_draft_run_and_report'],
        'Completeness of the Level 1 data and of the Level 2/3 data with the uncertainty treatment of 9.3.1.2 (sensitivity, partial safety factors '
        'or probabilistic) recorded; 9.3.1.3 printed "Table 9.2" read as the Table 9.1 datasheet (EDR-H55). Documentation check, never blocking. ' + _P9_REVIEW)
declare('clause', ['9.3.2.1', '9.3.2.2', '9.3.3.1', '9.3.3.2'], 'guidance', _DSF, [_DS + 'DatasheetModelTests::test_completeness_by_level_and_conditions'],
        'Design data (code, material specifications, MAWP, design conditions; geometry from the calculation and the solution route) and the five '
        'history determinations of 9.3.3.2(a)–(e) recorded; Part 2 (2.3.1, 2.3.2) itself is not reproduced. ' + _P9_REVIEW)
declare('clause', ['9.3.4.1', '9.3.4.2', '9.3.4.3'], 'rule_check', _DSF + ['backend/ffs/engine.py'],
        [_DS + 'DatasheetModelTests::test_completeness_by_level_and_conditions'],
        'Load cases with pressure and temperature run in the engine (load cases, 0.87.0); the stress computation method, linearization per VIII-2 Part 5, '
        'elastic-plastic use only for a flaw after loading and joint efficiency 1.0 (9.3.4.2(b)–(e)) and the classification of secondary stresses (9.3.4.3(b)) '
        'are recorded, with notes when a choice departs from the clause. Primary, secondary and residual inputs remain separate in the engine. ' + _P9_REVIEW)
declare('clause', ['9.3.5.1', '9.3.5.2', '9.3.5.3', '9.3.5.4'], 'rule_check', _DSF,
        [_DS + 'DatasheetModelTests::test_completeness_by_level_and_conditions'],
        'Strength basis with the residual-stress yield basis of 9.3.5.1(b) checked, strength adjustments, toughness basis and degradation, the growth model '
        'required when remaining life is evaluated, and the source of physical constants. Annex 2E is not reproduced. ' + _P9_REVIEW)

# Characterization and inspection (0.99.17, EDR-H56): 9.3.6, 9.3.7, Eqs. 9.1–9.10, Figures 9.1–9.9.
_CH = 'tests/test_characterization_09917.py::'
_CHF = ['backend/ffs/characterization.py', 'backend/ffs/multiple_flaws.py']
declare('clause', ['9.3.6', '9.3.6.1'], 'guidance', _CHF, [_CH + 'BranchedAndInspectionTests::test_branched_network_depth'],
        'The idealization rules are applied as listed below; the 9.3.6.1 statement (Level 3 may model flaws explicitly by FEA) is recorded with every '
        'characterization. ' + _P9_REVIEW)
declare('clause', ['9.3.6.2', '9.3.6.3'], 'calculation', ['backend/ffs/characterization.py'],
        [_CH + 'BranchedAndInspectionTests::test_branched_network_depth'],
        'Length: principal plane, Option 1, Option 2 (Eqs. 9.1–9.4). Depth: measured, oblique (Eqs. 9.6/9.7), default surface depth (Eq. 9.5) and the '
        'through-wall default with its note. ' + _P9_REVIEW)
declare('clause', ['9.3.6.4'], 'calculation', ['backend/ffs/characterization.py'], [_CH + 'BranchedAndInspectionTests::test_branched_network_depth'],
        'Branched network: the rectangle length with the 9.3.6.2 length methods and a = 1.2·a0 (Figure 9.6(d)). Drawing the rectangle is the engineer\'s. ' + _P9_REVIEW)
declare('clause', ['9.3.6.5'], 'calculation', ['backend/ffs/multiple_flaws.py', 'backend/ffs/characterization.py'],
        [_CH + 'GroupingTests::test_embedded_pairs_use_their_half_height', _CH + 'GroupingTests::test_stacked_and_nonaligned_flaws'],
        'Surface and embedded flaws: coplanar alignment (0.5 in / 13 mm), overlap after projection, the Figure 9.8(b) aligned and 9.8(c) nonaligned '
        'combination limits, pairs tested on their own dimensions. Clad-interface surfaces are treated like the pressure-retaining surface; the '
        '9.3.6.5(d) explicit-solution alternative is the engineer\'s. ' + _P9_REVIEW)
declare('clause', ['9.3.6.6'], 'calculation', _CHF + ['backend/ffs/applicability.py'],
        [_CH + 'RecategorizationTests::test_eqs_9_8_and_9_9', _CH + 'RecategorizationTests::test_embedded_route_check'],
        'Embedded → surface (shall when d < 0.4a, may otherwise; Eqs. 9.8/9.9) in grouping and as a check on the embedded route; surface → through-wall '
        'for a/t > 0.8 (Eq. 9.10). The 9.3.6.6(b)(2)(ii) interpolation alternative between the a/t = 0.8 surface flaw and the through-wall flaw is not implemented. ' + _P9_REVIEW)
declare('equation', ['9.1', '9.2', '9.3', '9.4', '9.5', '9.6', '9.7', '9.10'], 'calculation', ['backend/ffs/characterization.py'],
        [_CH + 'BranchedAndInspectionTests::test_branched_network_depth'],
        'Evaluated in the characterization step for a single surface flaw, a branched network and each flaw of a group (checked by hand in '
        'tests/test_characterization.py). ' + _P9_REVIEW)
declare('equation', ['9.8', '9.9'], 'calculation', _CHF, [_CH + 'RecategorizationTests::test_eqs_9_8_and_9_9', _CH + 'GroupingTests::test_near_surface_embedded_flaw_is_recategorized_first'],
        '2c_s = 2c_b + 2d and a_s = 2a_b + d (Figure 9.9(a)) in grouping and in the embedded-route check. ' + _P9_REVIEW)
declare('figure', ['9.2', '9.3', '9.4', '9.5', '9.6', '9.7', '9.8', '9.9'], 'calculation', _CHF,
        [_CH + 'GroupingTests::test_stacked_and_nonaligned_flaws', _CH + 'BranchedAndInspectionTests::test_branched_network_depth'],
        'The procedures these figures show are computed: Option 2 length (9.2/9.3), oblique depth (9.4/9.5), branched network (9.6), multiple flaws and '
        'the combination criteria (9.7/9.8), recategorization (9.9). ' + _P9_REVIEW)
declare('figure', ['9.1'], 'reference', ['backend/figures.py'], [_CH + 'BranchedAndInspectionTests::test_branched_network_depth'],
        'Nomenclature and idealized shapes; each route draws its flaw geometry with these symbols.', status='reference_only')
declare('clause', ['9.3.7.1', '9.3.7.2', '9.3.7.3', '9.3.7.4', '9.3.7.5'], 'rule_check', ['backend/datasheet.py'],
        [_CH + 'BranchedAndInspectionTests::test_inspection_notes', 'tests/test_datasheet.py::DatasheetModelTests::test_completeness_by_level_and_conditions'],
        'Inspection methods for length, depth and depth below surface, sizing uncertainty and uninspectable regions recorded in the datasheet; notes when '
        'length is sized visually (9.3.7.3), depth is not sized by UT (9.3.7.4) or a region could not be inspected (9.3.7.5). NDE qualification is the '
        'engineer\'s. ' + _P9_REVIEW)

# Assessment levels, actions and the limiting flaw size (0.99.18, EDR-H57): 9.4.
_LV = 'tests/test_part9_levels.py::'
_LVF = ['backend/ffs/engine.py', 'backend/ffs/applicability.py', 'backend/engineering_report.py']
declare('clause', ['9.4.1.1'], 'guidance', _LVF, [_LV + 'LevelOutcomeTests::test_criterion_and_actions', _LV + 'LevelOutcomeTests::test_level_1_by_the_level_2_calculation'],
        'Level 1 (screening tool, or the Level 2 calculation within 9.2.2(e)(1)), Level 2 (the assessment) and Level 3 (the Level 3 record, required for growth) '
        'are recorded with every run with the level outcome. ' + _P9_REVIEW)
declare('clause', ['9.4.2', '9.4.2.1', '9.4.2.2'], 'calculation', ['backend/ffs/level1.py', 'backend/datasheet.py', 'backend/ffs/characterization.py'],
        [_LV + 'LevelOutcomeTests::test_level_1_by_the_level_2_calculation', 'tests/test_datasheet.py::DatasheetModelTests::test_completeness_by_level_and_conditions'],
        'Level 1 screening tool (STEPs 3–7, Figures 9.12–9.18, Table 9.2) with the 9.2.2(e)(1) limits; STEPs 1–2 (load cases, temperature, characterization) '
        'through the assessment, the datasheet and the characterization step. ' + _P9_REVIEW)
declare('clause', ['9.4.2.3'], 'rule_check', ['backend/ffs/applicability.py'], [_LV + 'LevelOutcomeTests::test_level_1_by_the_level_2_calculation'],
        'Level 1 by the Level 2 calculation is a declarable level, refused unless the 9.2.2(e)(1) limits are met; the (e)(2)/(e)(3) load and material limits '
        'are the engineer\'s statement in the assessment (checked numerically by the screening tool). ' + _P9_REVIEW)
declare('clause', ['9.4.2.4', '9.4.3.6'], 'rule_check', _LVF + ['backend/workspace_models.py'],
        [_LV + 'LevelOutcomeTests::test_criterion_and_actions', _LV + 'LevelOutcomeTests::test_next_action_record', _LV + 'LimitingFlawTests::test_report_bands'],
        'When the criterion is not met the actions are listed with the run and report; the engineer records the action taken in the basis. ' + _P9_REVIEW)
declare('clause', ['9.4.3', '9.4.3.2'], 'calculation', _LVF + ['backend/ffs/fad.py'],
        [_LV + 'LevelOutcomeTests::test_criterion_and_actions', 'tests/test_part9_equations.py::LevelTwoEquationTests::test_eqs_9_11_to_9_18_by_hand_at_both_points'],
        'STEPs 1–12 run for every route; STEP 12.2 is reported as the numerical criterion at every crack-front point evaluated (the deepest and surface points '
        'or the solution\'s points), never as acceptance (disposition not evaluated, owner policy). STEPs 8/9 set a negative K to zero (0.99.23). ' + _P9_REVIEW)
declare('clause', ['9.4.3.3'], 'calculation', ['backend/ffs/constraint_9h.py'], ['tests/test_constraint_9h.py::ToughnessTests::test_us_and_si_and_hand_check'],
        'Annex 9H constraint-modified toughness in STEP 11 (0.90.1, EDR-C102; R-20/R-21 fixes). ' + _P9_REVIEW)
declare('clause', ['9.4.3.5'], 'calculation', ['backend/ffs/limiting_flaw.py'],
        [_LV + 'LimitingFlawTests::test_limiting_size_is_on_the_fad', _LV + 'LimitingFlawTests::test_outside_flaw_and_through_wall_and_domain'],
        'Proportional increments by the aspect ratio (c only through-wall, a only unbounded), expansion then bisection to a bracket ≤ 0.01 %; the solution '
        'domain ending first is reported. The SIF-ratio proportioning option of 9.4.3.5(a) is not offered. ' + _P9_REVIEW)
declare('figure', ['9.10', '9.11'], 'calculation', _LVF, [_LV + 'LevelOutcomeTests::test_criterion_and_actions'],
        'The flow of Figures 9.10/9.11 is the journey (characterize, Level 1/2/3, criterion, actions) with the level outcome and recorded next action; '
        'blend grinding to Part 5 and rerating are the engineer\'s actions. ' + _P9_REVIEW)

# Annex 9I (0.99.19, EDR-H58): 9.4.3.4.
declare('clause', ['9.4.3.4'], 'calculation', ['backend/ffs/annex_9i.py', 'backend/ffs/engine.py'],
        ['tests/test_annex_9i.py::Annex9ITests::test_k_by_hand', 'tests/test_annex_9i.py::Annex9ITests::test_closed_form_average_equals_numerical_integration'],
        'Annex 9I.1.3.1 crack-front averaged K for the longitudinal cylinder semi-elliptical surface routes (Tables 9B.12/9B.13 β-polynomials), recorded with '
        'its own Kr beside the peak-value FAD; refused elsewhere. 9I.1.3.2 (general profiles by numerical integration over the crack front) is not implemented: '
        'K at an arbitrary crack-front position (9B.14.4/9B.14.5) is not available. ' + _P9_REVIEW)

# Remaining life and leak-before-break (0.99.20, EDR-H59): 9.5.
_LB = 'tests/test_part9_lbb_life.py::'
declare('clause', ['9.5.1.1', '9.5.1.3'], 'guidance', ['backend/ffs/remaining_life.py'], [_LB + 'RemainingLifeTests::test_step_six_and_statements'],
        '9.5.1.1(a)–(h) are recorded with every remaining-life evaluation ((e) is the implemented integration over load blocks with rainflow counting); '
        '9.5.1.3 is stated: the ASME VIII-3 KD-4 / Appendix D alternative is outside the supplied standard and not implemented. ' + _P9_REVIEW)
declare('clause', ['9.5.1.2'], 'calculation', ['backend/ffs/remaining_life.py', 'backend/ffs/crack_growth.py'],
        [_LB + 'RemainingLifeTests::test_step_six_and_statements'],
        'STEPs 1–7 as a saved-assessment workflow: STEP 1 with the Level 3 record, STEP 2 data and environment, STEPs 4–5 integration with the FAD at '
        'every size and the through-wall stop, STEP 6 life against the required period with margin and the declared conditions (2)–(5), STEP 7 plan. ' + _P9_REVIEW)
declare('clause', ['9.5.2', '9.5.2.1', '9.5.2.3', '9.5.2.4', '9.5.2.5'], 'calculation', ['backend/ffs/lbb.py', 'backend/ffs/engine.py'],
        [_LB + 'LeakBeforeBreakTests::test_circumferential_surface_flaw', _LB + 'LeakBeforeBreakTests::test_limitations_leak_rate_and_detection'],
        'Longitudinal and circumferential cylinder surface flaws: STEP 1 this assessment\'s FAD, Eq. 9.21 flaw, STEP 2 critical through-wall length '
        '(KCTCL / KCTCC), STEP 3 COA (Annex 9E.2.1/9E.2.2) with plasticity, STEP 4 leak area and leak rate comparisons. Sphere, plate and embedded-flaw LBB '
        'are not offered (no sphere/plate route in the calculator). ' + _P9_REVIEW)
declare('clause', ['9.5.2.2', '9.5.2.6', '9.5.2.7'], 'rule_check', ['backend/ffs/engine.py', 'backend/reports.py'],
        [_LB + 'LeakBeforeBreakTests::test_limitations_leak_rate_and_detection'],
        '9.5.2.2(a)–(d) declared and reported (a non-PWHT circumferential weld named); 9.5.2.6 leak rate user-supplied with its model reference and '
        'compared with the detectable rate (the Annex 9A reference models are not implemented); 9.5.2.7 detection basis recorded. ' + _P9_REVIEW)
declare('equation', ['9.21'], 'calculation', ['backend/ffs/lbb.py', 'backend/ffs/engine.py'], [_LB + 'LeakBeforeBreakTests::test_circumferential_surface_flaw'],
        '2c_LBB = 2c + 2t for longitudinal and circumferential cylinder surface flaws. ' + _P9_REVIEW)
declare('figure', ['9.21', '9.22', '9.23'], 'guidance', ['backend/ffs/remaining_life.py', 'backend/ffs/engine.py'],
        [_LB + 'RemainingLifeTests::test_step_six_and_statements', _LB + 'LeakBeforeBreakTests::test_circumferential_surface_flaw'],
        'The growing-crack evaluation (9.21) and growth-analysis method (9.22) are the remaining-life workflow; 9.23 (LBB pitfalls near stress '
        'concentrations) is the 9.5.2.2(b) declaration and note. ' + _P9_REVIEW)

# Remediation, monitoring and documentation (0.99.21, EDR-H60): 9.6–9.8.
_RM = 'tests/test_part9_remediation.py::'
_RMF = ['backend/remediation.py', 'backend/workspace_models.py', 'backend/engineering_report.py']
declare('clause', ['9.6.1', '9.6.2', '9.6.2.1', '9.6.2.2', '9.6.2.3', '9.6.2.4', '9.6.2.5', '9.6.2.6', '9.6.2.7'], 'guidance', _RMF,
        [_RM + 'RemediationTests::test_methods_monitoring_and_documents', _RM + 'RemediationTests::test_report'],
        'The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; '
        'designing the remediation is the engineer\'s. ' + _P9_REVIEW)
declare('clause', ['9.7.1', '9.7.2'], 'rule_check', _RMF, [_RM + 'RemediationTests::test_methods_monitoring_and_documents'],
        'Monitoring method, interval, validation and sizing allowance recorded; notes when growth is permitted without monitoring or a method is not '
        'validated; the limiting depth less the sizing allowance is shown when the 9.4.3.5 search ran. ' + _P9_REVIEW)
declare('clause', ['9.8', '9.8.1', '9.8.2', '9.8.3', '9.8.4'], 'rule_check', _RMF + ['backend/reports.py'],
        [_RM + 'RemediationTests::test_documentation_checklist', _RM + 'RemediationTests::test_report'],
        'Immutable runs and reports; the 9.8.2(a)–(k) checklist by level from the run and the basis; 9.8.3 reasons per method; 9.8.4 documents of a monitoring '
        'or leak-detection system. Part 2, 2.8 is not reproduced (9.8.1). ' + _P9_REVIEW)

# Level 3 Methods C and E (0.99.22, EDR-H61): 9.4.4.
_L3 = 'tests/test_level3_c_e.py::MethodCTests::'
declare('clause', ['9.4.4', '9.4.4.1'], 'calculation', ['backend/ffs/tearing.py', 'backend/ffs/method_c.py', 'backend/ffs/material_fad.py'],
        [_L3 + 'test_recovers_the_known_reference_stress_factor', _L3 + 'test_method_e_and_report', 'tests/test_level3.py::EngineTests::test_method_d_series'],
        'Methods A, B (Eqs. 9.19/9.20), C (Annex 9G.4.2 J-based FAD from the engineer\'s finite element J results, STEPs 4–14), D (ductile tearing) and '
        'E (another recognized procedure, recorded as documentation). The finite element analysis of Method C (9G.3) and the Method E procedure are the '
        'engineer\'s; the Annex 9G driving-force method (9G.5) is not offered. ' + _P9_REVIEW)
declare('clause', ['9.4.4.2', '9.4.4.3'], 'rule_check', ['backend/ffs/tearing.py'], [_L3 + 'test_rules', 'tests/test_level3.py::ApiTests::test_saved_run_study_link_and_report'],
        'The uncertainty treatment (sensitivity analysis, partial safety factors or probabilistic) is required with its reference and an optional saved '
        'study; the documentation reference is required. The probabilistic analysis itself is not performed (EDR-F05). ' + _P9_REVIEW)
