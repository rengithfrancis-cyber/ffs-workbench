"""The guided journey (0.94.0, EDR-H31): the steps of a Part 9 crack-like flaw assessment as the form presents them, and which step
every request field belongs to. Shared by the missing-input list, the step guide and the sample projects."""
import json
from functools import lru_cache
from pathlib import Path



STEPS = [
    {'id': 'solution', 'title': 'Flaw and solution', 'annex': 'Annex 9B / 9C', 'tab': 'method',
     'help': 'The component, crack and loading you described pick the stress intensity (9B) and reference stress (9C) solutions.'},
    {'id': 'geometry', 'title': 'Geometry and flaw size', 'annex': '9.3', 'tab': 'assessment',
     'help': 'Wall thickness, the crack depth and length, and the dimensions the solution needs.'},
    {'id': 'loads', 'title': 'Loads', 'annex': '9.4.3 STEP 1–2', 'tab': 'assessment',
     'help': 'Pressure or the primary stress at the flaw, with its source.'},
    {'id': 'material', 'title': 'Material and toughness', 'annex': 'Annex 9F', 'tab': 'properties',
     'help': 'Yield strength and the fracture toughness: supplied, or from a 9F curve at the assessment temperature.'},
    {'id': 'residual', 'title': 'Weld residual stress', 'annex': 'Annex 9D', 'tab': 'properties',
     'help': 'A uniform value with its source, or the Annex 9D distribution for the weld at the flaw.'},
    {'id': 'run', 'title': 'Run and save', 'annex': '9.4.3 STEP 7–12', 'tab': 'assessment',
     'help': 'Lr, Kr and the failure assessment diagram; the run is saved as a record in the project.'},
    {'id': 'extras', 'title': 'Results and next steps', 'annex': 'Annex 9E / 9F, 9.5', 'tab': 'assessment',
     'help': 'Optional: applicability conditions, load cases, leak-before-break (9E), remaining life (9F, 9.5.1), studies, the report.'},
]
STEP_IDS = [s['id'] for s in STEPS]
ROUTE_BLOCKS = ('fillet', 'ring', 'bar', 'nozzle', 'embedded', 'plate', 'sphere', 'circumferential', 'hole', 'arbitrary')
GEOMETRY_KEYS = {'inside_radius', 'thickness', 'depth', 'half_length', 'weld_toe_radius', 'weld_angle_degrees', 'attachment_length', 'ring_area',
                 'nozzle_thickness', 'nozzle_diameter', 'd1', 'half_width', 'restraint', 'cracks', 'shape', 'component', 'orientation', 'shell', 'surface'}
# 0.99.12 follow-up (Codex R-28, EDR-H52): the Level 3 material data are material values. The Method B stress–strain curve (its numbers and
# source; its metal, data type and strain basis are choices) and the Method D J-R curve constants, modulus, Poisson's ratio and basis belong to
# the material step, so a template without material values clears them; the extension settings of Method D remain solution choices.
TEARING_MATERIAL_KEYS = {'jr_c', 'jr_n', 'jr_initiation', 'modulus', 'poisson', 'basis'}
INPUT_STEPS = {'inside_radius': 'geometry', 'thickness': 'geometry', 'depth': 'geometry', 'half_length': 'geometry', 'pressure': 'loads',
               'primary_stress': 'loads', 'residual_stress': 'residual', 'yield_strength': 'material', 'toughness': 'material', 'temperature': 'material'}


def step_of(loc):
    """The journey step of a request field, given its path (['inputs', 'depth'], ['fillet', 'membrane_stress'], ...)."""
    head = str(loc[0]) if loc else ''
    leaf = next((str(k) for k in reversed(loc) if isinstance(k, str)), '')
    if head == 'inputs':
        return INPUT_STEPS.get(leaf, 'geometry')
    if head in ROUTE_BLOCKS:
        return 'geometry' if leaf in GEOMETRY_KEYS else 'loads'
    if head in ('material', 'material_reference', 'fad_curve'):
        return 'material'
    if head == 'ductile_tearing' and leaf in TEARING_MATERIAL_KEYS:
        return 'material'
    # 0.99.24 (Codex R-33, EDR-H63): Annex 9I — the material statement is material data, the supplied primary linearisation and its basis are
    # loading; Method C — E and ν are material data, the FE steps, operating stress and K_SR are loading (and templates.clear_unkept keeps the
    # whole Method C block only with geometry, loads and material).
    if head == 'annex_9i':
        return 'material' if leaf == 'material_note' else 'loads'
    if head == 'method_c':
        # 0.99.25 (Codex R-37, EDR-H64): K_SR is the elastic K of the secondary and residual stresses: it follows the residual step.
        if leaf in ('k_sr', 'k_sr_source'):
            return 'residual'
        return 'material' if leaf in ('modulus', 'poisson') else 'loads'
    if head == 'stress_profiles':
        return 'residual'
    if head in ('lbb', 'remaining_life', 'load_cases', 'component', 'applicability', 'characterization', 'limiting_flaw'):
        return 'extras'
    return 'solution'


@lru_cache(maxsize=1)
def samples():
    """The sample projects (backend/ffs/data/samples.json, built by scripts/build_samples.py)."""
    return json.loads((Path(__file__).parent/'data'/'samples.json').read_text())['samples']
