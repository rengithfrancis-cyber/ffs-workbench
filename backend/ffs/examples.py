"""Manually checked example inputs. Coefficients are example-specific, not tables."""
from copy import deepcopy
from .eligibility_context import eligibility_context
from .outside_examples import OUTSIDE_EXAMPLES

EXAMPLES = {
    "sample-9-5": {
        "id": "sample-9-5", "name": "Example 9.5", "project": "Sample pressure vessel",
        "component": "Cylindrical shell", "flaw": "Longitudinal inside surface crack",
        "material": "SA-516 Grade 70", "method": "KCSCLE1",
        "source": "Sample.pptx, slides 1–6; PTB-14:2023, printed pp. 9-13–9-22 (PDF 369–378)",
        "coefficient_source": "PTB-14:2023, p. 9-18; supplied interpolated A0 coefficients for this geometry only",
        "inputs": {"unit_system": "US", "inside_radius": 60, "thickness": 1, "depth": 0.2,
                   "half_length": 1.6, "pressure": 275, "primary_stress": [16500, 0, 0, 0, 0],
                   "residual_stress": 29520, "yield_strength": 38000, "toughness": 53523.1, "temperature": 50},
        "a0": [0.4141982, 1.1344888, 1.7439464, -6.2232541, 7.7907137, -4.9072442, 1.2389750],
        "a1": None,
        "expected": {"kp_base": 15613.141, "kp_edge": 5426.083, "kr_base": 0.8894,
                     "kr_edge": 0.2963, "lr": 0.4455, "cutoff": 1.0},
        "notes": "Pressure solution. Primary membrane stress is derived from pressure. Toughness and residual stress are supplied inputs. The original worked example neglected pressure bending for reference stress; the treatment used for each result is stated with that result."
    },
    "demethanizer-cd1-1": {
        "id": "demethanizer-cd1-1", "name": "CD1-1", "project": "Demethanizer",
        "component": "Cylinder #1", "flaw": "Longitudinal inside surface crack",
        "material": "SA-203 Grade E · user-defined", "method": "KCSCLE2",
        "source": "Demethanizer report, printed pp. 15–23 (PDF 16–24)",
        "coefficient_source": "Demethanizer report, printed p. 18; supplied interpolated A0/A1 coefficients",
        "inputs": {"unit_system": "US", "inside_radius": 120.0625, "thickness": 2.6175, "depth": 0.075,
                   "half_length": 0.3981, "pressure": 500, "primary_stress": [32712, -14551, 31285, -65013, 42991],
                   "residual_stress": 10000, "yield_strength": 40000, "toughness": 27632.62, "temperature": -200},
        "a0": [0.51364728, 0.24297962, 5.02370422, -14.02393197, 18.12033013, -11.91944945, 3.15561842],
        "a1": [0.05408014, 0.21360442, 2.02309845, -2.42059822, 1.30842853, -0.73649272, 0.24325979],
        "expected": {"kp_base": 17032.89, "kp_edge": 7909.54, "kr_base": 0.8414,
                     "kr_edge": 0.3884, "lr": 0.7374},
        "notes": "Assessment dimensions already include the report's corrosion treatment. Stress coefficients use x/t measured from the inside surface. Pressure is added on the crack face only; changing pressure does not rescale the supplied stress profile. Source FAD cut-off is not transcribed; chart is limited to Lr ≤ 1.0."
    },
    "demethanizer-ab1-1": {
        "id": "demethanizer-ab1-1", "name": "AB1-1", "project": "Demethanizer",
        "component": "Nozzle N9 barrel", "flaw": "Longitudinal inside surface crack",
        "material": "SA-350 LF3 · user-defined", "method": "KCSCLE2",
        "source": "Demethanizer report, printed pp. 62–69 (PDF 63–70)",
        "coefficient_source": "Demethanizer report, printed p. 65; supplied interpolated A0/A1 coefficients",
        "inputs": {"unit_system": "US", "inside_radius": 4.0625, "thickness": 2.2188, "depth": 0.075,
                   "half_length": 0.3981, "pressure": 500, "primary_stress": [42929, -62877, 64011, -50901, 20563],
                   "residual_stress": 0, "yield_strength": 37500, "toughness": 27626.95, "temperature": -200},
        "a0": [0.51146275, 0.25752058, 4.92835408, -13.8579592, 17.96959861, -11.84299139, 3.1386384],
        "a1": [0.05368072, 0.21608925, 1.9965538, -2.34445987, 1.17590495, -0.62120317, 0.20575578],
        "expected": {"kp_base": 21615.71, "kp_edge": 10259.69, "kr_base": 0.7824,
                     "kr_edge": 0.3714, "lr": 0.7899},
        "notes": "Assessment dimensions are transcribed from the report. No residual stress for this example. Stress coefficients are fixed imported loads, independent of crack-face pressure. Source FAD cut-off is not transcribed; chart is limited to Lr ≤ 1.0."
    },
    "demethanizer-cd2-1": {
        "id": "demethanizer-cd2-1", "name": "CD2-1", "project": "Demethanizer",
        "component": "Cylinder #1", "flaw": "Longitudinal inside surface crack",
        "material": "SA-203 Grade E · user-defined", "method": "KCSCLE2",
        "source": "Demethanizer report, printed pp. 37–45 (PDF 38–46)",
        "coefficient_source": "Demethanizer report, printed p. 40 (PDF 41); supplied interpolated A0/A1 coefficients",
        "inputs": {"unit_system": "US", "inside_radius": 120.0625, "thickness": 2.6175, "depth": 0.07,
                   "half_length": 0.3981, "pressure": 500, "primary_stress": [35341, -18737, 22045, -42543, 26841],
                   "residual_stress": 10000, "yield_strength": 40000, "toughness": 28510.57, "temperature": -150},
        "a0": [0.49256058, 0.35667274, 4.74632331, -13.57363837, 17.61100866, -11.57124852, 3.0527653],
        "a1": [0.05001287, 0.20406641, 2.10454128, -2.60484692, 1.5175828, -0.85642062, 0.27014375],
        "expected": {"kp_base": 17846.47, "kp_edge": 7943.35, "kr_base": 0.8394,
                     "kr_edge": 0.3714, "lr": 0.7607},
        "notes": "Assessment dimensions include the report's corrosion treatment. Stress coefficients use x/t from the inside surface; pressure is added on the primary crack face only. The report places this flaw at zero distance to a major structural discontinuity; applicability requires review. At original inputs, the printed ξ gives edge Kr 0.371349592 (displayed 0.3713), versus the report's rounded 0.3714; calculated values are retained. Numerical reproduction only; chart cut-off limited to Lr ≤ 1.0."
    },
    "demethanizer-ab2-1": {
        "id": "demethanizer-ab2-1", "name": "AB2-1", "project": "Demethanizer",
        "component": "Nozzle N9 barrel", "flaw": "Longitudinal inside surface crack",
        "material": "SA-350 LF3 · user-defined", "method": "KCSCLE2",
        "source": "Demethanizer report, printed pp. 82–88 (PDF 83–89)",
        "coefficient_source": "Demethanizer report, printed p. 85 (PDF 86); supplied interpolated A0/A1 coefficients",
        "inputs": {"unit_system": "US", "inside_radius": 4.0625, "thickness": 2.2188, "depth": 0.07,
                   "half_length": 0.35, "pressure": 500, "primary_stress": [42821, -64049, 53568, -26982, 4285],
                   "residual_stress": 0, "yield_strength": 37500, "toughness": 27626.95, "temperature": -200},
        "a0": [0.53078253, 0.14735502, 5.20008338, -14.27588613, 18.39599847, -12.10821507, 3.21259375],
        "a1": [0.05709942, 0.22636553, 1.90302525, -2.09455467, 0.8392403, -0.39373886, 0.14525225],
        "expected": {"kp_base": 20728, "kp_edge": 10216.69, "kr_base": 0.7503,
                     "kr_edge": 0.3698, "lr": 0.7675},
        "notes": "Uses the displayed assessment thickness 2.2188 in and full flaw length 0.7000 in (c = 0.35 in). Yield strength is 37,500 psi from Step 7, not the rounded 38 ksi heading. No secondary or residual driving force. Inside-surface polynomial loads are independent of crack-face pressure. Numerical reproduction only; chart cut-off limited to Lr ≤ 1.0."
    },
}


for example in EXAMPLES.values():
    example.update(surface='inside', coefficient_table='9B.12', stress_coordinate='inside_x_over_t')
EXAMPLES.update(OUTSIDE_EXAMPLES)

# 0.94.0 (EDR-H31): method families for an assessment started from scratch. They carry no inputs, no source coefficients and no
# published result: only the cylinder solution family (KCSCLE1 pressure, KCSCLE2 stress distribution; inside surface) and the
# coordinate convention. Every other route (sphere, plate, embedded, nozzle, bar, ring, fillet) starts from new-pressure.
_NEW = {'project': None, 'component': 'Component entered with the assessment', 'flaw': 'Entered with the assessment', 'material': '',
        'source': 'New assessment: every input entered by the user (no template)', 'coefficient_source': 'No source coefficients',
        'inputs': None, 'a0': None, 'a1': None, 'expected': None, 'generic': True, 'surface': 'inside', 'coefficient_table': '9B.12',
        'stress_coordinate': 'inside_x_over_t'}
FAMILIES = {}
FAMILIES['new-pressure'] = {**_NEW, 'id': 'new-pressure', 'name': 'New assessment', 'method': 'KCSCLE1',
                            'notes': 'Pressure loading of a cylinder (KCSCLE1) and every non-cylinder route; inputs entered by the user.'}
FAMILIES['new-stress'] = {**_NEW, 'id': 'new-stress', 'name': 'New assessment', 'method': 'KCSCLE2',
                          'notes': 'Through-wall stress distribution on a cylinder (KCSCLE2, inside surface); inputs entered by the user.'}
# 0.99.5 (EDR-C132/H44): the outside-surface cylinder families. x = 0 at the outside (cracked) surface; Table 9B.13 G0/G1 rows; pressure by
# Eq. 9B.188 (no crack-face pressure) with Pb = -p/2 (Eq. 9C.50); the entered hoop-stress polynomial, residual and secondary profiles all
# use the same coordinate. The longitudinal crack calculator's outside route (0.98.9) is the basis these families are checked against.
_NEW_OUT = {**_NEW, 'surface': 'outside', 'coefficient_table': '9B.13', 'stress_coordinate': 'outside_x_over_t'}
FAMILIES['new-pressure-outside'] = {**_NEW_OUT, 'id': 'new-pressure-outside', 'name': 'New assessment (outside surface)', 'method': 'KCSCLE1',
                                    'notes': 'Pressure loading of a cylinder, outside-surface crack (KCSCLE1, Eq. 9B.188, Table 9B.13); inputs entered by the user.'}
FAMILIES['new-stress-outside'] = {**_NEW_OUT, 'id': 'new-stress-outside', 'name': 'New assessment (outside surface)', 'method': 'KCSCLE2',
                                  'notes': 'Through-wall stress distribution on a cylinder, outside-surface crack (KCSCLE2, Table 9B.13, x from the outside surface); inputs entered by the user.'}
# Every request resolves its example_id here: a template (EXAMPLES) or a method family.
ROUTES = {**EXAMPLES, **FAMILIES}


def demethanizer_inventory():
    """Source coverage is separate from the selectable calculation templates."""
    cases = [
        ('CD1-1', 'inside', 16, 24), ('CD1-2', 'outside', 27, 35),
        ('CD2-1', 'inside', 38, 46), ('CD2-2', 'outside', 49, 57),
        ('AB1-1', 'inside', 63, 70), ('AB1-2', 'outside', 73, 80),
        ('AB2-1', 'inside', 83, 89), ('AB2-2', 'outside', 92, 99),
    ]
    return [{
        'id': 'demethanizer-' + name.lower(), 'name': name,
        'component': 'Cylinder #1' if name.startswith('CD') else 'Nozzle N9 barrel',
        'surface': surface, 'pdf_pages': [start, end],
        'calculation_available': 'demethanizer-' + name.lower() in EXAMPLES,
        'note': ('Original-case numerical reproduction; engineering applicability remains open.' if surface == 'inside'
                 else 'Bounded report reproduction; original geometry/polynomial only. Physical stress coordinates require engineering review.'),
    } for name, surface, start, end in cases]

ANNEXES = [
    {"id": "9A", "name": "Technical basis and validation", "status": "Benchmarks: Example 9.5 and eight Demethanizer cases; frozen verification evidence for every release"},
    {"id": "9B", "name": "Stress intensity factors", "status": "Semi-elliptical (Tables 9B.12/9B.13, full Eq. 9B.187), infinite-length (Table 9B.10), through-wall longitudinal and circumferential (Tables 9B.6–9B.9)"},
    {"id": "9C", "name": "Reference stress", "status": "Shell 9C.85 and heavy-wall 9C.124 (Tables 9C.1/9C.2); infinite-length 9C.64; through-wall 9C.47, 9C.51 and 9C.61"},
    {"id": "9D", "name": "Residual stresses", "status": "Butt welds in cylinders, spheres and tank courses (9D.5–9D.9, both stress directions, heat-input classes), corner joints (9D.10), tee joints (9D.11), repair welds (9D.12), uniform PWHT; Example 9.5 weld branch"},
    {"id": "9E", "name": "Crack opening areas", "status": "Longitudinal, circumferential and sphere COA (Tables 9E.1–9E.6) with plasticity correction; used for leak-before-break"},
    {"id": "9F", "name": "Material properties and crack growth", "status": "Indexed KIC/KIR, Master Curve with T0 options A–D, fatigue growth laws with Tables 9F.4/9F.5, load blocks and rainflow"},
]


def list_families():
    return [deepcopy(f) for f in FAMILIES.values()]


def list_examples():
    return [{**deepcopy(e), 'eligibility_context': eligibility_context(e['id'])} for e in EXAMPLES.values()]

