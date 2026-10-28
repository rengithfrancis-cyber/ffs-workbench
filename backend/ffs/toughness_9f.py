"""Annex 9F toughness routes added from the owner's Kmat workbook (0.92.0, EDR-D13): the Charpy transition consistent with the
ASME VIII exemption curves and the reference temperature (9F.2.4.2–9F.2.4.3, Eqs. 9F.22–9F.29), the ASME VIII Div 1/2
toughness (9F.3.5, Eqs. 9F.40–9F.43), and the sub-size Charpy correction (9F.2.2(b), Eqs. 9F.1–9F.4). Equations read from the
rendered pages PDF 873–880. US: °F, ksi, ft·lb, ksi√in; SI: °C, MPa, J, MPa√m."""
import math

D_EXEMPTION = {'A': (45.6, 114.0), 'B': (24.4, 76.0), 'C': (3.3, 38.0), 'D': (-11.1, 12.0)}   # 9F.27 (°C, °F)
C_TANH = (36.7, 66.0)                                                                          # 9F.28
CV_DEFAULT = {'carbon': (20.0, 15.0), 'low_alloy': (27.0, 20.0)}                              # 9F.2.4.3 (J, ft·lb)


def check_specified_yield(value, si):
    """0.99.49/0.99.50 (owner Figure 2, Codex R-75; EDR-H91): the specified minimum yield strength is entered in the input stress unit
    (psi or MPa). A value below 10 ksi / 69 MPa is below any structural steel, so it is a unit mistake (36 typed for a 36 ksi steel gave
    Tref −78 °F instead of +74 °F); every consumer of σmsys refuses it here, the assessment resolver and the standalone tools alike.
    Returns the value in the input unit."""
    floor, unit, example = (69.0, 'MPa', 'a 250 MPa steel is 250 MPa') if si else (10000.0, 'psi', 'a 36 ksi steel is 36000 psi')
    if value is not None and value < floor:
        raise ValueError(f'Specified minimum yield strength {value:g} {unit} is below any structural steel; the field takes {unit} ({example}).')
    return value


def cv_upper(sigma, si):
    """9F.22 (J, MPa) / 9F.23 (ft·lb, ksi): upper-shelf Charpy energy for the exemption-curve transition."""
    if si:
        return (0.290*math.sqrt(3)*sigma - 27)**2/(0.535*sigma) + sigma/101.7
    return (2*math.sqrt(3)*sigma - 27)**2/(5*sigma) + sigma/20


def cv_lower(si):
    """9F.24/9F.25 with K_Id-LS from 9F.26."""
    return (29.7/14.155)**2 if si else (27/15)**2


def charpy_tref(curve, sigma_msys, steel, cv, si):
    """9F.29: T_ref = D + (C/2)·ln[(Cv − Cv_LS)/(Cv_US − Cv)]; returns (Tref, detail)."""
    D = D_EXEMPTION[curve][0 if si else 1]
    C = C_TANH[0 if si else 1]
    cv_used = cv if cv is not None else CV_DEFAULT[steel][0 if si else 1]
    us, ls = cv_upper(sigma_msys, si), cv_lower(si)
    if not ls < cv_used < us:
        raise ValueError(f'9F.29 needs C_V-LS < C_V < C_V-US: {ls:.4g} < {cv_used:.4g} < {us:.4g} fails for σmsys = {sigma_msys:g} '
                         f'{"MPa" if si else "ksi"}; the exemption-curve transition cannot give T_ref.')
    tref = D + C/2*math.log((cv_used - ls)/(us - cv_used))
    return tref, {'exemption_curve': curve, 'D': D, 'C': C, 'cv': cv_used, 'cv_basis': 'supplied' if cv is not None else
                  f'9F.2.4.3 default for {"carbon" if steel == "carbon" else "low-alloy"} steel', 'cv_upper': us, 'cv_lower': ls,
                  'k_id_lower_shelf': 29.7 if si else 27.0, 'tref': tref,
                  'equations': ['9F.22' if si else '9F.23', '9F.24' if si else '9F.25', '9F.26', '9F.27', '9F.28', '9F.29']}


def asme_viii_toughness(temperature, curve, sigma_msys, rate, si):
    """9F.40–9F.43: K_Id (dynamic) or K_IC (static) consistent with the ASME VIII exemption curves."""
    D = D_EXEMPTION[curve][0 if si else 1]
    C = C_TANH[0 if si else 1]
    shift = 0.0 if rate == 'dynamic' else (41.67 if si else 75.0)
    ratio = (186.16 if si else 27.0)/sigma_msys
    k = (0.1594 if si else 1.0)*sigma_msys*(math.sqrt(3) + (math.sqrt(3) - ratio)*math.tanh((temperature - (D - shift))/C))
    eq = {('dynamic', True): '9F.40', ('dynamic', False): '9F.41', ('static', True): '9F.42', ('static', False): '9F.43'}[(rate, si)]
    return k, {'D': D, 'C': C, 'shift': shift, 'equation': eq}


def subsize_charpy(cv_ss, tt_ss, t_ss, si):
    """9F.1–9F.4: C_V-std = C_V-ss·(t_std/t_ss); TT_std = TT_ss + T_shift with T_shift from 9F.3/9F.4 as corrected by errata 23-879
    item 16 (leading minus sign, 0.99.33): the shift is positive for a sub-size specimen. The errata does not change Eq. 9F.1."""
    t_std = 10.0 if si else 10/25.4
    if not 0 < t_ss <= t_std:
        raise ValueError('9F.1 applies to a sub-size specimen thinner than the 10 mm standard specimen.')
    cv_std = cv_ss*(t_std/t_ss)
    ratio = t_ss/10.0 if si else 2.54*t_ss
    inner = 2*ratio**0.25 - 1
    if inner <= 0:
        raise ValueError('9F.3/9F.4 is undefined for this specimen thickness (2(t_ss/10 mm)^0.25 − 1 ≤ 0).')
    shift = -(51.4 if si else 92.52)*math.log(inner)
    return {'cv_std': cv_std, 't_std': t_std, 't_shift': shift, 'tt_std': tt_ss + shift,
            'equations': ['9F.1', '9F.2', '9F.3' if si else '9F.4'],
            'source': 'Eqs. 9F.3/9F.4 as corrected by errata 23-879 item 16 (2023): leading minus sign',
            'caution': ('With the errata sign the full-size transition is at a higher temperature than the sub-size one (TT_std > TT_ss), '
                        'as 9F.2.2(a)(2) states. Eq. 9F.1 (energy scaled by t_std/t_ss) is unchanged by the errata; the owner workbook\'s '
                        'inverse energy ratio remains an open decision (EDR-D14).')}
