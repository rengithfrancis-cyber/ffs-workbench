"""9.4.3.5 limiting flaw size (0.99.18, EDR-H57): the flaw is increased in small proportional increments from its inspected size, the Level 2
procedure is repeated at each size, and the size whose assessment point reaches the FAD (curve or cut-off) is the limiting flaw size.

Increments are proportioned by the flaw aspect ratio (9.4.3.5(a)): a = s·a0 and c = s·c0 for a finite surface or embedded flaw; c = s·c0 for a
through-wall flaw (its depth is the wall); a = s·a0 for a flaw of unbounded length. The scale s is found by expanding and then bisecting on the
assessment point being on or inside the FAD at every crack-front point evaluated; a size the selected solution cannot evaluate (its domain) ends
the search there and is reported as such. An inspected flaw already outside the FAD gives a limiting size smaller than it (s < 1)."""
import math

from .engine import through_wall_selected
from .fad_points import governing_kr

TOLERANCE = 1e-4          # relative width of the final bracket on s
MAX_EVALUATIONS = 80


def _mode(request):
    if through_wall_selected(request):
        return 'length'
    unbounded = request.crack_length == 'infinite' or any(
        getattr(request, k, None) is not None and getattr(request, k).shape in ('360', 'infinite') for k in ('circumferential', 'sphere', 'plate', 'embedded', 'bar'))
    if request.ring is not None or unbounded or (request.arbitrary is not None and request.arbitrary.family.endswith(('infinite', '360'))):
        return 'depth'
    return 'both'


def limiting_flaw_block(request, result, calculate_fn):
    from pydantic import ValidationError
    from .models import CalculationRequest
    spec = request.limiting_flaw
    a0, c0 = request.inputs.depth, request.inputs.half_length
    mode = _mode(request)
    if mode in ('both', 'depth') and not a0:
        raise ValueError('The limiting flaw size (9.4.3.5) grows the flaw from its inspected depth: enter the depth.')
    if mode in ('both', 'length') and not c0:
        raise ValueError('The limiting flaw size (9.4.3.5) grows the flaw from its inspected length: enter the half-length.')
    evaluations = []

    def assess(s):
        data = request.model_dump()
        if mode in ('both', 'depth'):
            data['inputs']['depth'] = a0*s
        if mode in ('both', 'length'):
            data['inputs']['half_length'] = c0*s
        for key in ('limiting_flaw', 'remaining_life', 'load_cases', 'ductile_tearing', 'level3', 'lbb', 'characterization', 'solution_selection'):
            data[key] = None
        row = {'scale': s, 'depth': data['inputs']['depth'], 'half_length': data['inputs']['half_length']}
        try:
            res = calculate_fn(CalculationRequest.model_validate(data))
        except (ValueError, ValidationError) as exc:
            row['blocked'] = str(exc)[:240]
            evaluations.append(row)
            return None
        fad = res['fad']
        kr = governing_kr(fad)                         # 0.99.41 (R-52): the whole crack front where it was evaluated
        row.update(lr=res['lr'], kr=kr, status=fad['status'])
        evaluations.append(row)
        if not fad['complete']:
            return None
        return fad['status'] == 'within_envelope'

    if request.fad is None:
        raise ValueError('The limiting flaw size (9.4.3.5) needs the FAD evaluation.')
    start = result['fad']['status'] == 'within_envelope'
    if not result['fad']['complete']:
        raise ValueError('The limiting flaw size (9.4.3.5) needs a complete FAD at the inspected size.')
    lo, hi, edge = (1.0, None, None) if start else (None, 1.0, 'fad')
    if start:
        s = 1.0
        while hi is None and len(evaluations) < MAX_EVALUATIONS and s < spec.max_scale:
            s = min(s*1.25, spec.max_scale)
            inside = assess(s)
            if inside is True:
                lo = s
            else:
                hi, edge = s, ('fad' if inside is False else 'domain')
        if hi is None:
            return _record(request, mode, 'no_limit_within_range', lo, None, evaluations, spec)
    else:
        s = 1.0
        while lo is None and len(evaluations) < MAX_EVALUATIONS and s > 1e-3:
            s *= 0.8
            inside = assess(s)
            if inside is True:
                lo = s
            elif inside is False:
                hi = s
            else:
                return _record(request, mode, 'limited_by_domain', None, s, evaluations, spec)
        if lo is None:
            return _record(request, mode, 'no_acceptable_size_found', None, hi, evaluations, spec)
    while hi - lo > TOLERANCE*hi and len(evaluations) < MAX_EVALUATIONS:
        mid = (lo + hi)/2
        inside = assess(mid)
        if inside is True:
            lo = mid
        else:
            hi = mid
            edge = 'fad' if inside is False else 'domain'
    status = 'limiting_flaw_found' if edge == 'fad' else 'limited_by_domain'
    return _record(request, mode, status, lo, hi, evaluations, spec)


def _record(request, mode, status, lo, hi, evaluations, spec):
    a0, c0 = request.inputs.depth, request.inputs.half_length
    unit = 'mm' if request.inputs.unit_system == 'SI' else 'in'
    s = lo
    out = {'clause': '9.4.3.5', 'mode': mode, 'proportion': {'both': 'a and c by the aspect ratio a0/c0', 'length': 'c only (through-wall flaw)',
                                               'depth': 'a only (flaw of unbounded length)'}[mode],
           'status': status, 'scale': s, 'scale_bracket': [lo, hi], 'length_unit': unit, 'max_scale': spec.max_scale,
           'evaluations': evaluations, 'count': len(evaluations)}
    if s is not None:
        out['depth'] = a0*s if (mode != 'length' and a0) else a0
        out['half_length'] = c0*s if (mode != 'depth' and c0) else c0
    out['text'] = {
        'limiting_flaw_found': 'The assessment point reaches the FAD at this size (9.4.3.5(c)); it may be used to select an NDE technique and, less the sizing '
                               'uncertainty, a limiting size for continued operation (9.7.2).',
        'limited_by_domain': 'The selected solution cannot evaluate a larger flaw (its domain ends first); the limiting size is at least the size shown.',
        'no_limit_within_range': f'The assessment point stays inside the FAD up to {spec.max_scale:g} times the inspected size.',
        'no_acceptable_size_found': 'No smaller size was found inside the FAD.',
    }[status]
    out['note'] = 'Numerical search only (scale bracket width ≤ 0.01 % of the size); it is not an acceptance of any flaw size.'
    return out
