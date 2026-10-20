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
