"""Materials library (0.86.0, EDR-H23): Table 2E.7 / 2E.7M strength-versus-temperature curves and workspace library records
(materials with provenance, weld procedures). Library values feed the assessment inputs through an explicit "apply" that is
recorded on the request as a material reference; every value stays editable and an edit is recorded, never hidden."""
import json
from pathlib import Path

TABLE_2E7 = json.loads((Path(__file__).resolve().parent/'ffs'/'data'/'table_2e7.json').read_text())
GROUPS = {g['key']: g for g in TABLE_2E7['groups']}
LIBRARY_VERSION = '1.0.0'
RATIO_LIMITS = (0.2, 1.5)


def groups():
    return [{'key': g['key'], 'material': g['material'], 'material_class': g['material_class'],
             'yield_rt_ksi': g['US']['yield_rt'], 'tensile_rt_ksi': g['US']['tensile_rt'], 'yield_rt_mpa': g['SI']['yield_rt'], 'tensile_rt_mpa': g['SI']['tensile_rt']}
            for g in TABLE_2E7['groups']]


def _poly(c, t):
    return sum(ci*t**i for i, ci in enumerate(c))


def strength_2e7(group_key, temperature, unit_system, yield_rt=None, tensile_rt=None):
    """Minimum yield and tensile strength at `temperature` (degF for US, degC for SI) in the input stress unit (psi or MPa).
    `yield_rt`/`tensile_rt` override the table's room-temperature values with specification minimums (same unit as the result)."""
    g = GROUPS.get(group_key)
    if g is None:
        raise ValueError(f'Unknown Table 2E.7 material group: {group_key}.')
    tab = g['US' if unit_system == 'US' else 'SI']
    scale = 1000.0 if unit_system == 'US' else 1.0   # table in ksi / MPa; inputs in psi / MPa
    fy, fu = 10**_poly(tab['yield_c'], temperature), 10**_poly(tab['tensile_c'], temperature)
    lo, hi = RATIO_LIMITS
    if not (lo <= fy <= hi and lo <= fu <= hi):
        raise ValueError(f'Table 2E.7 ratio outside {lo}-{hi} at {temperature} {"degF" if unit_system == "US" else "degC"} for {g["material"]}: '
                         f'the temperature is outside the range the curve fit can represent.')
    y_rt = yield_rt if yield_rt is not None else tab['yield_rt']*scale
    u_rt = tensile_rt if tensile_rt is not None else tab['tensile_rt']*scale
    return {'group': g['key'], 'material': g['material'], 'material_class': g['material_class'], 'temperature': temperature, 'unit_system': unit_system,
            'stress_unit': 'psi' if unit_system == 'US' else 'MPa', 'yield_ratio': fy, 'tensile_ratio': fu,
            'yield_rt': y_rt, 'tensile_rt': u_rt, 'yield_strength': y_rt*fy, 'tensile_strength': u_rt*fu,
            'room_temperature_basis': 'specification minimum (library)' if yield_rt is not None or tensile_rt is not None else f'Table 2E.7{"" if unit_system == "US" else "M"} room-temperature value',
            'equation': 'Table 2E.7 notes 2 and 3: sigma(T) = sigma_rt * 10^(C0 + C1 T + ... + C5 T^5)', 'transcription': TABLE_2E7['transcription']}


def provenance_text(material, strength):
    p = material.get('provenance') or {}
    src = ', '.join(x for x in (p.get('source'), p.get('edition'), p.get('reference')) if x)
    parts = [f"Library material {material['name']} (revision {material.get('revision')}", f"{material.get('specification') or 'no specification'})"]
    if strength:
        parts.append(f"Table 2E.7{'' if strength['unit_system'] == 'US' else 'M'} group {strength['material']} at {strength['temperature']} "
                     f"{'degF' if strength['unit_system'] == 'US' else 'degC'}: yield ratio {strength['yield_ratio']:.4f}, tensile ratio {strength['tensile_ratio']:.4f}; "
                     f"room-temperature basis: {strength['room_temperature_basis']}")
    if src:
        parts.append(f'source: {src}')
    if p.get('note'):
        parts.append(p['note'])
    return ' · '.join(parts)
