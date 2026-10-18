"""Cylindrical shell minimum thickness, MAWP and membrane stress (Annex 2C, 2C.3.3.1) and the Part 3 brittle
fracture screening and minimum allowable temperature (3.1.5(h), 3.4.2.1 Level 1, 3.4.3.1 Level 2 Method A).

Sources (supplied 2021 PDF, equations read on rendered pages):
- Annex 2C Eqs. 2C.9–2C.23, PDF 99–100.
- Part 3: 3.1.5(h)/3.1.6 (PDF 193), 3.4.2.1 (PDF 197–199), 3.4.3.1 Eqs. 3.2–3.9 (PDF 200–202), Table 3.4 curve equations
  for Figures 3.5 and 3.7 (PDF 216–217), Figure 3.7 notes (PDF 230), nomenclature E* = max(E, 0.80) (PDF 214).

All calculations are in US customary units (psi, in, °F); callers convert. These are numerical steps only: the
equipment MAT and code acceptance remain the engineer's.
"""
import math

COMPONENT_VERSION = '1.0.0'
PSI_8KSI = 8000.0


def cylinder(pressure, radius, thickness, allowable, e_longitudinal=1.0, e_circumferential=1.0, t_sl=0.0, formula='annex_2c'):
    """Annex 2C 2C.3.3.1 for a cylinder. formula 'annex_2c' selects (a)/(c) or (b)/(d) by the printed limits;
    'exponential' uses the (b)/(d) forms at every pressure (the VIII-2 4.3 alternative 2C.3.3 permits)."""
    p, r, t, s = pressure, radius, thickness, allowable
    if not (p >= 0 and r > 0 and t > 0 and s > 0 and t > t_sl >= 0):
        raise ValueError('Annex 2C needs P ≥ 0, R > 0, S > 0 and t > t_sl ≥ 0.')
    se_c, se_l = s*e_longitudinal, s*e_circumferential
    thin_c = p*r/(se_c - 0.6*p) if se_c > 0.6*p else math.inf                          # 2C.9
    use_a = formula == 'annex_2c' and p <= 0.385*se_c and thin_c <= 0.5*r
    if use_a:
        circ = {'branch': '(a)', 'equations': ['2C.9', '2C.10', '2C.11'], 'tmin': thin_c,
                'mawp': se_c*t/(r + 0.6*t), 'sigma_m': p/e_longitudinal*(r/t + 0.6)}
    else:
        circ = {'branch': '(b)', 'equations': ['2C.12', '2C.13', '2C.14'], 'tmin': r*(math.exp(p/se_c) - 1),
                'mawp': se_c*math.log((r + t)/r), 'sigma_m': p/e_longitudinal/math.log((r + t)/r)}
    tl = t - t_sl
    thin_l = p*r/(2*se_l + 0.4*p) + t_sl                                                 # 2C.15
    use_c = formula == 'annex_2c' and p <= 1.25*se_l and thin_l <= 0.5*r
    if use_c:
        long = {'branch': '(c)', 'equations': ['2C.15', '2C.16', '2C.17'], 'tmin': thin_l,
                'mawp': 2*se_l*tl/(r - 0.4*tl), 'sigma_m': p/(2*e_circumferential)*(r/tl - 0.4)}
    else:
        long = {'branch': '(d)', 'equations': ['2C.18', '2C.19', '2C.20'], 'tmin': r*(math.sqrt(p/se_l + 1) - 1) + t_sl,
                'mawp': se_l*(((r + tl)/r)**2 - 1), 'sigma_m': p/e_circumferential/(((r + tl)/r)**2 - 1)}
    result = {'circumferential': circ, 'longitudinal': long,
              'tmin': max(circ['tmin'], long['tmin']), 'mawp': min(circ['mawp'], long['mawp']),
              'sigma_max': max(circ['sigma_m'], long['sigma_m']),                       # 2C.21–2C.23
              'formula': formula}
    if not all(math.isfinite(v) for v in (result['tmin'], result['mawp'], result['sigma_max'])):
        raise ValueError('Annex 2C values exceed the supported numerical range.')
    return result


def figure_3_5(curve, t):
    """Table 3.4 equations for the Figure 3.5 exemption curves (US: t in inches, MAT in °F)."""
    if not 0 < t <= 6.0:
        raise ValueError('Figure 3.5 covers governing thicknesses 0 < t ≤ 6 in.')
    if curve == 'A':
        return 18.0 if t <= 0.394 else (-76.911 + 284.85*t - 27.560*t**2)/(1.0 + 1.7971*t - 0.17887*t**2)
    if curve == 'B':
        return -20.0 if t <= 0.394 else (-135.79 + 171.56*t**0.5 + 103.63*t - 172.0*t**1.5 + 73.737*t**2 - 10.535*t**2.5)
    if curve == 'C':
        return -55.0 if t <= 0.394 else 101.29 - 255.50/t + 287.86/t**2 - 196.42/t**3 + 69.457/t**4 - 9.8082/t**5
    if curve == 'D':
        return -55.0 if t <= 0.50 else -92.965 + 94.065*t - 39.812*t**2 + 9.6838*t**3 - 1.1698*t**4 + 0.054687*t**5
    raise ValueError('Exemption curve must be A, B, C or D.')


def figure_3_7_curve(allowable_room):
    """Figure 3.7 Notes 2–4: curve threshold by design allowable stress at room temperature (psi)."""
    if allowable_room <= 17500:
        return 'Note 2', 0.40
    if allowable_room <= 20000:
        return 'Note 3', 0.35
    if allowable_room <= 25000:
        return 'Note 4', 0.30
    return None, None


def temperature_reduction(rts):
    """Table 3.4, Figure 3.7: TR (°F) for Rts above the curve threshold."""
    if rts >= 0.6:
        return 100.0*(1.0 - rts), 'TR = 100(1 − Rts)'
    return (-9979.57 - 14125.0*rts**1.5 + 9088.11*math.exp(rts) - 17.3893*math.log(rts)/rts**2,
            'TR = −9979.57 − 14125.0Rts^1.5 + 9088.11exp(Rts) − 17.3893 ln(Rts)/Rts²')


def brittle_fracture(spec, component):
    """Part 3 numerical steps. spec (US units): cet, thickness_nominal, loss, fca, e_longitudinal, start ('curve'|'impact_test'),
    curve, governing_thickness, impact_test_temperature, pwht, p1_group, weld_thickness, allowable_room, rts_basis,
    rating_pressure, assessment_pressure, construction_code, specified_yield."""
    notes, steps = [], {}
    screening = {'sigma_max': component['sigma_max'], 'threshold': PSI_8KSI, 'over_8ksi': component['sigma_max'] > PSI_8KSI,
                 'thickness_2in': spec.thickness_nominal >= 2.0,
                 'required': component['sigma_max'] > PSI_8KSI and spec.thickness_nominal >= 2.0}
    if spec.construction_code == 'div2_2007_or_later':
        notes.append('3.4.2.1(a): for vessels built to the 2007 or later editions of VIII-2 the current VIII-2 toughness rules should be used. '
                     'The Part 3 Level 1/Level 2 steps below are shown for comparison; the VIII-2 rules are not in the source set.')
    # Level 1, STEP 1.
    tg = spec.governing_thickness or spec.thickness_nominal
    if spec.start == 'curve':
        permitted = not (tg > 4.0 and spec.cet < 120.0)
        if spec.specified_yield is not None and spec.specified_yield > 65000:
            permitted = False
            notes.append('Option A exemption curves are limited to specified minimum yield ≤ 65 ksi (3.4.2.1(d)(1)(i)); a Level 3 assessment is required.')
        if not permitted:
            notes.append('Governing thickness above 4 in with CET colder than 120 °F: the Figure 3.5 curves are not permitted (3.4.2.1(e)(1)(v)).')
        mat_14 = figure_3_5(spec.curve, min(tg, 6.0)) if tg <= 6.0 else None
        step_15 = bool(spec.pwht and spec.p1_group and spec.weld_thickness is not None and spec.weld_thickness <= 1.5)
        mat_1 = max(mat_14 - 30.0, -55.0) if (step_15 and mat_14 is not None) else mat_14          # Eq. 3.1
        steps['level_1'] = {'option': 'A', 'curve': spec.curve, 'governing_thickness': tg, 'mat_step_1_4': mat_14,
                            'step_1_5_applied': step_15, 'mat': mat_1, 'curves_permitted': permitted,
                            'equations': ['Table 3.4 (Figure 3.5)'] + (['3.1'] if step_15 else [])}
        start = mat_14
    else:
        mat_1 = spec.impact_test_temperature
        steps['level_1'] = {'option': 'B', 'impact_test_temperature': mat_1, 'mat': mat_1, 'step_1_5_applied': False,
                            'curves_permitted': True, 'equations': []}
        start = mat_1
        permitted = True
    level_1_pass = mat_1 is not None and permitted and spec.cet >= mat_1
    steps['level_1']['satisfied'] = level_1_pass
    # Level 2 Method A.
    note, threshold = figure_3_7_curve(spec.allowable_room)
    level_2 = {'curve_note': note, 'threshold': threshold, 'applicable': note is not None and start is not None and permitted}
    if note is None:
        level_2['reason'] = 'Method A applies only to components with an allowable stress ≤ 25 ksi (3.4.3.1(b)); a Level 3 assessment is required.'
    elif start is None or not permitted:
        level_2['reason'] = 'No Level 1 starting MAT is available for Method A.'
    if level_2['applicable']:
        e_star = max(spec.e_longitudinal, 0.80)
        if spec.rts_basis == 'thickness':
            rts = component['tmin']*e_star/(spec.thickness_nominal - spec.loss - spec.fca)                   # Eq. 3.2
            basis = {'equation': '3.2', 'tmin': component['tmin']}
        elif spec.rts_basis == 'stress':
            rts = component['sigma_max_e1']*e_star/(spec.allowable_room*spec.e_longitudinal)                 # Eq. 3.3
            basis = {'equation': '3.3', 'applied_stress': component['sigma_max_e1']}
        else:
            rts = spec.assessment_pressure/spec.rating_pressure                                              # Eq. 3.4
            basis = {'equation': '3.4', 'rating_pressure': spec.rating_pressure}
        level_2.update(rts=rts, e_star=e_star, basis=spec.rts_basis, **basis)
        if rts <= threshold:
            tr, tr_equation, reduced, equation = None, None, -155.0, 'STEP 4 (I): Rts ≤ threshold → MAT = −155 °F'
        else:
            tr, tr_equation = temperature_reduction(rts)
            if spec.start == 'curve':
                reduced, equation = max(start - tr, -55.0), '3.5'
            elif spec.impact_test_temperature <= -50.0:
                reduced, equation = max(start - tr, -155.0), '3.6'
            elif spec.pwht:
                reduced, equation = max(start - tr, -155.0), '3.8'
            else:
                reduced, equation = max(start - tr, -55.0), '3.7'
        # Project reading (EDR-D08): a "reduced" MAT is never warmer than its starting point.
        guarded = min(reduced, start)
        level_2.update(tr=tr, tr_equation=tr_equation, mat_step_4=reduced, equation=equation, start=start,
                       guard_applied=guarded != reduced, mat_step_4_used=guarded)
        step_5 = bool(spec.start == 'curve' and spec.p1_group and spec.weld_thickness is not None and spec.weld_thickness <= 1.5 and spec.pwht)
        mat_2 = max(guarded - 30.0, -155.0) if step_5 else guarded                                         # Eq. 3.9
        level_2.update(step_5_applied=step_5, mat=mat_2, satisfied=spec.cet >= mat_2)
    steps['level_2_method_a'] = level_2
    final = min([m for m in (mat_1 if permitted else None, level_2.get('mat')) if m is not None], default=None)
    return {'screening': screening, 'steps': steps, 'mat': final, 'cet': spec.cet,
            'satisfied': final is not None and spec.cet >= final, 'notes': notes,
            'source_pdf_pages': [193, 197, 198, 199, 200, 201, 202, 214, 216, 217, 230]}
