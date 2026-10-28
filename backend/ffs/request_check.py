"""What an assessment still needs before it can run (0.94.0, W3). The answer comes from the request model itself, so the list the form
shows is exactly what the calculation would refuse; each item names the input in words and the tab where it is entered."""
import copy

from pydantic import ValidationError

from .models import CalculationRequest
from .journey import step_of
from .relevance import OPTIONAL, input_relevance

TABS = {'inputs': 'assessment', 'material': 'properties', 'stress_profiles': 'properties', 'component': 'properties',
        'applicability': 'applicability', 'remaining_life': 'remaining', 'load_cases': 'assessment'}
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
                'uncapped_toughness', 'upper_shelf_toughness')


def toughness_preview(body):
    """0.99.49 (owner feedback, EDR-H90): the toughness the entered inputs give, before a run, so the form shows Kmat as soon as the numbers
    are in: (record, '') or (None, reason). The evidence texts still to be written are stood in for, and the stress profiles are set aside
    (a uniform residual of 0), so only the toughness route can fail. The run resolves everything again from the request as entered."""
    if not isinstance(body, dict) or not isinstance(body.get('material'), dict) or not isinstance(body.get('inputs'), dict):
        return None, ''
    trial = copy.deepcopy(body)
    trial['material'] = {k: ('(pending)' if isinstance(v, str) and v == '' else v) for k, v in trial['material'].items()}
    trial['stress_profiles'] = {'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'none'}}
    if trial['inputs'].get('residual_stress') is None:
        trial['inputs']['residual_stress'] = 0.0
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


def request_check(body):
    result = _request_check(body)
    material, error = toughness_preview(body)
    if error:
        result['items'].append({'label': 'Toughness: cannot be calculated from these inputs', 'message': error, 'tab': 'properties',
                               'tab_name': TAB_NAMES['properties'], 'loc': ['material'], 'step': 'material'})
        result['complete'] = False
    return {**result, 'material': material, 'material_error': error}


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
            tab = TABS.get(str(loc[0]), 'method')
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
                    items.append({'label': NAMES[f], 'message': 'required', 'tab': 'assessment', 'tab_name': TAB_NAMES['assessment'], 'loc': ['inputs', f]})
            items = [i for i in items if not (i['loc'] == [] and i['message'].startswith('Enter '))]
        for item in items:
            item['step'] = step_of(item['loc']) if item['loc'] else 'geometry'
        return {'complete': False, 'items': items}
