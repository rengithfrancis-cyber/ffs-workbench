"""Which assessment inputs the selected route uses (0.93.0, EDR-H27). Works on the request as entered (a dict, possibly incomplete) so
the form can grey out inputs that cannot affect the result. Every 'unused' rule is checked by perturbation on every route in
tests/test_input_relevance.py: changing an unused input leaves Lr, Kr, the FAD status and the applicability result unchanged."""
from .examples import EXAMPLES

FIELDS = ('inside_radius', 'thickness', 'depth', 'half_length', 'pressure', 'residual_stress', 'yield_strength', 'toughness', 'temperature')
TEMPERATURE_MODES = {'indexed_curve', 'master_curve', 'asme_viii', 'austenitic_table'}


def geometry(req):
    for g in ('fillet', 'ring', 'bar', 'nozzle', 'embedded', 'plate', 'sphere', 'circumferential'):
        if req.get(g):
            return g
    return 'cylinder'


def input_relevance(req):
    """{field: {'used': bool, 'reason': str}} for the Assessment inputs."""
    g = geometry(req)
    opt = req.get(g) or {}
    ex = EXAMPLES.get(req.get('example_id'), {})
    material = (req.get('material') or {}).get('mode', 'supplied')
    residual = ((req.get('stress_profiles') or {}).get('residual') or {}).get('mode', 'uniform')
    through_wall = (g == 'cylinder' and req.get('crack_type') == 'through_wall') or (g in ('plate', 'sphere') and opt.get('shape') == 'through_wall')
    full = ((g == 'cylinder' and req.get('crack_length') == 'infinite') or (g in ('circumferential', 'sphere') and opt.get('shape') == '360')
            or (g in ('plate', 'embedded') and opt.get('shape') == 'infinite') or g in ('nozzle', 'bar', 'ring'))
    label = {'cylinder': 'the cylinder template', 'circumferential': 'the circumferential crack', 'sphere': 'the sphere crack', 'plate': 'the flat plate',
             'embedded': f'the embedded crack in a {opt.get("component", "plate")}', 'nozzle': 'the nozzle corner crack', 'bar': 'the bar or bolt',
             'ring': 'the ring-stiffened cylinder', 'fillet': 'the fillet-weld toe crack'}[g]
    out = {f: {'used': True, 'reason': ''} for f in FIELDS}

    def unused(f, why):
        out[f] = {'used': False, 'reason': why}

    if g in ('plate', 'nozzle', 'bar', 'fillet') or (g == 'embedded' and opt.get('component', 'plate') == 'plate'):
        unused('inside_radius', f'Not used by {label}: no shell radius enters its solution.')
    if g in ('plate', 'embedded', 'nozzle', 'bar', 'fillet'):
        unused('pressure', f'Not used by {label}: the primary stress is entered with the crack options (Method & coefficients).')
    if g == 'sphere' and opt.get('loading') == 'polynomial' and opt.get('surface') == 'outside':
        unused('pressure', 'Not used: an outside-surface sphere crack takes the stress polynomial entered with its options (no crack-face pressure).')
    published = (req.get('fad') or {}).get('interaction_mode', 'published_example') == 'published_example'
    if g == 'cylinder' and ex.get('surface') == 'outside' and ex.get('method') == 'KCSCLE2' and not published:
        # With the published-example interaction, every geometry, load and yield input decides whether the source's ξ/Φ may be reused (fad.py).
        unused('pressure', 'Not used: the outside-surface report template keeps its source primary polynomial.')
    if through_wall:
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
