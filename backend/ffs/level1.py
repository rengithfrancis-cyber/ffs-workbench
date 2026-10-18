"""Level 1 assessment of a crack-like flaw (9.4.2) with the screening curves of Figures 9.12–9.18.

Source: supplied API 579-1/ASME FFS-1:2021 9.2.2(e)(1) (PDF 457–458), 9.4.2.2 STEPs 1–7 (PDF 468–469), Table 9.2/9.2M
(PDF 485–486) and Figures 9.12–9.18 / 9.12M–9.18M (PDF 501–514). The curves are the published polylines read from the PDF
vector paths (backend/ffs/data/level1_2021.json); validated against PTB-14:2023 Examples 9.1 and 9.2.

A stateless calculator. The Level 1 result is a screening comparison of the measured length with the permissible
length; it does not issue an equipment disposition.
"""
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

LEVEL1_VERSION = '1.0.0'
DATASET = ('level1_2021.json', 'b3b8233eb9a6a5e32e82efac9a4107634848c9db7fd2dfa1d595aee34210869a')
FIGURE_FOR = {('plate', None, 'parallel'): '9.12',
              ('cylinder', 'longitudinal', 'parallel'): '9.13', ('cylinder', 'longitudinal', 'perpendicular'): '9.14',
              ('cylinder', 'circumferential', 'parallel'): '9.15', ('cylinder', 'circumferential', 'perpendicular'): '9.16',
              ('sphere', None, 'parallel'): '9.17', ('sphere', None, 'perpendicular'): '9.18'}
IN = 25.4
KSI_PER_MPA = 1/6.894757293168361


@lru_cache(maxsize=1)
def dataset():
    raw = Path(__file__).with_name('data').joinpath(DATASET[0]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATASET[1]:
        raise ValueError('Level 1 screening dataset integrity check failed.')
    return json.loads(raw)


def figure_for(component, joint, orientation):
    key = (component, joint if component == 'cylinder' else None, orientation)
    if key not in FIGURE_FOR:
        raise ValueError('No Level 1 figure for this geometry: a flat plate is covered only for a flaw parallel to the joint (Figure 9.12), '
                         'and a cylinder needs the joint (longitudinal or circumferential).')
    return FIGURE_FOR[key]


def reference_temperature(unit_system, material_class, curve, smys):
    """Table 9.2 (US: ksi, °F) or 9.2M (SI: MPa, °C), linear interpolation in SMYS within the printed range."""
    table = dataset()['table_9_2'][unit_system]
    rows = table[material_class]
    column = 'ABCD'.index(curve) + 1
    lo, hi = rows[0][0], rows[-1][0]
    if not lo <= smys <= hi:
        raise ValueError(f'SMYS {smys:g} {table["smys_unit"]} is outside Table 9.2{"M" if unit_system == "SI" else ""} '
                         f'for {material_class.replace("_", " ")} steel ({lo:g}–{hi:g} {table["smys_unit"]}).')
    for (s1, *v1), (s2, *v2) in zip(rows, rows[1:]):
        if s1 <= smys <= s2:
            w = (smys - s1)/(s2 - s1)
            value = v1[column-1] + w*(v2[column-1] - v1[column-1])
            return value, {'table': '9.2M' if unit_system == 'SI' else '9.2', 'material_class': material_class, 'curve': curve,
                           'smys': smys, 'rows': [[s1, v1[column-1]], [s2, v2[column-1]]], 'weight': w,
                           'pdf_page': 486 if unit_system == 'SI' else 485}
    raise ValueError('Table 9.2 lookup failed.')


def allowable_length(points, x):
    """Linear interpolation on the published polyline. Below the figure (x < 0) there is no permissible length."""
    if x < points[0][0]:
        return None
    if x >= points[-1][0]:
        return points[-1][1]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if x1 <= x <= x2:
            return y1 if x2 == x1 else y1 + (y2 - y1)*(x - x1)/(x2 - x1)
    return points[-1][1]


def depth_curve(unit_system, thickness, depth, depth_qualified):
    """STEP 4 (2)–(3): 1/4-t or 1-t screening curve."""
    t_in, a_in = (thickness/IN, depth/IN) if unit_system == 'SI' else (thickness, depth)
    if not depth_qualified:
        return 'one_t', 'The depth is not established by qualified NDE: the 1-t curve is used (9.4.2.2(d)(2)).'
    if t_in <= 1.0:
        return ('quarter_t', 'a ≤ t/4 with t ≤ 1 in (25 mm): 1/4-t curve.') if a_in <= t_in/4 else ('one_t', 'a > t/4 with t ≤ 1 in (25 mm): 1-t curve.')
    if t_in <= 1.5:
        return (('quarter_t', 'a ≤ 0.25 in (6 mm) with 1 < t ≤ 1.5 in: 1/4-t curve.') if a_in <= 0.25 else
                ('one_t', 'a > 0.25 in (6 mm) with 1 < t ≤ 1.5 in: 1-t curve.'))
    return 'one_t', 't > 1.5 in (38 mm) is outside the Level 1 limits; the 1-t curve is shown for information only.'


def material_curve(location, pwht):
    """STEP 4 (4): A base metal, B weld metal with PWHT, C weld metal without PWHT or with PWHT in question."""
    if location == 'base':
        return 'A', 'Base metal more than 2t from the weld centreline: Curve A.'
    if pwht == 'yes':
        return 'B', 'Weld metal (within 2t of the weld centreline) subject to PWHT: Curve B.'
    return 'C', 'Weld metal not subject to PWHT, or PWHT in question: Curve C.'


def applicability(spec):
    """9.2.2(a)–(d) declarations and the 9.2.2(e)(1) Level 1 limits (calculated where the inputs allow)."""
    si = spec.unit_system == 'SI'
    t_in = spec.thickness/IN if si else spec.thickness
    length_in = spec.length/IN if si else spec.length
    checks = []

    def add(item, status, detail):
        checks.append({'item': item, 'status': status, 'detail': detail})

    def declared(item, value, text):
        add(item, 'satisfied' if value is True else 'not_satisfied' if value is False else 'not_declared', text)

    declared('9.2.2(a) Original design criteria per Part 2, 2.2.3', spec.design_basis_ok, 'User declaration.')
    declared('9.2.2(b) Not operating in the creep range', spec.not_creep, 'User declaration.')
    declared('9.2.2(c) Dynamic loading not significant', spec.no_dynamic, 'User declaration.')
    declared('9.2.2(d) No crack growth expected in service', spec.no_growth, 'User declaration; growth needs Level 3 and 9.5.')
    add('9.2.2(e)(1)(i) Flat plate, cylinder or sphere', 'satisfied', spec.component.capitalize())
    if spec.component != 'plate':
        ratio = spec.inside_radius/spec.thickness if spec.inside_radius else None
        add('9.2.2(e)(1)(ii) R/t ≥ 5', 'not_declared' if ratio is None else 'satisfied' if ratio >= 5 else 'not_satisfied',
            'Inside radius not entered.' if ratio is None else f'R/t = {ratio:.4g}')
    add('9.2.2(e)(1)(iii) Wall thickness less than 1.5 in (38 mm)', 'satisfied' if t_in < 1.5 else 'not_satisfied',
        f't = {spec.thickness:g} {"mm" if si else "in"}')
    add('9.2.2(e)(1)(iv) Surface or through-thickness flaw, 2c ≤ 8 in (200 mm)', 'satisfied' if length_in <= 8.0 + 1e-9 else 'not_satisfied',
        f'2c = {spec.length:g} {"mm" if si else "in"}')
    if spec.component != 'plate':
        if spec.lmsd is None or not spec.inside_radius:
            add('9.2.2(e)(1)(v) Distance to a major structural discontinuity ≥ 1.8√(Dt)', 'not_declared', 'Lmsd or inside radius not entered.')
        else:
            limit = 1.8*math.sqrt(2*spec.inside_radius*spec.thickness)
            add('9.2.2(e)(1)(v) Distance to a major structural discontinuity ≥ 1.8√(Dt)', 'satisfied' if spec.lmsd >= limit else 'not_satisfied',
                f'Lmsd = {spec.lmsd:g}; 1.8√(Dt) = {limit:.4g} {"mm" if si else "in"}')
    declared('9.2.2(e)(1)(v) Flaw perpendicular to a principal stress direction', spec.principal_orientation, 'User declaration (or characterize by 9.3.6.2(b)).')
    declared('9.2.2(e)(2)(i) Pressure loading producing only a membrane stress field', spec.membrane_only, 'User declaration; supplemental loads need Level 2/3.')
    declared('9.2.2(e)(2)(ii) Membrane stresses within the original design limits', spec.within_design, 'User declaration.')
    declared('9.2.2(e)(2)(iv) Single-V or double-V weld joint', spec.v_groove, 'User declaration.')
    declared('9.2.2(e)(3)(i) Carbon steel, P1 Group 1 or 2', spec.p1_carbon, 'User declaration.')
    for item, value, limit in (('9.2.2(e)(3)(i) Allowable stress ≤ 25 ksi (172 MPa)', spec.allowable_stress, 25.0),
                               ('9.2.2(e)(3)(ii) SMYS ≤ 40 ksi (276 MPa)', spec.smys_base, 40.0),
                               ('9.2.2(e)(3)(ii) SMTS ≤ 70 ksi (483 MPa)', spec.smts_base, 70.0)):
        if value is None:
            add(item, 'not_declared', 'Not entered.')
        else:
            ksi = value*KSI_PER_MPA if si else value
            # SI specification values are rounded conversions (e.g. 485 MPa for 70 ksi, PTB-14 Example 9.2): 1 % tolerance in SI (EDR-H10).
            ok = ksi <= limit*(1.01 if si else 1 + 1e-9)
            add(item, 'satisfied' if ok else 'not_satisfied',
                f'{value:g} {"MPa" if si else "ksi"}' + (f' (= {ksi:.4g} ksi, within SI rounding of {limit:g} ksi)' if si and ok and ksi > limit else ''))
    declared('9.2.2(e)(3)(iii) Toughness not degraded (≥ lower-bound KIC of Annex 9F)', spec.toughness_ok, 'User declaration.')
    return checks


def level1(spec):
    data = dataset()
    si = spec.unit_system == 'SI'
    if spec.material_class == 'low_alloy':
        material_note = ('Low-alloy steel: Table 9.2 gives its reference temperature, but 9.2.2(e)(3)(i) limits Level 1 to carbon steel (P1 Group 1 or 2).')
    else:
        material_note = None
    if not (spec.thickness > 0 and spec.depth >= 0 and spec.length > 0):
        raise ValueError('Enter t > 0, a ≥ 0 and 2c > 0.')
    if spec.depth > spec.thickness*(1 + 1e-9):
        raise ValueError('The flaw depth cannot exceed the wall thickness.')
    figure = figure_for(spec.component, spec.joint, spec.orientation)
    system = 'SI' if si else 'US'
    fig = data['figures'][figure][system]
    depth_key, depth_note = depth_curve(spec.unit_system, spec.thickness, spec.depth, spec.depth_qualified)
    letter, letter_note = material_curve(spec.location, spec.pwht)
    if spec.tref_mode == 'table':
        tref, tref_record = reference_temperature(system, spec.material_class, spec.exemption_curve, spec.smys)
    else:
        if spec.tref is None:
            raise ValueError('Enter the reference temperature or select Table 9.2.')
        tref, tref_record = spec.tref, {'table': None, 'source': spec.tref_source or 'Supplied'}
    x = spec.temperature - tref + fig['x_offset']
    points = fig['curves'][depth_key][letter]
    allowable = allowable_length(points, x)
    checks = applicability(spec)
    blocking = [c for c in checks if c['status'] == 'not_satisfied']
    open_items = [c for c in checks if c['status'] == 'not_declared']
    notes = [depth_note, letter_note]
    if material_note:
        notes.append(material_note)
    if allowable is None:
        status, criterion = 'below_figure', False
        notes.append(f'T − Tref + {fig["x_offset"]:g} = {x:.4g} is below the figure range: the screening curves give no permissible length.')
    else:
        criterion = allowable >= spec.length
        status = 'within_screening' if criterion else 'exceeds_screening'
        if x > points[-1][0]:
            notes.append(f'T − Tref + {fig["x_offset"]:g} = {x:.4g} is beyond the figure; the value at the end of the curve is used.')
    level1_applicable = not blocking and status != 'below_figure'
    curves = {d: {k: v for k, v in fig['curves'][d].items()} for d in ('quarter_t', 'one_t')}
    return {'calculator_version': LEVEL1_VERSION, 'dataset_version': data['version'], 'unit_system': spec.unit_system,
            'figure': fig['figure'], 'figure_title': data['figures'][figure]['title'], 'pdf_page': fig['pdf_page'],
            'x_axis': fig['x_axis'], 'length_unit': fig['length_unit'], 'temperature_unit': '°C' if si else '°F',
            'depth_curve': depth_key, 'material_curve': letter, 'reference_temperature': tref, 'reference_temperature_record': tref_record,
            'x': x, 'allowable_length': allowable, 'measured_length': spec.length, 'screening_met': bool(criterion),
            'status': status, 'level1_limits_met': level1_applicable, 'checks': checks,
            'blocking': [c['item'] for c in blocking], 'not_declared': [c['item'] for c in open_items],
            'curves': curves, 'max_length': fig['max_length'], 'notes': notes, 'disposition': 'not_evaluated',
            'source_pdf_pages': [457, 458, 468, 469, 485, 486, fig['pdf_page']],
            'interpolation': data['interpolation'], 'extraction': data['extraction']}
