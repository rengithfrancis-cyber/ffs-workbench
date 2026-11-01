"""9.5.1.2 remaining-life workflow for a growing crack in a saved assessment (supplied 2021 PDF 475–477, 899–907).

STEP 1 is the assessment's own numerical FAD at the initial size (a Level 2 stand-in: Level 3, 9.4.4, is not implemented).
STEP 2 records the growth model, its data source and the environment. STEP 3 is the loading model: cyclic primary-load
factors (fatigue, corrosion fatigue) or a sustained primary-load factor (stress corrosion, hydrogen assisted cracking);
residual and secondary stresses are constant. STEP 4 grows the crack (depth with the deepest-point K, length with the
surface-point K), and STEP 5 re-evaluates the FAD at every size. Growth stops when the point leaves the FAD, a/t
exceeds 0.8 (9.3.6.6 recategorization) or K reaches the upper limit of a time-dependent law. STEP 6 compares the
life with the required period times the margin; its other conditions and STEP 7 are recorded, not evaluated.

Laws: cyclic 9F.5.2 (crack_growth.py); time-dependent 9F.171 da/dt = D1·K^n1, 9F.172 da/dt = D2·t^n2,
9F.173 da/dt = D3 (Kth ≤ K ≤ KIC) and 9F.174 da/dt = D·K^n (Kth ≤ K ≤ KIC-H). Interpretations: register EDR-C32 to EDR-C35.
"""
import copy

from .crack_growth import LIMITING_STOPS, integrate, load_steps, resolve_law, tip_rate

WORKFLOW_VERSION = '1.2.1'   # 1.2.1: only the rate-law warnings of evaluations the recorded growth used (0.99.44, EDR-H85); 1.2.0: rate-law range warnings recorded with the growth (0.99.43); 1.1.0: STEP 6 declarations, 9.5.1.1 guidance, 9.5.1.3 statement (0.99.20)
HOURS_PER_YEAR = 8760.0
LIMITS = {**LIMITING_STOPS, 'k_upper_reached': 'K reached the upper limit of the time-dependent law (KIC or KIC-H, 9F.5.5).'}
MECHANISMS = {'fatigue': ('Fatigue', '9F.5.1.1, 9F.5.2'), 'corrosion_fatigue': ('Corrosion fatigue', '9F.5.1.4'),
              'scc': ('Stress corrosion cracking', '9F.5.1.2, 9F.5.5'), 'hac': ('Hydrogen assisted cracking', '9F.5.1.3, 9F.5.5')}




def validate(request):
    from .engine import through_wall_selected
    if through_wall_selected(request):                                # 0.99.12 (Codex R-22): every through-wall representation
        raise ValueError('The remaining-life workflow grows a surface crack; a through-wall crack is the 9.5.2 leak-before-break case.')
    if request.fad is None or request.fad.interaction_mode != 'table_9_3':
        raise ValueError('9.5.1.2 STEP 5 re-evaluates the FAD at every crack size: enable the FAD with automatic Table 9.3 ξ.')
    longitudinal_finite = request.circumferential is None and request.sphere is None and request.plate is None and request.crack_length == 'finite'
    if longitudinal_finite and request.coefficients.mode != 'table_9b':
        raise ValueError('Crack growth changes the geometry: select automatic Table 9B.12/9B.13 coefficients for the remaining-life workflow.')


STEP6 = [('monitored', 'Crack growth is monitored on-stream or during shutdowns by a validated technique (STEP 6(2)).'),
         ('observed_rate_below', 'The observed growth rate is below the rate used in this prediction (STEP 6(3)).'),
         ('upsets_avoidable', 'Upset conditions in loading or environmental severity are avoidable (STEP 6(4)).'),
         ('lbb_if_through_wall', 'If the limiting flaw is through-wall, an acceptable leak-before-break case is satisfied (STEP 6(5), 9.5.2).')]
GUIDANCE_9511 = [
    '(a)–(d) Growth depends on the mechanism, the environment and the loading; threshold values may be exceeded elsewhere in the structure.',
    '(e) Growth is integrated numerically over a repeated block of representative service loading (rainflow counting for complex histories).',
    '(f) Errors come from initial-flaw sizing, material variability and simplification of the load spectrum; estimates still guide inspection intervals.',
    '(g) Subcritical growth is analysed by an engineer knowledgeable in cracks, environment, design and loading, with Level 3 procedures.',
    '(h) Where growth data are minimal, periodic NDE monitoring of the growth is recommended and its data used in the assessment.',
]
ALTERNATIVE_9513 = ('9.5.1.3 permits the ASME VIII-3 Article KD-4 / Appendix D methodology with the KD-412 design margin and the mean-stress correction '
                    'f(R_K) as an alternative for growing fatigue cracks; those documents are not part of the supplied standard and the alternative is not '
                    'implemented here.')


def step_six_conditions(option):
    """0.99.20 (EDR-H59): STEP 6(2)–(5) with the engineer's declarations (not evaluated by the application)."""
    c = option.conditions
    out = []
    for key, text in STEP6:
        value = getattr(c, key) if c is not None else 'unknown'
        out.append({'id': key, 'statement': text, 'status': {'unknown': 'not_declared', 'met': 'declared_met', 'not_met': 'declared_not_met',
                                                              'not_applicable': 'not_applicable'}[value]})
    return out


def time_rate(law, k, t_hours):
    """da/dt for one crack-front point, or None when K is above the upper limit (the law no longer applies)."""
    if law.k_upper is not None and k > law.k_upper:
        return None
    if k < law.k_threshold:
        return 0.0
    if law.equation in ('9F.171', '9F.174'):
        return law.d*k**law.n if k > 0 else 0.0
    if law.equation == '9F.172':
        return law.d*t_hours**law.n
    return law.d


def comparison(status, life, required, margin):
    if required is None:
        return None
    needed = required*margin
    if status == 'indeterminate':
        criterion = 'not_determined'
    elif status == 'not_reached_within_target':
        criterion = 'numerically_met' if life >= needed else 'not_determined'
    else:
        criterion = 'numerically_met' if life >= needed else 'not_met'
    return {'required': required, 'margin': margin, 'required_with_margin': needed, 'criterion': criterion}


def remaining_life_block(request, result, calculate):
    """Run the workflow for a calculation request whose own result (initial size) is `result`."""
    from .models import CalculationRequest
    validate(request)
    option = request.remaining_life
    unit = request.inputs.unit_system
    cyclic = option.mechanism in ('fatigue', 'corrosion_fatigue')
    payload = request.model_dump()
    # Each grown size is a plain assessment: blocks that are not re-evaluated per size are removed.
    for key in ('remaining_life', 'lbb', 'component', 'primary_profile', 'characterization'):
        payload[key] = None
    t = request.inputs.thickness
    single = (request.crack_length == 'infinite' or (request.circumferential is not None and request.circumferential.shape == '360')
              or (request.sphere is not None and request.sphere.shape == '360') or (request.plate is not None and request.plate.shape == 'infinite'))
    law = option.time_law
    if law is not None and law.k_upper is None:
        law = law.model_copy(update={'k_upper': next(r['value'] for r in result['trace'] if r['symbol'] == 'Kmat')})
        upper_basis = 'KIC taken as the assessment toughness Kmat (EDR-C34).'
    else:
        upper_basis = 'K upper limit entered with the law.' if law is not None else None
    if cyclic:
        spec = resolve_law(option.growth, unit)
        steps = load_steps(option.growth)
        target, step_fraction = option.growth.target_cycles, option.growth.step_fraction
    else:
        spec, steps = None, None
        target, step_fraction = option.target_hours, option.step_fraction

    def rates(a, c, n):
        data = copy.deepcopy(payload)
        data['inputs'].update(depth=a, half_length=c)
        try:
            grown = calculate(CalculationRequest.model_validate(data))
        except Exception as exc:  # geometry or numerical domain reached
            raise StopIteration('solution_domain: '+str(exc).splitlines()[0][:200])
        fad = grown.get('fad')
        points = {p['position']: p for p in grown['points']}
        info = {'lr': grown['lr'], 'fad_status': fad['status'] if fad else None,
                **{f'kr_{p["position"]}': p['kr'] for p in (fad['points'] if fad else [])}}
        if fad and fad['status'] == 'outside_envelope':
            raise StopIteration('fad_outside_envelope')
        out = {}
        # 0.99.43: applicability warnings of the rate law (e.g. 9F.170 at R ≥ 0.5); 0.99.44 (EDR-H85): per evaluation, and integrate keeps
        # only those of the evaluations the recorded growth used
        law_warnings = set()
        info['law_warnings'] = law_warnings
        for position, point in points.items():
            if cyclic:
                delta_k, r, rate = tip_rate(spec, unit, steps, point['kp'], point['k_sr'], law_warnings)
                info.update({f'delta_k_{position}': delta_k, f'r_{position}': r})
                if law is not None:   # superimposed stress-corrosion term at the peak K of the block (EDR-C33)
                    k_max = max(f_max for _, _, f_max in steps)*point['kp'] + point['k_sr']
                    extra = time_rate(law, k_max, law.elapsed_hours + n*option.cycle_period_hours)
                    if extra is None:
                        raise StopIteration('k_upper_reached')
                    rate += extra*option.cycle_period_hours
            else:
                k = law.sustained_load_factor*point['kp'] + point['k_sr']
                rate = time_rate(law, k, law.elapsed_hours + n)
                info[f'k_{position}'] = k
                if rate is None:
                    raise StopIteration('k_upper_reached')
            out[position] = rate
        return out['base'], (0.0 if single else out.get('edge', 0.0)), info

    from .engine import aspect_limit                                   # lazy: engine imports this module
    cap = aspect_limit(request)                                        # 0.99.60 (EDR-H97): 2.0 on the longitudinal cylinder route, 1.0 elsewhere

    def limits(a, c):
        if a/t > 0.8:
            return 'depth_limit_a_over_t_0.8'
        if not single and a/c > cap:
            return f'aspect_limit_a_over_c_{cap:g}'
        return None

    grown = integrate((request.inputs.depth, request.inputs.half_length), rates, target_cycles=target, thickness=t,
                      limits=limits, step_fraction=step_fraction, with_time=True)
    stop = grown['stop']
    if stop in LIMITS:
        status, basis = 'limiting_size_reached', LIMITS[stop]
    elif stop in ('target_cycles', 'below_threshold'):
        status, basis = 'not_reached_within_target', 'The limiting flaw size was not reached within the target; the life is at least this value.'
    else:
        status, basis = 'indeterminate', 'Growth stopped at a solution limit (a/c or solution domain), not at a limiting flaw size; the life is not determined.'
    life = grown['cycles']
    if cyclic:
        required, margin, life_unit = option.growth.required_cycles, option.growth.life_margin, 'cycles'
    else:
        required, margin, life_unit = option.required_hours, option.life_margin, 'hours'
    length = 'mm' if unit == 'SI' else 'in'
    k_unit = 'MPa√m' if unit == 'SI' else 'ksi√in'
    name, clauses = MECHANISMS[option.mechanism]
    annex = getattr(spec, 'annex_law', None) if cyclic else None
    law_record = ({'kind': 'cyclic', 'law': annex.law if annex else spec.law, 'c': spec.c, 'n': spec.n, 'walker_m': getattr(spec, 'walker_m', None),
                   **({'annex_law': annex.model_dump()} if annex else {}),
                   'threshold_mode': spec.threshold_mode, 'threshold': getattr(spec, 'threshold', None), 'preset': option.growth.preset,
                   'rate_unit': f'{length}/cycle', 'k_unit': k_unit} if cyclic else None)
    time_record = ({'equation': law.equation, 'd': law.d, 'n': law.n, 'k_threshold': law.k_threshold, 'k_upper': law.k_upper,
                    'k_upper_basis': upper_basis, 'elapsed_hours': law.elapsed_hours, 'sustained_load_factor': law.sustained_load_factor,
                    'rate_unit': f'{length}/h', 'k_unit': k_unit} if law is not None else None)
    initial_fad = result.get('fad') or {}
    steps_record = {
        'step_1': {'status': initial_fad.get('status', 'not_evaluated'),
                   'note': ((f'Level 3 Method {request.level3.method} record (9.4.4) with this assessment\'s FAD at the initial size. ' if request.level3 is not None else
                             'This assessment\'s FAD at the initial size; record the Level 3 method (9.4.4), which 9.5.1.2 STEP 1 requires. ')
                            + 'Remedial measures to prevent further growth (9.6): ' + (option.remediation or 'not recorded.'))},
        'step_2': {'mechanism': name, 'clauses': clauses, 'data_basis': option.data_basis, 'environment': option.environment,
                   'note': 'Selection of the model, data and test conditions is the engineer\'s responsibility (9.5.1.1(b), 9.5.1.2 STEP 2).'},
        'step_3': {'future_conditions': option.future_conditions or 'not recorded',
                   'loading': ('Primary loading cycles by the factors of the load block; residual and secondary stresses are constant.' if cyclic else
                               f'Sustained primary-load factor {law.sustained_load_factor:g}; K = f·K_P + K_SR (residual and secondary included, EDR-C32).')},
        'step_4': {'note': 'Depth grows with the deepest-point rate and length with the surface-point rate (Heun integration, adaptive blocks).'
                           + (' A 360° or infinite-length crack grows in depth only.' if single else '')},
        'step_5': {'stop': stop, 'basis': basis, 'final_fad': (grown['history'][-1].get('fad_status') if grown['history'] else None)},
        'step_6': {'status': status, 'life': life, 'life_unit': life_unit, 'life_years': (life/HOURS_PER_YEAR if life_unit == 'hours' else None),
                   'comparison': comparison(status, life, required, margin),
                   'monitoring': option.monitoring or 'not recorded',
                   'conditions': step_six_conditions(option)},
        'step_7': {'note': 'At the next inspection, establish the actual growth rate and re-evaluate the flaw (9.5.1.2(g)), or repair, replace '
                           'or mitigate. ' + ('Monitoring and inspection plan: ' + option.monitoring if option.monitoring else 'No plan recorded.')}}
    history = grown['history']
    if len(history) > 400:
        keep = sorted({0, len(history)-1, *range(0, len(history), max(1, len(history)//400))})
        history = [history[i] for i in keep]
    return {'workflow_version': WORKFLOW_VERSION, 'mechanism': option.mechanism, 'mechanism_name': name, 'clauses': clauses,
            'guidance_9511': GUIDANCE_9511, 'alternative_9513': ALTERNATIVE_9513,
            'cyclic': cyclic, 'law': law_record, 'time_law': time_record, 'cycle_period_hours': option.cycle_period_hours,
            'loading': ({'steps': [{'cycles': n, 'min_factor': lo, 'max_factor': hi} for n, lo, hi in steps],
                         'source': option.growth.block_source or option.growth.source} if cyclic else None),
            'target': target, 'life_unit': life_unit, 'length_unit': length, 'k_unit': k_unit,
            'initial': {'a': request.inputs.depth, 'c': request.inputs.half_length},
            'final': {'a': grown['a'], 'c': grown['c']}, 'stop': stop, 'history': history, 'steps': steps_record,
            'level': 'Level 3 procedure (9.5.1.1(g), 9.5.1.2); numerical steps only', 'disposition': 'not_evaluated',
            'notes': ['The alternative procedure of 9.5.1.3 (ASME VIII-3, KD-4) is not implemented.',
                      'Initiation of new cracks elsewhere (9.5.1.1(d)), retardation and load-sequence effects are not modelled.',
                      'Thresholds may not apply in the presence of residual stress (9F.5.2.1); review the threshold choice.']
                     + [f'Rate law outside its stated range during the growth: {w}' for w in grown['law_warnings']],
            'law_warnings': grown['law_warnings']}
