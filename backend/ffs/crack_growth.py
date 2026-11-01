"""Fatigue crack growth for the implemented surface cracks (9F.5.2, 9F.5.3; supplied 2021 PDF 900–905, 919–920).

Laws: Paris (Eq. 9F.134), Paris with threshold (9F.135/136), modified Paris for welded joints
(9F.140/141) and Walker (9F.144–9F.146). Presets: Tables 9F.4/9F.4M (Barsom upper bound) and
9F.5/9F.5M (welded joints), in in/cycle with ksi√in (US) or mm/cycle with MPa√m (SI), as printed.

Cyclic loading model (project choice, recorded with every result): the primary loading (pressure and
any primary stress polynomial) cycles between load factors f_min and f_max of its full value; residual and
secondary stresses are constant. Then ΔK = (f_max − f_min)·K_P and R = (f_min·K_P + K_SR)/(f_max·K_P + K_SR)
at each crack tip. Constant amplitude uses f_max = 1. Variable amplitude (9.5.1.1(e), PDF 475) uses a repeated
block of load steps, for example from Annex 14C rainflow counting: the growth rate is the cycle-weighted mean of
the step rates (linear summation, no load-interaction or retardation effects). Depth grows with the
deepest-point ΔK and half-length with the surface-point ΔK, integrated by Heun's method with adaptive cycle
blocks. An infinite-length crack grows in depth only.
"""
import copy
import math

GROWTH_VERSION = '1.4.1'  # 1.4.1: only the warnings of evaluations the recorded growth used (0.99.44, EDR-H85); 1.4.0: rate-law range warnings met during the growth are recorded (0.99.43); 1.3.0: Kr of the governing point over the whole crack front in each step's record (0.99.41, R-52)

PRESETS = {
    'barsom_martensitic': {'table': '9F.4/9F.4M', 'label': 'Barsom upper bound · martensitic steels (yield 80–300 ksi / 552–2068 MPa), room temperature, air',
                           'law': 'paris_threshold', 'US': (6.60e-9, 2.25), 'SI': (1.36e-7, 2.25), 'threshold': 'barsom'},
    'barsom_ferritic_pearlitic': {'table': '9F.4/9F.4M', 'label': 'Barsom upper bound · ferritic-pearlitic steels, room temperature, air',
                                  'law': 'paris_threshold', 'US': (3.6e-10, 3.0), 'SI': (6.89e-9, 3.0), 'threshold': 'barsom'},
    'barsom_austenitic': {'table': '9F.4/9F.4M', 'label': 'Barsom upper bound · austenitic stainless steels, room temperature, air',
                          'law': 'paris_threshold', 'US': (3.00e-10, 3.25), 'SI': (5.61e-9, 3.25), 'threshold': 'barsom'},
    'welded_upper': {'table': '9F.5/9F.5M', 'label': 'Welded joints · upper bound (99.5 % survival), steels in air',
                     'law': 'modified_paris', 'US': (1.33e-9, 2.75), 'SI': (2.60e-8, 2.75), 'threshold': {'US': 1.82, 'SI': 2.00}},
    'welded_mean': {'table': '9F.5/9F.5M', 'label': 'Welded joints · mean (50 % survival), steels in air',
                    'law': 'modified_paris', 'US': (7.40e-10, 2.75), 'SI': (1.45e-8, 2.75), 'threshold': {'US': 2.18, 'SI': 2.45}},
}
PRESET_PAGES = {'9F.4/9F.4M': 919, '9F.5/9F.5M': 920}


def threshold_value(spec, unit_system, r):
    if spec.threshold_mode == 'none':
        return 0.0
    if spec.threshold_mode == 'constant':
        return spec.threshold
    # Tables 9F.4/9F.4M: ΔKth = 6.37(1 − 0.85R) ksi√in or 7.0(1 − 0.85R) MPa√m.
    return (7.0 if unit_system == 'SI' else 6.37)*(1 - 0.85*r)


def growth_rate(spec, unit_system, delta_k, r, warnings=None):
    """0.99.43: a rate block's applicability warning (e.g. Eq. 9F.170 at R ≥ 0.5, 9F.5.4.1) is added to `warnings` so the integrated
    record carries it — before 0.99.43 only the single-rate laws tool showed it."""
    annex = getattr(spec, 'annex_law', None)
    if annex is not None:                        # 0.99.11 (EDR-H50): any printed 9F.5 law, evaluated by the laws tool's rate block
        if delta_k <= 0:
            return 0.0
        from types import SimpleNamespace
        from .growth_laws_9f5 import rate_block
        block = rate_block(SimpleNamespace(**annex.model_dump(), delta_k=delta_k, r=r, k_max=None), unit_system == 'SI')
        if warnings is not None and block.get('warning'):
            warnings.add(block['warning'])
        return block['rate']
    th = threshold_value(spec, unit_system, r)
    if spec.law in ('paris_threshold', 'modified_paris', 'walker') and delta_k <= th:
        return 0.0
    if spec.law == 'modified_paris':
        return spec.c*(delta_k**spec.n - th**spec.n)                          # Eq. 9F.140
    if spec.law == 'walker':
        return spec.c*(delta_k/(1 - r)**spec.walker_m)**spec.n                # Eqs. 9F.144/9F.145
    return spec.c*delta_k**spec.n                                              # Eqs. 9F.134/9F.135


def resolve_law(spec, unit_system):
    """Apply a preset's printed constants for the unit system; returns a plain namespace-like copy."""
    resolved = copy.copy(spec)
    if spec.preset != 'custom':
        preset = PRESETS[spec.preset]
        resolved.c, resolved.n = preset[unit_system]
        resolved.law = preset['law']
        if preset['threshold'] == 'barsom':
            resolved.threshold_mode = 'barsom'
        else:
            resolved.threshold_mode, resolved.threshold = 'constant', preset['threshold'][unit_system]
    return resolved


def integrate(start, rates, *, target_cycles, thickness, limits, step_fraction=0.01, max_steps=2000, with_time=False):
    """Heun integration of (a, c) with da/dN, dc/dN = rates(a, c). Pure function, independent of the engine.

    rates returns (da_dn, dc_dn, info) or raises StopIteration(reason) when the state is not evaluable.
    limits(a, c) returns a stop reason or None. Block size keeps Δa ≤ step_fraction·min(a, t) and Δc ≤ step_fraction·c.
    with_time: rates is called as rates(a, c, n) for a rate that depends on the elapsed cycles or time (Eq. 9F.172).
    0.99.44 (EDR-H85): info may carry 'law_warnings'; they are taken out of the step record and returned as result['law_warnings'] only for
    the evaluations whose rates the recorded growth used (each recorded state and the predictor of each accepted step), never for a
    trial that ended the integration.
    """
    a, c = start
    n = 0.0
    history = []
    used = set()

    def keep(info):
        used.update(info.pop('law_warnings', ()))
        return info

    def done(**r):
        return {**r, 'history': history, 'law_warnings': sorted(used)}
    if with_time:
        timed = rates
        rates = lambda a_, c_, at=None: timed(a_, c_, n if at is None else at)
    try:
        da, dc, info = rates(a, c)
    except StopIteration as stop:
        return done(cycles=0.0, a=a, c=c, stop=str(stop))
    history.append({'cycles': n, 'a': a, 'c': c, **keep(info)})
    for _ in range(max_steps):
        if n >= target_cycles:
            return done(cycles=n, a=a, c=c, stop='target_cycles')
        if da <= 0 and dc <= 0:
            return done(cycles=target_cycles, a=a, c=c, stop='below_threshold')
        block = target_cycles - n
        if da > 0:
            block = min(block, step_fraction*min(a, thickness)/da)
        if dc > 0:
            block = min(block, step_fraction*c/dc)
        trial = (a + block*da, c + block*dc)
        reason = limits(*trial)
        if reason:
            # Final partial block to the limit with the current rates (explicit Euler): bisection for the
            # largest fraction of the block that stays within the limits (fraction 0 is the current valid state).
            low, high = 0.0, 1.0
            for _bisect in range(60):
                mid = (low+high)/2
                if limits(a + mid*block*da, c + mid*block*dc):
                    high = mid
                else:
                    low = mid
            n += low*block; a += low*block*da; c += low*block*dc
            history.append({'cycles': n, 'a': a, 'c': c, 'stop_step': True})
            return done(cycles=n, a=a, c=c, stop=reason)
        try:
            da2, dc2, info2 = rates(*trial, n + block) if with_time else rates(*trial)
        except StopIteration as stop:
            return done(cycles=n, a=a, c=c, stop=str(stop))
        keep(info2)                                    # the predictor's rates enter the accepted step (or the recorded trial state)
        a_new, c_new = a + block*(da + da2)/2, c + block*(dc + dc2)/2
        reason = limits(a_new, c_new)
        if reason:
            n += block; a, c = trial
            history.append({'cycles': n, 'a': a, 'c': c, 'stop_step': True})
            return done(cycles=n, a=a, c=c, stop=reason)
        n += block; a, c = a_new, c_new
        try:
            da, dc, info = rates(a, c)
        except StopIteration as stop:
            return done(cycles=n, a=a, c=c, stop=str(stop))
        history.append({'cycles': n, 'a': a, 'c': c, **keep(info)})
    return done(cycles=n, a=a, c=c, stop='step_limit')


LIMITING_STOPS = {'fad_outside_envelope': 'Assessment point at full load leaves the FAD (9.5.1.2 STEP 5).',
                  'depth_limit_a_over_t_0.8': 'a/t > 0.8: recategorization as a through-wall flaw (9.3.6.6, 9.5.1.2 STEP 5).'}


def remaining_life(result, growth):
    """9.5.1.2 STEP 6 numerical comparison only; acceptance needs a Level 3 assessment and the listed conditions."""
    stop = result['stop']
    if stop in LIMITING_STOPS:
        status, cycles, basis = 'limiting_size_reached', result['cycles'], LIMITING_STOPS[stop]
    elif stop in ('target_cycles', 'below_threshold'):
        status, cycles = 'not_reached_within_target', result['cycles']
        basis = 'The limiting flaw size was not reached within the target cycles; the life is at least this value.'
    else:
        status, cycles = 'indeterminate', result['cycles']
        basis = 'Growth stopped at a solution limit (a/c or solution domain), not at a limiting flaw size; the life is not determined.'
    comparison = None
    if growth.required_cycles is not None:
        needed = growth.required_cycles*growth.life_margin
        if status == 'indeterminate':
            criterion = 'not_determined'
        elif status == 'not_reached_within_target':
            criterion = 'numerically_met' if cycles >= needed else 'not_determined'
        else:
            criterion = 'numerically_met' if cycles >= needed else 'not_met'
        comparison = {'required_cycles': growth.required_cycles, 'margin': growth.life_margin,
                      'required_with_margin': needed, 'criterion': criterion}
    return {'status': status, 'cycles': cycles, 'basis': basis, 'comparison': comparison, 'level': 'Level 3 (9.5.1.1(g), 9.5.1.2)',
            'conditions_not_evaluated': [
                'Crack growth is monitored on-stream or during shutdowns by a validated technique (STEP 6(2)).',
                'The observed growth rate is below the rate used in this prediction (STEP 6(3)).',
                'Upset conditions in loading or environmental severity are avoidable (STEP 6(4)).',
                'If the limiting flaw is through-wall, an acceptable leak-before-break case is satisfied (STEP 6(5), 9.5.2).',
                'A Level 3 assessment at the initial and current sizes and the full range of operating conditions (STEPS 1, 3, 5).'],
            'disposition': 'not_evaluated'}


def load_steps(growth):
    """The repeated block as (cycles, f_min, f_max); constant amplitude is one step of one cycle."""
    if growth.blocks is None:
        return [(1.0, growth.min_load_factor, 1.0)]
    return [(step.cycles, step.min_factor, step.max_factor) for step in growth.blocks]


def tip_rate(spec, unit, steps, kp, ksr, warnings=None):
    """Cycle-weighted mean growth rate over one block and the governing (largest ΔK) step."""
    total = sum(n for n, _, _ in steps)
    rate, governing = 0.0, None
    for n, f_min, f_max in steps:
        delta_k = (f_max - f_min)*kp
        k_max = f_max*kp + ksr
        r = (f_min*kp + ksr)/k_max if k_max > 0 else 0.0
        rate += n*growth_rate(spec, unit, delta_k, r, warnings)
        if governing is None or delta_k > governing[0]:
            governing = (delta_k, r)
    return governing[0], governing[1], rate/total


def crack_growth(request):
    """Engine-coupled growth for a calculation request (see module docstring)."""
    from .engine import calculate, aspect_limit
    from .fad_points import governing_kr
    from .models import CalculationRequest
    base = request.calculation
    unit = base.inputs.unit_system
    spec = resolve_law(request.growth, unit)
    from .engine import through_wall_selected
    if through_wall_selected(base):                                   # 0.99.12 (Codex R-22): every through-wall representation
        raise ValueError('Fatigue growth of a through-wall crack is not implemented; grow the surface flaw instead.')
    infinite = base.crack_length == 'infinite'
    if not infinite and base.coefficients.mode != 'table_9b':
        raise ValueError('Crack growth changes the geometry: select automatic Table 9B.12 coefficients.')
    if base.fad is not None and base.fad.interaction_mode not in ('table_9_3',):
        raise ValueError('Crack growth re-evaluates the FAD at each size: use automatic Table 9.3 ξ or disable the FAD.')
    if base.characterization is not None:
        raise ValueError('Remove the recorded 9.3.6 characterization for growth runs; the grown size is the assessment size.')
    payload = base.model_dump()
    payload['lbb'] = None  # leak-before-break is not re-evaluated at each grown size
    t = base.inputs.thickness
    f_min = request.growth.min_load_factor
    steps = load_steps(request.growth)
    cycles_per_block = sum(n for n, _, _ in steps)
    trace = {'fad': []}
    def evaluate(a, c):
        data = copy.deepcopy(payload)
        data['inputs'].update(depth=a, half_length=c)
        try:
            result = calculate(CalculationRequest.model_validate(data))
        except Exception as exc:  # geometry or numerical domain reached
            raise StopIteration('solution_domain: '+str(exc).splitlines()[0][:200])
        law_warnings = set()                          # 0.99.44: this evaluation's own; integrate keeps those of the recorded growth
        rows = {point['position']: tip_rate(spec, unit, steps, point['kp'], point['k_sr'], law_warnings) for point in result['points']}
        edge = rows.get('edge', (None, None, 0.0))   # an infinite-length crack has no surface tip
        fad = result.get('fad')
        kr = {p['position']: p['kr'] for p in fad['points']} if fad else {}
        info = {'delta_k_base': rows['base'][0], 'delta_k_edge': edge[0], 'r_base': rows['base'][1], 'r_edge': edge[1],
                'lr': result['lr'], 'fad_status': fad['status'] if fad else None,
                'kr_base': kr.get('base'), 'kr_edge': kr.get('edge'), 'kr_governing': governing_kr(fad), 'law_warnings': law_warnings}
        if fad and fad['status'] == 'outside_envelope':
            trace['fad'].append((a, c))
            raise StopIteration('fad_outside_envelope')
        return rows['base'][2], edge[2], info

    cap = aspect_limit(base)                                           # 0.99.60 (EDR-H97): 2.0 on the longitudinal cylinder route, 1.0 elsewhere

    def limits(a, c):
        if a/t > 0.8:
            return 'depth_limit_a_over_t_0.8'
        if not infinite and a/c > cap:
            return f'aspect_limit_a_over_c_{cap:g}'
        return None

    result = integrate((base.inputs.depth, base.inputs.half_length), evaluate, target_cycles=request.growth.target_cycles,
                       thickness=t, limits=limits, step_fraction=request.growth.step_fraction)
    length = 'mm' if unit == 'SI' else 'in'
    life = remaining_life(result, request.growth)
    return {'growth_version': GROWTH_VERSION, **result, 'remaining_life': life, 'law_warnings': result['law_warnings'], 'unit': length, 'k_unit': 'MPa√m' if unit == 'SI' else 'ksi√in',
            'law': spec.annex_law.law if getattr(spec, 'annex_law', None) else spec.law, 'law_c': spec.c, 'law_n': spec.n, 'walker_m': getattr(spec, 'walker_m', None),
            **({'annex_law': spec.annex_law.model_dump()} if getattr(spec, 'annex_law', None) else {}),
            'threshold_mode': spec.threshold_mode, 'threshold': getattr(spec, 'threshold', None),
            'preset': request.growth.preset, 'preset_record': ({**PRESETS[request.growth.preset], 'pdf_page': PRESET_PAGES[PRESETS[request.growth.preset]['table']]}
                                                               if request.growth.preset != 'custom' else None),
            'min_load_factor': f_min, 'target_cycles': request.growth.target_cycles, 'disposition': 'not_evaluated',
            'crack_length': base.crack_length,
            'loading': {'mode': 'variable_amplitude_block' if request.growth.blocks is not None else 'constant_amplitude',
                        'steps': [{'cycles': n, 'min_factor': lo, 'max_factor': hi} for n, lo, hi in steps],
                        'cycles_per_block': cycles_per_block, 'blocks_completed': result['cycles']/cycles_per_block,
                        'source': request.growth.block_source,
                        'basis': '9.5.1.1(e) (PDF 475): growth incremented for a repeated block of representative service loading; '
                                 'blocks may come from rainflow counting (Annex 14C).'},
            'notes': [('Variable amplitude: the primary loading follows the repeated block of load steps (factors of its full value); the growth rate is '
                       'the cycle-weighted mean of the step rates. Load-sequence (retardation/acceleration) effects are not modelled.'
                       if request.growth.blocks is not None else
                       'Constant-amplitude cycling of the primary loading between f_min and full load.')
                      +' Residual and secondary stresses are constant. The FAD is checked at full load (factor 1), which bounds every load step.',
                      ('An infinite-length crack grows in depth only, with the deepest-point ΔK (Heun integration, adaptive cycle blocks).' if infinite else
                       'Depth grows with the deepest-point ΔK and half-length with the surface-point ΔK (Heun integration, adaptive cycle blocks).'),
                      'Growth stops at the target cycles, the a/t = 0.8 or a/c = 1 solution limits, a solution-domain error or a FAD point outside '
                      'the envelope at full load. No remaining-life acceptance (9.5) is concluded.',
                      'Crack growth data should represent the material and environment (9F.5.3.1); thresholds may not apply with residual stress (9F.5.2.1).']}
