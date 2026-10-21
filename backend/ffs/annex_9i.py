"""Annex 9I (0.99.19, EDR-H58): alternative estimate of the Mode I stress intensity factors for Kr, averaged over the crack front (9.4.3.4).
Supplied 2021 PDF 969–972. 9I.1.3.1: the primary and the secondary-plus-residual stresses linearized over 0 ≤ x ≤ a (Eqs. 9I.1/9I.2), the
crack-front averages of G0 and G1 (Eqs. 9I.3–9I.9, closed form for the Annex 9B β-polynomials), G_b = G0 − 2(a/t)·G1 (Eq. 9I.10) and
K = (σm·Ḡ0 + σb·Ḡb)·√(πa/Q) (Eqs. 9I.11/9I.12). Implemented for the longitudinal cylinder semi-elliptical surface routes with the Table
9B.12/9B.13 coefficients; 9I.1.3.2 (numerical integration for general profiles) needs K at any crack-front position (9B.14.4/9B.14.5), which is
not available, and is refused. Limits 9I.1.2: surface semi-elliptical flaws, carbon and low-alloy steels in the transition region, no overlay or
cladding, profiles representable by membrane and bending over the crack depth, initiation of brittle fracture only. The engine's FAD keeps the peak
K values; the Annex 9I point is recorded beside it."""
import math

from .constraint_9h import linearise


def average(coefficients):
    """Eqs. 9I.7/9I.8: Ḡ = ∫0^1 Σ A_i β^i dβ = Σ A_i/(i + 1)."""
    return sum(c/(i + 1) for i, c in enumerate(coefficients))


def eligible(request, example):
    from .engine import active_components
    if active_components(request) or request.crack_type != 'surface' or request.crack_length != 'finite' or example['method'] not in ('KCSCLE1', 'KCSCLE2'):
        raise ValueError('Annex 9I is implemented for semi-elliptical surface flaws on the longitudinal cylinder routes (KCSCLE1/KCSCLE2, Tables 9B.12/9B.13); '
                         'it applies only to surface-breaking semi-elliptical flaws (9I.1.2).')


def annex_9i_record(request, example, values, coefficients, q, crack_pressure):
    spec = request.annex_9i
    eligible(request, example)
    if coefficients.a1 is None:
        raise ValueError('Annex 9I needs the G1 coefficients of the flaw (Table 9B.12/9B.13 rows); select the automatic coefficients.')
    a, t = values['depth'], values['thickness']
    g0, g1 = average(coefficients.a0), average(coefficients.a1)
    gb = g0 - 2*(a/t)*g1                                                        # Eq. 9I.10
    if spec.primary_membrane is not None:
        pm, pb, pdev, basis = spec.primary_membrane, spec.primary_bending or 0.0, None, f'supplied: {spec.primary_basis}'
        if request.inputs.unit_system == 'SI':
            from .units import MPA_PER_PSI
            pm, pb = pm/MPA_PER_PSI, pb/MPA_PER_PSI
    elif example['method'] == 'KCSCLE2':
        stress = list(values['primary_stress']); stress[0] += crack_pressure
        pm, pb, pdev = linearise(stress, a, t); basis = 'linearised from the primary stress profile with the crack-face pressure (Eqs. 9I.1/9I.2)'
    else:
        raise ValueError('Annex 9I needs the primary stress linearised over the crack depth: a pressure route takes its primary K from pressure, so enter '
                         'σm^P and σb^P with their basis (Eqs. 9I.1/9I.2).')
    sr = [r + s for r, s in zip(values['residual_profile'], values['secondary_profile'])]
    sm, sb, sdev = linearise(sr, a, t)
    root = math.sqrt(math.pi*a/q)
    kp, ksr = (pm*g0 + pb*gb)*root, (sm*g0 + sb*gb)*root                       # Eqs. 9I.11 / 9I.12 (psi√in)
    worst = max(d for d in (pdev, sdev) if d is not None)
    return {'clause': '9.4.3.4, Annex 9I.1.3.1', 'g0_average': g0, 'g1_average': g1, 'gb_average': gb, 'q': q,
            'primary': {'membrane': pm, 'bending': pb, 'deviation': pdev, 'basis': basis},
            'secondary_residual': {'membrane': sm, 'bending': sb, 'deviation': sdev},
            'kp_psi': kp, 'ksr_psi': ksr, 'max_linearisation_deviation': worst,
            'equations': ['9I.1', '9I.2', '9I.7', '9I.8', '9I.10', '9I.11', '9I.12'],
            'statements': {'material': spec.material_note, 'linearity': spec.linearity_note},
            'limits': '9I.1.2: semi-elliptical surface flaws; carbon and low-alloy steels in the ductile-brittle transition region; no weld overlay or '
                      'cladding; stresses representable by membrane and bending over 0 ≤ x ≤ a; initiation of brittle fracture only (not local crack growth). '
                      'The general-profile method 9I.1.3.2 is not implemented.'}
