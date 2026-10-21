"""Annex 9F.5 — crack growth laws and material data as a stateless tool (0.98.17, EDR-C128).

Evaluates da/dN (or da/dt) at an entered ΔK, R and K_max for every law printed in 9F.5.2, 9F.5.3.9, 9F.5.4.1 and 9F.5.5, lists the
printed data sets (Tables 9F.4–9F.10) and converts constants between unit systems (9F.5.7). The assessment crack-growth engine
(crack_growth.py, remaining_life.py) is unchanged; this tool records which law and constants an engineer may carry into it.
Equations read on the rendered pages PDF 898–907 and the tables on PDF 919–928. Nothing here evaluates acceptance.
"""
import math

from .crack_growth import PRESETS as TABLE_9F_4_5

LAWS_VERSION = '1.0.2'  # 1.0.2: Collipriest refused where (1 − R)·K_IC ≤ ΔK_th (0.99.12, Codex R-25); 1.0.1: R_E inside the exponent in Eqs. 9F.137/9F.142 (0.99.2, Codex R-10)
MM_PER_IN = 25.4
MPA_M_PER_KSI_IN = 1.0988434                      # 1 ksi√in = 1.0988 MPa√m
GUIDANCE = {
    '9F.5.1.1': 'Fatigue crack growth under cyclic stress: LEFM relates da/dN to ΔK through a growth model (Paris the simplest, 9F.5.2.2); advanced '
                'models account for stress ratio, threshold ΔK_th and plasticity-induced closure for certain materials and environments.',
    '9F.5.1.2': 'Stress corrosion cracking needs a corrosive environment, a static tensile stress and a susceptible material; above a threshold K the '
                'crack accelerates then grows at a velocity nearly independent of K (Figure 9F.8(a)).',
    '9F.5.1.3': 'Hydrogen-assisted cracking (hydrogen embrittlement, HIC, SOHIC, sulfide stress cracking) is most severe at ambient temperature and '
                'low strain rate; growth continues above K_th while a critical hydrogen concentration is maintained at the crack tip and fast fracture '
                'is governed by K_IC-H (Figure 9F.8(b)); a typical model is Eq. 9F.174.',
    '9F.5.1.4': 'Corrosion fatigue: true corrosion fatigue (enhanced rates below K_ISCC), stress corrosion fatigue (plateau above K_ISCC) and their '
                'combination (Figure 9F.9); upper-bound models are advisable.',
    '9F.5.2.1': 'The fatigue laws are summarised, not fully discussed (references [18]–[22]); fatigue cracks in structures with residual stresses may '
                'not show threshold behaviour, which the analysis should consider.',
    '9F.5.2.9': 'ASME VIII Division 3 KD-430 gives Paris-type equations with an R-dependent multiplier and residual stress in R for high-pressure '
                'vessels (design pressure generally above 70 MPa / 10 ksi, autofrettaged vessels); not reproduced here.',
    '9F.5.3.1': 'Crack growth data should come from tests on similar materials and environments; literature data must be checked for applicable '
                'loading and environment.',
    '9F.5.3.2': 'ASME VIII Division 3 models and parameters (low-alloy steels ≤ 621 MPa, high-strength alloy steels, martensitic PH steels, austenitic '
                'stainless steels, aluminium alloys) shall be used for Division 3 vessels; not reproduced here.',
    '9F.5.3.3': 'ASME XI models for nuclear components: ferritic steel in air and light-water reactor, austenitic stainless steel in air and water; not '
                'reproduced here.',
    '9F.5.3.4': 'AFCEN RSE-M models: ferritic and austenitic steels in air, PWR and void, Ni-Cr-Fe in air and PWR; not reproduced here.',
    '9F.5.3.5': 'Table 9F.4: Barsom upper-bound constants for the Paris equation.',
    '9F.5.3.6': 'Table 9F.5: as-welded joint constants (99.5 % limit and mean) for ferritic and austenitic steels, constant-amplitude or random loading.',
    '9F.5.3.7': 'Table 9F.6: BS 7910 screening constants (yield ≤ 600 MPa / 87 ksi), the slope-3 upper bounds of the 9F.5.3.8 equations.',
    '9F.5.3.8': 'Tables 9F.7/9F.8: BS 7910 two-stage constants and thresholds; the mean + 2σ values for R ≥ 0.5 are recommended for as-welded joints.',
    '9F.5.3.9': 'Pipeline steels in crude oil (Eqs. 9F.156–9F.169, mean values) and the API RP 1176 sampling in Table 9F.9.',
    '9F.5.3.10': 'NASGRO parameters are given in reference [20]; not reproduced here.',
    '9F.5.4.1': 'ASME B31.12 PL-3.7.1.b.2 (Eq. 9F.170, Table 9F.10) for carbon steels in gaseous hydrogen pipeline service to 20 MPa (3000 psi), R < 0.5.',
    '9F.5.4.2': 'ASME VIII Division 3 KD-10 testing in hydrogen; Code Case 2938 may be used in lieu of testing for qualifying vessels; not reproduced here.',
    '9F.5.5': 'SCC growth models relate da/dt to K, material, environment and time (Eqs. 9F.171–9F.173); HAC by Eq. 9F.174.',
    '9F.5.6': 'SCC data should come from tests in a similar environment; literature data must be checked (reference [28]).',
    '9F.5.7': 'Unit conversion of C for cyclic (9F.175/9F.176) and time-dependent (9F.177/9F.178) laws: C_B = C_A·F_A/(F_B)^n.',
}
TABLE_9F_6 = {'US': [('ferritic_austenitic_air_212', 'Ferritic and austenitic steels, air or non-aggressive, up to 212 °F', 8.61e-10, 3.0, 1.8, '9F.137/9F.138 (as printed; the SI table cites 9F.135/9F.136)'),
                     ('ferritic_austenitic_air_1112_1hz', 'Ferritic and austenitic steels, air or non-aggressive, 212–1112 °F at ≥ 1 Hz', 8.61e-10, 3.0, 1.8, '9F.137/9F.138'),
                     ('ferritic_marine_cp_68', 'Ferritic steels, marine with cathodic protection, up to 68 °F', 3.80e-9, 3.0, 1.8, '9F.135/9F.136'),
                     ('ferritic_marine_free_68', 'Ferritic steels, marine without cathodic protection, up to 68 °F', 3.80e-9, 3.0, 0.0, '9F.135/9F.136')],
              'SI': [('ferritic_austenitic_air_212', 'Ferritic and austenitic steels, air or non-aggressive, up to 100 °C', 1.65e-8, 3.0, 2.0, '9F.135/9F.136'),
                     ('ferritic_austenitic_air_1112_1hz', 'Ferritic and austenitic steels, air or non-aggressive, 100–600 °C at ≥ 1 Hz', 1.65e-8, 3.0, 2.0, '9F.137/9F.138'),
                     ('ferritic_marine_cp_68', 'Ferritic steels, marine with cathodic protection, up to 20 °C', 7.27e-8, 3.0, 2.0, '9F.135/9F.136'),
                     ('ferritic_marine_free_68', 'Ferritic steels, marine without cathodic protection, up to 20 °C', 7.27e-8, 3.0, 0.0, '9F.135/9F.136')]}
# Table 9F.7 / 9F.7M: (C1 mean, C1 mean+2σ, n1, C2 mean, C2 mean+2σ, n2, transition mean, transition mean+2σ) by environment and R band.
TABLE_9F_7 = {'US': {'air': {'low': (1.79e-15, 6.45e-15, 8.16, 4.29e-10, 7.31e-10, 2.88, 10.45, 9.07), 'high': (1.37e-11, 5.97e-11, 5.1, 6.32e-10, 1.39e-9, 2.88, 5.64, 4.14)},
                     'marine_free': {'low': (2.20e-10, 6.27e-10, 3.42, 5.04e-7, 7.65e-7, 1.3, 38.45, 28.58), 'high': (3.94e-10, 1.26e-9, 3.42, 1.15e-6, 1.51e-6, 1.11, 31.60, 21.53)},
                     'marine_cp_850': {'low': (1.79e-15, 6.45e-15, 8.16, 2.64e-9, 6.76e-9, 2.67, 13.30, 12.49), 'high': (1.37e-11, 5.97e-11, 5.1, 3.07e-9, 1.03e-8, 2.67, 9.30, 8.35)},
                     'marine_cp_1100': {'low': (1.79e-15, 6.45e-15, 8.16, 3.12e-7, 5.23e-7, 1.4, 16.58, 14.79), 'high': (1.37e-11, 5.97e-11, 5.1, 2.97e-7, 5.77e-7, 1.4, 14.88, 11.94)}},
              'SI': {'air': {'low': (2.10e-14, 7.59e-14, 8.16, 8.32e-9, 1.41e-8, 2.88, 11.48, 9.96), 'high': (2.14e-10, 9.38e-10, 5.1, 1.22e-8, 2.70e-8, 2.88, 6.20, 4.55)},
                     'marine_free': {'low': (4.05e-9, 1.15e-8, 3.42, 1.13e-5, 1.72e-5, 1.3, 42.25, 31.40), 'high': (7.24e-9, 2.32e-8, 3.42, 2.62e-5, 3.46e-5, 1.11, 34.72, 23.65)},
                     'marine_cp_850': {'low': (2.10e-14, 7.59e-14, 8.16, 5.22e-8, 1.34e-7, 2.67, 14.61, 13.72), 'high': (2.14e-10, 9.38e-10, 5.1, 6.07e-8, 2.04e-7, 2.67, 10.21, 9.17)},
                     'marine_cp_1100': {'low': (2.10e-14, 7.59e-14, 8.16, 6.94e-6, 1.16e-5, 1.4, 18.21, 16.25), 'high': (2.14e-10, 9.38e-10, 5.1, 6.61e-6, 1.28e-5, 1.4, 16.35, 13.12)}}}
TABLE_9F_7_LABELS = {'air': 'Steel in air (note 2: yield ≤ 101 ksi / 700 MPa, up to 212 °F / 100 °C)', 'marine_free': 'Steel freely corroding in a marine environment (note 3)',
                     'marine_cp_850': 'Steel in a marine environment with cathodic protection at −850 mV (Ag/AgCl) (note 3)', 'marine_cp_1100': 'Steel in a marine environment with cathodic protection at −1100 mV (Ag/AgCl) (note 3)'}
TABLE_9F_8 = {'US': [('Steels including austenitic stainless steels', 'Air or other non-aggressive environments up to 212 °F', 1.8), ('Steels excluding austenitic stainless steels', 'Marine with cathodic protection up to 70 °F', 1.8),
                     ('Steels including austenitic stainless steels', 'Marine unprotected', 0.0)],
              'SI': [('Steels including austenitic stainless steels', 'Air or other non-aggressive environments up to 100 °C', 2.0), ('Steels excluding austenitic stainless steels', 'Marine with cathodic protection up to 20 °C', 2.0),
                     ('Steels including austenitic stainless steels', 'Marine unprotected', 0.0)]}
TABLE_9F_8_KEY = {'air': 0, 'marine_cp_850': 1, 'marine_cp_1100': 1, 'marine_free': 2}
TABLE_9F_9 = [('barsom_rolfe', 'Barsom & Rolfe [31]', 'Typical ferrite-pearlite steels', 3.60e-10, 6.89e-9, 3.0),
              ('vosikovsky_aqueous', 'Vosikovsky [32]', 'X65 in aqueous environments', 5.20e-10, 1.01e-8, 2.82),
              ('vosikovsky_air_low', 'Vosikovsky [33]', 'X65 in air, ΔK < 18 ksi√in (20 MPa√m)', 6.8e-11, 1.24e-9, 3.5),
              ('vosikovsky_air_high', 'Vosikovsky [33]', 'X65 in air, ΔK ≥ 18 ksi√in (20 MPa√m)', 2.7e-9, 5.42e-8, 2.5),
              ('vosikovsky_sweet_low', 'Vosikovsky [33]', 'X65 sweet crude, ΔK < 31 ksi√in (34 MPa√m)', 1.4e-12, 2.26e-11, 4.8),
              ('vosikovsky_sweet_high', 'Vosikovsky [33]', 'X65 sweet crude, ΔK ≥ 31 ksi√in (34 MPa√m)', 3.8e-8, 8.07e-7, 1.9),
              ('vosikovsky_sour_low', 'Vosikovsky [33]', 'X65 sour crude, ΔK < 23 ksi√in (25 MPa√m)', 7.3e-14, 1.01e-12, 6.4),
              ('vosikovsky_sour_high', 'Vosikovsky [33]', 'X65 sour crude, ΔK ≥ 23 ksi√in (25 MPa√m)', 8.9e-9, 1.75e-7, 2.7),
              ('andreason_grade_b', 'Andreason & Vitovec [34]', 'Grade B', 2.15e-13, 3.28e-12, 5.4),
              ('keller_x52', 'Keller et al. (DOE) [35]', 'X52', 4.30e-11, 7.66e-10, 3.77),
              ('san_marchi_tmcp', 'San Marchi et al. [36] & Stahlheim et al. [37]', 'TMCP', 1.34e-13, 2.45e-12, 3.5),
              ('vintage_youngstown', 'Vintage line pipe, early 1950s', 'Youngstown DC-ERW', 1.12e-10, 2.08e-9, 3.31),
              ('vintage_kaiser', 'Vintage line pipe, early 1950s', 'Kaiser SSAW (US value printed "1.51-11", read as 1.51E-11)', 1.51e-11, 2.63e-10, 4.01),
              ('vintage_ao_smith', 'Vintage line pipe, early 1950s', 'A.O. Smith', 2.33e-11, 4.10e-10, 3.89),
              ('lambert_x60', 'Lambert et al. [38]', 'X60 fatigue component of SCC lab testing (SCC rate 0.00365 in/yr, 0.0927 mm/yr)', 1.53e-14, 2.67e-13, 3.97),
              ('maxey_air', 'Maxey', '10 and 12 inch (250 and 300 mm) OD X52 ERW, in air', 2.12e-11, 3.69e-10, 4.0),
              ('maxey_nacl', 'Maxey', '10 and 12 inch (250 and 300 mm) OD X52 ERW, NaCl at free corrosion potential', 8.33e-11, 1.51e-9, 3.60)]
TABLE_9F_10 = {'US': {'a1': 2.1746e-10, 'b1': 3.2106, 'a2': 2.9637e-12, 'b2': 6.4822, 'a3': 2.7018e-9, 'b3': 3.6147},
               'SI': {'a1': 4.0812e-9, 'b1': 3.2106, 'a2': 4.0862e-11, 'b2': 6.4822, 'a3': 4.8810e-8, 'b3': 3.6147}}


def rate_block(spec, si):
    """da/dN for the entered ΔK (and R, K_max, E ratio) by the selected law; returns the rate, the printed equation ids and the derived quantities."""
    dk, r, law = spec.delta_k, spec.r, spec.law
    kmax = spec.k_max if spec.k_max is not None else (dk/(1 - r) if r < 1 else None)
    th = spec.threshold or 0.0
    out = {'law': law, 'delta_k': dk, 'r': r, 'k_max': kmax, 'threshold': th, 'equations': [], 'rate_unit': 'mm/cycle' if si else 'in/cycle', 'k_unit': 'MPa√m' if si else 'ksi√in'}
    c, n = spec.c, spec.n
    if law == 'paris':
        rate, eqs = c*dk**n, ['9F.134']
    elif law == 'paris_threshold':
        rate, eqs = (c*dk**n, ['9F.135']) if dk > th else (0.0, ['9F.136'])
    elif law == 'paris_temperature':
        re = max(spec.modulus_ratio, 1.0); out['r_e'] = re                                      # 9F.139
        rate, eqs = (c*(re*dk)**n, ['9F.137', '9F.139']) if dk > th else (0.0, ['9F.138', '9F.139'])    # 9F.137: C·(R_E·ΔK)^n (0.99.2, Codex R-10)
    elif law == 'modified_paris':
        rate, eqs = (c*(dk**n - th**n), ['9F.140']) if dk > th else (0.0, ['9F.141'])
    elif law == 'modified_paris_temperature':
        re = max(spec.modulus_ratio, 1.0); out['r_e'] = re
        rate, eqs = (c*((re*dk)**n - th**n), ['9F.142', '9F.139']) if dk > th else (0.0, ['9F.143', '9F.139'])   # 9F.142: C·((R_E·ΔK)^n − ΔK_th^n) (Codex R-10)
    elif law == 'walker':
        if r >= 1:
            raise ValueError('The Walker equation needs R < 1.')
        dk_eff = dk/(1 - r)**spec.walker_m                                                       # 9F.145
        out['delta_k_eff'] = dk_eff
        out['delta_k_eff_9f_147'] = dk**(1 - spec.walker_m)*kmax**spec.walker_m if kmax else None
        out['delta_k_eff_9f_148'] = (1 - r)**(1 - spec.walker_m)*kmax if kmax else None
        rate, eqs = (c*dk_eff**n, ['9F.144', '9F.145', '9F.146', '9F.147', '9F.148']) if dk > th else (0.0, ['9F.144'])
    elif law in ('trilinear', 'bilinear'):
        t1 = spec.transition_1
        t2 = spec.transition_2 if law == 'trilinear' else None
        if dk <= th:
            rate, eqs = 0.0, ['9F.149']
        elif dk < t1:
            rate, eqs = spec.c1*dk**spec.n1, ['9F.149']
        elif t2 is None or dk < t2:
            rate, eqs = spec.c2*dk**spec.n2, ['9F.150'] if t2 is not None else ['9F.150', '9F.151']
        else:
            rate, eqs = spec.c3*dk**spec.n3, ['9F.151']
        out['stage'] = eqs[0]
    elif law == 'modified_forman':
        if kmax is None or kmax >= spec.k_ic:
            raise ValueError('The Modified Forman equation needs K_max below K_IC.')
        if dk <= th:
            rate, eqs = 0.0, ['9F.152']
        else:
            rate = c*dk**n*((1 - r)**spec.forman_m*(1 - th/dk)**spec.p)/(1 - kmax/spec.k_ic)**spec.q
            eqs = ['9F.152']
        out['walker_equivalent_m_w'] = -spec.forman_m/n; out['equations_note'] = 'm_F = −m_w·n (9F.153) when p = q = 0'
        eqs = eqs + ['9F.153']
    elif law == 'nasgro':
        if r >= 1 or dk/((1 - r)*spec.k_ic) >= 1:
            raise ValueError('The NASGRO equation needs ΔK/((1 − R)·K_IC) < 1 and R < 1.')
        if dk <= th:
            rate, eqs = 0.0, ['9F.154']
        else:
            rate = c*dk**n*((1 - spec.closure_f)**n*(1 - th/dk)**spec.p)/((1 - r)**n*(1 - dk/((1 - r)*spec.k_ic))**spec.q)
            eqs = ['9F.154']
    elif law == 'collipriest':
        kic = spec.k_ic
        if th <= 0 or r >= 1 or dk <= 0:
            raise ValueError('The Collipriest equation needs ΔK_th > 0, ΔK > 0 and R < 1.')
        # 0.99.12 (Codex R-25, EDR-H51): Eq. 9F.155 divides by ln((1 − R)·K_IC/ΔK_th). At (1 − R)·K_IC = ΔK_th it is zero (no rate), and below it
        # the sigmoid is inverted; both are refused as outside the equation's domain. R is fixed by the load block, so a growth run is refused
        # at its first step rather than partway.
        if (1 - r)*kic <= th:
            raise ValueError(f'The Collipriest equation (9F.155) needs (1 − R)·K_IC > ΔK_th: here (1 − R)·K_IC = {(1 - r)*kic:.6g} and '
                             f'ΔK_th = {th:.6g}, so its denominator ln((1 − R)·K_IC/ΔK_th) is {"zero" if (1 - r)*kic == th else "negative"}. '
                             'Check the threshold, K_IC and R.')
        inner = math.log(dk**2/(th*(1 - r)*kic))/math.log((1 - r)*kic/th)
        rate = c*(th*kic)**(n/2)*math.exp((n/2)*math.log(kic/th)*spec.collipriest_a*math.tanh(inner))
        eqs = ['9F.155']
        out['tanh_argument'] = inner
    elif law == 'pipeline_crude':
        if si is False:
            raise ValueError('The 9F.5.3.9 pipeline correlations are printed in mm/cycle and MPa√m: use SI units for that law.')
        if spec.crude == 'sour':
            ch2s = spec.h2s_ppm or 0.0
            cl, nl, cu, nu, thp = 7.12e-16*ch2s + 3.40e-13, 6.40, 2.50e-11*ch2s + 1.48e-7, 2.72, 6.0
            eqs = ['9F.160', '9F.161', '9F.162', '9F.163', '9F.164']
        else:
            cl, nl, cu, nu, thp = 1.48e-11, 4.80, 4.00e-7, 1.90, 8.0
            eqs = ['9F.165', '9F.166', '9F.167', '9F.168', '9F.169']
        b = 4.0                                                                                  # 9F.158
        tran = (cl/cu)**(1/(nu - nl))                                                             # 9F.159
        out.update(c_l=cl, n_l=nl, c_u=cu, n_u=nu, b=b, delta_k_tran=tran, threshold=thp)
        if dk <= thp:
            rate, eqs = 0.0, ['9F.156'] + eqs
        elif dk < tran:
            rate, eqs = cl*(dk + b*r)**nl, ['9F.156', '9F.158', '9F.159'] + eqs
        else:
            rate, eqs = cu*(dk + b*r)**nu, ['9F.157', '9F.158', '9F.159'] + eqs
    elif law == 'b31_12_hydrogen':
        k = TABLE_9F_10['SI' if si else 'US']
        if r >= 0.5:
            out['warning'] = 'Eq. 9F.170 is applicable for R < 0.5 (9F.5.4.1).'
        rate = k['a1']*dk**k['b1'] + 1/(1/(k['a2']*dk**k['b2']) + 1/(k['a3']*dk**k['b3']))
        eqs = ['9F.170', '9F.146']; out['constants'] = k; out['table'] = '9F.10M' if si else '9F.10'
    else:
        raise ValueError(f'Unknown law {law}.')
    out['rate'] = rate; out['equations'] = eqs
    return out


def time_rate_block(spec, si):
    k, t = spec.k, spec.t_hours
    if not spec.k_threshold <= k <= spec.k_upper:
        return {'equation': spec.equation, 'rate': 0.0, 'rate_unit': 'mm/h' if si else 'in/h', 'k': k, 'note': 'K lies outside K_th ≤ K ≤ K_IC (K_IC-H for 9F.174): the law does not apply.', 'equations': [spec.equation]}
    if spec.equation in ('9F.171', '9F.174'):
        rate = spec.d*k**spec.n
    elif spec.equation == '9F.172':
        if t <= 0 and spec.n < 0:
            raise ValueError('Eq. 9F.172 with a negative exponent needs t > 0.')
        rate = spec.d*t**spec.n
    else:
        rate = spec.d
    return {'equation': spec.equation, 'rate': rate, 'rate_unit': 'mm/h' if si else 'in/h', 'k': k, 't_hours': t, 'equations': [spec.equation],
            'note': 'HAC up to K_IC-H' if spec.equation == '9F.174' else 'SCC between K_th and K_IC'}


def convert_block(spec):
    """9F.5.7: C_B = C_A·F_A/F_B^n with F_A the da/dN (or da/dt) factor and F_B the K factor from system A to B."""
    if spec.direction == 'US_to_SI':
        fa, fb = MM_PER_IN, MPA_M_PER_KSI_IN
    else:
        fa, fb = 1/MM_PER_IN, 1/MPA_M_PER_KSI_IN
    cb = spec.c*fa/fb**spec.n
    return {'c_a': spec.c, 'n': spec.n, 'direction': spec.direction, 'f_a': fa, 'f_b': fb, 'c_b': cb, 'kind': spec.kind,
            'equations': ['9F.175', '9F.176'] if spec.kind == 'cyclic' else ['9F.177', '9F.178'],
            'note': 'F_A converts the rate (in/cycle ↔ mm/cycle or in/h ↔ mm/h, 25.4) and F_B converts K (ksi√in ↔ MPa√m, 1.0988).'}


def tables_block(si):
    u = 'SI' if si else 'US'
    t45 = [{'key': k, 'table': v['table'], 'label': v['label'], 'law': v['law'], 'c': v[u][0], 'n': v[u][1], 'threshold': v['threshold'] if isinstance(v['threshold'], str) else v['threshold'][u]} for k, v in TABLE_9F_4_5.items()]
    t6 = [{'key': k, 'label': l, 'c': c, 'n': n, 'threshold': th, 'equations': e} for k, l, c, n, th, e in TABLE_9F_6[u]]
    t7 = [{'environment': env, 'label': TABLE_9F_7_LABELS[env], 'r_band': band, 'c1_mean': v[0], 'c1_upper': v[1], 'n1': v[2], 'c2_mean': v[3], 'c2_upper': v[4], 'n2': v[5],
           'transition_mean': v[6], 'transition_upper': v[7], 'threshold_9f_8': TABLE_9F_8[u][TABLE_9F_8_KEY[env]][2]} for env, bands in TABLE_9F_7[u].items() for band, v in bands.items()]
    t8 = [{'material': m, 'environment': e, 'threshold': th} for m, e, th in TABLE_9F_8[u]]
    t9 = [{'key': k, 'source': s, 'application': a, 'c': (c_si if si else c_us), 'n': n} for k, s, a, c_us, c_si, n in TABLE_9F_9]
    return {'unit_system': u, 'table_9f_4_5': t45, 'table_9f_6': t6, 'table_9f_7': t7, 'table_9f_8': t8, 'table_9f_9': t9, 'table_9f_10': TABLE_9F_10[u],
            'units': {'rate': 'mm/cycle' if si else 'in/cycle', 'k': 'MPa√m' if si else 'ksi√in'},
            'notes': ['Table 9F.6: yield ≤ 600 MPa (87 ksi), screening; the US row 1 comment cites 9F.137/9F.138 where the SI row cites 9F.135/9F.136 (EDR-C128).',
                      'Table 9F.7: note 2 air ≤ 101 ksi (700 MPa) to 212 °F (100 °C); note 3 marine ≤ 87 ksi (600 MPa) to 70 °F (20 °C), excluding austenitic and duplex; mean + 2σ for R ≥ 0.5 recommended for as-welded joints.',
                      'Table 9F.9: upper-bound sampling from API RP 1176; the Kaiser SSAW US constant is printed "1.51-11" and read as 1.51E-11 (EDR-C128).',
                      'Table 9F.10: B31.12 constants for Eq. 9F.170 (R < 0.5).']}


def sweep(spec, si):
    """da/dN against ΔK for the Figure 9F.7 convention (log-log), evaluated with the entered law at the entered R."""
    points = []
    lo, hi = max(spec.threshold or 0.0, 0.5 if si else 0.5), 100.0 if si else 90.0
    if spec.law in ('modified_forman', 'nasgro') and spec.k_ic:
        hi = min(hi, 0.98*(1 - spec.r)*spec.k_ic)
    for i in range(0, 41):
        dk = lo*(hi/lo)**(i/40)
        try:
            probe = spec.model_copy(update={'delta_k': dk, 'k_max': None})
            rate = rate_block(probe, si)['rate']
        except ValueError:
            continue
        if rate > 0:
            points.append({'delta_k': dk, 'rate': rate})
    return points


def growth_laws(request):
    si = request.unit_system == 'SI'
    out = {'laws_version': LAWS_VERSION, 'unit_system': request.unit_system, 'equations': [], 'notes': [], 'guidance': [{'clause': k, 'statement': v} for k, v in GUIDANCE.items()],
           'disposition': 'not_evaluated'}
    if request.cyclic is not None:
        out['cyclic'] = rate_block(request.cyclic, si); out['equations'] += out['cyclic']['equations']
        out['cyclic']['figure_9f_7'] = sweep(request.cyclic, si)
    if request.time_dependent is not None:
        out['time_dependent'] = time_rate_block(request.time_dependent, si); out['equations'] += out['time_dependent']['equations']
    if request.conversion is not None:
        out['conversion'] = convert_block(request.conversion); out['equations'] += out['conversion']['equations']
    if request.include_tables:
        out['tables'] = tables_block(si)
    seen = []
    for e in out['equations']:
        if e not in seen:
            seen.append(e)
    out['equations'] = seen
    out['notes'] += ['Annex 9F.5 crack growth laws and data; the growth used in a remaining-life assessment is set on the Fatigue growth and Remaining life tools and nothing here evaluates acceptance.',
                     'US: in/cycle, in/h, ksi√in; SI: mm/cycle, mm/h, MPa√m.']
    return out
