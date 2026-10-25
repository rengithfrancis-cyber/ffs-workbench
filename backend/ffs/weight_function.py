"""The weight-function method for surface cracks (9B.14) and the eight arbitrary-stress solutions that use it:
KPSCL2, KPSCE3, KCSCLL3, KCSCCL3, KCSCLE3, KCSCCE3, KSSCCL3 and KSSCCE3, with their paired reference stresses.

Sources (supplied 2021 PDF, read on the rendered pages): 9B.14.1-9B.14.5 Eqs. 9B.261-9B.280 (PDF 565-569); the solution clauses
9B.3.3/9B.3.6 (Eq. 9B.48), 9B.5.6/9B.5.9/9B.5.12/9B.5.15 and 9B.6.4/9B.6.7 (PDF 529-557), each taking G0/G1 from its family's
tabulated clause; the reference clauses 9C.3.3/9C.3.6, 9C.5.6/9C.5.9/9C.5.12/9C.5.15 and 9C.6.4/9C.6.7 (PDF 781-795), each pointing
to the family's implemented reference stress with the equivalent membrane and bending stress of 9C.2.2.2 (Eqs. 9C.1/9C.2).

The through-wall stress σ(x) is entered as points (x/t, σ) spanning the full wall and treated as piecewise linear; x runs from the
cracked surface. K = ∫0a h(x,a)σ(x)dx (Eq. 9B.261) is integrated segment by segment in closed form (the weight functions 9B.262/9B.263
are sums of half-integer powers, so a linear σ integrates exactly): a uniform stress therefore reproduces σ0·G0·√(πa/Q) and a linear
stress σ1·G1·(a/t)·√(πa/Q) identically, which the tests assert. Pm and Pb come from the exact piecewise-linear form of Eqs. 9C.1/9C.2.
Interpretations: register EDR-C71 to EDR-C73. A stateless calculator in consistent units (US in, psi, psi√in; SI mm, MPa, MPa√m).
"""
import math
from types import SimpleNamespace

from .circumferential import g2_g4, q_factor, rcscce1, table_9b_11, table_9b_14_15, u_360, poly as beta_poly
from .cylinder_tables import lookup_coefficients
from .fad import fad_ordinate, step_8_9
from .infinite_crack import lookup as infinite_lookup
from .interaction_table import InteractionUnavailable, lookup_xi
from .plate import g_infinite, plate_reference, width_factor
from .sphere import mt_sphere, table_9b_18, table_9b_19_20
from .through_wall import folias_mt

CALCULATOR_VERSION = '1.7.1'   # 1.7.1 (0.99.44): the second piece mapped from a − a(1 − s) so it meets the tip exactly (EDR-H85); 1.7.0 (0.99.43): 1 − sin φ without cancellation and the second-piece variable pinned to [0, 1] near φ = π/2 (EDR-H84); 1.6.0 (0.99.41): the second piece of Eq. 9B.300 integrated in the stable product form (R-55, EDR-H82); 1.5.0 (0.99.35): the adopted 9B.14.4 kernel (EDR-H74); 1.4.0 (0.99.33): errata 23-879 items 7/8 in the 9B.3.6 closed form; 1.3.0 (0.98.12): K at any crack-front angle φ by 9B.14.4/9B.14.5(c) (Eqs. 9B.281–9B.300, EDR-C123); 1.2.0 (0.98.9): outside longitudinal families
FAMILIES = {
    'plate_infinite': ('KPSCL2', 'RPSCL2', '9B.3.3 / 9C.3.3'),
    'plate_semi': ('KPSCE3', 'RPSCE3', '9B.3.6 / 9C.3.6'),
    'cyl_long_infinite': ('KCSCLL3', 'RCSCLL3', '9B.5.6 / 9C.5.6'),
    'cyl_circ_360': ('KCSCCL3', 'RCSCCL3', '9B.5.9 / 9C.5.9'),
    'cyl_long_semi': ('KCSCLE3', 'RCSCLE3', '9B.5.12 / 9C.5.12'),
    'cyl_circ_semi': ('KCSCCE3', 'RCSCCE3', '9B.5.15 / 9C.5.15'),
    'sphere_360': ('KSSCCL3', 'RSSCCL3', '9B.6.4 / 9C.6.4'),
    'sphere_semi': ('KSSCCE3', 'RSSCCE3', '9B.6.7 / 9C.6.7'),
}


def plate_closed_form_coefficients(a, c, t):
    """9B.3.6 (Eqs. 9B.49-9B.70): the plate semi-elliptical weight-function coefficients M1-M3 (deepest point, from Y0/Y1 fits) and
    N1-N3 (surface point, from F0/F1 fits) as printed, without the tabulated G0/G1 of 9B.14.3."""
    at, ac = a/t, a/c
    q = q_factor(a, c)
    b0 = 1.10190 - 0.019863*ac - 0.043588*ac**2                                       # 9B.54
    b1 = 4.32489 - 14.9372*ac + 19.4389*ac**2 - 8.52318*ac**3                          # 9B.55
    b2 = -3.03329 + 9.96083*ac - 12.582*ac**2 + 5.3462*ac**3                           # 9B.56 as corrected by errata 23-879 item 7 (0.99.33)
    y0 = b0 + b1*at**2 + b2*at**4                                                       # 9B.53
    a0 = 0.456128 - 0.114206*ac - 0.046523*ac**2                                       # 9B.58
    a1 = 3.022 - 10.8679*ac + 14.94*ac**2 - 6.8537*ac**3                               # 9B.59
    a2 = -2.28655 + 7.88771*ac - 11.0675*ac**2 + 5.16354*ac**3                         # 9B.60
    y1 = a0 + a1*at**2 + a2*at**4                                                       # 9B.57
    m1 = math.pi/math.sqrt(2*q)*(4*y0 - 6*y1) - 24/5                                   # 9B.50
    m2 = 3.0                                                                            # 9B.51
    m3 = 2*(math.pi/math.sqrt(2*q)*y0 - m1 - 4)                                         # 9B.52
    alpha = 1.14326 + 0.0175996*at + 0.501001*at**2                                     # 9B.66
    beta = 0.458320 - 0.102985*at - 0.398175*at**2                                      # 9B.67
    gamma = 0.976770 - 0.131975*at + 0.484875*at**2                                     # 9B.69 as corrected by errata 23-879 item 8 (0.99.33)
    delta = 0.448863 - 0.173295*at - 0.267775*at**2                                     # 9B.70
    f0 = alpha*ac**beta                                                                 # 9B.65
    f1 = gamma*ac**delta                                                                # 9B.68
    n1 = math.pi/math.sqrt(4*q)*(30*f1 - 18*f0) - 8                                     # 9B.62
    n2 = math.pi/math.sqrt(4*q)*(60*f0 - 90*f1) + 15                                    # 9B.63
    n3 = -(1 + n1 + n2)                                                                 # 9B.64
    return {'deepest': {'m1': m1, 'm2': m2, 'm3': m3, 'y0': y0, 'y1': y1, 'equations': ['9B.49', '9B.50', '9B.51', '9B.52', '9B.53', '9B.54', '9B.55', '9B.56', '9B.57', '9B.58', '9B.59', '9B.60']},
            'surface': {'m1': n1, 'm2': n2, 'm3': n3, 'f0': f0, 'f1': f1, 'equations': ['9B.61', '9B.62', '9B.63', '9B.64', '9B.65', '9B.66', '9B.67', '9B.68', '9B.69', '9B.70']},
            'q': q}


def wf_coefficients(g0, g1, q, deepest):
    """Eqs. 9B.267-9B.269 (deepest, M1-M3) or 9B.270-9B.272 (surface, N1-N3) from the G0/G1 reference solutions."""
    if deepest:
        return {'m1': 2*math.pi/math.sqrt(2*q)*(3*g1 - g0) - 24/5, 'm2': 3.0,
                'm3': 6*math.pi/math.sqrt(2*q)*(g0 - 2*g1) + 8/5}
    return {'m1': 3*math.pi/math.sqrt(q)*(2*g0 - 5*g1) - 8, 'm2': 15*math.pi/math.sqrt(q)*(3*g1 - g0) + 15,
            'm3': 3*math.pi/math.sqrt(q)*(3*g0 - 10*g1) - 8}


# 0.99.35 (EDR-H74): the 9B.14.4 forms as adopted by the owner's decision of 24 October 2026 (EDR-H72): Eq. 9B.291 with M2 = (3 − M1)/3 and
# Eq. 9B.288 with 910 for the ηz coefficient. Evidence (docs/evidence/crack-front-derivation-20261024.*, crack-front-stable-form-20261024.py):
# the printed M1/M3 (9B.290/9B.292) solve the G0/G1 moment conditions of 9B.298/9B.299 only with the reversed M2; G2–G4 then equal the exact
# moments only with 910, the only value for which the G42 bracket vanishes at φ = π/2 (with 909, G4 diverges at the deepest point). Not an
# issued correction; 'as_printed' keeps the 2021 forms for comparison.
KERNEL_FORMS = ('adopted', 'as_printed')


def crack_front_coefficients(g0, g1, q, phi, form='adopted'):
    """9B.14.4: M1–M4 (Eqs. 9B.290–9B.293) from G0/G1 at the crack-front angle φ, with z = sin φ, δ = √(1 + z), ω = √(1 − z), η = √(1/z − 1)
    (Eqs. 9B.294–9B.297); 0 < φ < π/2 (the endpoints use 9B.14.3)."""
    if form not in KERNEL_FORMS:
        raise ValueError(form)
    z = math.sin(phi)
    if not 0 < z < 1:
        raise ValueError('The 9B.14.4 crack-front coefficients are given for 0 < φ < π/2; use the 9B.14.3 forms at φ = 0 and φ = π/2.')
    rq = math.sqrt(q)
    # 0.99.43 (EDR-H84): 1 − sin φ = 2 sin²((π/2 − φ)/2) without cancellation, so ω, η and the (z − 1) factors keep their precision near φ = π/2
    one_minus_z = 2*math.sin((math.pi/2 - phi)/2)**2
    delta, omega, eta = math.sqrt(1 + z), math.sqrt(one_minus_z), math.sqrt(one_minus_z/z)
    m1 = ((-1050*math.pi*g1 + 105*math.pi*g0*(3 + 7*z) - 4*rq*(35 - 70*z + 35*z**2 + 189*delta*z**0.5 + 61*delta*z**1.5))
          / (rq*(168 + 152*z)*z**0.5*delta))                                                                                 # 9B.290
    m2 = (3 - m1)/3 if form == 'adopted' else (m1 - 3)/3                                                                      # 9B.291 (EDR-H74)
    m3 = -2*(-105*math.pi*g1 + 45*math.pi*g0*z + rq*(28 + 24*z - 52*z**2 + 44*delta*z**1.5))/(rq*(19*z + 21)*one_minus_z*eta)  # 9B.292
    m4 = -(1 + m3*eta)*z/one_minus_z                                                                                           # 9B.293
    # n = M3·η·(z − 1) without the cancelling factors (−21 + 2z + 19z² = (19z + 21)(z − 1)); the stable second-piece integral uses it
    n = 2*(-105*math.pi*g1 + 45*math.pi*g0*z + rq*(28 + 24*z - 52*z**2 + 44*delta*z**1.5))/(rq*(19*z + 21))
    return {'m1': m1, 'm2': m2, 'm3': m3, 'm4': m4, 'n': n, 'z': z, 'one_minus_z': one_minus_z, 'delta': delta, 'omega': omega, 'eta': eta,
            'g0': g0, 'g1': g1, 'form': form}


def g2_g4_at_phi(m, q):
    """9B.14.4: G2, G3, G4 at the angle φ from M1 and M3 (Eqs. 9B.281–9B.289). The adopted form (EDR-H74) is evaluated with the M3 terms
    combined: M3·η = n/(z − 1) with n = 2(−105πG1 + 45πG0z + √Q(28 + 24z − 52z² + 44δz^1.5))/(√Q(19z + 21)), and each M3 bracket of
    9B.282/9B.285/9B.288 equals (z − 1) times a polynomial, so the (z − 1) cancels exactly and no precision is lost near φ = π/2; it equals
    the printed arrangement (with 910) to rounding and, unlike it, holds to the deepest point."""
    z, d, w, e, m1, m3 = m['z'], m['delta'], m['omega'], m['eta'], m['m1'], m['m3']
    rq = math.sqrt(q)
    if m.get('form', 'adopted') == 'adopted':
        g0, g1 = m['g0'], m['g1']
        n = 2*(-105*math.pi*g1 + 45*math.pi*g0*z + rq*(28 + 24*z - 52*z**2 + 44*d*z**1.5))/(rq*(19*z + 21))
        g2 = rq/(945*math.pi)*(108 + 180*z + 576*z**2 - 864*z**3 + (1056 + 128*m1)*d*z**2.5 + n*(-171*z**2 - 99*z - 45))      # 9B.281–9B.283
        g3 = rq/(13860*math.pi)*(880 + 1232*z + 2112*z**2 + 7040*z**3 - 11264*z**4 + (13056 + 1280*m1)*d*z**3.5
                                 + n*(-2057*z**3 - 1353*z**2 - 825*z - 385))                                                     # 9B.284–9B.286
        g4 = rq/(45045*math.pi)*(1820 + 2340*z + 3328*z**2 + 5824*z**3 + 19968*z**4 - 33280*z**5 + (37376 + 3072*m1)*d*z**4.5
                                 + n*(-5681*z**4 - 4017*z**3 - 2769*z**2 - 1729*z - 819))                                        # 9B.287–9B.289 (910)
        return [g2, g3, g4]
    g21 = 108 + 180*z + 576*z**2 - 864*z**3 + (1056 + 128*m1)*d*z**2.5                                                      # 9B.281
    g22 = m3*(45*e + 54*e*z + 72*e*z**2 - 315*w*z**2.5 + 144*e*z**3)                                                         # 9B.282
    g2 = rq/(945*math.pi)*(g21 + g22)                                                                                         # 9B.283
    g31 = 880 + 1232*z + 2112*z**2 + 7040*z**3 - 11264*z**4 + (13056 + 1280*m1)*d*z**3.5                                     # 9B.284
    g32 = m3*(385*e + 440*e*z + 528*e*z**2 + 704*e*z**3 - 3465*w*z**3.5 + 1408*e*z**4)                                       # 9B.285
    g3 = rq/(13860*math.pi)*(g31 + g32)                                                                                       # 9B.286
    g41 = 1820 + 2340*z + 3328*z**2 + 5824*z**3 + 19968*z**4 - 33280*z**5 + (37376 + 3072*m1)*d*z**4.5                       # 9B.287
    g42 = m3*(819*e + 909*e*z + 1040*e*z**2 + 1248*e*z**3 + 1664*e*z**4 - 9009*w*z**4.5 + 3328*e*z**5)                       # 9B.288
    g4 = rq/(45045*math.pi)*(g41 + g42)                                                                                       # 9B.289
    return [g2, g3, g4]


def wf_integrate_at_phi(points_xt, a, t, m, phi):
    """Eq. 9B.300: K = ∫0^(a sin φ) h1 σ dx + ∫(a sin φ)^a h2 σ dx with h1/h2 from Eqs. 9B.298/9B.299, the piecewise-linear σ integrated in
    closed form. With s = sin φ: u = 1 − x/(a s) on the first part (h1 = √(s+1)/√(π a s u)·[1 + M1 u + M2 u²]) and v = x/(a s) − 1 on the
    second (h2 = √(1−s)/√(π a s v)·[1 + M3 v^½ + M4 v]).

    0.99.41 (EDR-H82, review R-55/R36-06): the second part is integrated in w = v/η² ∈ [0, 1] (x = a s + a(1 − s)w), where it becomes
    √(a/π)·∫ w^−½ [(1 − s) − n w^½ + (n − (1 − s)) w] σ dw with n = M3·η·(z − 1) — the product forms of M3 and M4 with the vanishing width,
    with no cancellation, so a narrow second part near φ = π/2 keeps its finite contribution. No piece is skipped by an absolute width."""
    s = m['z']
    xs = a*s
    total = 0.0
    scale1 = math.sqrt((1 + s)*a*s/math.pi)
    scale2 = math.sqrt(a/math.pi)
    s1m = m.get('one_minus_z', 1 - s)
    width2 = a*s1m
    n = m['n'] if 'n' in m else -m['m3']*m['eta']*s1m
    second = ((s1m, -0.5), (-n, 0.0), (n - s1m, 0.5))
    # 0.99.43 (EDR-H84): w is pinned to [0, 1] — at the crack tip x = a it is exactly 1. (a − a·s)/(a(1 − s)) lost all precision near φ = π/2
    # (Codex: 89.999999° on a 0.6 in plate crack gave w = 1.667 and K 2 % high).
    # 0.99.44 (EDR-H85): the second part is mapped from x0 = a − a(1 − s), so x = x0 + width·w meets the tip x = a exactly at w = 1 for both
    # the bounds and σ(w); a·s and a − a(1 − s) differ only by rounding, and the first part keeps its own junction a·s.
    x0 = a - width2
    w_of = lambda x: 1.0 if x >= a else 0.0 if x <= xs else min(max((x - x0)/width2, 0.0), 1.0)
    for (x1t, s1), (x2t, s2) in zip(points_xt, points_xt[1:]):
        x1, x2 = x1t*t, x2t*t
        if x1 >= a:
            break
        aa, bb = _segment_stress(x1, s1, x2, s2)                                      # σ(x) = aa + bb·x on the segment
        # first part: x in [x1, min(x2, xs)] → u from 1 − x/xs
        lo, hi = x1, min(x2, xs)
        if hi > lo:
            u_hi, u_lo = 1 - lo/xs, 1 - hi/xs                                       # u decreases with x
            cu, su = aa + bb*xs, -bb*xs                                               # σ(u) = aa + bb·xs(1 − u)
            total += scale1*sum(c*_power_integral(pw, u_lo, u_hi, cu, su) for c, pw in ((1.0, -0.5), (m['m1'], 0.5), (m['m2'], 1.5)))
        # second part: x in [max(x1, xs), min(x2, a)] → w = (x − x0)/(a(1 − s))
        lo, hi = max(x1, xs), min(x2, a)
        if hi > lo and width2 > 0:
            w_lo, w_hi = w_of(lo), w_of(hi)
            cw, sw = aa + bb*x0, bb*width2                                            # σ(w) = aa + bb·(x0 + a(1 − s)w)
            total += scale2*sum(c*_power_integral(pw, w_lo, w_hi, cw, sw) for c, pw in second)
    return total


def crack_front_block(points_xt, a, t, q, fw, phi_deg, g0, g1):
    """0.98.12: the 9B.14.4 / 9B.14.5(c) forms at the angle φ with the identity ratios an independent reviewer needs (EDR-C123); since 0.99.35
    (EDR-H74) evaluated with the adopted kernel, the as-printed forms kept beside it for comparison."""
    phi = math.radians(phi_deg)
    m = crack_front_coefficients(g0, g1, q, phi)                                                    # 9B.290–9B.297 (adopted)
    g234 = g2_g4_at_phi(m, q)                                                                       # 9B.281–9B.289 (adopted)
    printed = crack_front_coefficients(g0, g1, q, phi, form='as_printed')
    root = math.sqrt(math.pi*a/q)
    k_wf = wf_integrate_at_phi(points_xt, a, t, m, phi)*fw                                          # 9B.298–9B.300
    uniform = wf_integrate_at_phi([(0.0, 1.0), (1.0, 1.0)], a, t, m, phi)/(g0*root)
    linear = wf_integrate_at_phi([(0.0, 0.0), (1.0, 1.0)], a, t, m, phi)/(g1*(a/t)*root)
    as_printed = {'wf': printed, 'g2_g4': g2_g4_at_phi(printed, q), 'k_weight_function': wf_integrate_at_phi(points_xt, a, t, printed, phi)*fw,
                  'identity': {'uniform_ratio': wf_integrate_at_phi([(0.0, 1.0), (1.0, 1.0)], a, t, printed, phi)/(g0*root),
                               'linear_ratio': wf_integrate_at_phi([(0.0, 0.0), (1.0, 1.0)], a, t, printed, phi)/(g1*(a/t)*root)}}
    g_int = [wf_integrate_at_phi([(i/400, (i/400)**k) for i in range(401)], a, t, m, phi)/((a/t)**k*root) for k in (2, 3, 4)]
    pm, pb = equivalent_membrane_bending(points_xt, t)
    # Eq. 9B.274 with the entered σ(x) reduced to a fourth-order fit is not attempted; the comparison uses the uniform-plus-linear part of σ(x)
    # (Pm, Pb → σ0 = Pm + Pb, σ1 = −2Pb) with the tabulated G0/G1 and the printed G2–G4 for the remaining terms of a least-squares quartic.
    from .residual_9d import fit_quartic
    coeffs = list(fit_quartic([(x, s) for x, s in points_xt])) if len(points_xt) >= 5 else None
    k_poly = None
    if coeffs is not None:
        gs = [g0, g1, *g234]
        k_poly = sum(gs[i]*coeffs[i]*(a/t)**i for i in range(5))*root*fw                            # 9B.274
    return {'angle_degrees': phi_deg, 'beta': phi_deg/90, 'g0': g0, 'g1': g1, 'wf': m, 'g2_g4': g234, 'g2_g4_integrated': g_int,
            'k_weight_function': k_wf, 'k_polynomial_9b_274': k_poly, 'quartic_fit': coeffs,
            'identity': {'uniform_ratio': uniform, 'linear_ratio': linear}, 'kernel_form': 'adopted', 'kernel_basis': 'EDR-H74',
            'as_printed': as_printed,
            'equations': ['9B.281', '9B.282', '9B.283', '9B.284', '9B.285', '9B.286', '9B.287', '9B.288', '9B.289', '9B.290', '9B.291', '9B.292', '9B.293',
                          '9B.294', '9B.295', '9B.296', '9B.297', '9B.298', '9B.299', '9B.300'],
            'status': 'evaluated'}


def _power_integral(p, lo, hi, const, slope):
    """∫ u^p (const + slope·u) du from lo to hi, p > −1 (closed form)."""
    f = lambda u: const*u**(p + 1)/(p + 1) + slope*u**(p + 2)/(p + 2)
    return f(hi) - f(lo)


def _segment_stress(x1, s1, x2, s2):
    """σ(x) = A + B·x on the segment."""
    b = (s2 - s1)/(x2 - x1)
    return s1 - b*x1, b


def wf_integrate(points_xt, a, t, m, deepest):
    """K = ∫0a h(x,a)σ(x)dx (Eq. 9B.261) with h from Eq. 9B.262 (deepest, u = 1 − x/a) or 9B.263 (surface, v = x/a),
    integrated in closed form over the piecewise-linear σ between the entered points."""
    coef = [1.0, m['m1'], m['m2'], m['m3']]
    powers = [-0.5, 0.0, 0.5, 1.0]
    total = 0.0
    scale = math.sqrt(2*a/math.pi) if deepest else 2*math.sqrt(a/math.pi)
    for (x1t, s1), (x2t, s2) in zip(points_xt, points_xt[1:]):
        x1, x2 = x1t*t, x2t*t
        if x1 >= a - 1e-15:
            break
        x2 = min(x2, a)
        if deepest:
            u1, u2 = 1 - x1/a, 1 - x2/a                        # u decreases along the segment
            aa, bb = _segment_stress(x1, s1, x2t*t, s2)         # the original segment line, clamped only in the bounds
            # σ as a function of u: x = a(1 − u) → σ = (aa + bb·a) − bb·a·u
            cu, su = aa + bb*a, -bb*a
            total += scale*sum(c*_power_integral(p, u2, u1, cu, su) for c, p in zip(coef, powers))
        else:
            v1, v2 = x1/a, x2/a
            aa, bb = _segment_stress(x1, s1, x2t*t, s2)
            cv, sv = aa, bb*a                                   # σ(v) = aa + bb·a·v
            total += scale*sum(c*_power_integral(p, v1, v2, cv, sv) for c, p in zip(coef, powers))
    return total


def equivalent_membrane_bending(points_xt, t):
    """Eqs. 9C.1/9C.2 for the piecewise-linear σ over the full wall: Pm = (1/t)∫σdx, Pb = (6/t²)∫σ(t/2 − x)dx (exact)."""
    pm = pb = 0.0
    for (x1t, s1), (x2t, s2) in zip(points_xt, points_xt[1:]):
        d = x2t - x1t
        pm += d*(s1 + s2)/2
        aa, bb = _segment_stress(x1t, s1, x2t, s2)              # σ(ξ) = aa + bb·ξ, ξ = x/t
        # ∫(aa + bb·ξ)(1/2 − ξ)dξ = aa·ξ/2 + bb·ξ²/4 − aa·ξ²/2 − bb·ξ³/3, evaluated exactly per segment.
        lo, hi = x1t, x2t
        integral = (aa*(hi**1/1)/2 + bb*(hi**2/2)/2 - aa*hi**2/2 - bb*hi**3/3) - (aa*(lo/1)/2 + bb*(lo**2/2)/2 - aa*lo**2/2 - bb*lo**3/3)
        pb += 6*integral
    return pm, pb


def _sigma_at(points_xt, xt):
    for (x1, s1), (x2, s2) in zip(points_xt, points_xt[1:]):
        if x1 - 1e-12 <= xt <= x2 + 1e-12:
            return s1 + (s2 - s1)*(xt - x1)/(x2 - x1)
    raise ValueError('The stress points do not cover the requested position.')


def _family_g(spec, points_needed):
    """(G0, G1) per crack-front point plus Q, fw and the lookup evidence for the selected family."""
    family = spec.family
    t = spec.thickness
    a = spec.depth
    at = a/t
    if family == 'plate_infinite':
        g = g_infinite(at)
        return {'deepest': (g[0], g[1])}, 1.0, 1.0, {'table_9b_2_equation_form': True}, None
    if family == 'plate_semi':
        c = spec.half_length
        ac = a/c
        if (getattr(spec, 'plate_coefficients', None) or 'table_9b_12') == 'closed_form':
            if not 0.1 < ac <= 1.0 + 1e-12:
                raise ValueError('The 9B.3.6 closed-form weight function is given for 0.1 < a/c ≤ 1.0 (9B.3.6.2(b)(2)).')
            if not 0 < at <= 0.8 + 1e-12:
                raise ValueError('The 9B.3.6 closed-form weight function is given for 0 < a/t ≤ 0.8 (9B.3.6.2(b)(1)).')
            closed = plate_closed_form_coefficients(a, c, t)
            fw = width_factor(c, a, t, spec.half_width)
            return {'deepest': None, 'surface': None}, closed['q'], fw, {'closed_form_9b_3_6': closed}, c
        if not 0.03125 - 1e-12 <= ac <= 1.0 + 1e-12:
            raise ValueError('KPSCE3 uses the Table 9B.12 coefficients at t/Ri = 0; this project evaluates 0.03125 ≤ a/c ≤ 1.0 (as KPSCE2).')
        q = q_factor(a, c)
        fw = width_factor(c, a, t, spec.half_width)
        a0, a1, lookup = lookup_coefficients('inside', {'t_over_ri': 0.0, 'a_over_c': ac, 'a_over_t': at})
        return {'deepest': (sum(a0), sum(a1)), 'surface': (a0[0], a1[0])}, q, fw, {'table_9b_12_t_over_ri_0': lookup, 'rows': (a0, a1)}, c
    ri = spec.inside_radius
    if family == 'cyl_long_infinite':
        g, lookup = infinite_lookup('9B.10', spec.surface, t/ri, at)
        return {'deepest': (g[0], g[1])}, 1.0, 1.0, {'table_9b_10': lookup}, None
    if family == 'cyl_circ_360':
        g, lookup = table_9b_11(spec.surface, t/ri, at)
        return {'deepest': (g[0], g[1])}, 1.0, 1.0, {'table_9b_11': lookup}, None
    if family == 'cyl_long_semi':
        c = spec.half_length
        q = q_factor(a, c)
        a0, a1, lookup = lookup_coefficients(spec.surface, {'t_over_ri': t/ri, 'a_over_c': a/c, 'a_over_t': at})
        return {'deepest': (sum(a0), sum(a1)), 'surface': (a0[0], a1[0])}, q, 1.0, {'table_9b_12_13': lookup, 'rows': (a0, a1)}, c
    if family == 'cyl_circ_semi':
        c = spec.half_length
        q = q_factor(a, c)
        rows, lookup = table_9b_14_15(spec.surface, t/ri, a/c, at)
        return {'deepest': (beta_poly(rows['a0'], 1.0), beta_poly(rows['a1'], 1.0)),
                'surface': (beta_poly(rows['a0'], 0.0), beta_poly(rows['a1'], 0.0))}, q, 1.0, {'table_9b_14_15': lookup, 'rows': (rows['a0'], rows['a1'])}, c
    if family == 'sphere_360':
        g, lookup = table_9b_18(spec.surface, t/ri, at)
        return {'deepest': (g[0], g[1])}, 1.0, 1.0, {'table_9b_18': lookup}, None
    c = spec.half_length                                        # sphere_semi
    q = q_factor(a, c)
    rows, lookup = table_9b_19_20(spec.surface, t/ri, a/c, at)
    return {'deepest': (beta_poly(rows['a0'], 1.0), beta_poly(rows['a1'], 1.0)),
            'surface': (beta_poly(rows['a0'], 0.0), beta_poly(rows['a1'], 0.0))}, q, 1.0, {'tables_9b_19_20': lookup, 'rows': (rows['a0'], rows['a1'])}, c


def _reference(spec, pm, pb):
    """The family's implemented reference stress with the equivalent Pm/Pb (and σmc from the optional pressure where the form needs it)."""
    family, t, a = spec.family, spec.thickness, spec.depth
    at = a/t
    if family == 'plate_infinite':
        ref = plate_reference(SimpleNamespace(thickness=t, depth=a, half_length=None, half_width=None, restraint='pin_jointed',
                                              shape='infinite', loading='polynomial'), pm, pb)
        ref['branch'] = 'RPSCL2 (9C.3.2 form)'
        return ref
    if family == 'plate_semi':
        ref = plate_reference(SimpleNamespace(thickness=t, depth=a, half_length=spec.half_length, half_width=spec.half_width,
                                              restraint=spec.restraint, shape='semi_elliptical', loading='polynomial'), pm, pb)
        ref['branch'] = 'RPSCE3 (9C.3.4 form)'
        return ref
    ri = spec.inside_radius
    if family in ('cyl_long_infinite', 'sphere_360'):
        ms = 1/(1 - at)                                                                        # 9C.65 / 9C.66
        ref_val = (pb + math.sqrt(pb**2 + 9*(ms*pm*(1 - at)**2)**2))/(3*(1 - at)**2)           # 9C.64
        return {'branch': ('RCSCLL3' if family == 'cyl_long_infinite' else 'RSSCCL3') + ' (9C.5.4.1 form, Eq. 9C.64)',
                'pm': pm, 'pb': pb, 'alpha': at, 'ms': ms, 'sigma_ref': ref_val, 'equations': ['9C.1', '9C.2', '9C.64', '9C.65', '9C.66']}
    if family == 'cyl_circ_360':
        if ri/t < 2 - 1e-12:
            raise ValueError('RCSCCL3 is evaluated for Ri/t ≥ 2 here (Eq. 9C.84); the 1 ≤ Ri/t < 2 interpolation of the circumferential tool is not applied (EDR-C72).')
        sigma_mc = spec.pressure*ri/t                                                          # 9C.82 / 9C.83
        tau = t/(ri + t)
        z = 1/(1 - at*((2 - 2*tau + at*tau)/(2 - tau)))                                        # 9C.79
        sig_m = math.sqrt(((sigma_mc - z*pm)**2 + sigma_mc**2 + (z*pm)**2)/2)                  # 9C.78
        u = u_360(at, ri/t)                                                                    # 9C.84
        ref_val = (pb + math.sqrt(pb**2 + 9*(u*sig_m*(1 - at)**2)**2))/(3*(1 - at)**2)         # 9C.77
        return {'branch': 'RCSCCL3 (9C.5.8 form, Eq. 9C.77)', 'pm': pm, 'pb': pb, 'sigma_mc': sigma_mc, 'z': z, 'sigma_m_eq': sig_m,
                'u': u, 'alpha': at, 'sigma_ref': ref_val, 'equations': ['9C.1', '9C.2', '9C.77', '9C.78', '9C.79', '9C.82/9C.83', '9C.84']}
    c = spec.half_length
    if family == 'cyl_circ_semi':
        sigma_mc = spec.pressure*ri/t
        ref = rcscce1(SimpleNamespace(inside_radius=ri, thickness=t, depth=a, surface=spec.surface), pm, sigma_mc, pb, c)
        ref['branch'] = 'RCSCCE3 (9C.5.13.1 form)'
        ref['pm'] = pm
        ref['equations'] = ['9C.1', '9C.2'] + ref['equations']
        return ref
    # cyl_long_semi and sphere_semi: Eq. 9C.85 with Ms from Mt(λa); the cylinder uses the 9C.15 Folias factor, the sphere its 9C.15 sphere form.
    alpha = at/(1 + t/c)                                                                       # 9C.86
    lam_a = 1.818*c/math.sqrt(ri*a)                                                            # 9C.19
    mt = folias_mt(lam_a) if family == 'cyl_long_semi' else mt_sphere(lam_a)                   # 9C.15
    ms = 1/(1 - at + at/mt)                                                                    # 9C.18
    gg = 1 - 20*(a/(2*c))**0.75*alpha**3                                                       # 9C.32
    ref_val = (gg*pb + math.sqrt((gg*pb)**2 + 9*(ms*pm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)  # 9C.85
    return {'branch': ('RCSCLE3' if family == 'cyl_long_semi' else 'RSSCCE3') + ' (9C.5.10.1 form, Eq. 9C.85)',
            'pm': pm, 'pb': pb, 'alpha': alpha, 'lambda_a': lam_a, 'mt': mt, 'ms': ms, 'g': gg, 'sigma_ref': ref_val,
            'equations': ['9C.1', '9C.2', '9C.85', '9C.86', '9C.32', '9C.18', '9C.19', '9C.15']}


def weight_function(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    family = spec.family
    method, rmethod, clause = FAMILIES[family]
    t, a = spec.thickness, spec.depth
    if not 0 < a < t:
        raise ValueError('The crack depth must be positive and less than the wall thickness.')
    pts = [(float(x), float(s)) for x, s in spec.stress_points]
    if len(pts) < 2 or any(x2 <= x1 + 1e-12 for (x1, _), (x2, _) in zip(pts, pts[1:])):
        raise ValueError('Enter at least two stress points with strictly increasing x/t.')
    if abs(pts[0][0]) > 1e-9 or abs(pts[-1][0] - 1.0) > 1e-9:
        raise ValueError('The stress points must span the full wall: the first at x/t = 0 and the last at x/t = 1 '
                         '(x from the cracked surface; Pm and Pb integrate over the whole thickness, Eqs. 9C.1/9C.2).')
    notes = []
    if family.startswith('cyl') or family.startswith('sphere'):
        if spec.inside_radius is None:
            raise ValueError('This family needs the inside radius.')
    gpts, q, fw, lookups, c = _family_g(spec, None)
    root = math.sqrt(math.pi*a/q)
    phi_deg = getattr(spec, 'crack_front_angle', None)
    rows = lookups.pop('rows', None)
    crack_front = None
    if phi_deg is not None:
        # 0.98.12 (EDR-C123) / 0.99.35 (EDR-H74): K at an intermediate crack-front angle by the adopted 9B.14.4 / 9B.14.5(c) kernel, with the
        # as-printed forms beside it. This tool's FAD keeps the two endpoints; the assessment routes evaluate the whole front (0.99.36).
        if rows is None:
            raise ValueError('A crack-front angle applies to the semi-elliptical families with tabulated G0/G1 polynomials in β = 2φ/π '
                             '(not to the infinite-length families or the 9B.3.6 closed form).')
        if not 0 < phi_deg < 90:
            raise ValueError('The crack-front angle must lie strictly between 0° and 90°; the endpoints are the surface and deepest points.')
        crack_front = crack_front_block(pts, a, t, q, fw, phi_deg, beta_poly(rows[0], phi_deg/90), beta_poly(rows[1], phi_deg/90))
    residual = spec.residual_stress
    secondary = getattr(spec, 'secondary_stress', 0.0) or 0.0
    points = []
    closed = lookups.get('closed_form_9b_3_6')
    for name, g01 in gpts.items():
        deepest = name == 'deepest'
        if closed is not None:
            # 9B.3.6: M1-M3 / N1-N3 printed closed forms; G0 and G1 follow from them by integrating a uniform and a linear stress (EDR-C112).
            m = {k: closed[name][k] for k in ('m1', 'm2', 'm3')}
            g0 = wf_integrate([(0.0, 1.0), (1.0, 1.0)], a, t, m, deepest)/root
            g1 = wf_integrate([(0.0, 0.0), (1.0, 1.0)], a, t, m, deepest)/root/(a/t)
        else:
            g0, g1 = g01
            m = wf_coefficients(g0, g1, q, deepest)
        kp = wf_integrate(pts, a, t, m, deepest)*fw                                            # 9B.261 (fw per Eq. 9B.48)
        g234 = g2_g4(g0, g1, q, deepest)
        points.append({'position': name, 'g0': g0, 'g1': g1, 'g2_g4': list(g234), 'wf': m,
                       'kp': kp, 'k_residual': g0*residual*root*fw, 'k_secondary': g0*secondary*root*fw,
                       'fad_length': a if deepest else c})
    if closed is not None:
        notes.append('KPSCE3 by the printed 9B.3.6 weight function (Eqs. 9B.49–9B.70: M1–M3 from the Y0/Y1 fits, N1–N3 from the F0/F1 fits); '
                     'G0 and G1 shown are the uniform and linear integrals of that weight function.')
    pm, pb = equivalent_membrane_bending(pts, t)
    reference = _reference(spec, pm, pb)
    if reference['pm'] < 0:
        raise ValueError('Compressive equivalent primary membrane stress is outside the reference-stress branch implemented here.')
    ref = reference['sigma_ref']
    if not (math.isfinite(ref) and ref > 0):
        raise ValueError('The reference stress is not positive and finite for these inputs.')
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    for pt in points:
        constraint = spec.tip_constraint if pt['position'] == 'surface' else spec.deepest_constraint
        divisor = 6 if constraint == 'plane_strain' else 2
        pt['constraint'] = constraint
        kp, ksr, flen = pt['kp'], pt['k_residual'] + pt['k_secondary'], pt['fad_length']
        kp_raw = kp
        kp, ksr, step89 = step_8_9(kp, ksr)              # 0.99.23 (EDR-H62): 9.4.3.2 STEPs 8/9
        eff = flen + (ksr/spec.yield_strength)**2/(divisor*math.pi)
        phi0 = math.sqrt(eff/flen)
        xi, source, missing, x = 1.0, 'No residual stress: interaction contribution is zero.', None, None
        if ksr > 0:
            if kp == 0:
                source = 'K-primary = 0: Φ = Φ0 (9.4.3.2(j)(3)).'
            else:
                x = phi0*ksr*lr/kp
                try:
                    xi, source = lookup_xi(lr, x)['xi'], 'Table 9.3 (automatic, bilinear interpolation pending review)'
                except InteractionUnavailable as exc:
                    xi, missing = None, str(exc)
        phi = phi0*xi if xi is not None else None
        kr = (kp + phi*ksr)*kf/spec.toughness if phi is not None else None
        pt.update(kp=kp_raw*kf, **({'step_8_9': step89} if step89 else {}), k_residual=pt['k_residual']*kf, k_secondary=pt['k_secondary']*kf,
                  fad={'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing, 'phi': phi,
                       'kr': kr, 'kr_limit': limit, 'within_envelope': None if kr is None or limit is None else kr <= limit})
    krs = [pt['fad']['kr'] for pt in points]
    if lr > spec.lr_max or any(k is not None and limit is not None and k > limit for k in krs):
        status = 'outside_envelope'
    elif any(k is None for k in krs):
        status = 'incomplete'
    else:
        status = 'within_envelope'
    governing = max(points, key=lambda pt: pt['fad']['kr'] or 0)['position'] if status != 'incomplete' else None
    if crack_front is not None:
        ap = crack_front['as_printed']['identity']
        notes.append(f"Crack-front angle φ = {phi_deg:g}° (not in this tool's FAD, which keeps the endpoints): G0/G1 from the family polynomials at β = 2φ/π; "
                     "M1–M4 by Eqs. 9B.290–9B.293 and G2–G4 by Eqs. 9B.281–9B.289 as adopted by owner decision (EDR-H74: M2 = (3 − M1)/3, 910 in Eq. 9B.288; "
                     "not an issued correction); K by Eq. 9B.300 with the weight functions of Eqs. 9B.298/9B.299 and by Eq. 9B.274. The adopted kernel reproduces "
                     f"the uniform and linear loads at {crack_front['identity']['uniform_ratio']:.6f} and {crack_front['identity']['linear_ratio']:.6f}; the "
                     f"2021 printed forms, kept for comparison, give {ap['uniform_ratio']:.3f} and {ap['linear_ratio']:.3f}.")
    notes += [f'{method}: K = ∫h(x,a)σ(x)dx (Eq. 9B.261) with h from Eqs. 9B.262/9B.263 and M/N from Eqs. 9B.267–9B.272 using the '
              f"family's tabulated G0/G1 ({clause}). The entered σ(x) is piecewise linear and each segment is integrated in closed form (EDR-C71).",
              'A uniform entered stress reproduces σ0·G0·√(πa/Q) exactly, and a linear stress σ1·G1·(a/t)·√(πa/Q) exactly (the weight-function identities).',
              f'Reference stress: {reference["branch"]} with Pm and Pb from the exact piecewise-linear Eqs. 9C.1/9C.2.',
              'The weld-/geometry-specific stress distribution must come from a stress analysis of the uncracked component; the workbench does not compute it.',
              'A uniform residual (or secondary) stress, if entered, uses G0 directly (the uniform identity).',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    if family == 'cyl_long_infinite' and t/spec.inside_radius >= 1:
        notes.append('t/Ri ≥ 1: heavy-wall applicability of the shell reference formula is not established (as RCSCLL2).')
    return {'calculator_version': CALCULATOR_VERSION, 'solution': f'{method} / {rmethod}', 'family': family, 'clause': clause, 'crack_front': crack_front,
            'k_equation': '9B.261', 'q': q, 'fw': fw, 'a_over_t': a/t, 'a_over_c': (a/c if c else None), 'points': points,
            'pm': pm, 'pb': pb, 'stress_points': pts,
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'deepest': spec.deepest_constraint, 'surface': spec.tip_constraint}, 'coefficients': lookups,
            'disposition': 'not_evaluated', 'notes': notes, 'source_pdf_pages': [529, 533, 548, 549, 551, 553, 555, 557, 565, 566, 567, 569, 781, 782, 787, 790, 793, 794, 795]}
