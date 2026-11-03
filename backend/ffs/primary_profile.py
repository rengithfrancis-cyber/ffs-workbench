"""Build the primary stress profile σ(x) = Σ σi (x/t)^i (Eq. 9B.3) instead of typing σ0–σ4.

Source: supplied API 579-1/ASME FFS-1:2021 9B.2.2.2–9B.2.2.3 (PDF 526–527): the general stress distribution normal to
the crack face comes from an elasticity solution (for example the Lamé solution for a thick-wall cylinder) or a
numerical analysis, and the fourth-order polynomial "can be obtained by curve-fitting the general stress
distribution". The standard does not prescribe the fitting method; a least-squares fit over the full wall
0 ≤ x/t ≤ 1 is a project choice (register EDR-E12). x is measured from the inside surface, the convention of the
inside-surface templates.

Two builders:
- 'points': through-wall stress points, for example along an FEA stress-classification line.
- 'lame': the elastic hoop stress of a thick-wall cylinder under internal pressure,
  σθ(r) = p·Ri²/(Ro² − Ri²)·(1 + Ro²/r²), r = Ri + x. Hoop stress opens a longitudinal crack.
Units are those of the request; the fit is unit-consistent.
"""
import math

from .residual_9d import fit_quartic

PROFILE_VERSION = '1.0.0'
LAME_SAMPLES = 101
MAX_POINTS = 500


def evaluate(coefficients, u):
    return sum(c*u**i for i, c in enumerate(coefficients))


def _stats(samples, coefficients):
    residuals = [y - evaluate(coefficients, u) for u, y in samples]
    scale = max(abs(y) for _, y in samples) or 1.0
    rms = math.sqrt(sum(r*r for r in residuals)/len(residuals))
    worst = max(abs(r) for r in residuals)
    return {'rms_error': rms, 'max_abs_error': worst, 'max_rel_error': worst/scale}


def from_points(points, thickness=None, x_basis='x_over_t'):
    """points: [(x, σ)]; x as x/t (0..1) or as a distance from the inside surface (needs thickness)."""
    if not 5 <= len(points) <= MAX_POINTS:
        raise ValueError(f'Enter between 5 and {MAX_POINTS} through-wall stress points.')
    if x_basis == 'distance':
        if not thickness or thickness <= 0:
            raise ValueError('A distance basis needs the wall thickness t.')
        samples = [(x/thickness, s) for x, s in points]
    else:
        samples = [(float(x), float(s)) for x, s in points]
    if not all(math.isfinite(u) and math.isfinite(s) for u, s in samples):
        raise ValueError('Stress points must be finite numbers.')
    if any(u < -1e-9 or u > 1 + 1e-9 for u, _ in samples):
        raise ValueError('Points must lie within the wall: 0 ≤ x/t ≤ 1 from the inside surface.')
    distinct = sorted({round(u, 12) for u, _ in samples})
    if len(distinct) < 5:
        raise ValueError('A fourth-order fit needs at least five distinct through-wall positions.')
    span = distinct[-1] - distinct[0]
    coefficients = fit_quartic([(min(max(u, 0.0), 1.0), s) for u, s in samples])
    notes = ['Least-squares fourth-order fit (Eq. 9B.3) of the supplied points; x/t from the inside surface (9B.2.2.3).']
    if len(distinct) == 5:
        notes.append('Exactly five positions: the polynomial interpolates the points, so the fit error is zero by construction.')
    if span < 0.999:
        notes.append(f'The points cover x/t = {distinct[0]:.4g} to {distinct[-1]:.4g}; the polynomial is extrapolated over the rest '
                     'of the wall, which also enters Pm and Pb (9C.4/9C.5).')
    return {'version': PROFILE_VERSION, 'method': 'points', 'coefficients': coefficients, 'points': len(samples),
            'coverage': [distinct[0], distinct[-1]], 'samples': [[u, s, evaluate(coefficients, u)] for u, s in sorted(samples)],
            **_stats(samples, coefficients), 'equations': ['9B.3'], 'notes': notes}


def lame_hoop(pressure, inside_radius, thickness):
    if not (pressure >= 0 and inside_radius > 0 and thickness > 0):
        raise ValueError('The Lamé profile needs p ≥ 0, Ri > 0 and t > 0.')
    ri, ro = inside_radius, inside_radius + thickness
    k = pressure*ri**2/(ro**2 - ri**2)
    return lambda u: k*(1 + ro**2/(ri + u*thickness)**2)


def from_lame(pressure, inside_radius, thickness):
    stress = lame_hoop(pressure, inside_radius, thickness)
    samples = [(n/(LAME_SAMPLES - 1), stress(n/(LAME_SAMPLES - 1))) for n in range(LAME_SAMPLES)]
    coefficients = fit_quartic(samples)
    mean = sum(v/(i+1) for i, v in enumerate(coefficients))
    return {'version': PROFILE_VERSION, 'method': 'lame', 'coefficients': coefficients, 'points': LAME_SAMPLES, 'coverage': [0.0, 1.0],
            'samples': [[u, s, evaluate(coefficients, u)] for u, s in samples[::10]], **_stats(samples, coefficients),
            'membrane_check': {'pm_fit': mean, 'p_ri_over_t': pressure*inside_radius/thickness},
            'equations': ['9B.3'],
            'notes': ['Elastic thick-wall (Lamé) hoop stress under internal pressure, σθ = pRi²/(Ro² − Ri²)·(1 + Ro²/r²) (9B.2.2.2), '
                      f'sampled at {LAME_SAMPLES} points and fitted by least squares (9B.2.2.3).',
                      'The membrane value of the fit is compared with pRi/t, the exact Lamé mean (membrane_check). Crack-face pressure is added separately by the K solution.']}


def from_membrane_bending(membrane_stress, bending_stress):
    """0.99.74 (owner decision of 2 November 2026, EDR-H99): membrane and bending stresses as the first-order profile
    σ(x) = σm + σb·(1 − 2x/t), x from the cracked surface, tension at the cracked surface positive: σ0 = σm + σb, σ1 = −2σb,
    σ2 = σ3 = σ4 = 0. Exact, so the fit error is zero; the same convention as the sphere and through-wall forms' 'Use σ0 + σ1·x/t'."""
    sm, sb = float(membrane_stress), float(bending_stress)
    coefficients = [sm + sb, -2.0*sb, 0.0, 0.0, 0.0]
    samples = [[x, sm + sb*(1 - 2*x), sm + sb*(1 - 2*x)] for x in (0.0, 0.5, 1.0)]
    return {'version': PROFILE_VERSION, 'method': 'membrane_bending', 'coefficients': coefficients, 'points': 3, 'coverage': [0.0, 1.0],
            'membrane_stress': sm, 'bending_stress': sb, 'rms_error': 0.0, 'max_abs_error': 0.0, 'max_rel_error': 0.0, 'samples': samples, 'equations': ['9B.3'],
            'notes': ['σ(x) = σm + σb·(1 − 2x/t), x from the cracked surface, tension at the cracked surface positive: σ0 = σm + σb, σ1 = −2σb (EDR-H99). '
                      'The reference stress of the polynomial route follows from these coefficients; crack-face pressure is added separately by the K solution.']}


def check(record_spec, inputs):
    """Re-derive a recorded profile from its stored basis and compare with the coefficients actually used."""
    used = list(inputs['primary_stress'])
    if record_spec['method'] == 'lame':
        built = from_lame(inputs['pressure'], inputs['inside_radius'], inputs['thickness'])
    elif record_spec['method'] == 'points':
        built = from_points([tuple(p) for p in record_spec['points']], x_basis='x_over_t')
    elif record_spec['method'] == 'membrane_bending':
        built = from_membrane_bending(record_spec['membrane_stress'], record_spec['bending_stress'])
    else:
        return {'method': 'entered', 'matches_inputs': None}
    scale = max(abs(c) for c in built['coefficients']) or 1.0
    matches = all(abs(a - b) <= 1e-6*scale for a, b in zip(built['coefficients'], used))
    return {**{k: v for k, v in built.items() if k != 'samples'}, 'matches_inputs': matches}
