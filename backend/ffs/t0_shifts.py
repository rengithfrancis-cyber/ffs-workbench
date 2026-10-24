"""Master Curve index-temperature adjustments (0.89.0, EDR-D12): 9F.4.7 temper embrittlement of Cr-Mo steels (T0 from FATT),
9F.4.6.2 hydrogen (temperature shift or arrest toughness), 9F.4.5.2 dynamic loading and 9F.4.5.3 crack arrest (T0 shift).
Temperatures in °C (SI) or °F (US); yield strength in MPa (SI) or ksi (US). Equations read from the rendered pages PDF 889–895."""
import math


def x_bar(p, sb, sn, as_):
    return (10*p + 5*sb + 4*sn + as_)*100                                    # 9F.107 / 9F.117


def j_factor(mn, si_, p, sn):
    return (mn + si_)*(p + sn)*10000                                        # 9F.112


J_VINTAGE = {'post_1990': 100.0, '1975_1990': 146.0, 'pre_1975': 230.0}    # 9F.4.7.3(a)(1)(ii); post-1990 J = 100 per errata 23-879 item 19 (0.99.33)


def fatt_125cr(x, si):
    return -87.355 + 11.437*x - 0.14712*x**2 if si else -125.239 + 20.5866*x - 0.26480*x**2      # 9F.108 / 9F.109


def fatt_225cr_j(j, si):
    if j <= 50:
        return -30.0 if si else -22.0
    if j >= 230:
        return 120.0 if si else 248.0
    return 0.8333*j - 71.667 if si else 1.50*j - 97.0                       # 9F.113 / 9F.114


def fatt_225cr_x(x, si):
    if x <= 10:
        return -30.0 if si else -22.0
    if x >= 23:
        return 120.0 if si else 248.0
    return 11.538*x - 145.385 if si else 20.769*x - 229.692                 # 9F.118 / 9F.119


def temper_t0(spec, si):
    """T0 for a temper-embrittled Cr-Mo steel (9F.4.7.2 / 9F.4.7.3) with the chemistry parameter and its basis."""
    grade = spec.grade
    shift = 50.0 if si else 90.0                                             # 9F.110/111, 9F.115/116, 9F.120/121
    if grade == '1.25cr_0.5mo':
        if spec.x_bar is not None:
            x, basis = spec.x_bar, 'X̄ supplied'
        elif spec.tramp_p is not None:
            x, basis = x_bar(spec.tramp_p, spec.tramp_sb or 0, spec.tramp_sn or 0, spec.tramp_as or 0), 'X̄ from tramp elements (Eq. 9F.107)'
        else:
            x, basis = 35.0, 'tramp elements unknown: conservative X̄ = 35 (9F.4.7.2(a)(2))'
        fatt = fatt_125cr(x, si)
        return fatt - shift, {'parameter': 'X̄', 'value': x, 'basis': basis, 'fatt': fatt,
                              'equations': ['9F.107' if 'tramp' in basis else None, '9F.108' if si else '9F.109', '9F.110' if si else '9F.111']}
    if grade == '2.25cr_1mo_base':
        if spec.j_factor is not None:
            j, basis = spec.j_factor, 'J supplied'
        elif spec.tramp_mn is not None:
            j, basis = j_factor(spec.tramp_mn, spec.tramp_si or 0, spec.tramp_p or 0, spec.tramp_sn or 0), 'J from Mn, Si, P, Sn (Eq. 9F.112)'
        else:
            j, basis = J_VINTAGE[spec.vintage or 'pre_1975'], f'tramp elements unknown: J by vintage ({(spec.vintage or "pre_1975").replace("_", " ")}), 9F.4.7.3(a)(1)(ii)'
        fatt = fatt_225cr_j(j, si)
        return fatt - shift, {'parameter': 'J', 'value': j, 'basis': basis, 'fatt': fatt,
                              'equations': ['9F.112' if 'Mn' in basis else None, '9F.113' if si else '9F.114', '9F.115' if si else '9F.116']}
    # 2.25Cr-1Mo weld metal: X̄; unknown tramp elements → no worse than the base metal (9F.4.7.3(b)(1)(ii))
    if spec.x_bar is None and spec.tramp_p is None:
        base = type(spec)(**{**spec.model_dump(), 'grade': '2.25cr_1mo_base'})
        t0, d = temper_t0(base, si)
        d['basis'] = 'weld tramp elements unknown: weld metal taken as no worse than the base metal (9F.4.7.3(b)(1)(ii)); ' + d['basis']
        return t0, d
    x, basis = (spec.x_bar, 'X̄ supplied') if spec.x_bar is not None else (x_bar(spec.tramp_p, spec.tramp_sb or 0, spec.tramp_sn or 0, spec.tramp_as or 0), 'X̄ from tramp elements (Eq. 9F.117)')
    fatt = fatt_225cr_x(x, si)
    return fatt - shift, {'parameter': 'X̄', 'value': x, 'basis': basis, 'fatt': fatt,
                          'equations': ['9F.117' if 'tramp' in basis else None, '9F.118' if si else '9F.119', '9F.120' if si else '9F.121']}


def hydrogen_shift(spec, si):
    """9F.4.6.2(a): returns (shift, force_arrest, note)."""
    if spec.concentration_ppm <= 1:
        return 0.0, False, 'Hydrogen ≤ 1 ppm: effect on toughness negligible (9F.4.6.2).'
    if spec.material == '2.25cr_1mo':
        if spec.alternative_shift is not None:
            return spec.alternative_shift, False, f'Alternative temperature shift from material data (9F.4.6.2(a)(1)): {spec.alternative_basis}'
        return (50.0 if si else 90.0), False, '2.25Cr-1Mo: upper-limit shift T_shift = 50 °C (90 °F), Eqs. 9F.103/9F.104.'
    if spec.material == '2.25cr_1mo_v':
        return 0.0, False, '2.25Cr-1Mo-V: no shift, Eqs. 9F.105/9F.106.'
    return 0.0, True, ('Carbon steel or low-chrome alloy: no shift is defined; the Master Curve arrest toughness is used as the lower bound '
                       '(9F.4.6.2(a)(3), 9F.4.5.3). The arrest toughness is no threshold for subcritical hydrogen-assisted growth.')


def zener_hollomon(t0, ys, si):
    return 1.78*math.exp(((t0 + 273.15)/194)**1.9 + (ys/44.2)**0.37) if si else 1.78*math.exp(((t0 + 459.67)/349)**1.9 + (ys/6.41)**0.37)   # 9F.93/94


def dynamic_shift(t0, ys, k_dynamic, k_static, si):
    gamma = zener_hollomon(t0, ys, si)
    r = math.log(k_dynamic/k_static)
    if r <= 0:
        raise ValueError('The dynamic stress-intensity rate must exceed the quasi-static rate (9F.4.5.2 STEP 3).')
    if gamma - r <= 0:
        raise ValueError('9F.95/9F.96: Γ − ln(K̇dynamic/K̇static) must be positive; the loading rate is outside the correlation.')
    return ((t0 + 273.15) if si else (t0 + 459.67))*r/(gamma - r), gamma           # 9F.95 / 9F.96


def arrest_shift(t0, ys, nickel, si):
    if nickel is not None and nickel > 1:
        e = 5.48 - (t0 + 273.15)/172.0 + ys/27000 - nickel/4.3 if si else 5.48 - (t0 + 459.67)/309.6 + ys/3916.0 - nickel/4.3   # 9F.100/101
        return (math.exp(e) if si else 1.8*math.exp(e)), '9F.100' if si else '9F.101'
    e = 5.25 - (t0 + 273.15)/162.6 + ys/1897.4 if si else 5.25 - (t0 + 459.67)/292.7 + ys/275.1                                 # 9F.98/99
    return (math.exp(e) if si else 1.8*math.exp(e)), '9F.98' if si else '9F.99'


def adjust_t0(t0, adj, yield_input, si):
    """Apply the adjustments in the order temper embrittlement → hydrogen → loading rate. Returns (T0 used, record)."""
    steps = [{'step': 'Master Curve T0 (9F.4.3.2)', 't0': t0}]
    if adj.temper_embrittlement is not None:
        t0_te, detail = temper_t0(adj.temper_embrittlement, si)
        detail['equations'] = [e for e in detail['equations'] if e]
        t0_new = max(t0, t0_te)
        steps.append({'step': f'Temper embrittlement ({adj.temper_embrittlement.grade.replace("_", " ")}), 9F.4.7', 't0_embrittled': t0_te,
                      't0': t0_new, **detail,
                      'rule': '9F.4.7.1: the lower toughness governs, i.e. the higher of the two T0 values' + (' — embrittlement governs' if t0_te > t0 else ' — no effect')})
        t0 = t0_new
    rate = adj.loading_rate
    if adj.hydrogen is not None:
        shift, force_arrest, note = hydrogen_shift(adj.hydrogen, si)
        t0 += shift
        steps.append({'step': 'Hydrogen, 9F.4.6.2', 'concentration_ppm': adj.hydrogen.concentration_ppm, 'shift': shift, 't0': t0, 'note': note})
        if force_arrest and rate != 'arrest':
            if rate == 'dynamic':
                raise ValueError('Hydrogen > 1 ppm in a carbon or low-chrome steel requires the arrest toughness (9F.4.6.2(a)(3)); select the arrest loading rate.')
            rate = 'arrest'
    ys = yield_input if si else yield_input/1000.0                           # σysA in MPa or ksi
    if rate == 'dynamic':
        k_static = adj.k_rate_static if adj.k_rate_static is not None else (1.0 if si else 0.91)
        shift, gamma = dynamic_shift(t0, ys, adj.k_rate_dynamic, k_static, si)
        t0 += shift
        steps.append({'step': 'Dynamic loading, 9F.4.5.2', 'gamma': gamma, 'k_rate_dynamic': adj.k_rate_dynamic, 'k_rate_static': k_static,
                      'yield_strength': ys, 'shift': shift, 't0': t0, 'equations': ['9F.93' if si else '9F.94', '9F.95' if si else '9F.96', '9F.97']})
    elif rate == 'arrest':
        shift, eq = arrest_shift(t0, ys, adj.nickel_percent, si)
        t0 += shift
        steps.append({'step': 'Crack arrest, 9F.4.5.3', 'nickel_percent': adj.nickel_percent, 'yield_strength': ys, 'shift': shift, 't0': t0,
                      'equations': [eq, '9F.102']})
    if not math.isfinite(t0):
        raise ValueError('The adjusted Master Curve T0 is not finite.')
    return t0, {'loading_rate': rate, 'steps': steps, 't0_used': t0, 'basis': adj.basis,
                'order': 'temper embrittlement (9F.4.7) → hydrogen (9F.4.6.2) → loading rate (9F.4.5); project order (EDR-D12)',
                'yield_note': 'σysA is the yield strength input at the assessment temperature (MPa or ksi).'}
