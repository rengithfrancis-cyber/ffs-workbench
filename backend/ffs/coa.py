"""Annex 9E crack opening area for through-wall cracks in cylinders (9E.2.1, 9E.2.2, 9E.2.4).

Circumferential cracks (9E.2.2): Eq. 9E.10 (pressure), 9E.14 (membrane/bending) and 9E.19 (global
bending moment) with H0, H1, H5 from Tables 9E.3/9E.4; their row groups are printed as Hp, H0, H1,
and the c -> 0 limits identify them as H0, H1, H5.

Meridional cracks in spheres (9E.2.3): Eq. 9E.22 (pressure) and 9E.26 (membrane/bending) with
eighth-order polynomial Hp, H0, H1 from Tables 9E.5/9E.6 (Ri/t 3–100). The source states no lambda
range; a project limit lambda <= 8 is applied (all fits positive and increasing to lambda 8.96).

Source: supplied 2021 PDF 859–866. Linear-elastic COA from Eq. 9E.1 (internal pressure) and
Eq. 9E.5 (membrane and through-wall bending), with Hp, H0, H1 from Tables 9E.1 (inside
surface) and 9E.2 (outside surface); plasticity factor Eq. 9E.32 for 0 ≤ Lr ≤ 1.2. Any
consistent unit set may be used: lengths and stresses in the input units give COA in
length². Leak-rate and leak-before-break procedures are not implemented.
"""
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

COA_VERSION = '1.2.0'
DATASETS = {'longitudinal': ('table_9e_1_2_2021.json', '16858da825a5bb54794f78c50620023c757c94429e799420807f9bfa67594455'),
            'circumferential': ('table_9e_3_4_2021.json', '2a8eb871c976200d9c68dc3ffa4fe651443858b15e6a945932fc6f2d97256451'),
            'sphere_meridional': ('table_9e_5_6_2021.json', '0779998bd0747a837f39f926d2be85edf974d407efb1919d94470cfba37d7e4f')}
PARAMETERS = {'longitudinal': ('Hp', 'H0', 'H1'), 'circumferential': ('H0', 'H1', 'H5'), 'sphere_meridional': ('Hp', 'H0', 'H1')}


@lru_cache(maxsize=3)
def _dataset(orientation='longitudinal'):
    filename, expected = DATASETS[orientation]
    raw = Path(__file__).with_name('data').joinpath(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Annex 9E {orientation} COA dataset integrity check failed.')
    return json.loads(raw)


def fit(coefficients, lam):
    # Tables 9E.1/9E.2: (A0..A3)/(1 + A4..A7 terms); Tables 9E.3/9E.4: (A0..A2)/(1 + A3..A5 terms);
    # Tables 9E.5/9E.6: polynomial A0 + A1·λ + … + A8·λ⁸.
    if len(coefficients) == 9:
        return sum(a*lam**i for i, a in enumerate(coefficients))
    half = len(coefficients)//2
    numerator = sum(a*lam**i for i, a in enumerate(coefficients[:half]))
    denominator = 1 + sum(a*lam**(i+1) for i, a in enumerate(coefficients[half:]))
    if not denominator > 0:
        raise ValueError('The Table 9E fit is not defined at this shell parameter (non-positive denominator).')
    return numerator/denominator


def parameters(surface, ri_over_t, lam, orientation='longitudinal'):
    """H parameters at Ri/t, interpolating linearly in Ri/t between tabulated rows."""
    data = _dataset(orientation)
    rows = data['ri_over_t']
    if ri_over_t < rows[0] and not math.isclose(ri_over_t, rows[0], rel_tol=1e-12):
        raise ValueError(f'Ri/t = {ri_over_t:.6g} is below the Annex 9E tables (Ri/t ≥ {rows[0]:g}); extrapolation is not supported.')
    if 'lambda_limit' in data and lam > data['lambda_limit']:
        raise ValueError(f"λ = {lam:.6g} exceeds the project limit λ ≤ {data['lambda_limit']:g} for the Table 9E.5/9E.6 polynomials "
                         '(the source states no range; the fits stay positive and increasing only to about λ = 9).')
    used = min(max(ri_over_t, rows[0]), rows[-1])  # table note 2: Ri/t > 100 uses 100
    exact = next((r for r in rows if math.isclose(used, r, rel_tol=1e-12)), None)
    bracket = [exact] if exact is not None else [max(r for r in rows if r < used), min(r for r in rows if r > used)]
    weights = [1.0] if exact is not None else [(bracket[1]-used)/(bracket[1]-bracket[0]), (used-bracket[0])/(bracket[1]-bracket[0])]
    table = data['coefficients'][surface]
    values = {name: math.fsum(w*fit(table[name][str(r)], lam) for r, w in zip(bracket, weights)) for name in PARAMETERS[orientation]}
    return values, {'ri_over_t': ri_over_t, 'ri_over_t_used': used, 'rows': bracket, 'weights': weights}


def plasticity_factor(lr):
    if not 0 <= lr <= 1.2:
        raise ValueError('Eq. 9E.32 is valid for 0 ≤ Lr ≤ 1.2.')
    return 1.008 - 0.33015*lr**2 + 5.53696*lr**4 - 3.96974*lr**6 + 2.00844*lr**8


def crack_opening_area(spec, unit_system):
    ri, t, c, e = spec.inside_radius, spec.thickness, spec.half_length, spec.modulus
    ro = ri + t
    lam = 1.818*c/math.sqrt(ri*t)
    gamma = plasticity_factor(spec.load_ratio) if spec.load_ratio is not None else None
    length = 'mm' if unit_system == 'SI' else 'in'
    orientation = spec.orientation
    data = _dataset(orientation)
    results = {}
    for surface in ('inside', 'outside'):
        h, interpolation = parameters(surface, ri/t, lam, orientation)
        shape = 2*math.pi*c**2/e
        moment = 0.0
        if orientation == 'longitudinal':
            pressure = h['Hp']*(spec.pressure*ro/t)*shape                                   # Eq. 9E.1
        elif orientation == 'sphere_meridional':
            pressure = h['Hp']*(spec.pressure*ro**2/(ro**2-ri**2))*shape                    # Eq. 9E.22
        else:
            pressure = h['H0']*(spec.pressure*ro**2/(ro**2-ri**2))*shape                    # Eq. 9E.10
            moment = h['H5']*(spec.moment*ro/((math.pi/4)*(ro**4-ri**4)))*shape             # Eq. 9E.19
        stress = (spec.membrane*h['H0'] + spec.bending*(h['H0']-2*h['H1']))*shape           # Eq. 9E.5 / 9E.14
        elastic = pressure + stress + moment
        corrected = gamma*elastic if gamma is not None else None
        for value in (pressure, stress, elastic):
            if not math.isfinite(value):
                raise ValueError('Crack opening area exceeds the supported numerical range.')
        results[surface] = {'table': data['tables'][surface], **h, 'interpolation': interpolation,
                            'coa_pressure': pressure, 'coa_membrane_bending': stress, 'coa_global_bending': moment, 'coa_elastic': elastic,
                            'coa': corrected, 'closed': elastic <= 0}
    notes = [('Linear-elastic superposition of Eq. 9E.1 (pressure) and Eq. 9E.5 (membrane and through-wall bending).' if orientation == 'longitudinal' else
              'Meridional crack in a sphere: linear-elastic superposition of Eq. 9E.22 (pressure) and Eq. 9E.26 (membrane and through-wall bending) '
              'with the Table 9E.5/9E.6 polynomials, used only for λ ≤ 8 (project limit).' if orientation == 'sphere_meridional' else
              'Linear-elastic superposition of Eq. 9E.10 (pressure), Eq. 9E.14 (membrane and through-wall bending) and Eq. 9E.19 (global bending). '
              'Table row groups printed as Hp, H0, H1 are used as H0, H1, H5, as their c → 0 limits require. The orientation of the net-section '
              'moment relative to the crack may cause asymmetric or partial closure (9E.1.2.5).'),
             'The solutions assume a crack remote from structural discontinuities (9E.1.2.1); mean material properties '
             'should be used (9E.1.2.2). Residual-stress crack-face rotation (9E.1.2.4) is not included.']
    if any(r['closed'] for r in results.values()):
        notes.append('Non-positive elastic COA at a surface indicates crack closure there; if complete closure occurs, '
                     'a leak-before-break analysis cannot be justified (9E.1.2.3).')
    if ri/t > 100:
        notes.append('Ri/t > 100: Ri/t = 100 is used for Hp, H0 and H1 (table note 2).')
    if gamma is None:
        notes.append('No load ratio supplied: plasticity correction (9E.2.4) not applied; COA values are elastic only.')
    equations = {'longitudinal': ['9E.1', '9E.5'], 'circumferential': ['9E.10', '9E.14', '9E.19'],
                 'sphere_meridional': ['9E.22', '9E.26']}[orientation]
    clause = {'longitudinal': '9E.2.1', 'circumferential': '9E.2.2', 'sphere_meridional': '9E.2.3'}[orientation]
    return {'coa_version': COA_VERSION, 'orientation': orientation, 'clause': clause,
            'equations': equations + (['9E.31', '9E.32'] if gamma is not None else []),
            'lambda': lam, 'outside_radius': ro, 'plasticity_factor': gamma, 'load_ratio': spec.load_ratio,
            'load_ratio_source': spec.load_ratio_source, 'length_unit': length, 'area_unit': length+'²',
            'surfaces': results, 'dataset': {'id': data['id'], 'version': data['version'], 'sha256': DATASETS[orientation][1],
                                             'source': deepcopy(data['source']), 'interpolation': data['interpolation'],
                                             'verification': data['verification']},
            'notes': notes, 'source_pdf_pages': [859, 860, 861, 863, 865, 866]}
