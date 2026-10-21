"""Level 3 Method C (0.99.22, EDR-H61): the J-based FAD of Annex 9G.4.2 for the configuration of interest (9.4.4.1(c); supplied 2021 PDF 944–946).

The engineer supplies the elastic-plastic finite element results — the applied primary stress and the J-integral at each load step (primary loads
only, applied proportionally) — with E and ν, the operating primary stress and the elastic K of the secondary and residual stresses (STEP 11, by
crack-face traction or weight function). The product carries out STEPs 4–14: K_J = √(J·E/(1 − ν²)) (Eq. 9G.1); the elastic K_I^P per unit stress
from the initial slope of K_J against stress (STEP 5); Kr = K_I^P/K_J at each step (Eq. 9G.2); Kr at Lr = 1 (Eq. 9G.4) and the stress σ* where the
curve reaches it, so F_ref = σys/σ* and Lr = σ/σ* (Eqs. 9G.3, 9G.5, 9G.6); the FAD curve to the Figure 9.19 cut-off (STEP 8); the operating point
with Φ by the Part 9 procedure (STEP 12) and Kr by Eq. 9G.7. The finite element analysis itself (9G.3) is the engineer's."""
import math

from .interaction_table import InteractionUnavailable, lookup_xi


def kj(j, modulus, poisson, si):
    """Eq. 9G.1. US: J in in·lb/in², E in psi → psi√in. SI: J in kJ/m², E in MPa → MPa√m (J·10⁻³ MPa·m)."""
    return math.sqrt((j*1e-3 if si else j)*modulus/(1 - poisson**2))


def kr_at_unit_lr(modulus, ys):
    """Eq. 9G.4: Kr at Lr = 1 with ε_ref = 0.002 + σys/E: [E·ε_ref/σys + σys/(2E·ε_ref)]^−½."""
    e_ref = 0.002 + ys/modulus
    return (modulus*e_ref/ys + ys/(2*modulus*e_ref))**-0.5


def method_c_block(request, result):
    spec = request.method_c
    si = request.inputs.unit_system == 'SI'
    ys = request.inputs.yield_strength
    steps = sorted((float(s), float(j)) for s, j in spec.steps)
    if any(s <= 0 or j <= 0 for s, j in steps):
        raise ValueError('Method C load steps need positive applied stress and J (9G.4.2 STEP 3).')
    k = [(s, kj(j, spec.modulus, spec.poisson, si)) for s, j in steps]
    n = min(spec.elastic_steps, len(k))
    slope = sum(s*kv for s, kv in k[:n])/sum(s*s for s, _ in k[:n])                     # STEP 5: K_I^P per unit stress, through the origin
    curve = [(s, slope*s/kv) for s, kv in k]                                               # Eq. 9G.2
    target = kr_at_unit_lr(spec.modulus, ys)                                               # Eq. 9G.4
    star = None
    for (s0, k0), (s1, k1) in zip(curve, curve[1:]):
        if (k0 - target)*(k1 - target) <= 0 and k0 != k1:
            star = s0 + (target - k0)*(s1 - s0)/(k1 - k0)
            break
    if star is None:
        raise ValueError(f'The load steps do not reach Kr = {target:.4g} (Lr = 1, Eq. 9G.4): extend the analysis into the fully plastic range (9G.4.2 STEP 3).')
    f_ref = ys/star                                                                         # Eq. 9G.6
    lr_cap = (result.get('fad') or {}).get('lr_max') or request.fad.lr_max
    # 0.99.24 (Codex R-32): the full FE curve is kept for evaluation; the displayed curve is clipped at the cut-off with an interpolated end point.
    full = [[0.0, 1.0]] + [[s/star, kr] for s, kr in curve]
    fad_curve = [pt for pt in full if pt[0] <= lr_cap + 1e-12]
    if fad_curve[-1][0] < lr_cap - 1e-12 and full[-1][0] > lr_cap:
        k = next(i for i, pt in enumerate(full) if pt[0] > lr_cap)
        (l0, k0), (l1, k1) = full[k - 1], full[k]
        fad_curve.append([lr_cap, k0 + (k1 - k0)*(lr_cap - l0)/(l1 - l0)])
    lr = spec.operating_stress/star                                                         # Eqs. 9G.3/9G.5: σref = F_ref·σ
    kp = slope*spec.operating_stress                                                        # STEP 10
    ksr = spec.k_sr                                                                         # entered in the K input unit (psi√in US, MPa√m SI)
    # 0.99.24 (Codex R-31): the effective dimension follows the crack form — c for a through-wall crack (any representation), a otherwise.
    from .engine import through_wall_selected
    through = through_wall_selected(request)
    length = request.inputs.half_length if through else request.inputs.depth
    if not length:
        raise ValueError('Method C STEP 12 needs the ' + ('half-length c of the through-wall crack.' if through else 'flaw depth a.'))
    constraint = request.fad.edge_constraint if through else request.fad.base_constraint
    divisor = 6 if constraint == 'plane_strain' else 2
    # 0.99.24 (Codex R-29): (K/σys)² has units of length in m for SI (MPa√m / MPa) and in for US; the dimension is mm or in.
    zone = (ksr/ys)**2/(divisor*math.pi)*(1000.0 if si else 1.0)
    phi0 = math.sqrt((length + zone)/length) if ksr > 0 else 1.0
    xi, xi_note = 1.0, 'No secondary or residual K: Φ = 1.'
    if ksr > 0 and kp > 0:
        try:
            xi, xi_note = lookup_xi(lr, phi0*ksr*lr/kp)['xi'], 'Table 9.3'
        except InteractionUnavailable as exc:
            raise ValueError(f'Method C STEP 12: {exc}')
    elif ksr > 0:
        xi_note = 'K_I^P = 0: Φ = Φ0 (9.4.3.2(j)(3)).'
    phi = phi0*xi
    kmat = (result.get('material') or {}).get('toughness') or request.inputs.toughness       # resolved toughness, input unit
    kr = (kp + phi*ksr)/kmat                                                                # Eq. 9G.7
    data_limited = False
    if lr > lr_cap:
        limit, inside = None, False
    else:
        limit = next((k0 + (kr1 - k0)*(lr - l0)/(l1 - l0) for (l0, k0), (l1, kr1) in zip(full, full[1:]) if l0 <= lr <= l1), None)
        data_limited = limit is None                                                       # the FE steps end below the operating Lr
        inside = limit is not None and kr <= limit
    unit_k = 'MPa√m' if si else 'psi√in'
    return {'clause': '9.4.4.1(c), Annex 9G.4.2', 'k_elastic_per_stress': slope, 'k_unit': unit_k, 'kr_at_unit_lr': target, 'stress_at_unit_lr': star,
            'f_ref': f_ref, 'fad_curve': fad_curve, 'lr_max': lr_cap, 'elastic_steps': n,
            'operating': {'stress': spec.operating_stress, 'lr': lr, 'kp': kp, 'ksr': ksr, 'phi0': phi0, 'xi': xi, 'xi_source': xi_note, 'phi': phi,
                          'kmat': kmat, 'kr': kr, 'kr_limit': limit, 'within_envelope': None if data_limited else inside,
                          'effective_dimension': 'c' if through else 'a', 'constraint': constraint},
            'status': 'incomplete' if data_limited else 'within_envelope' if inside else 'outside_envelope',
            **({'data_note': 'The finite element steps end below the operating Lr; extend the analysis to evaluate the point.'} if data_limited else {}),
            'equations': ['9G.1', '9G.2', '9G.3', '9G.4', '9G.5', '9G.6', '9G.7'],
            'source': spec.source, 'k_sr_source': spec.k_sr_source,
            'note': 'The FE analysis (9G.3: mesh, crack-tip modelling, convergence, proportional primary loading) and the elastic K_I^SR are the engineer\'s; '
                    'partial safety factors are not prescribed (9G.4.2 STEP 15). A numerical comparison only.'}
