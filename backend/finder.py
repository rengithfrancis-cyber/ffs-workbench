"""Assessment finder, catalog and search (0.99.27, EDR-H66; docs/ASSESSMENT_FINDER_BEDROCK_HANDOFF.md, delivery step 1).

A versioned catalog of the product's actual destinations: the solution guide's routes, the calculator tools, the published examples,
the worked samples, the Annex 9D residual stress clauses, and the combinations the product does not support. Search is deterministic:
exact identifiers, words with a curated synonym list and small typing errors, and filters for confirmed facts. No model is called.

The route entries are generated from the solution guide itself (every declaration the guide accepts), so the catalog adds descriptions
and synonyms without restating the eligibility rules. A route matches the confirmed facts only when the guide offers it for them; a
fact the route depends on and the user has not confirmed is listed as missing, never filled by a default. Finding a route does not
check numerical applicability, save anything or qualify anything: the existing start dialog, input, applicability, calculation, review
and issuance workflows still apply."""
import re
from functools import lru_cache
from itertools import product

from .ffs.coverage import _inventory
from .ffs.examples import EXAMPLES
from .ffs.solution_guide import GUIDE_VERSION, guide, residual_clause
from .ffs.journey import samples

FINDER_VERSION = '1.0.1'  # 1.0.1: generic words alone ('crack') use the confirmed facts or list the routes (0.99.48)

# The facts a description can establish. Values are SolutionDeclaration's (objective and joint are the finder's own additions).
FACETS = {
    'component': {'label': 'Component', 'question': 'What kind of component is cracked?', 'values': {
        'cylinder': 'Cylinder or pipe', 'sphere': 'Sphere', 'plate': 'Flat plate', 'nozzle': 'Nozzle', 'bar': 'Round bar', 'bolt': 'Bolt',
        'ring_stiffened_cylinder': 'Ring-stiffened cylinder', 'fillet_tee_joint': 'Fillet-welded tee joint or attachment',
        'elbow': 'Elbow or pipe bend', 'plate_with_hole': 'Plate with a hole'}},
    'crack': {'label': 'Crack form', 'question': 'Does the crack break one surface, go through the wall, sit below the surface, or start at a nozzle corner?',
              'values': {'surface': 'Surface crack', 'through_wall': 'Through-wall crack', 'embedded': 'Embedded (subsurface) crack', 'corner': 'Corner crack'}},
    'orientation': {'label': 'Orientation', 'question': 'Does the crack run along the axis (longitudinal) or around the circumference?',
                    'values': {'longitudinal': 'Longitudinal (axial)', 'circumferential': 'Circumferential'}},
    'extent': {'label': 'Extent', 'question': 'Is the crack of finite length, or does it run the full length or the full circumference?',
               'values': {'finite': 'Finite length', 'full': 'Infinite length or 360°'}},
    'surface': {'label': 'Cracked surface', 'question': 'Is the crack on the inside or the outside surface?',
                'values': {'inside': 'Inside surface', 'outside': 'Outside surface'}},
    'loading': {'label': 'Stress input', 'question': 'How will the stress at the crack be given: internal pressure, membrane and bending stress, a through-wall stress distribution, or net-section force and moment?',
                'values': {'pressure': 'Internal pressure', 'membrane_bending': 'Membrane and bending stress', 'polynomial': 'Through-wall stress distribution',
                           'force_moment': 'Force and moment'}},
    'joint': {'label': 'Weld at the flaw', 'question': 'Is the flaw at a weld, and which kind?', 'values': {
        'none': 'No weld', 'longitudinal_seam': 'Longitudinal seam weld', 'circumferential_girth': 'Circumferential (girth) weld',
        'tee_fillet': 'Tee or fillet weld', 'nozzle_corner': 'Nozzle corner weld', 'branch_connection': 'Piping branch connection', 'repair': 'Repair weld'}},
    'objective': {'label': 'Objective', 'question': 'What do you need: a fracture assessment, remaining life, fatigue growth, leak-before-break, toughness, or residual stress?',
                  'values': {'assessment': 'Fracture assessment (FAD)', 'screening': 'Level 1 screening', 'remaining_life': 'Remaining life',
                             'fatigue_growth': 'Fatigue crack growth', 'lbb': 'Leak-before-break', 'toughness': 'Fracture toughness',
                             'residual_stress': 'Weld residual stress', 'stress_input': 'Stress at the crack location'}},
}
DIMENSIONS = ('component', 'crack', 'orientation', 'extent', 'surface', 'loading')
LABELS = {'match': 'Matches confirmed facts', 'needs': 'Needs information', 'tool': 'Tool only', 'unsupported': 'Unsupported combination',
          'differs': 'Differs from confirmed facts'}
# 0.99.30 (Codex review R-45): the stress input of each published example's solution (all are finite longitudinal surface cracks in a cylinder).
EXAMPLE_LOADING = {'KCSCLE1': 'pressure', 'KCSCLE2': 'polynomial'}

# Curated synonyms: ordinary words → the facet value they suggest. A suggestion is shown for the user to confirm; it is never applied.
SUGGEST = [
    (('pipe', 'piping', 'pipeline', 'cylinder', 'cylindrical', 'shell', 'drum', 'tube', 'column', 'barrel'), 'component', 'cylinder'),
    (('sphere', 'spherical', 'ball'), 'component', 'sphere'),
    (('plate', 'flat', 'tank course'), 'component', 'plate'),
    (('nozzle', 'branch', 'manway'), 'component', 'nozzle'),
    (('bolt', 'stud', 'thread', 'threaded'), 'component', 'bolt'),
    (('bar', 'rod', 'shaft'), 'component', 'bar'),
    (('ring stiffened', 'stiffener', 'stiffening ring', 'ring'), 'component', 'ring_stiffened_cylinder'),
    (('fillet', 'attachment', 'clip', 'lug', 'support', 'tee joint', 'tee'), 'component', 'fillet_tee_joint'),
    (('elbow', 'bend'), 'component', 'elbow'),
    (('hole', 'bore'), 'component', 'plate_with_hole'),
    (('through wall', 'through-wall', 'throughwall', 'leak', 'leaking', 'weeping'), 'crack', 'through_wall'),
    (('embedded', 'subsurface', 'sub-surface', 'buried', 'internal flaw', 'lack of fusion', 'slag', 'porosity'), 'crack', 'embedded'),
    (('surface crack', 'surface-breaking', 'surface breaking', 'toe crack'), 'crack', 'surface'),
    (('corner',), 'crack', 'corner'),
    (('longitudinal', 'axial', 'long seam'), 'orientation', 'longitudinal'),
    (('circumferential', 'circ', 'girth'), 'orientation', 'circumferential'),
    (('360', 'full circumference', 'infinite', 'full length', 'continuous'), 'extent', 'full'),
    (('inside', 'internal surface', 'id', 'inner'), 'surface', 'inside'),
    (('outside', 'external', 'od', 'outer'), 'surface', 'outside'),
    (('pressure', 'pressurized', 'pressurised'), 'loading', 'pressure'),
    (('membrane', 'bending'), 'loading', 'membrane_bending'),
    (('polynomial', 'stress distribution', 'through-wall stress', 'stress profile', 'fe stress', 'finite element'), 'loading', 'polynomial'),
    (('force', 'moment'), 'loading', 'force_moment'),
    (('seam',), 'joint', 'longitudinal_seam'),
    (('girth weld',), 'joint', 'circumferential_girth'),
    (('repair',), 'joint', 'repair'),
    (('remaining life', 'life', 'how long', 'retirement', 'inspection interval'), 'objective', 'remaining_life'),
    (('fatigue', 'cyclic', 'cycles', 'growth', 'paris'), 'objective', 'fatigue_growth'),
    (('leak before break', 'leak-before-break', 'lbb', 'crack opening'), 'objective', 'lbb'),
    (('toughness', 'charpy', 'cvn', 'kic', 'kmat', 'master curve', 't0', 'ctod'), 'objective', 'toughness'),
    (('residual', 'pwht', 'post weld heat', 'weld stress'), 'objective', 'residual_stress'),
    (('screening', 'level 1', 'quick check'), 'objective', 'screening'),
]
# Words with no facet of their own that still find entries (search text only).
GENERIC = {'crack', 'cracks', 'cracked', 'flaw', 'flaws', 'defect', 'defects', 'indication', 'weld', 'welded', 'assessment', 'stress'}
WORDS = {'kr': 'fad failure assessment', 'lr': 'fad failure assessment reference stress', 'sif': 'stress intensity', 'k': 'stress intensity',
         'fad': 'failure assessment diagram', 'vessel': 'cylinder sphere', 'head': 'sphere', 'weld': 'weld residual fillet',
         'flaw': 'crack', 'defect': 'crack'}
STOP = {'a', 'an', 'the', 'in', 'on', 'of', 'at', 'to', 'for', 'and', 'or', 'with', 'i', 'need', 'my', 'is', 'it', 'near', 'next', 'by', 'from',
        'we', 'have', 'there', 'this', 'that', 'some', 'what', 'which', 'how', 'do', 'find', 'me', 'please'}


def _source(sid):
    """An inventory entry by its full id (clause:9.5.1, solution:KCSCLE1, table:9B.22), with its coverage and qualification status."""
    e = {x['id']: x for x in _inventory()['entries']}.get(sid)
    if e is None:
        raise KeyError(f'Finder source {sid} is not in the coverage inventory.')
    return {'id': sid, 'source_id': e['source_id'], 'title': e['title'], 'pdf_pages': e['pdf_pages'],
            'implementation_status': e['implementation_status'], 'qualification_status': e['qualification_status']}


def _clause_ids(text):
    """Clause and table references in a text, as inventory ids ('Table 9B.22' → table:9B.22, '9B.12.1' → clause:9B.12.1)."""
    out = []
    for table, ref in re.findall(r'(Table\s+)?\b(9[A-F]?\.\d+(?:\.\d+)*)\b', text or ''):
        out.append(f"{'table' if table else 'clause'}:{ref}")
    return out


def _route_entries():
    """Every guide candidate over the declaration space, with the fact values for which the guide offers it."""
    seen = {}
    values = {k: list(FACETS[k]['values']) for k in DIMENSIONS}
    for comp, crack, orient, extent, surface, loading in product(*(values[k] for k in DIMENSIONS)):
        extras = [{}]
        if comp == 'nozzle':
            extras = [{'nozzle_position': p, 'shell': s} for p in ('G', 'A', 'B', 'C_E', 'D_F') for s in ('cylinder', 'sphere', 'plate')]
        elif comp == 'fillet_tee_joint':
            extras = [{'attachment': a} for a in ('flat_plate', 'longitudinal_cylinder', 'circumferential_cylinder', 'sphere')]
        for extra in extras:
            d = {'component': comp, 'crack': crack, 'orientation': orient, 'extent': extent, 'surface': surface, 'loading': loading, 'joint': 'none',
                 'attachment': None, 'shell': None, 'nozzle_position': 'G', **extra}
            for c in guide(d)['candidates']:
                key = (c['id'], c['title'])
                e = seen.setdefault(key, {'candidate': c, 'facts': {k: set() for k in DIMENSIONS}, 'declaration': None, 'statuses': set(),
                                          'extra': extra})
                e['statuses'].add(c['status'])
                if c['status'] == 'available':
                    e.setdefault('objectives', []).append(set(c.get('objectives') or ['assessment']))
                if c['status'] in ('available', 'tool_only', 'not_implemented'):
                    for k in DIMENSIONS:
                        e['facts'][k].add(d[k])
                        e.setdefault('routes', {}).setdefault(k, {}).setdefault(d[k], set()).add(repr(sorted((c.get('route') or {}).items())))
                    # the text of a declaration the guide offers it for; an available one is preferred (0.99.42: a route can be not
                    # implemented for some declarations, e.g. a full-extent tee, and available for others)
                    if e['declaration'] is None or (c['status'] == 'available' and e['candidate']['status'] != 'available'):
                        e['declaration'], e['candidate'] = d, c
    out = []
    for (cid, title), e in seen.items():
        if e['declaration'] is None:
            continue
        c = e['candidate']
        status = 'available' if 'available' in e['statuses'] else 'tool_only' if 'tool_only' in e['statuses'] else 'not_implemented'
        facts = {k: sorted(v) for k, v in e['facts'].items()}
        # A fact is relevant when the guide offers the route for only some of its values, or when the route it opens changes with it
        # (the surface of a sphere or cylinder surface crack): either way it must be confirmed, never left to a default.
        varies = {k for k, by in e.get('routes', {}).items() if len({frozenset(v) for v in by.values()}) > 1}
        relevant = [k for k in DIMENSIONS if len(facts[k]) < len(FACETS[k]['values']) or k in varies]
        codes = sorted({s['code'] for s in c['solutions']} | {s['reference_stress']['code'] for s in c['solutions'] if s.get('reference_stress')})
        sources = ([f'solution:{x}' for x in codes if _has(f'solution:{x}')] + [x for x in _clause_ids(c['note'] + ' ' + title) if _has(x)]
                   + [f"clause:{s['clause']}" for s in c['solutions'] if s.get('clause') and _has(f"clause:{s['clause']}")])
        crack = facts['crack']
        # 0.99.38 (UI-025, EDR-H78): the objectives the guide states for the route, never inferred from the crack form
        objective = sorted(set().union(*e['objectives'])) if e.get('objectives') else ['assessment']
        slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
        ex = e['extra']
        extra_facts = {k: v for k, v in ex.items() if k in ('nozzle_position', 'attachment', 'shell')}
        out.append({
            'id': f'route:{cid}:{slug}', 'kind': 'route', 'title': title, 'route': cid, 'status': status,
            'summary': c['note'] or ('Solutions: ' + ', '.join(f"{s['code']} ({s['clause'] or '—'})" for s in c['solutions'])),
            'solutions': [{'code': s['code'], 'title': s['title'], 'clause': s['clause']} for s in c['solutions']],
            'facts': facts, 'relevant': relevant, 'objective': objective, 'sources': sources, 'declaration_base': e['declaration'],
            'listed_at': extra_facts if comp_listed(cid) else {},
            'required': [f"Stress input: {', '.join(FACETS['loading']['values'][x].lower() for x in facts['loading'])}."] if status == 'available' else [],
            'exclusions': [], 'synonyms': [], 'destination': {'action': 'start' if status == 'available' else 'none'}})
    return out


def comp_listed(cid):
    """Routes listed for a 9B.8.3 nozzle position or a 9B.12.2 tee junction carry that location."""
    return cid.startswith(('nozzle_', 'tee_')) and cid != 'nozzle_corner'


def _has(sid):
    return sid in {x['id'] for x in _inventory()['entries']}


# Calculator tools and assessment workflows: the tab that runs them, whether they work on the open assessment, and their sources.
TOOLS = [
    ('level1', 'Level 1 screening', 'screening', False, ['clause:9.4.2'], 'Screening curves for a surface or through-wall crack at a weld or in base metal (Figures 9.13–9.19).',
     ['Component thickness, flaw size, the screening curve for the location, and the minimum temperature.'], 'screening level 1 curves'),
    ('remaining', 'Remaining life · 9.5.1', 'remaining_life', True, ['clause:9.5.1', 'clause:9.5.1.2'],
     'The 9.5.1.2 remaining-life procedure on the open assessment: the growth mechanism, the limiting flaw size and the remaining time or cycles.',
     ['An open assessment of a surface, embedded or corner crack.', 'The growth mechanism and its rate data with their source.'], 'remaining life subcritical growth'),
    ('growth', 'Fatigue crack growth · 9F.5.2', 'fatigue_growth', True, ['clause:9F.5', 'clause:9.5.1.1'],
     'Grows the open assessment crack under cyclic primary loading with a 9F.5 growth law, at constant amplitude or as a repeated load block (with rainflow counting).',
     ['An open assessment of a surface, embedded or corner crack.', 'Growth law constants with their environment basis, and the load cycles.'], 'fatigue paris rainflow cycles'),
    ('laws', 'Crack growth laws · 9F.5', 'fatigue_growth', False, ['clause:9F.5'], 'Evaluates the printed 9F.5 cyclic and sustained-load growth laws at given ΔK or K values.',
     ['The law, its constants and their source.'], 'paris walker nasgro collipriest growth rate'),
    ('lbb', 'Leak-before-break · 9.5.2', 'lbb', False, ['clause:9.5.2'], 'The 9.5.2 leak-before-break steps for a through-wall crack in a cylinder or sphere: critical length, crack opening area and leak rate inputs.',
     ['Geometry, loading, material properties and the leak detection capability with their sources.'], 'leak before break opening area'),
    ('coa', 'Crack opening area · 9E', 'lbb', False, ['clause:9E.1'], 'Crack opening area of a through-wall crack in a cylinder or sphere (Tables 9E.1–9E.6) with the plasticity correction.',
     ['Geometry, crack length, loading and elastic modulus.'], 'crack opening area coa'),
    ('charpy', 'Charpy & toughness · 9F.2/9F.3', 'toughness', False, ['clause:9F.2', 'clause:9F.3'],
     'Charpy transition fits, the 9F.2 correlations and the 9F.3 lower-bound toughness curves; the result is an estimate with its basis, not a material property.',
     ['Charpy data or the material specification, the temperature, and the source of each value.'], 'charpy cvn impact energy toughness kic'),
    ('estimation', 'Toughness estimation · 9F.4', 'toughness', False, ['clause:9F.4'], 'The 9F.4 Master Curve and toughness estimation procedures (T0 options).',
     ['Test data or a reference temperature with its source.'], 'master curve t0 kjc'),
    ('stressanalysis', 'Stress analysis · 9B.2/9C.2', 'stress_input', False, ['clause:9B.2', 'clause:9C.2'],
     'Fits a through-wall stress distribution and classifies it into membrane and bending parts for the solutions and the reference stress.',
     ['Stresses from a stress analysis of the uncracked component, with their source.'], 'stress linearization polynomial fit membrane bending'),
    ('weightfn', 'Arbitrary stress · 9B.14', 'stress_input', False, ['clause:9B.14'], 'The 9B.14 weight function for a surface crack under an arbitrary through-wall stress distribution.',
     ['Stress points σ(x) through the wall from a stress analysis of the uncracked component.'], 'weight function arbitrary stress'),
    ('infinite', 'Infinite crack · KCSCLL1', 'assessment', False, ['solution:KCSCLL1'], 'Calculator for an infinite-length longitudinal surface crack in a cylinder.', [], 'infinite length'),
    ('longitudinal', 'Longitudinal crack · KCSCLE', 'assessment', False, ['solution:KCSCLE1', 'solution:KCSCLE2'], 'Calculator for a semi-elliptical longitudinal surface crack in a cylinder.', [], 'longitudinal semi elliptical'),
    ('throughwall', 'Through-wall cracks', 'assessment', False, ['solution:KCTCL', 'solution:KCTCC1'], 'Calculator for longitudinal and circumferential through-wall cracks in a cylinder.', [], 'through wall'),
    ('circumferential', 'Circumferential crack', 'assessment', False, ['solution:KCSCCE1', 'solution:KCSCCL1'], 'Calculator for circumferential surface cracks in a cylinder.', [], 'circumferential'),
    ('ring', 'Ring-stiffened crack', 'assessment', False, ['solution:KRCSCCL1'], 'Calculator for a 360° crack at a stiffening ring weld.', [], 'ring stiffener'),
    ('plate', 'Plate crack', 'assessment', False, ['solution:KPSCE1'], 'Calculator for plate surface and through-wall cracks.', [], 'plate'),
    ('hole', 'Plate with hole', 'assessment', False, ['solution:KPHTC1', 'solution:KPHSC1'], 'Calculator for cracks at a hole in a plate.', [], 'hole bore'),
    ('embedded', 'Embedded crack', 'assessment', False, ['solution:KPECE1'], 'Calculator for embedded cracks in plates, cylinders and spheres.', [], 'embedded subsurface'),
    ('sphere', 'Sphere crack', 'assessment', False, ['solution:KSSCCE1'], 'Calculator for sphere surface and through-wall cracks.', [], 'sphere'),
    ('nozzle', 'Nozzle crack', 'assessment', False, ['solution:KNCC1'], 'Calculator for a nozzle corner crack.', [], 'nozzle corner'),
    ('bar', 'Bar / bolt crack', 'assessment', False, ['solution:KBSCS', 'solution:KBSC'], 'Calculator for round bar and bolt cracks.', [], 'bar bolt'),
    ('fillet', 'Fillet weld crack', 'assessment', False, ['solution:KFWSCE1'], 'Calculator for a toe crack at a fillet-welded tee joint.', [], 'fillet weld toe'),
]
# Facts each calculator tool covers, so a filter narrows the tools as it narrows the routes.
TOOL_FACTS = {
    'infinite': {'component': ['cylinder'], 'crack': ['surface'], 'orientation': ['longitudinal'], 'extent': ['full']},
    'longitudinal': {'component': ['cylinder'], 'crack': ['surface'], 'orientation': ['longitudinal'], 'extent': ['finite']},
    'throughwall': {'component': ['cylinder'], 'crack': ['through_wall']},
    'circumferential': {'component': ['cylinder'], 'crack': ['surface'], 'orientation': ['circumferential']},
    'ring': {'component': ['ring_stiffened_cylinder'], 'crack': ['surface']},
    'plate': {'component': ['plate'], 'crack': ['surface', 'through_wall']},
    'hole': {'component': ['plate_with_hole'], 'crack': ['surface', 'through_wall']},
    'embedded': {'component': ['plate', 'cylinder', 'sphere'], 'crack': ['embedded']},
    'sphere': {'component': ['sphere'], 'crack': ['surface', 'through_wall']},
    'nozzle': {'component': ['nozzle'], 'crack': ['corner']},
    'bar': {'component': ['bar', 'bolt'], 'crack': ['surface']},
    'fillet': {'component': ['fillet_tee_joint'], 'crack': ['surface']},
    'remaining': {'crack': ['surface', 'embedded', 'corner']},
    'growth': {'crack': ['surface', 'embedded', 'corner']},
    'lbb': {'component': ['cylinder', 'sphere'], 'crack': ['through_wall', 'surface']},
    'coa': {'component': ['cylinder', 'sphere'], 'crack': ['through_wall']},
    'level1': {'component': ['cylinder', 'sphere', 'plate'], 'crack': ['surface', 'through_wall']},
}


def _tool_entries():
    out = []
    for tab, title, objective, needs, sources, summary, required, words in TOOLS:
        facts = {k: list(v) for k, v in TOOL_FACTS.get(tab, {}).items()}
        out.append({'id': f'tool:{tab}', 'kind': 'tool', 'title': title, 'status': 'tool_only', 'summary': summary, 'facts': facts, 'relevant': [],
                    'objective': [objective], 'sources': sources, 'required': required, 'exclusions': [], 'synonyms': words.split(),
                    'destination': {'action': 'tool', 'tab': tab, 'needs_assessment': needs}})
    return out


# Combinations the product does not support, with the supported alternatives (explained, never redirected silently).
RESTRICTIONS = [
    ('through-wall-growth', 'Remaining life or fatigue growth of a through-wall crack',
     'The remaining-life and fatigue-growth workflows grow a surface, embedded or corner crack; a through-wall crack is the 9.5.2 leak-before-break case. '
     'No remaining-life result is offered for a through-wall crack.',
     {'crack': ['through_wall']}, ['remaining_life', 'fatigue_growth'], ['clause:9.5.1', 'clause:9.5.2'], ['tool:lbb', 'tool:coa'],
     'through wall remaining life growth'),
    ('embedded-repair-residual', 'Annex 9D residual stress for an embedded flaw at a repair weld',
     'The 9D.12 repair-weld profile is a surface-crack representation; an embedded crack needs a full-thickness butt-weld profile or a sourced uniform value.',
     {'crack': ['embedded']}, ['residual_stress'], ['clause:9D.12'], [], 'repair weld embedded residual'),
    ('bar-residual', 'Annex 9D residual stress for a bar or bolt',
     'Annex 9D gives no residual stress distribution for bars and bolts; enter a sourced uniform value.',
     {'component': ['bar', 'bolt']}, ['residual_stress'], ['clause:9D.1'], [], 'bar bolt residual'),
]
# Damage outside Part 9: explained, never forced into a crack route.
SCOPE = [
    ('general-metal-loss', 'General or local metal loss (corrosion, erosion, thinning)', 'API 579-1 Parts 4 and 5', 'corrosion erosion thinning metal loss wall loss general local lta'),
    ('pitting', 'Pitting corrosion', 'API 579-1 Part 6', 'pitting pits pit'),
    ('hydrogen', 'Hydrogen blisters, HIC and SOHIC damage', 'API 579-1 Part 7', 'blister blisters blistering hic sohic hydrogen'),
    ('distortion', 'Weld misalignment and shell distortion (out-of-roundness, bulges)', 'API 579-1 Part 8', 'misalignment distortion out of roundness bulge peaking'),
    ('creep', 'Components operating in the creep range', 'API 579-1 Part 10', 'creep high temperature'),
    ('fire', 'Fire damage', 'API 579-1 Part 11', 'fire heat damage'),
    ('dents', 'Dents, gouges and dent–gouge combinations', 'API 579-1 Part 12', 'dent dents gouge gouges'),
    ('laminations', 'Laminations', 'API 579-1 Part 13', 'lamination laminations'),
]


def _other_entries():
    out = []
    for key, title, summary, facts, objective, sources, alternatives, words in RESTRICTIONS:
        out.append({'id': f'restriction:{key}', 'kind': 'restriction', 'title': title, 'status': 'unsupported', 'summary': summary, 'facts': facts, 'relevant': [],
                    'objective': objective, 'sources': sources, 'required': [], 'exclusions': [summary], 'synonyms': words.split(), 'alternatives': alternatives,
                    'destination': {'action': 'none'}})
    for key, title, part, words in SCOPE:
        out.append({'id': f'scope:{key}', 'kind': 'scope', 'title': title, 'status': 'out_of_scope',
                    'summary': f'Not a crack-like flaw: assessed under {part}, which this product does not implement. A crack found with it is assessed here under Part 9.',
                    'facts': {}, 'relevant': [], 'objective': [], 'sources': [], 'required': [], 'exclusions': [], 'synonyms': words.split(), 'destination': {'action': 'none'}})
    seen = set()
    for comp, crack, orient, joint in product(['cylinder', 'sphere', 'plate', 'nozzle', 'fillet_tee_joint'], ['surface', 'through_wall', 'embedded', 'corner'],
                                             ['longitudinal', 'circumferential'], [j for j in FACETS['joint']['values'] if j != 'none']):
        r = residual_clause({'component': comp, 'crack': crack, 'orientation': orient, 'joint': joint})
        if not r.get('clause') or r['text'] in seen:
            continue
        seen.add(r['text'])
        clause = r['clause'].split(' ')[0]
        same = [c2 for c2, cr, o, j in product(['cylinder', 'sphere', 'plate', 'nozzle', 'fillet_tee_joint'], ['surface', 'through_wall', 'embedded', 'corner'],
                                              ['longitudinal', 'circumferential'], [joint])
                if residual_clause({'component': c2, 'crack': cr, 'orientation': o, 'joint': j}).get('text') == r['text']]
        facts = {'joint': [joint], 'component': sorted(set(same))}
        if comp in ('cylinder',) and joint in ('longitudinal_seam', 'circumferential_girth'):
            facts['orientation'] = [orient]
        out.append({'id': f"residual:{r['clause'].replace(' ', '')}:{joint}" + (f':{orient}' if 'orientation' in facts else ''), 'kind': 'residual',
                    'title': f"Weld residual stress · {r['text'].split(':')[0].split(' (')[0]}", 'status': 'available', 'summary': r['text'],
                    'facts': facts, 'relevant': [], 'objective': ['residual_stress'], 'sources': [x for x in [f'clause:{clause}'] if _has(x)],
                    'required': ['An open assessment: the profile is chosen in Material & stress (residual stress, Annex 9D) with the weld details.'],
                    'exclusions': [], 'synonyms': ['residual', 'weld', 'annex', '9d'], 'destination': {'action': 'start'}})
    for e in EXAMPLES.values():
        out.append({'id': f"example:{e['id']}", 'kind': 'example', 'title': f"{e['name']} · {e['project']}", 'status': 'example',
                    'summary': f"Published example: {e['component']}, {e['flaw'].lower()}, {e['method']}. Reproduces the source; opens with the source values.",
                    'facts': {'component': ['cylinder'], 'crack': ['surface'], 'orientation': ['longitudinal'], 'extent': ['finite'],
                              'surface': [e.get('surface', 'inside')], 'loading': [EXAMPLE_LOADING[e['method']]]},
                    'relevant': [], 'objective': ['assessment'], 'sources': [f"solution:{e['method']}"], 'required': [], 'exclusions': [],
                    'synonyms': [e['project'].lower(), e['name'].lower()], 'destination': {'action': 'example', 'example_id': e['id']}})
    for s in samples():
        d = s['declaration']
        out.append({'id': f"sample:{s['id']}", 'kind': 'sample', 'title': s['name'], 'status': 'sample', 'summary': s.get('summary') or s['route_title'],
                    'facts': {k: [d[k]] for k in ('component', 'crack', 'orientation') if d.get(k)}, 'relevant': [], 'objective': ['assessment'],
                    'sources': [], 'required': [], 'exclusions': [], 'synonyms': [(s.get('code') or '').lower(), s['project'].lower()],
                    'destination': {'action': 'sample', 'sample_id': s['id']}, 'project': s['project'], '_declaration': d, '_route': s['route']})
    return out


def _worked_facts(entries):
    """0.99.30 (Codex review R-45): a worked sample states every fact of its fixed declaration that matters to its route (the route entry's
    relevant facts), so a confirmed fact it contradicts (an outside crack against an inside sample) is detected, never called a match."""
    routes = [e for e in entries if e['kind'] == 'route']
    for e in entries:
        if e['kind'] != 'sample':
            continue
        d, rid = e.pop('_declaration'), e.pop('_route')
        r = next((x for x in routes if x['route'] == rid and all(d[k] in x['facts'][k] for k in DIMENSIONS)), None)
        if r is None:
            raise ValueError(f"Worked sample {e['id']} has no route entry for its declaration.")
        e['facts'] = {k: [d[k]] for k in DIMENSIONS if k in ('component', 'crack', 'orientation') or k in r['relevant']}


@lru_cache(maxsize=1)
def catalog():
    """The versioned catalog: every entry with resolved sources (titles and statuses from the coverage inventory)."""
    entries = _route_entries() + _tool_entries() + _other_entries()
    _worked_facts(entries)
    ids = [e['id'] for e in entries]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise ValueError(f'Duplicate finder entries: {sorted(dup)}')
    for e in entries:
        e['sources'] = [_source(s) for s in dict.fromkeys(e['sources'])]
        e['text'] = _norm(' '.join([e.get('route') or '', e['title'], e['summary'], ' '.join(e['synonyms']),
                                    ' '.join(s['source_id'] + ' ' + s['title'] for s in e['sources']),
                                    ' '.join(x['code'] for x in e.get('solutions', []))]))
    return {'version': FINDER_VERSION, 'guide_version': GUIDE_VERSION, 'inventory_version': _inventory()['version'], 'entries': entries}


def public_catalog():
    """The catalog as served: facets, labels and the entries without search internals."""
    c = catalog()
    return {'version': c['version'], 'guide_version': c['guide_version'], 'inventory_version': c['inventory_version'],
            'facets': {k: {'label': v['label'], 'question': v['question'], 'values': v['values']} for k, v in FACETS.items()},
            'labels': LABELS, 'private_templates': 'deferred',
            'entries': [_public(e) for e in c['entries']]}


def _public(e):
    return {k: v for k, v in e.items() if k not in ('text', 'declaration_base', 'synonyms')}


def _norm(text):
    return re.sub(r'[^a-z0-9.° ]+', ' ', (text or '').lower().replace('–', '-').replace('-', ' ')).strip()


def _edit1(a, b):
    """True for an edit distance (insert, delete, replace, swap) of at most one."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(s == t[:i] + t[i + 1:] for i in range(len(t)))


@lru_cache(maxsize=1)
def _vocabulary():
    words = set()
    for e in catalog()['entries']:
        words.update(e['text'].split())
    for phrases, _, _ in SUGGEST:
        for p in phrases:
            words.update(_norm(p).split())
    return frozenset(w for w in words if len(w) >= 4)


def _correct(token):
    """A typing error in a longer word corrected to a catalog word (one edit); exact words are kept."""
    if len(token) < 5 or token in _vocabulary():
        return token
    for w in sorted(_vocabulary()):
        if abs(len(w) - len(token)) <= 1 and _edit1(token, w):
            return w
    return token


def suggestions(query):
    """Facet values the words suggest, each with the words that suggest it. Shown for confirmation, never applied."""
    text = ' ' + ' '.join(_correct(t) for t in _norm(query).split()) + ' '
    found = {}
    for phrases, facet, value in SUGGEST:
        for p in phrases:
            if f' {_norm(p)} ' in text:
                found.setdefault((facet, value), []).append(p)
                break
    out = [{'facet': f, 'value': v, 'label': FACETS[f]['values'][v], 'words': w} for (f, v), w in found.items()]
    # A word that suggests two values of one facet is a conflict for the user to resolve, never a ranking tie-break.
    by = {}
    for s in out:
        by.setdefault(s['facet'], []).append(s['value'])
    conflicts = [{'facet': f, 'values': v, 'question': FACETS[f]['question']} for f, v in by.items() if len(v) > 1]
    return out, conflicts


def _exact(query):
    """An exact identifier: a solution code, a clause or table, an entry id, a route id, a tool tab or a sample id."""
    q = re.sub(r'^(table|clause|eq\.?|equation|solution|figure)\s+', '', query.strip(), flags=re.I)
    if not q or ' ' in q:
        return None
    up, low = q.upper(), q.lower()
    hits = []
    for e in catalog()['entries']:
        # 0.99.38 (UI-026, EDR-H78): a tool tab is an exact identifier only with the explicit 'tool:' prefix, so an ordinary word such as
        # 'ring' never hides the route results; codes, clauses, entry, route, sample and example ids keep exact matching.
        tab = (e['destination'].get('tab') or '').lower()
        ids = {e['id'].lower(), (e.get('route') or '').lower(), (f'tool:{tab}' if tab else ''),
               (e['destination'].get('sample_id') or '').lower(), (e['destination'].get('example_id') or '').lower()} - {''}
        codes = {s['source_id'].upper() for s in e['sources']} | {x['code'].upper() for x in e.get('solutions', [])}
        if low in ids or up in codes:
            hits.append(e['id'])
    return hits or None


def _fact_check(e, facts):
    """Conflicts (a confirmed fact outside the entry's values) and missing facts (relevant to the entry, not confirmed)."""
    conflicts = [k for k, v in facts.items() if k in e['facts'] and e['facts'][k] and v not in e['facts'][k]]
    if 'objective' in facts and e['objective'] and facts['objective'] not in e['objective']:
        conflicts.append('objective')
    missing = [k for k in e['relevant'] if k not in facts]
    return conflicts, missing


def _route_declaration(e, facts):
    """The declaration a route opens the start dialog with: the confirmed facts over the route's own values. The facts the user has not
    confirmed are listed for confirmation in the dialog; the guide must still offer the route for the merged declaration."""
    d = dict(e['declaration_base'])
    d.update({k: v for k, v in facts.items() if k in DIMENSIONS or k == 'joint'})
    g = guide(d)
    c = next((c for c in g['candidates'] if c['id'] == e['route'] and c['title'] == e['title']), None)
    return d, c


def search(query='', facts=None, limit=12):
    """Ranked catalog entries for the words and the confirmed facts, each with its label, missing facts and destination."""
    facts = {k: v for k, v in (facts or {}).items() if v}
    for k, v in facts.items():
        if k not in FACETS or v not in FACETS[k]['values']:
            raise ValueError(f'Unknown {k} value {v!r}.')
    tokens = [_correct(t) for t in _norm(query).split() if t not in STOP]
    expanded = []
    for t in tokens:
        expanded.append(t)
        expanded.extend(WORDS.get(t, '').split())
    exact = _exact(query)
    suggested, word_conflicts = suggestions(query)
    # 0.99.48 (Codex finder review): words that are all generic ('crack', 'flaw') name no facet and find no entry by themselves, so they
    # are read as no words: the confirmed facts filter the catalog, and with none the assessment routes are listed with the question that
    # narrows them, never 'nothing matches'.
    broad = exact is None and bool(tokens) and all(t in GENERIC for t in expanded)
    rows = []
    for e in catalog()['entries']:
        conflicts, missing = _fact_check(e, facts)
        contrast = bool(conflicts) and exact is not None and e['id'] in exact and e['kind'] in ('sample', 'example')
        if conflicts and not contrast:
            continue
        if exact is not None:
            if e['id'] not in exact:
                continue
            score = 100.0
        elif broad and not facts:
            if e['kind'] != 'route':
                continue
            score = 1.0
        elif tokens and not broad:
            words = e['text'].split()
            title = _norm(e['title']).split()
            hit = [t for t in expanded if t not in GENERIC and (t in words or any(w.startswith(t) for w in words if len(t) >= 3))]
            if not hit:
                continue
            core = sum(1 for t in tokens if t in hit or any(x in hit for x in WORDS.get(t, '').split()))
            score = core * 4 + len(hit) + sum(2 for t in tokens if t in title)
            score += sum(3 for s in suggested if s['value'] in e['facts'].get(s['facet'], [])
                         or (s['facet'] == 'objective' and s['value'] in e['objective']))
            score -= 3 if e['kind'] in ('sample', 'example') else 0     # worked cases follow the routes and tools they illustrate
        else:
            # facts alone: an entry is listed when it positively matches a confirmed fact, not merely because it has none
            if not any(v in e['facts'].get(k, []) or (k == 'objective' and v in e['objective']) for k, v in facts.items()):
                continue
            score = 1.0
        rows.append((e, score, missing, conflicts))
    # Among equal scores: startable routes and restrictions, tools, tool-only routes, residual stress, worked cases, unsupported, scope.
    group = {('route', 'available'): 0, ('restriction', 'unsupported'): 0, ('tool', 'tool_only'): 1, ('route', 'tool_only'): 2, ('residual', 'available'): 3,
             ('sample', 'sample'): 4, ('example', 'example'): 5, ('route', 'not_implemented'): 6, ('scope', 'out_of_scope'): 7}
    index = {e['id']: i for i, e in enumerate(catalog()['entries'])}
    # 0.99.29 (evaluation case C02): worked cases (samples, published examples) follow every route, tool, restriction and scope entry the
    # words found, whatever their scores, so a worked case never hides the route it illustrates; an exact identifier is unaffected.
    worked = lambda e: exact is None and tokens and e['kind'] in ('sample', 'example')
    rows.sort(key=lambda r: (bool(worked(r[0])), bool(r[3]), -r[1], group[(r[0]['kind'], r[0]['status'])], index[r[0]['id']]))
    results = []
    for e, score, missing, conflicts in rows[:limit]:
        results.append(_result(e, facts, missing, score, conflicts))
    return {'version': FINDER_VERSION, 'guide_version': GUIDE_VERSION, 'query': query, 'facts': facts, 'exact': bool(exact),
            'suggestions': [s for s in suggested if facts.get(s['facet']) != s['value']], 'conflicts': word_conflicts
            + [{'facet': s['facet'], 'values': [facts[s['facet']], s['value']], 'question': FACETS[s['facet']]['question']}
               for s in suggested if s['facet'] in facts and facts[s['facet']] != s['value']],
            'questions': _questions(rows, facts) or _questions(_consistent_routes(facts), facts), 'total': len(rows), 'results': results,
            'broad': (f"“{query.strip()}” describes every Part 9 assessment, so it does not narrow the list. "
                      + ('The results follow your confirmed facts.' if facts else 'Answer the question or add the component, crack form or '
                         'orientation to narrow it.')) if broad else '',
            'note': 'A match is not an applicability check, a calculation or an engineering acceptance; the start dialog, inputs, applicability, '
                    'calculation and review steps still apply.'}


def _result(e, facts, missing, score, conflicts=()):
    r = _public(e)
    r['score'] = round(score, 2)
    r['missing'] = [{'facet': k, 'question': FACETS[k]['question']} for k in missing]
    if e['kind'] == 'route':
        if e['status'] == 'not_implemented':
            r['label'] = 'unsupported'
        elif e['status'] == 'tool_only':
            r['label'] = 'tool'
        else:
            d, c = _route_declaration(e, facts)
            if c is None or c['status'] != 'available':
                r['label'] = 'unsupported'
                r['summary'] = (c or {}).get('note') or 'The solution guide does not offer this route for the confirmed facts.'
                r['destination'] = {'action': 'none'}
            else:
                r['label'] = 'needs' if missing else 'match'
                # The weld at the flaw decides the residual stress guidance, not the route; unconfirmed, it is confirmed in the dialog too.
                r['destination'] = {'action': 'start', 'declaration': d, 'route': e['route'], 'confirm': missing + ([] if 'joint' in facts else ['joint'])}
    elif e['kind'] == 'tool':
        r['label'] = 'tool'
    elif e['kind'] in ('restriction', 'scope'):
        r['label'] = 'unsupported'
    elif e['kind'] == 'residual':
        r['label'] = 'needs' if any(k not in facts for k in e['facts']) else 'match'
        r['missing'] = [{'facet': k, 'question': FACETS[k]['question']} for k in e['facts'] if k not in facts]
        r['destination'] = {'action': 'start', 'declaration': None, 'route': None, 'confirm': []}
    elif conflicts:
        # R-45: a worked case asked for by its identifier that contradicts confirmed facts opens unchanged, labelled with the differences
        r['label'] = 'differs'
        r['differences'] = [{'facet': k, 'confirmed': facts[k], 'case': e['facts'][k][0], 'text':
                             f"{FACETS[k]['label']}: this case is {FACETS[k]['values'][e['facts'][k][0]].lower()}; you confirmed "
                             f"{FACETS[k]['values'][facts[k]].lower()}."} for k in conflicts if k in e['facts']]
    else:
        # R-45: a worked case matches only when every fact it states (its route's relevant facts) is confirmed, and none contradicts it
        unconfirmed = [k for k in e['facts'] if k not in facts]
        r['label'] = 'needs' if unconfirmed else 'match'
        r['missing'] = [{'facet': k, 'question': FACETS[k]['question']} for k in unconfirmed]
    if e.get('alternatives'):
        by = {x['id']: x for x in catalog()['entries']}
        r['alternatives'] = [{'id': a, 'title': by[a]['title'], 'destination': by[a]['destination']} for a in e['alternatives']]
    r['label_text'] = LABELS[r['label']]
    return r


def _consistent_routes(facts):
    """0.99.29 (evaluation cases I04, I08): when the words found no route, the questions come from every route consistent with the
    confirmed facts, so a confirmed fact still leads to the next question; with no confirmed fact there is nothing to narrow."""
    if not facts:
        return []
    rows = []
    for e in catalog()['entries']:
        if e['kind'] == 'route':
            conflicts, missing = _fact_check(e, facts)
            if not conflicts:
                rows.append((e, 0, missing))
    return rows


def _questions(rows, facts):
    """The facts that would narrow the routes found, most dividing first: one question at a time is asked from this list."""
    counts = {}
    for e, _, missing, *_ in rows:
        if e['kind'] == 'route':
            for k in missing:
                counts[k] = counts.get(k, 0) + 1
    order = ['component', 'crack', 'orientation', 'surface', 'extent', 'loading']
    return [{'facet': k, 'question': FACETS[k]['question'], 'routes': n} for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], order.index(kv[0])))
            if k not in facts]
