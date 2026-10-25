"""A user's own assessment templates (0.95.0, EDR-H32): the route and set-up of an assessment saved for reuse, beside the published
examples and the blank start. Kept steps keep every value; for the other steps the choices stay (methods, shapes, modes) and the
numbers and sources are cleared, so the missing-input list asks for them each time. Stored as append-only library revisions."""
import copy

from .ffs.examples import ROUTES
from .ffs.journey import step_of
from .ffs.partial import structure_error, with_defaults

TEMPLATE_VERSION = '1.1.0'  # 1.1.0: a list's length is structure: a list with fewer or more members than the model allows is refused; a blank member keeps its position (0.99.47, Codex R-71, EDR-H88); 1.0.9: null is a number's blank or an optional block's absence only; a missing required list, block or choice and a block without its method (mode) are refused; missing required texts and defaulted collections are filled (0.99.46, Codex R-70, EDR-H87); 1.0.8: the calculation's structure is checked before anything reads it, and it is stored with its non-numeric defaults filled; a stored template is reconciled to the calculation the editor applies, or reported unusable (0.99.45, Codex R-67/R-68, EDR-H86); 1.0.7: a derived declaration keeps the engineer's prior loading and orientation or refuses, never guesses; it is marked declaration_derived; a malformed or multi-block calculation is refused (0.99.44, EDR-H85); 1.0.6: an empty route block is a block; a missing declaration is derived from the route (0.99.43, Codex T42-1/2); 1.0.5: the route is matched on the calculation's structural route facts, so an incomplete contradiction is refused; stored templates are reconciled on reading (0.99.42, R-60); 1.0.4: Method C K_SR follows the residual step (0.99.25, R-37); 1.0.3: Annex 9I and Method C follow their steps; Method C kept only with geometry, loads and material (0.99.24, R-33); 1.0.2: the Method B curve and the Method D J-R material data belong to the material step (0.99.13, Codex R-28); 1.0.1: nested rows cleared when their step is not kept (0.99.12, Codex R-24)
KIND = 'assessment_template'
CLEARABLE = ('geometry', 'loads', 'material', 'residual')


def clear_unkept(calculation, keep_steps):
    """The calculation with the values of the steps not kept cleared: numbers to blank, texts to empty; choices kept."""
    calc = copy.deepcopy(calculation)
    clear = {s for s in CLEARABLE if s not in keep_steps}
    # 0.99.24 (Codex R-33, EDR-H63): Method C finite element results belong to the geometry, the loading and the material together; they are kept
    # only when all three are kept.
    fe_clear = bool({'geometry', 'loads', 'material'} & clear)
    TEXTS = ('source', 'stress_source', 'reference_source', 'applicability_note', 'yield_basis_note', 'k_sr_source',
             'primary_basis', 'material_note', 'linearity_note')

    def walk(node, path):
        if isinstance(node, dict):
            for k in list(node):
                node[k] = walk(node[k], path + [k])
            return node
        if not path or path[0] in ('example_id', 'coefficients', 'applicability', 'solution_selection', 'fad'):
            return node
        if step_of(path) not in clear and not (fe_clear and path[0] == 'method_c'):
            return node
        if isinstance(node, bool):
            return node
        if isinstance(node, (int, float)):
            return None
        if isinstance(node, list):
            # 0.99.12 (Codex R-24, EDR-H51): nested rows (the arbitrary-stress profile points, material-curve points) are cleared the same
            # way as flat lists, element by element, so no unkept magnitude survives inside a row.
            return [walk(v, path) if isinstance(v, (list, dict)) else (None if isinstance(v, (int, float)) and not isinstance(v, bool) else v)
                    for v in node]
        if isinstance(node, str) and (path[-1] in TEXTS or path == ['ductile_tearing', 'basis']):   # R-28 (J-R basis); R-33 (9H/9I/Method C texts)
            return ''
        return node
    calc = walk(calc, [])
    original = (calculation.get('inputs') or {}).get('primary_stress')
    if original is not None and not any(original):      # all zero: not used by the route (pressure family); keep the zeros
        calc['inputs']['primary_stress'] = list(original)
    return calc


def build(body, created_by=None):
    """A template document from TemplateCreate (dict): validated route family, cleared values, the basis text if kept."""
    calc = body['calculation']
    # 0.99.45 (Codex R-68, EDR-H86): the structure is checked before the family conversion, the derivation and the clearing read it; numbers
    # may be blank. Then (R-67) the template keeps the calculation with its non-numeric defaults filled, as the route was matched on them.
    error = structure_error(calc)
    if error:
        raise ValueError(error)
    if calc['example_id'] not in ROUTES:
        raise ValueError('The template needs the calculation of an assessment (with its method family or template).')
    if ROUTES[calc['example_id']].get('surface') == 'outside' and not ROUTES[calc['example_id']].get('generic'):
        raise ValueError('An outside-surface report reproduction cannot be a template; start from its published example instead.')
    calc = with_defaults(to_family(calc))
    # 0.99.38 (UI-007, EDR-H79): the declaration must describe the calculation's route. The route is derived from the two, never taken on trust;
    # a stated route that differs, or a complete calculation no declared route matches, is refused.
    # 0.99.43 (Codex T42-2): a template saved after a route edit has no valid declaration of its own; the server derives the one the
    # calculation's route answers (never a guessed loading), or refuses.
    # 0.99.44 (EDR-H85): the loading and orientation are the engineer's statements, which the route alone does not fix (KCTCL takes a
    # pressure or a membrane-and-bending declaration). They come from the declaration made before the route edit (prior_declaration) when
    # the new route offers them, or from the route when it offers only one; otherwise the template is refused rather than given a guess.
    derived = not body.get('declaration')
    if derived:
        try:
            declaration, route, route_title = derive_declaration(calc, body.get('prior_declaration'))
        except (KeyError, TypeError, AttributeError, StopIteration) as exc:
            raise ValueError('The calculation is not a well-formed assessment; save the template again from the assessment.') from exc
        body = {**body, 'declaration': declaration}
    else:
        # 0.99.42 (R-60, EDR-H83): the route is matched on the calculation's structural route facts, so an incomplete calculation is checked too.
        route, route_title = matching_route(body['declaration'], calc)
    if body.get('route') and route and body['route'] != route:
        raise ValueError(f'The template\'s route "{body["route"]}" is not the route its calculation follows for the declared flaw ("{route}"); '
                         'save the template again from the assessment.')
    if not route:
        raise ValueError('The declared flaw does not describe the route this calculation follows; update the flaw description (start dialog) '
                         'so it matches the method before saving the template.')
    keep = list(dict.fromkeys(body.get('keep_steps') or []))
    basis = {k: v for k, v in (body.get('basis') or {}).items() if k != 'procedure' and isinstance(v, str)} if 'basis' in keep else {}
    for k in ('equipment_tag',):        # an equipment tag belongs to one assessment, never to a template
        basis.pop(k, None)
    return {'name': body['name'], 'description': body.get('description', ''), 'declaration': body['declaration'], 'declaration_derived': derived, 'route': route,
            'route_title': route_title, 'keep_steps': keep, 'calculation': clear_unkept(calc, keep), 'basis': basis,
            'template_version': TEMPLATE_VERSION}


def to_family(calc):
    """A template always starts from a method family: a published example's source coefficients and ξ are not carried over."""
    ex = ROUTES[calc['example_id']]
    if ex.get('generic'):
        return calc
    calc = copy.deepcopy(calc)
    calc['example_id'] = ('new-stress' if ex['method'] == 'KCSCLE2' else 'new-pressure') + ('-outside' if ex.get('surface') == 'outside' else '')
    if (calc.get('coefficients') or {}).get('mode') == 'example':
        calc['coefficients'] = {'mode': 'table_9b'}
    if (calc.get('fad') or {}).get('interaction_mode') == 'published_example':
        calc['fad']['interaction_mode'] = 'table_9_3'
    return calc


def declaration_for(calc, prior=None):
    return derive_declaration(calc, prior)[0]


def derive_declaration(calc, prior=None):
    """(declaration, route, route title). 0.99.43 (Codex T42-2): the flaw declaration the calculation's structural route answers — component, crack form, extent and surface
    from the route block. 0.99.44 (EDR-H85): the loading and orientation, which the route does not always fix, are kept from `prior` (the
    engineer's declaration before the route edit) when the route offers them, taken from the route when it offers only one, and otherwise
    refused; nothing is guessed."""
    from .ffs.solution_guide import LOADINGS, entered_route_of
    r = entered_route_of(calc)
    g = r['geometry']
    shape, fam = r.get('shape'), str(r.get('family') or '')
    component = {'cylinder': 'cylinder', 'sphere': 'sphere', 'plate': 'plate', 'hole': 'plate_with_hole', 'nozzle': 'nozzle', 'ring': 'ring_stiffened_cylinder',
                 'fillet': 'fillet_tee_joint', 'bar': 'bolt' if shape == 'bolt' else 'bar',
                 'embedded': r.get('component'), 'arbitrary': 'plate' if fam.startswith('plate') else 'sphere' if fam.startswith('sphere') else 'cylinder'}[g]
    crack = ('embedded' if g == 'embedded' else 'corner' if g == 'nozzle' or (g == 'hole' and shape == 'sc2')
             else 'through_wall' if shape == 'through_wall' or r.get('crack_type') == 'through_wall' or (g == 'hole' and str(shape).startswith('tc'))
             else 'surface')
    full = (r.get('crack_length') == 'infinite' or shape in ('360', 'infinite') or g == 'ring' or (g == 'arbitrary' and not fam.endswith('semi')))
    tee = r.get('tee_junction')
    base = {'component': 'fillet_tee_joint' if tee else component, 'crack': crack, 'extent': 'full' if full else 'finite',
            'surface': 'outside' if r.get('surface') == 'outside' else 'inside', 'joint': 'none', 'attachment': tee,
            'shell': r.get('shell') if g == 'nozzle' else None}
    if g == 'nozzle':
        base['nozzle_position'] = 'G'
    offered = [(o, loading, *m) for o in ('longitudinal', 'circumferential') for loading in LOADINGS
               for m in [matching_route({**base, 'orientation': o, 'loading': loading}, calc)] if m[0]]
    if not offered:
        raise ValueError('No flaw description the solution guide offers matches the route this calculation follows; describe the flaw in the '
                         'start dialog before saving the template.')
    prior = prior or {}

    def choose(i, name):
        values = list(dict.fromkeys(x[i] for x in offered))
        stated = prior.get(name)
        if stated in values:
            return stated
        if len(values) == 1:
            return values[0]
        raise ValueError(f'The route this calculation follows can be declared with more than one {name} ({", ".join(v.replace("_", " ") for v in values)}); '
                         f'state the flaw\'s {name} in the start dialog before saving the template.')
    orientation = choose(0, 'orientation')
    offered = [x for x in offered if x[0] == orientation]
    loading = choose(1, 'loading')
    route, title = next(x[2:] for x in offered if x[1] == loading)
    return {**base, 'orientation': orientation, 'loading': loading}, route, title


def route_check(item):
    """0.99.42 (R-60): reconcile a stored template (any revision, never rewritten) with its declaration before it is applied — the route its
    calculation follows now, and whether that agrees with the stored route. An old template saved incomplete with no route is checked too.
    0.99.45 (Codex R-67/R-68, EDR-H86): `calculation` is the calculation the editor applies, with the non-numeric defaults the route was
    matched on (an old template saved with an empty block opens with them); a malformed stored template is reported unusable with the reason,
    never left to fail the library."""
    calc, declaration = item.get('calculation'), item.get('declaration')
    error = structure_error(calc) or ('' if isinstance(declaration, dict) else 'It has no flaw declaration.')
    if error:
        return {'route': '', 'route_title': '', 'consistent': False, 'reason': error, 'calculation': None}
    try:
        route, title = matching_route(declaration, to_family(calc))
    except (KeyError, TypeError, ValueError, AttributeError):
        route, title = '', ''
    stored = item.get('route') or ''
    ok = bool(route) and (not stored or stored == route)
    return {'route': route, 'route_title': title, 'consistent': ok,
            'reason': '' if ok else ('Its calculation does not follow a route the declared flaw allows.' if not route else
                                     f'Its calculation follows "{title}", not the stored route.'),
            'calculation': with_defaults(calc) if ok else None}


def calculation_routable(calc):
    from .ffs.models import CalculationRequest
    try:
        CalculationRequest.model_validate(calc)
        return True
    except Exception:  # noqa: BLE001 — an incomplete calculation is kept with its declaration; the start dialog offers the guide's routes
        return False


def matching_route(declaration, calc):
    """The guide route for the declaration that the calculation follows ('' when none matches). 0.99.42 (R-60): from the structural route
    facts (entered_route_of), which an incomplete calculation has as well; before 0.99.42 an incomplete one was never matched."""
    from .ffs.solution_guide import entered_route_of, guide
    try:
        actual = entered_route_of(calc)
    except (KeyError, TypeError, AttributeError, StopIteration):
        return '', ''
    for c in guide(declaration)['candidates']:
        if c['status'] == 'available' and c['geometry'] == actual['geometry'] and all(actual.get(k) == v for k, v in c['route'].items()):
            return c['id'], c['title']
    return '', ''
