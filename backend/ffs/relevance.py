"""Which assessment inputs the selected route uses (0.93.0, EDR-H27). Works on the request as entered (a dict, possibly incomplete) so
the form can grey out inputs that cannot affect the result. Every 'unused' rule is checked by perturbation on every route in
tests/test_input_relevance.py: changing an unused input leaves Lr, Kr, the FAD status and the applicability result unchanged."""
from .examples import ROUTES

FIELDS = ('inside_radius', 'thickness', 'depth', 'half_length', 'pressure', 'residual_stress', 'yield_strength', 'toughness', 'temperature')
TEMPERATURE_MODES = {'indexed_curve', 'master_curve', 'asme_viii', 'austenitic_table'}


def _get(obj, k):
    return obj.get(k) if isinstance(obj, dict) else getattr(obj, k, None)


def geometry(req):
    """The route block of a request as entered (dict) or validated (CalculationRequest)."""
    for g in ('fillet', 'ring', 'bar', 'nozzle', 'embedded', 'plate', 'sphere', 'circumferential', 'hole', 'arbitrary'):
        if _get(req, g):
            return g
    return 'cylinder'


def through_wall(req):
    """0.99.44 (EDR-H85): the one rule for a through-wall crack, used by the input relevance and by the residual-profile guard
    (properties.whole_wall_consumer): the cylinder template's through-wall crack type, a through-wall plate, sphere or circumferential
    crack, or a through-thickness crack at a hole (tc shapes)."""
    g = geometry(req)
    opt = _get(req, g) or {}
    return bool((g == 'cylinder' and _get(req, 'crack_type') == 'through_wall')
                or (g in ('plate', 'sphere', 'circumferential') and _get(opt, 'shape') == 'through_wall')
                or (g == 'hole' and str(_get(opt, 'shape') or 'sc2').startswith('tc')))


def input_relevance(req):
    """{field: {'used': bool, 'reason': str}} for the Assessment inputs."""
    g = geometry(req)
    opt = req.get(g) or {}
    ex = ROUTES.get(req.get('example_id'), {})
    material = (req.get('material') or {}).get('mode', 'supplied')
    residual = ((req.get('stress_profiles') or {}).get('residual') or {}).get('mode', 'uniform')
    tw = through_wall(req)
    full = ((g == 'cylinder' and req.get('crack_length') == 'infinite') or (g in ('circumferential', 'sphere') and opt.get('shape') == '360')
            or (g in ('plate', 'embedded') and opt.get('shape') == 'infinite') or g in ('nozzle', 'bar', 'ring')
            or (g == 'arbitrary' and not str(opt.get('family', '')).endswith('semi')))
    label = {'cylinder': 'the cylinder template', 'circumferential': 'the circumferential crack', 'sphere': 'the sphere crack', 'plate': 'the flat plate',
             'embedded': f'the embedded crack in a {opt.get("component", "plate")}', 'nozzle': 'the nozzle corner crack', 'bar': 'the bar or bolt',
             'ring': 'the ring-stiffened cylinder', 'fillet': 'the fillet-weld toe crack', 'hole': 'the crack at a hole in a plate', 'arbitrary': 'the arbitrary-stress (weight-function) solution'}[g]
    out = {f: {'used': True, 'reason': ''} for f in FIELDS}

    def unused(f, why):
        out[f] = {'used': False, 'reason': why}

    # A nozzle in a shell keeps the radius: the Level 2 limit R/t ≥ 5 (9.2.2(e)(1)(ii)) checks it (0.94.0 correction, EDR-H31).
    if g == 'plate' and (opt.get('shell') or 'none') != 'none':
        pass   # 0.99.6: the 9B.3.4.2(d) shell modification takes the assessment's inside radius as the shell radius (Ri/t > 10)
    elif (g in ('plate', 'bar', 'fillet', 'hole') or (g == 'arbitrary' and str(opt.get('family', '')).startswith('plate')) or (g == 'nozzle' and opt.get('shell') == 'plate')
            or (g == 'embedded' and opt.get('component', 'plate') == 'plate')):
        unused('inside_radius', f'Not used by {label}: no shell radius enters its solution.')
    if g == 'arbitrary' and not str(opt.get('family', '')).startswith('cyl_circ'):
        unused('pressure', 'Not used: the arbitrary-stress solution takes σ(x) from the stress points (include any crack-face pressure in σ(x)).')
    if g in ('plate', 'embedded', 'nozzle', 'bar', 'fillet', 'hole'):
        unused('pressure', f'Not used by {label}: the primary stress is entered with the crack options (Method & coefficients).')
    if g == 'sphere' and opt.get('loading') == 'polynomial' and opt.get('surface') == 'outside':
        unused('pressure', 'Not used: an outside-surface sphere crack takes the stress polynomial entered with its options (no crack-face pressure).')
    published = (req.get('fad') or {}).get('interaction_mode', 'published_example') == 'published_example'
    if g == 'cylinder' and ex.get('surface') == 'outside' and ex.get('method') == 'KCSCLE2' and not published:
        # With the published-example interaction, every geometry, load and yield input decides whether the source's ξ/Φ may be reused (fad.py).
        unused('pressure', 'Not used: an outside-surface crack has no crack-face pressure; the hoop stress is the entered polynomial (x from the outside surface).'
               if ex.get('generic') else 'Not used: the outside-surface report template keeps its source primary polynomial.')
    if tw:
        unused('depth', 'Not used: a through-wall crack has no depth (a = t).')
    if full:
        unused('half_length', 'Not used: the crack is 360° or of infinite length, so it has no half-length.')
    if residual != 'uniform':
        unused('residual_stress', 'Not used: the residual stress comes from the selected profile on Material & stress.')
    if material != 'supplied':
        unused('toughness', 'Not used: the toughness is calculated by the selected method on Material & stress.')
    if material not in TEMPERATURE_MODES and not req.get('component') and not req.get('remaining_life') and not req.get('load_cases'):
        unused('temperature', 'Not used by this toughness method; it is recorded with the assessment.')
    return {'geometry': g, 'fields': out, 'unused': [f for f, v in out.items() if not v['used']]}


LABELS = {'inside_radius': 'the inside radius', 'depth': 'the crack depth', 'half_length': 'the crack half-length', 'pressure': 'the pressure',
          'residual_stress': 'the uniform residual stress', 'toughness': 'the fracture toughness', 'temperature': 'the assessment temperature'}
OPTIONAL = tuple(LABELS)


import contextvars

ENTERED = contextvars.ContextVar('entered_request', default=None)   # the request as entered, while its blanks are filled
NEUTRAL_VARIANT = 0   # tests switch to 1 to prove the stand-ins never change a result


def neutral_values(inputs, variant=0):
    """Stand-ins for blank inputs the route does not use. They never reach a record; tests/test_new_assessment.py proves two different
    sets give the identical result on every route."""
    t, si, v = inputs.thickness, inputs.unit_system == 'SI', variant
    c = inputs.half_length if inputs.half_length is not None else (1.0, 1.7)[v]*t
    a = inputs.depth if inputs.depth is not None else (0.5, 0.3)[v]*min(t, c)
    return {'inside_radius': (60.0, 37.0)[v]*t, 'depth': a, 'half_length': c,
            'pressure': (0.0, 17.0 if si else 2466.0)[v], 'residual_stress': (0.0, 23.0 if si else 3336.0)[v],
            'toughness': (110.0 if si else 100000.0, 61.0 if si else 55500.0)[v], 'temperature': (21.0 if si else 70.0, -29.0 if si else -20.0)[v]}


def complete_inputs(request):
    """The request with every blank input filled for calculation: refused when the route uses the blank input."""
    inputs = request.inputs
    blanks = [f for f in OPTIONAL if getattr(inputs, f) is None]
    if not blanks:
        return request
    relevance = input_relevance(request.model_dump(mode='json'))['fields']
    needed = [f for f in blanks if relevance[f]['used']]
    if needed:
        names = [LABELS[f] for f in needed]
        listed = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
        raise ValueError(f'Enter {listed}: the selected route uses {"it" if len(names) == 1 else "them"}.')
    fill = neutral_values(inputs, NEUTRAL_VARIANT)
    return request.model_copy(update={'inputs': inputs.model_copy(update={f: fill[f] for f in blanks})})
