"""The Table 9.1 datasheet and the 9.3 data requirements (0.99.16, EDR-H55).

9.3.1.3 asks for the datasheet to be completed before the assessment is started ("Table 9.2" in the printed text, which is the Level 1
reference-temperature table; the datasheet is Table 9.1 — project reading, EDR-H55). The datasheet is part of the assessment basis: the values
the calculation already carries (pressure, temperature, flaw size, thickness, strengths, toughness) are shown from it, never entered twice;
the rest are recorded here with the 9.3.2–9.3.5 data-requirement statements. Completeness is checked by assessment level (Table 9.1 Level 1
items, then the Level 2 items and 9.3.1.2 uncertainty treatment). The check documents; it never blocks a calculation or adds a review flag.
"""
DATASHEET_VERSION = '1.1.0'   # 1.1.0: 9.3.7 sizing uncertainty and inaccessible regions with their notes (0.99.17)

# (key, label, clause, level, choices or None)
FIELDS = [
    ('equipment_type', 'Equipment type', 'Table 9.1', 1, [('pressure_vessel', 'Pressure vessel'), ('storage_tank', 'Storage tank'), ('piping', 'Piping component')]),
    ('component_location', 'Component type and location', 'Table 9.1', 1, None),
    ('flaw_location', 'Location of flaw', 'Table 9.1', 1, [('base_metal', 'Base metal'), ('weld_metal', 'Weld metal'), ('haz', 'HAZ')]),
    ('orientation_to_weld', 'Flaw orientation to weld seam', 'Table 9.1', 1, [('parallel', 'Parallel'), ('perpendicular', 'Perpendicular'), ('no_weld', 'Not at a weld')]),
    ('pwht', 'Post weld heat treated (PWHT)', 'Table 9.1', 1, [('yes', 'Yes'), ('no', 'No')]),
    ('design_code', 'Design code', 'Table 9.1, 9.3.2.1', 1, None),
    ('base_material_spec', 'Base material specification', 'Table 9.1', 1, None),
    ('weld_material_spec', 'Weld material specification', 'Table 9.1', 1, None),
    ('mawp', 'MAWP (with unit)', 'Table 9.1', 1, None),
    ('process_environment', 'Process environment', 'Table 9.1, 9.3.5.2(b)', 1, None),
    ('design_conditions', 'Design pressure and temperature (with units)', 'Table 9.1, 9.3.2.1', 1, None),
    ('cyclic_loading', 'Cyclic loading conditions', 'Table 9.1', 1, None),
    ('inspection_length', 'Inspection method, flaw length', 'Table 9.1, 9.3.7.2', 1, None),
    ('inspection_depth', 'Inspection method, flaw depth', 'Table 9.1, 9.3.7.2', 1, None),
    ('inspection_depth_below_surface', 'Inspection method, depth below surface (embedded flaw)', 'Table 9.1, 9.3.7.2(b)', 1, None),
    ('sizing_uncertainty', 'Flaw sizing uncertainty and how it is allowed for (length, depth, orientation, number of flaws)', '9.3.7.3, 9.8.2(c)', 1, None),
    ('inaccessible_region', 'Regions that could not be inspected, and the flaw postulated there (or "none")', '9.3.7.5', 1, None),
    ('history_mechanism', 'Most probable cracking mechanism, from the maintenance and operating history', '9.3.3.2(a)', 1, None),
    ('history_growth', 'Whether the crack is growing', '9.3.3.2(b)', 1, None),
    ('history_prior_flaws', 'Prior records of cracking or experience in similar service', '9.3.3.2(c)', 1, None),
    ('history_failure_mode', 'Most probable failure mechanism expected', '9.3.3.2(d)', 1, None),
    ('history_remediation', 'Potential remediation measures', '9.3.3.2(e)', 1, None),
    ('stress_method', 'Stress analysis method', '9.3.4.2(b)', 2, [('handbook', 'Handbook or code-equation solution representing the geometry and loading'), ('finite_element', 'Numerical analysis (finite element)'), ('other', 'Other')]),
    ('stress_linearization', 'Linearization of computed through-wall stresses', '9.3.4.2(c)', 2, [('not_required', 'Not required (distribution used directly)'), ('viii2_part5', 'Per VIII-2, Part 5'), ('other', 'Other')]),
    ('elastic_plastic_stress', 'Elastic-plastic stress analysis', '9.3.4.2(d)', 2, [('no', 'No (elastic)'), ('yes_flaw_after_load', 'Yes: the flaw is verified to have occurred after the load was applied')]),
    ('joint_efficiency', 'Weld joint efficiency used in the stress computation', '9.3.4.2(e)', 2, [('one', '1.0'), ('other', 'Other than 1.0')]),
    ('secondary_classification', 'Secondary stresses with elastic follow-up or uncertain category', '9.3.4.3(b)', 2, [('none', 'None present'), ('treated_as_primary', 'Treated as primary'), ('justified_secondary', 'Kept as secondary with justification')]),
    ('strength_basis', 'Yield and tensile strength basis', '9.3.5.1(a)', 2, [('heat_specific', 'Heat-specific data'), ('specified_minimum', 'Specified minimum values'), ('annex_2e', 'Annex 2E estimate')]),
    ('residual_yield_basis', 'Yield strength used for residual stress', '9.3.5.1(b)', 2, [('actual', 'Actual yield strength'), ('adjusted_9d', 'Minimum yield adjusted by Annex 9D'), ('not_applicable', 'No weld residual stress')]),
    ('strength_adjustment', 'Adjustment of strengths for temperature, strain or thermal aging, degradation', '9.3.5.1(c)', 2, None),
    ('toughness_basis', 'Fracture toughness basis', '9.3.5.2(a), (d)', 2, [('material_specific', 'Material-specific test data'), ('annex_9f', 'Annex 9F estimate'), ('lower_bound', 'Lower-bound value')]),
    ('toughness_degradation', 'Environment, temperature envelope, degradation and local variation at the crack tip', '9.3.5.2(b), (c)', 2, None),
    ('physical_constants', 'Source of elastic modulus, Poisson ratio, thermal expansion', '9.3.5.4, Annex 2E', 2, None),
    ('uncertainty_treatment', 'Treatment of uncertainties', '9.3.1.2', 2, [('sensitivity', 'Sensitivity analysis'), ('partial_safety_factors', 'Partial safety factors'), ('probabilistic', 'Probabilistic analysis')]),
    ('weld_properties', 'Weld metal yield, tensile and toughness with their source', 'Table 9.1 (Level 2)', 2, None),
    ('haz_properties', 'HAZ yield, tensile and toughness with their source', 'Table 9.1 (Level 2)', 2, None),
    ('pof_category', 'Probability of failure category', 'Table 9.1 (Level 2)', 2, None),
]
KEYS = [f[0] for f in FIELDS]
CONDITIONAL = {
    'inspection_depth_below_surface': 'embedded flaw only',
    'weld_material_spec': 'flaw at or near a weld',
    'weld_properties': 'flaw in weld metal',
    'haz_properties': 'flaw in the HAZ',
    'residual_yield_basis': 'always (Annex 9D residual stress uses the actual yield strength)',
}


def _level(request):
    decl = ((request.get('applicability') or {}).get('declarations') or {})
    return 3 if request.get('level3') else 2 if decl.get('assessment_level') != 'level_1' else 1


def _needed(key, ds, request):
    if key == 'inspection_depth_below_surface':
        return request.get('embedded') is not None
    if key == 'weld_material_spec':
        return ds.get('flaw_location') in ('weld_metal', 'haz') or ds.get('orientation_to_weld') in ('parallel', 'perpendicular')
    if key == 'weld_properties':
        return ds.get('flaw_location') == 'weld_metal'
    if key == 'haz_properties':
        return ds.get('flaw_location') == 'haz'
    return True


def calculation_rows(request, result, unit):
    """The Table 9.1 items the calculation already carries (shown, not entered)."""
    i = request.get('inputs') or {}
    si = i.get('unit_system') == 'SI'
    L, S, T = ('mm', 'MPa', '°C') if si else ('in', 'psi', '°F')
    K = 'MPa√m' if si else 'psi√in'
    emb, circ = request.get('embedded'), request.get('circumferential')
    shape = 'embedded' if emb else 'through-wall' if (request.get('crack_type') == 'through_wall') else 'surface'
    rows = [('Assessment temperature', f"{i.get('temperature')} {T}", 'Table 9.1, 9.3.4.1'),
            ('Assessment pressure', f"{i.get('pressure')} {S}", 'Table 9.1'),
            ('Flaw type (surface or embedded)', shape, 'Table 9.1'),
            ('Flaw depth and length (a, 2c)', f"a = {i.get('depth')} {L}, 2c = {2*i['half_length'] if i.get('half_length') is not None else '—'} {L}", 'Table 9.1, 9.3.6'),
            ('Axial or circumferential crack', 'circumferential' if circ or (emb or {}).get('orientation') == 'circumferential' else 'axial (longitudinal)', 'Table 9.1'),
            ('Wall thickness', f"{i.get('thickness')} {L}", 'Table 9.1, 9.3.2.2'),
            ('Yield strength (assessment)', f"{i.get('yield_strength')} {S}", 'Table 9.1 (Level 2), 9.3.5.1'),
            ('Fracture toughness (assessment)', f"{(result or {}).get('material', {}).get('toughness', i.get('toughness'))} {K}", 'Table 9.1 (Level 2), 9.3.5.2')]
    if emb:
        rows.append(('Flaw depth below surface, d', f"{emb.get('d1')} {L}", 'Table 9.1'))
    tensile = (request.get('fad') or {}).get('tensile_strength')
    if tensile is not None:
        rows.append(('Tensile strength (assessment)', f'{tensile} {S}', 'Table 9.1 (Level 2)'))
    return rows


def check(request, basis):
    """Completeness of the datasheet for the assessment level: entered items, missing items, items not applicable."""
    basis = basis or {}
    ds = basis.get('datasheet') or {}
    level = _level(request)
    entered, missing, not_needed = [], [], []
    for key, label, clause, lvl, choices in FIELDS:
        value = ds.get(key)
        if lvl > max(level, 1) or (lvl == 2 and level < 2):
            continue
        if not _needed(key, ds, request):
            not_needed.append({'key': key, 'label': label, 'clause': clause, 'why': CONDITIONAL.get(key, '')})
            continue
        if value in (None, ''):
            missing.append({'key': key, 'label': label, 'clause': clause, 'level': lvl})
        else:
            shown = dict(choices).get(value, value) if choices else value
            entered.append({'key': key, 'label': label, 'clause': clause, 'level': lvl, 'value': shown})
    if request.get('remaining_life') is not None and not (ds.get('growth_model') or '').strip():
        missing.append({'key': 'growth_model', 'label': 'Crack growth model and constants, accounting for the environment', 'clause': '9.3.5.3', 'level': 3})
    elif ds.get('growth_model'):
        entered.append({'key': 'growth_model', 'label': 'Crack growth model and constants, accounting for the environment', 'clause': '9.3.5.3', 'level': 3,
                        'value': ds['growth_model']})
    notes = []
    if 'visual' in (ds.get('inspection_length') or '').lower():
        notes.append('9.3.7.3: a visual examination should not be used to determine the flaw length (the crack ends may be closed); use PT or MT.')
    depth_method = (ds.get('inspection_depth') or '').lower()
    if depth_method and not any(k in depth_method for k in ('ut', 'ultrason', 'tofd', 'phased')):
        notes.append('9.3.7.4: ultrasonic examination is the recommended technique for flaw depth and inclination.')
    region = (ds.get('inaccessible_region') or '').strip().lower()
    if region and region not in ('none', 'n/a', 'na', 'no'):
        notes.append('9.3.7.5: where a flaw is suspected in a region that cannot be inspected, a flaw the size of that region should be considered in the assessment.')
    if ds.get('joint_efficiency') == 'other':
        notes.append('9.3.4.2(e): stress computation shall use a weld joint efficiency of 1.0.')
    if ds.get('secondary_classification') == 'justified_secondary':
        notes.append('9.3.4.3(b): if it is uncertain whether a stress is primary or secondary, treating it as primary is the more conservative choice; '
                     'record the justification for keeping it secondary.')
    if ds.get('strength_basis') == 'specified_minimum' and ds.get('residual_yield_basis') not in ('actual', 'adjusted_9d', 'not_applicable'):
        notes.append('9.3.5.1(b): with specified minimum strengths, the yield strength for residual stresses is the actual value or the minimum adjusted by Annex 9D.')
    return {'version': DATASHEET_VERSION, 'level': level, 'recorded': bool(ds), 'entered': entered, 'missing': missing, 'not_applicable': not_needed,
            'complete': bool(ds) and not missing, 'notes': notes,
            'statement': '9.3.1.3: the datasheet (Table 9.1) is completed before the assessment so that all pertinent factors are considered and communicated. '
                         'Table 9.1 lists the Level 1 data and the additional Level 2 data; 9.3.2–9.3.5 state the data requirements recorded here.'}
