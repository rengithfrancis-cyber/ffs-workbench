"""What an assessment still needs before it can run (0.94.0, W3). The answer comes from the request model itself, so the list the form
shows is exactly what the calculation would refuse; each item names the input in words and the tab where it is entered."""
import copy

from pydantic import ValidationError

from .models import CalculationRequest
from .journey import step_of
from .relevance import OPTIONAL, input_relevance

TABS = {'inputs': 'assessment', 'material': 'properties', 'stress_profiles': 'properties', 'component': 'properties',
        'applicability': 'applicability', 'remaining_life': 'remaining', 'load_cases': 'assessment'}
# 0.99.72 (owner decision, the single material editor): these assessment inputs are entered on Material & stress.
INPUT_TABS = {'yield_strength': 'properties', 'toughness': 'properties', 'residual_stress': 'properties'}


def tab_of(loc):
    keys = [k for k in loc if isinstance(k, str)]
    if keys and keys[0] == 'inputs' and len(keys) > 1 and keys[1] in INPUT_TABS:
        return INPUT_TABS[keys[1]]
    return TABS.get(str(loc[0]), 'method') if loc else 'method'
TAB_NAMES = {'assessment': 'Assessment', 'method': 'Method & coefficients', 'properties': 'Material & stress',
             'applicability': 'Applicability', 'remaining': 'Remaining life'}
NAMES = {'inside_radius': 'Inside radius, Ri', 'thickness': 'Thickness, t', 'depth': 'Crack depth, a', 'half_length': 'Crack half-length, c',
         'pressure': 'Pressure', 'residual_stress': 'Uniform residual stress', 'yield_strength': 'Yield strength', 'toughness': 'Fracture toughness',
         'temperature': 'Assessment temperature', 'primary_stress': 'Primary stress coefficients', 'weld_toe_radius': 'Weld-toe radius, rw',
         'attachment_length': 'Attachment footprint length, L', 'ring_area': 'Ring cross-section area', 'nozzle_thickness': 'Nozzle wall thickness',
         'nozzle_diameter': 'Nozzle inside diameter', 'hole_radius': 'Hole radius, Rh', 'stress_points': 'Stress points (x/t, σ)', 'biaxiality': 'Biaxiality ratio, B', 'd1': 'Distance from the surface to the crack, d1', 'stress_source': 'Source of the stresses',
         'reference_temperature': 'Reference temperature, Tref', 'reference_source': 'Source of Tref', 'source': 'Source', 'yield_strength_9d': 'Yield strength for Annex 9D'}
GROUPS = {'fillet': 'Fillet weld', 'ring': 'Ring', 'bar': 'Bar or bolt', 'nozzle': 'Nozzle', 'embedded': 'Embedded crack', 'plate': 'Plate', 'hole': 'Plate with a hole', 'arbitrary': 'Arbitrary stress',
          'sphere': 'Sphere', 'circumferential': 'Circumferential crack', 'material': 'Toughness', 'stress_profiles': 'Stress profile',
          'component': 'Component check', 'remaining_life': 'Remaining life', 'load_cases': 'Load cases', 'solution_selection': 'Solution selection'}


def _name(loc):
    keys = [k for k in loc if isinstance(k, str)]
    leaf = keys[-1] if keys else ''
    name = NAMES.get(leaf) or leaf.replace('_', ' ').capitalize()
    group = GROUPS.get(keys[0]) if keys and keys[0] != 'inputs' else None
    return f'{group}: {name}' if group and leaf != keys[0] else name


PREVIEW_KEYS = ('mode', 'toughness', 'unit', 'curve', 'reference_temperature', 'assessment_temperature', 'temperature_unit', 'cap_applied',
                'uncapped_toughness', 'upper_shelf_toughness', 'crack_front_length', 'crack_front_basis', 'length_unit')


GEOMETRY_FREE = ('inside_radius', 'thickness', 'depth', 'half_length')


def _trial(body, material, stand_in_geometry):
    """The request as entered with the evidence texts stood in and, for the preview only, the inputs the toughness method cannot read
    stood in: a blank pressure, uniform residual and primary coefficients, and (when the method reads no geometry) a blank dimension."""
    trial = copy.deepcopy(body)
    trial['material'] = {k: ('(pending)' if isinstance(v, str) and v == '' else v) for k, v in material.items()}
    inputs = trial['inputs']
    if inputs.get('pressure') is None:
        inputs['pressure'] = 0.0
    if inputs.get('residual_stress') is None:
        inputs['residual_stress'] = 0.0
    if isinstance(inputs.get('primary_stress'), list):
        inputs['primary_stress'] = [0.0 if v is None else v for v in inputs['primary_stress']]
    if stand_in_geometry:                                                  # proportions the geometry rules accept; never read by the method
        from .relevance import through_wall
        t = inputs.get('thickness') if isinstance(inputs.get('thickness'), (int, float)) and inputs.get('thickness') > 0 else 1.0
        for k, v in (('thickness', t), ('depth', 0.25*t), ('half_length', t), ('inside_radius', 10*t)):
            if inputs.get(k) is None and not (k == 'depth' and through_wall(trial)):   # a through-wall crack has no depth
                inputs[k] = v
    return trial


def _resolve(trial):
    """(record, '') or (None, reason) for one trial request; a request the model refuses gives (None, '')."""
    try:
        request = CalculationRequest.model_validate(trial)
    except ValidationError:
        return None, ''
    from .examples import ROUTES
    from .properties import resolve_properties
    from .units import to_us
    try:
        record = resolve_properties(request, to_us(request.inputs), ROUTES[request.example_id]['method'])[0]
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        return None, str(exc)
    return {k: record[k] for k in PREVIEW_KEYS if k in record}, ''


def toughness_preview(body):
    """0.99.49 (owner feedback, EDR-H90), 0.99.50 (Codex R-74 and the unrelated-input gap): the toughness the entered inputs give, before a
    run, so the form shows Kmat as soon as the method's own inputs are in: (record, error, note). Only what the toughness method cannot
    read is stood in (the evidence texts, a blank pressure or residual, a blank dimension for a method that reads none; the stress profiles
    are set aside for a method that does not read them). The Annex 9H constraint correction reads the stresses and the geometry, so its
    Kmat is previewed from the request as entered and withheld, with the reason, until those are ready. The run resolves everything again."""
    if not isinstance(body, dict) or not isinstance(body.get('material'), dict) or not isinstance(body.get('inputs'), dict):
        return None, '', ''
    material = body['material']
    mode = material.get('mode', 'supplied')
    if mode == 'master_curve' and material.get('constraint_9h') is not None:
        plain = _trial(body, {k: v for k, v in material.items() if k != 'constraint_9h'}, False)
        plain['stress_profiles'] = {'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'none'}}
        record, error = _resolve(plain)
        if error or record is None:
            return None, error, ''                                           # the Master Curve itself is incomplete or wrong
        full = _trial(body, material, False)
        for k in ('pressure', 'residual_stress'):                            # 9H reads the stresses: nothing stood in for them
            full['inputs'][k] = body['inputs'].get(k)
        full['inputs']['primary_stress'] = body['inputs'].get('primary_stress')
        record9h, error9h = _resolve(full)
        if record9h is not None:
            return record9h, '', ''
        return None, '', ('Kmat with the Annex 9H constraint correction is shown once the stresses and geometry it reads are complete'
                          + (f': {error9h}' if error9h else '') + '.')
    trial = _trial(body, material, mode != 'master_curve')
    trial['stress_profiles'] = {'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'none'}}
    record, error = _resolve(trial)
    return record, error, ''


RESIDUAL_KEYS = ('mode', 'coefficients', 'unit', 'equation', 'annex_9d', 'maximum_stress', 'attenuation', 'distance_over_width',
                 'residual_yield_strength', 'basis', 'basis_clause')


def residual_preview(body):
    """0.99.77 (owner feedback round 2, F2-5b): the residual through-thickness distribution the entered profile gives, before a run, so the
    form shows the selected equation, the figures it cites and the computed curve as soon as the profile's own inputs are in: (record,
    error, note). The material and the evidence texts are stood in (the distribution does not read them), the pressure method is stood in
    as full Eq. 9B.187 so the preview shows the distribution whether or not the route can carry it (that is checked, and said, at the run),
    and the wall thickness, and the flaw depth for the 9D.11 and 9D.12 fits, must be entered. The run resolves everything again."""
    if not isinstance(body, dict) or not isinstance(body.get('inputs'), dict) or not isinstance(body.get('stress_profiles'), dict):
        return None, '', ''
    option = body['stress_profiles'].get('residual')
    if not isinstance(option, dict) or option.get('mode') in (None, 'uniform'):
        return None, '', ''
    inputs = body['inputs']
    if not (isinstance(inputs.get('thickness'), (int, float)) and inputs['thickness'] > 0):
        return None, '', 'The distribution is shown once the wall thickness is entered.'
    if option.get('mode') == 'annex_9d' and option.get('weld') in ('repair', 'tee_joint') and not (isinstance(inputs.get('depth'), (int, float)) and inputs['depth'] > 0):
        return None, '', 'The distribution is shown once the flaw depth is entered (the 9D.11 and 9D.12 fits are made over the crack depth).'
    trial = _trial(body, {'mode': 'supplied'}, True)
    trial['material'] = {'mode': 'supplied'}
    for k in ('toughness', 'yield_strength'):
        if trial['inputs'].get(k) is None:
            trial['inputs'][k] = 1.0
    option = dict(option)
    for k in ('source', 'applicability_note'):
        if (k in option and (option[k] is None or option[k] == '')) or (k not in option and option['mode'] in ('annex_9d', 'weld_9_5')):
            option[k] = '(pending)'
    trial['stress_profiles'] = {'residual': option, 'secondary': {'mode': 'none'}}
    trial['pressure_sif'] = 'equation_9b_187'
    try:
        request = CalculationRequest.model_validate(trial)
    except ValidationError as exc:
        missing = sorted({str(e['loc'][-1]) for e in exc.errors() if e['loc'] and e['loc'][0] == 'stress_profiles'})
        return None, '', 'The distribution is shown once the profile inputs are complete' + (f" ({', '.join(missing)})" if missing else '') + '.'
    from .examples import ROUTES
    from .properties import resolve_properties
    from .units import to_us
    try:
        profiles = resolve_properties(request, to_us(request.inputs), ROUTES[request.example_id]['method'])[1]
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        return None, str(exc), ''
    record = profiles['residual']
    return {k: record[k] for k in RESIDUAL_KEYS if k in record}, '', ''


def request_check(body):
    result = _request_check(body)
    material, error, note = toughness_preview(body)
    residual, residual_error, residual_note = residual_preview(body)
    if error:
        result['items'].append({'label': 'Toughness: cannot be calculated from these inputs', 'message': error, 'tab': 'properties',
                               'tab_name': TAB_NAMES['properties'], 'loc': ['material'], 'step': 'material'})
        result['complete'] = False
    return {**result, 'material': material, 'material_error': error, 'material_note': note,
            'residual': residual, 'residual_error': residual_error, 'residual_note': residual_note}


def _request_check(body):
    try:
        CalculationRequest.model_validate(body)
        return {'complete': True, 'items': []}
    except ValidationError as exc:
        items = []
        for error in exc.errors():
            loc = [k for k in error['loc'] if not (isinstance(k, str) and k in ('function-after', 'tagged-union'))]
            message = str(error['msg']).removeprefix('Value error, ')
            if not loc:                                        # a rule over the whole request (e.g. a blank input the route uses)
                tab = 'assessment' if message.startswith('Enter ') else 'method'
                items.append({'label': message, 'message': message, 'tab': tab, 'tab_name': TAB_NAMES[tab], 'loc': []})
                continue
            tab = tab_of(loc)
            blank = error['type'] in ('missing', 'float_type', 'string_type', 'string_too_short') and error.get('input') in (None, '')
            items.append({'label': _name(loc), 'message': 'required' if blank else message, 'tab': tab, 'tab_name': TAB_NAMES[tab],
                          'loc': [str(k) for k in loc]})
        # Blank inputs the route uses are listed at once (the model reports them only after every field error is fixed).
        inputs = body.get('inputs') if isinstance(body, dict) else None
        if isinstance(inputs, dict):
            try:
                used = input_relevance(body)['fields']
            except Exception:  # noqa: BLE001 — a request too incomplete for the relevance rules lists only its field errors
                used = {}
            listed = {tuple(i['loc']) for i in items}
            for f in OPTIONAL:
                if inputs.get(f) is None and used.get(f, {}).get('used') and ('inputs', f) not in listed:
                    items.append({'label': NAMES[f], 'message': 'required', 'tab': tab_of(['inputs', f]), 'tab_name': TAB_NAMES[tab_of(['inputs', f])], 'loc': ['inputs', f]})
            items = [i for i in items if not (i['loc'] == [] and i['message'].startswith('Enter '))]
        for item in items:
            item['step'] = step_of(item['loc']) if item['loc'] else 'geometry'
        return {'complete': False, 'items': items}
