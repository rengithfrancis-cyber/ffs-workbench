"""Versioned, conservative screening for the implemented cylinder branches.

This register is not a complete transcription of the governing standard. Its
unresolved source gate cannot be satisfied by a client declaration or review.
"""
import hashlib
import json
import math

from . import EDITION, ENGINE_VERSION, STANDARD
from .characterization import evaluate_request as characterization_record
from .coefficients import resolve_coefficients
from .examples import ROUTES
from .infinite_crack import infinite_spec, solve, validate_infinite_selection
from .through_wall import influence as through_wall_influence
from .through_wall_engine import validate_through_wall_selection
from . import circumferential as circumferential_solution
from .circumferential_engine import spec as circumferential_spec, validate_circumferential_selection
from . import sphere as sphere_solution
from .sphere_engine import spec as sphere_spec, validate_sphere_selection
from . import plate as plate_solution
from .plate_engine import spec as plate_spec, validate_plate_selection
from . import hole as hole_solution
from .hole_engine import spec as hole_spec, validate_hole_selection
from . import weight_function as wf_solution
from .arbitrary_engine import spec as arbitrary_spec, validate_arbitrary_selection
from . import embedded as embedded_solution
from .embedded_engine import spec as embedded_spec, validate_embedded_selection
from . import nozzle as nozzle_solution
from .nozzle_engine import spec as nozzle_spec, validate_nozzle_selection
from . import bar as bar_solution
from .bar_engine import spec as bar_spec, validate_bar_selection
from . import ring as ring_solution
from .ring_engine import spec as ring_spec, validate_ring_selection
from . import fillet as fillet_solution
from .fillet_engine import spec as fillet_spec, validate_fillet_selection
from .properties import resolve_properties
from .units import to_us
from .source_registry import GOVERNING_SOURCE

REGISTER_VERSION = '0.22.0'   # 0.22.0: literal 9.4.3.1 Level 2 eligibility verdict (0.99.34, EDR-H73); 0.21.0: Part 9 scope 9.1/9.2 declarations, Level 3 level and indication (0.99.15)
DECLARATION_FIELDS = [
    {'id': 'assessment_level', 'title': 'Assessment level', 'supported': 'level_2',
     'note': 'Level 3 when the run carries the Level 3 record (9.4.4); Level 2 otherwise; Level 1 by the Level 2 calculation within the 9.2.2(e)(1) limits (9.4.2.3). The Level 1 screening curves are a separate tool.',
     'choices': [('unknown', 'Not established'), ('level_1', 'Level 1 by the Level 2 calculation (9.4.2.3)'), ('level_2', 'Level 2'), ('level_3', 'Level 3'), ('other', 'Other level')]},
    {'id': 'component', 'title': 'Component geometry', 'supported': 'cylinder',
     'choices': [('unknown', 'Not established'), ('cylinder', 'Cylinder'), ('sphere', 'Sphere'), ('plate', 'Flat plate'), ('nozzle', 'Nozzle (inside corner)'), ('bar', 'Round bar'), ('bolt', 'Bolt'), ('ring_stiffened', 'Ring-stiffened cylinder'), ('fillet_tee', 'Fillet-welded tee joint'), ('plate_with_hole', 'Plate with a hole'), ('other', 'Other geometry')]},
    {'id': 'crack_surface', 'title': 'Crack surface', 'supported_by_example': True,
     'choices': [('unknown', 'Not established'), ('inside', 'Inside surface'), ('outside', 'Outside surface'), ('through_wall', 'Through wall'), ('embedded', 'Embedded'), ('corner', 'Inside corner (nozzle)')]},
    {'id': 'orientation', 'title': 'Crack orientation', 'supported': 'longitudinal',
     'choices': [('unknown', 'Not established'), ('longitudinal', 'Longitudinal'), ('circumferential', 'Circumferential'), ('other', 'Other orientation')]},
    {'id': 'crack_shape', 'title': 'Crack shape', 'supported': 'semi_elliptical',
     'note': 'Infinite-length mode requires infinite_length (KCSCLL1/KCSCLL2); through-wall mode requires through_wall (KCTCL); '
             'a 360° circumferential crack requires full_circumference (KCSCCL1/KCSCCL2).',
     'choices': [('unknown', 'Not established'), ('semi_elliptical', 'Semi-elliptical'), ('infinite_length', 'Infinite length (long axial)'),
                 ('full_circumference', '360° (full circumference)'), ('elliptical', 'Elliptical (embedded)'), ('quarter_circular', 'Quarter-circular (corner)'), ('straight_front', 'Straight front (bar)'), ('semi_circular', 'Semi-circular (bar)'), ('through_wall', 'Through-wall'), ('other', 'Other shape')]},
    {'id': 'stress_coordinate', 'title': 'Imported stress coordinate', 'supported_by_example': True,
     'choices': [('unknown', 'Not established'), ('inside_x_over_t', 'Inside origin, x/t'),
                 ('source_report_polynomial', 'Reported polynomial only · physical origin unverified'), ('other', 'Other coordinate')]},
    {'id': 'material_family', 'title': 'Material family for indexed or Master Curve toughness', 'supported': 'ferritic',
     'choices': [('unknown', 'Not established'), ('ferritic', 'Ferritic'), ('other', 'Other material')]},
    {'id': 'weld_condition', 'title': 'Weld condition for Example 9.5 residual method', 'supported': 'as_welded_longitudinal_parallel',
     'choices': [('unknown', 'Not established'), ('as_welded_longitudinal_parallel', 'No PWHT; full-penetration longitudinal seam; parallel flaw'), ('pwht', 'PWHT'), ('other', 'Other weld condition')]},
    {'id': 'design_basis', 'supported': 'part_2_2_2_3', 'title': 'Original design criteria · 9.2.2(a)', 'group': 'part_9_eligibility',
     'choices': [('unknown', 'Not established'), ('part_2_2_2_3', 'Per Part 2, 2.2.3'), ('other', 'Not per Part 2, 2.2.3')]},
    {'id': 'creep_range', 'supported': 'below_creep_range', 'title': 'Creep range · 9.2.2(b)', 'group': 'part_9_eligibility',
     'choices': [('unknown', 'Not established'), ('below_creep_range', 'Below the creep range (Part 4, 4.2.3)'), ('in_creep_range', 'Operating in the creep range')]},
    {'id': 'dynamic_loading', 'supported': 'not_significant', 'title': 'Dynamic loading · 9.2.2(c)', 'group': 'part_9_eligibility',
     'choices': [('unknown', 'Not established'), ('not_significant', 'Not significant'), ('significant', 'Significant (earthquake, impact, water hammer …)')]},
    {'id': 'crack_growth', 'supported': 'no_growth_expected', 'title': 'Crack growth in service · 9.2.2(d)', 'group': 'part_9_eligibility',
     'choices': [('unknown', 'Not established'), ('no_growth_expected', 'No growth expected'), ('growth_expected', 'Growth expected in service')]},
    # 0.99.15 (EDR-H54): Part 9 scope, 9.1.3–9.1.6, 9.2.1, 9.2.3(c), 9.2.4 (PDF 456–458).
    {'id': 'flaw_type', 'supported': 'planar_crack', 'title': 'Flaw type · 9.1.3, 9.1.4, 9.2.4', 'group': 'part_9_scope',
     'choices': [('unknown', 'Not established'), ('planar_crack', 'Planar crack'), ('lack_of_fusion_or_penetration', 'Lack of fusion or penetration in a weld'),
                 ('groove_like_corrosion', 'Sharp groove-like localized corrosion'), ('branched_environmental', 'Branched environmental cracking'),
                 ('volumetric_as_planar', 'Volumetric flaw treated as planar (9.1.4)'), ('groove_notch', 'Notch at the base of a groove-like flaw (Part 12)')]},
    {'id': 'damage_mechanism', 'supported': 'fabrication', 'title': 'Damage mechanism · 9.1.6, Annex 2B', 'group': 'part_9_scope',
     'choices': [('unknown', 'Not established'), ('fabrication', 'Fabrication flaw, no active mechanism'), ('fatigue', 'Fatigue'),
                 ('corrosion_fatigue', 'Corrosion fatigue'), ('stress_corrosion', 'Stress corrosion cracking'), ('hydrogen', 'Hydrogen assisted cracking'),
                 ('creep', 'Creep or creep-fatigue'), ('embrittlement', 'Embrittlement (temper, hydrogen, other)'), ('other', 'Other mechanism')]},
    {'id': 'predominant_crack', 'supported': 'single_flaw', 'title': 'Predominant crack · 9.1.6(c)', 'group': 'part_9_scope',
     'choices': [('unknown', 'Not established'), ('single_flaw', 'Single flaw'), ('identified', 'Predominant crack identified (9.3.6)'),
                 ('not_identifiable', 'No predominant crack can be identified')]},
    {'id': 'design_code', 'supported': 'recognized_code', 'title': 'Pressurized component to a recognized code · 9.2.1', 'group': 'part_9_scope',
     'choices': [('unknown', 'Not established'), ('recognized_code', 'Vessel, piping or tank designed to a recognized code or standard'), ('other', 'Not designed to a recognized code')]},
    {'id': 'high_gradients', 'supported': 'none', 'title': 'High stress, toughness or strength gradients at the flaw · 9.2.3(c)', 'group': 'part_9_scope',
     'choices': [('unknown', 'Not established'), ('none', 'None significant'), ('present', 'Present (e.g. weld/base mismatch)')]},
]
# 9.1.6(b): what the damage mechanism decides; 9.1.1/9.1.2/9.1.5/9.4.1.2: the basis of Part 9, stated with every assessment (0.99.15).
MECHANISM_DECISIONS = ['the material properties used in the assessment', 'an appropriate crack growth rate',
                       'the permissible crack extension before final fracture or the time between inspections',
                       'the mode of final failure (unstable fracture, ligament yielding, leak)',
                       'interactions between mechanisms (corrosion and fatigue, creep and fatigue, hydrogen and temper embrittlement, environmental cracking)']
GROWING_MECHANISMS = ('fatigue', 'corrosion_fatigue', 'stress_corrosion', 'hydrogen', 'creep')
PART9_BASIS = [
    ('9.1.1', 'The assessment procedures of Part 9 are based on the Failure Assessment Diagram (FAD) method; Annex 9A gives the background.'),
    ('9.1.2', 'The stress analysis concepts and methods are those of ASME Section VIII, Division 2, Part 5.'),
    ('9.1.5', 'Brittle fracture of an existing component may be assessed by postulating a reference flaw and solving for the MAT (Part 3) with '
              'the Level 2 or Level 3 procedure; the Annex 9J Level 2 MAT procedure is not implemented here.'),
    ('9.4.1.2', 'The assessment levels follow Part 2 and differ from those of BS PD6493, BS 7910 and R-6.'),
]
# 9.2.2(a)-(d), supplied 2021 PDF 457: explicit conditions for both Level 1 and Level 2.
# A declared failure blocks calculation; the application does not verify the evidence.
PART9_CONDITIONS = [
    ('design_basis', 'Original design criteria', 'part_2_2_2_3', '9.2.2(a)',
     'The Level 1 and Level 2 procedures apply only if the original design criteria were in accordance with Part 2, 2.2.3.'),
    ('creep_range', 'Not operating in the creep range', 'below_creep_range', '9.2.2(b)',
     'The Level 1 and Level 2 procedures do not apply to components operating in the creep range (Part 4, 4.2.3).'),
    ('dynamic_loading', 'Dynamic loading effects not significant', 'not_significant', '9.2.2(c)',
     'The Level 1 and Level 2 procedures do not apply where dynamic loading effects are significant.'),
    ('crack_growth', 'No crack growth in service', 'no_growth_expected', '9.2.2(d)',
     'A flaw expected to grow is evaluated with a Level 3 Assessment and a remaining-life evaluation (9.5.1): add the remaining-life '
     'evaluation and the Level 3 record to this assessment.'),
]
# Numerical declaration rendered separately from the choice lists (input length unit).
NUMERIC_DECLARATIONS = [
    {'id': 'discontinuity_distance', 'title': 'Distance to nearest major structural discontinuity, Lmsd',
     'group': 'part_9_eligibility', 'quantity': 'length', 'reference': '9.2.2(e)(1)(v), PDF 457'}]
CROSS_REFERENCE_NOTE = (
    '9.4.3.1 (PDF 469) states that the Level 2 Assessment applies to components and loading conditions satisfying 9.2.2(e)(1), '
    'which 9.2.2(e) introduces as Level 1 limits (PDF 457). Owner policy of 24 October 2026 (EDR-H73): the cross-reference is applied '
    'literally, so a component outside any 9.2.2(e)(1) limit is not eligible for a Level 2 Assessment and needs a Level 3 Assessment '
    '(9.4.4). This is a recorded project policy pending PE confirmation, not an issued interpretation; the official 2023 errata does not '
    'address it. The numerical calculation still runs, so source reproductions (for example the Demethanizer Level 2 cases, t > 1.5 in, '
    'Lmsd = 0) remain available, labelled as outside the Level 2 limits.')
CROSS_REFERENCE_SOURCE = 'Supplied 2021 9.4.3.1 (PDF 469) → 9.2.2(e)(1) (PDF 457); applied literally by owner policy (EDR-H73)'
LEVEL2_POLICY = 'owner_policy_literal'
REVIEW_RULES = [
    {'id': 'inspection', 'title': 'Inspection, flaw sizing and thickness basis',
     'reference': 'Supplied 2021 Part 9, 9.3.6–9.3.7; full mapping and publication status under review',
     'requirement': 'Record inspection method, sizing uncertainty, assessment thickness and treatment of corrosion allowances.'},
    {'id': 'flaw_interaction', 'title': 'Flaw interaction and characterization',
     'reference': 'Supplied 2021 Part 9, 9.3.6; full characterization mapping under review',
     'requirement': 'Review nearby flaws, interaction/grouping and the represented semi-elliptical dimensions.'},
    {'id': 'discontinuities', 'title': 'Structural discontinuities',
     'reference': 'Supplied 2021, 9.2.2(e)(1)(v) (PDF 457) and 9.4.3.1 (PDF 469); Lmsd distance checked separately',
     'requirement': 'Establish whether the selected cylinder solution represents the flaw location and any nearby nozzle, junction or other discontinuity. The recorded Lmsd distance check does not establish this.'},
    {'id': 'load_classification', 'title': 'Loading and stress-coordinate evidence',
     'reference': 'PTB-14:2023 p. 9-16; Demethanizer printed pp. 18–22',
     'requirement': 'Review load cases, primary/secondary/residual classification, polynomial origin and crack-face pressure. The pressure branch uses pressure as its primary load.'},
    {'id': 'material_basis', 'title': 'Strength and toughness applicability',
     'reference': '9F.4.2 as reproduced in PTB-14:2023 p. 9-17; full conditions pending',
     'requirement': 'Record material condition, temperature-dependent strength evidence, toughness/curve choice, Tref and any required upper-shelf limit.'},
    {'id': 'coefficient_evidence', 'title': 'Coefficient and interaction data review',
     'reference': 'Supplied 2021 Tables 9B.12 / 9B.13 / 9.3; table transcription and independent review are separate',
     'requirement': 'Independently check coefficient provenance, geometry/domain, interpolation and the base/edge interaction lookups.'},
    {'id': 'reference_stress', 'title': 'Reference-stress branch and FAD choices',
     'reference': 'Supplied 2021 9C.2.3, 9C.5.10–11, 9C.14; PDF 776–778, 785, 790, 799–800',
     'requirement': 'Review net-section/collapse branch, rectangular-area correction, bending treatment, shell versus heavy-wall method, crack-tip constraints and the FAD cut-off. Full 9B.187 mode uses 9C.85 with Pb = p/2 for t/Ri < 1 and Eq. 9C.124 / Table 9C.2 (interpolated F_ref) for 1 ≤ t/Ri ≤ 3; the change of method at t/Ri = 1 is discontinuous.'},
    {'id': 'service_conditions', 'title': 'Service conditions and assessment interval',
     'reference': 'Supplied 2021, 9.2.3 and 9.5; 9.2.2(a)-(d) are separate declarations; referenced dependencies under review',
     'requirement': 'Review temperature regime, damage mechanism, operating envelope, crack-growth requirements and intended assessment interval, including the evidence behind the 9.2.2(a)-(d) declarations.'},
    {'id': 'independent_review', 'title': 'Independent engineering review',
     'reference': 'Project release requirement; not an authenticated approval signature',
     'requirement': 'Record the independent reviewer and the calculation/evidence package reviewed. This record does not confer equipment acceptance.'},
]


def default_option_keys(request):
    """Request options left at their defaults are omitted from records, so earlier payload shapes are unchanged."""
    keys = set()
    if request.crack_length == 'finite':
        keys.add('crack_length')
    if request.crack_type == 'surface':
        keys.add('crack_type')
    if request.lbb is None:
        keys.add('lbb')
    if request.fad_curve is None:
        keys.add('fad_curve')
    if request.component is None:
        keys.add('component')
    if getattr(request, 'tee_junction', None) is None:
        keys.add('tee_junction')
    if getattr(request, 'material_reference', None) is None:
        keys.add('material_reference')
    if getattr(request, 'load_cases', None) is None:
        keys.add('load_cases')
    if getattr(request, 'solution_selection', None) is None:
        keys.add('solution_selection')
    if getattr(request, 'ductile_tearing', None) is None:
        keys.add('ductile_tearing')
    if getattr(request, 'level3', None) is None:
        keys.add('level3')
    if getattr(request, 'limiting_flaw', None) is None:
        keys.add('limiting_flaw')
    if getattr(request, 'annex_9i', None) is None:
        keys.add('annex_9i')
    if getattr(request, 'method_c', None) is None:
        keys.add('method_c')
    if request.primary_profile is None:
        keys.add('primary_profile')
    if request.circumferential is None:
        keys.add('circumferential')
    if request.remaining_life is None:
        keys.add('remaining_life')
    if request.sphere is None:
        keys.add('sphere')
    if request.plate is None:
        keys.add('plate')
    if getattr(request, 'hole', None) is None:
        keys.add('hole')
    if getattr(request, 'arbitrary', None) is None:
        keys.add('arbitrary')
    if request.embedded is None:
        keys.add('embedded')
    if request.nozzle is None:
        keys.add('nozzle')
    if request.bar is None:
        keys.add('bar')
    if request.ring is None:
        keys.add('ring')
    if request.fillet is None:
        keys.add('fillet')
    return keys


def scope_fingerprint(request):
    # Exact input snapshot, deliberately conservative. Even a unit-system change
    # requires reconfirmation; reviews themselves are excluded to avoid cycles.
    payload = request.model_dump(exclude={'applicability'} | default_option_keys(request))
    payload['declarations'] = request.applicability.declarations.model_dump()
    payload['register_version'] = REGISTER_VERSION
    payload['engine_version'] = ENGINE_VERSION
    payload['standard'] = STANDARD
    payload['edition'] = EDITION
    return hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()


def evaluate_applicability(request, result=None):
    from .relevance import ENTERED, complete_inputs
    entered = ENTERED.get() or request    # the fingerprint binds evidence to the inputs as entered, blanks included
    request = complete_inputs(request)
    example = ROUTES[request.example_id]
    scope = scope_fingerprint(entered)
    rows = []

    def add(key, title, status, reason, reference, kind='automatic', **extra):
        rows.append({'id': key, 'title': title, 'status': status, 'reason': reason,
                     'reference': reference, 'kind': kind, **extra})

    declarations = request.applicability.declarations
    circ = request.circumferential
    sph = request.sphere
    plt = request.plate
    emb = request.embedded
    noz = request.nozzle
    bar = request.bar
    rng = request.ring
    fwj = request.fillet
    requirements = [('assessment_level', 'Assessment level', 'level_3' if request.level3 is not None else 'level_2'),
                    ('component', 'Component geometry', 'fillet_tee' if fwj else 'ring_stiffened' if rng else ('bolt' if bar.shape == 'bolt' else 'bar') if bar else 'nozzle' if noz else emb.component if emb else 'plate' if plt else 'sphere' if sph else 'cylinder'),
                    ('crack_surface', 'Crack surface', ('through_wall' if circ.shape == 'through_wall' else circ.surface) if circ else 'through_wall' if request.crack_type == 'through_wall' else example['surface']),
                    ('orientation', 'Crack orientation', 'circumferential' if circ else 'longitudinal'),
                    ('crack_shape', 'Crack shape', ('full_circumference' if circ.shape == '360' else 'through_wall' if circ.shape == 'through_wall' else 'semi_elliptical') if circ else
                     'through_wall' if request.crack_type == 'through_wall' else
                     'infinite_length' if request.crack_length == 'infinite' else 'semi_elliptical')]
    arb = request.arbitrary
    if arb:                                                       # 0.99.9: the 9B.14 arbitrary-stress solutions
        fam = arb.family
        full = fam.endswith('infinite') or fam.endswith('360')
        requirements = [r for r in requirements if r[0] not in ('component', 'crack_surface', 'orientation', 'crack_shape')]
        requirements.append(('component', 'Component geometry', 'plate' if fam.startswith('plate') else 'sphere' if fam.startswith('sphere') else 'cylinder'))
        requirements.append(('crack_shape', 'Crack shape', ('infinite_length' if fam in ('plate_infinite', 'cyl_long_infinite') else 'full_circumference') if full else 'semi_elliptical'))
        if not fam.startswith('plate'):
            requirements.append(('crack_surface', 'Crack surface', arb.surface))
        if fam.startswith('cyl'):
            requirements.append(('orientation', 'Crack orientation', 'circumferential' if fam.startswith('cyl_circ') else 'longitudinal'))
    hol = request.hole
    if hol:                                                       # 0.99.8: a crack at a hole in a plate (9B.4)
        tw = hol.shape in ('tc1', 'tc2')
        requirements = [r for r in requirements if r[0] not in ('component', 'crack_surface', 'orientation', 'crack_shape')]
        requirements += [('component', 'Component geometry', 'plate_with_hole'), ('crack_surface', 'Crack surface', 'through_wall' if tw else 'outside'),
                         ('crack_shape', 'Crack shape', 'through_wall' if tw else 'semi_elliptical')]
    if sph:
        tw = sph.shape == 'through_wall'
        requirements = [r for r in requirements if r[0] not in ('crack_surface', 'orientation', 'crack_shape')]
        requirements += [('crack_surface', 'Crack surface', 'through_wall' if tw else sph.surface),
                         ('crack_shape', 'Crack shape', 'through_wall' if tw else 'full_circumference' if sph.shape == '360' else 'semi_elliptical')]
        if not tw:
            requirements.append(('orientation', 'Crack orientation', 'circumferential'))
    if emb:
        requirements = [r for r in requirements if r[0] not in ('crack_surface', 'orientation', 'crack_shape')]
        requirements += [('crack_surface', 'Crack surface', 'embedded'), ('crack_shape', 'Crack shape', 'infinite_length' if emb.shape == 'infinite' else 'elliptical')]
        if emb.component != 'plate':
            requirements.append(('orientation', 'Crack orientation', 'circumferential' if emb.component == 'sphere' else emb.orientation))
    if fwj:
        requirements = [r for r in requirements if r[0] not in ('crack_surface', 'orientation', 'crack_shape')]
        requirements.append(('crack_shape', 'Crack shape', 'semi_elliptical'))
    if rng:
        requirements = [r for r in requirements if r[0] not in ('crack_surface', 'orientation', 'crack_shape')]
        requirements += [('crack_surface', 'Crack surface', 'inside'), ('orientation', 'Crack orientation', 'circumferential'),
                         ('crack_shape', 'Crack shape', 'full_circumference')]
    if bar:
        # The bolt solution covers semi-circular and straight-front cracks, so no crack shape is required for a bolt (EDR-C61).
        requirements = [r for r in requirements if r[0] not in ('crack_surface', 'orientation', 'crack_shape')]
        requirements.append(('crack_surface', 'Crack surface', 'outside'))
        if bar.shape != 'bolt':
            requirements.append(('crack_shape', 'Crack shape', {'360': 'full_circumference', 'straight': 'straight_front', 'semi_circular': 'semi_circular'}[bar.shape]))
    if noz:
        requirements = [r for r in requirements if r[0] not in ('crack_surface', 'orientation', 'crack_shape')]
        requirements += [('crack_surface', 'Crack surface', 'corner'), ('crack_shape', 'Crack shape', 'quarter_circular')]
    if plt:
        requirements = [r for r in requirements if r[0] not in ('crack_surface', 'orientation', 'crack_shape')]
        requirements.append(('crack_shape', 'Crack shape', {'through_wall': 'through_wall', 'infinite': 'infinite_length', 'semi_elliptical': 'semi_elliptical'}[plt.shape]))
        if plt.shape == 'through_wall':
            requirements.append(('crack_surface', 'Crack surface', 'through_wall'))
    if (example['method'] == 'KCSCLE2' and circ is None and sph is None and plt is None and emb is None and noz is None and bar is None and rng is None and fwj is None) or any(getattr(request.stress_profiles, k).mode == 'polynomial' for k in ('residual', 'secondary')):
        requirements.append(('stress_coordinate', 'Stress coordinate', example['stress_coordinate']))
    if request.material.mode in ('indexed_curve', 'master_curve'):
        requirements.append(('material_family', 'Ferritic material family for the toughness curve', 'ferritic'))
    if request.stress_profiles.residual.mode == 'weld_9_5':
        requirements.append(('weld_condition', 'Selected weld configuration', 'as_welded_longitudinal_parallel'))
    for field, title, expected in requirements:
        value = getattr(declarations, field)
        if field == 'assessment_level' and expected == 'level_2' and value == 'level_1':
            expected = 'level_1'                          # 0.99.18: Level 1 by the Level 2 calculation (9.4.2.3), restricted below
        status = 'requires_review' if value == 'unknown' else 'satisfied' if value == expected else 'not_satisfied'
        reason = ('No condition has been declared.' if value == 'unknown' else
                  f"Declared {value.replace('_', ' ')}; the implemented branch requires {expected.replace('_', ' ')}.")
        add('scope_'+field, title, status, reason, 'Implemented solution scope; declaration is user supplied.', 'declaration')

    for field, title, expected, clause, consequence in PART9_CONDITIONS:
        value = getattr(declarations, field)
        if field == 'crack_growth' and value == 'growth_expected' and request.remaining_life is not None:
            # 0.99.15: 9.2.2(d) sends a growing flaw to Level 3 with the 9.5 remaining-life evaluation, which this run carries.
            status, reason = (('satisfied', 'Growth expected: the run carries the 9.5.1 remaining-life evaluation and the Level 3 record (9.2.2(d), 9.4.4.1).')
                              if request.level3 is not None else
                              ('requires_review', 'Growth expected: the run carries the 9.5.1 remaining-life evaluation; record the Level 3 method '
                                                  '(9.4.4) as 9.2.2(d) and 9.4.1.1(c) require.'))
            add('part9_'+field, title, status, reason, f'Supplied 2021 Part 9, {clause} (PDF 457); declaration is user supplied', 'declaration')
            continue
        if value == 'unknown':
            status, reason = 'requires_review', f'Not declared. {clause} applies to both Level 1 and Level 2.'
        elif value == expected:
            status, reason = 'satisfied', 'Declared satisfied by the user; the application does not verify the supporting evidence.'
        else:
            status, reason = 'not_satisfied', 'Declared not satisfied. '+consequence
        add('part9_'+field, title, status, reason, f'Supplied 2021 Part 9, {clause} (PDF 457); declaration is user supplied', 'declaration')
    for row in part9_scope_rows(request):
        add(*row[:5], kind=row[5])
    level2 = level2_cross_reference(request)
    level2_state = level2_eligibility_state(request, declarations, level2['state'])
    for row in level2['rows']:
        add(*row, kind='level_2_eligibility')
    if level2_state != 'not_applicable':
        # 0.99.34 (EDR-H73): the one Level 2 eligibility verdict, from the literal 9.4.3.1 → 9.2.2(e)(1) policy.
        status, reason = {
            'eligible': ('satisfied', 'Every 9.2.2(e)(1) limit is met: the component is eligible for a Level 2 Assessment (9.4.3.1, literal policy EDR-H73).'),
            'not_eligible': ('not_satisfied', 'A 9.2.2(e)(1) limit is not met: under the literal policy (EDR-H73) Level 2 does not apply and a Level 3 '
                                              'Assessment (9.4.4) is required. Add the Level 3 record to this assessment; the Level 2 FAD result is '
                                              'shown for information only.'),
            'indeterminate': ('requires_review', 'A 9.2.2(e)(1) limit is not established (for example Lmsd not recorded): Level 2 eligibility is '
                                                 'indeterminate until it is (9.4.3.1, literal policy EDR-H73).')}[level2_state]
        add('level2_eligibility', 'Level 2 eligibility · 9.4.3.1 → 9.2.2(e)(1)', status, reason, CROSS_REFERENCE_SOURCE, 'level_2_eligibility')
    if declarations.assessment_level == 'level_1' and request.level3 is None:
        # 0.99.18 (EDR-H57): 9.4.2.3 — Level 1 may use the Level 2 calculation subject to the 9.2.2(e)(1) limits; (e)(2)/(e)(3) load and material
        # limits are the engineer's statement (the Level 1 screening tool checks them numerically).
        met = level2['state'] == 'met'
        add('level1_by_level2', 'Level 1 by the Level 2 calculation · 9.4.2.3', 'satisfied' if met else 'not_satisfied',
            ('The 9.2.2(e)(1) geometry limits are met; the 9.2.2(e)(2) membrane-pressure loading and (e)(3) material limits must also hold (engineer\'s statement).'
             if met else 'A Level 1 Assessment by the Level 2 calculation is restricted to components within the 9.2.2(e)(1) limits (9.4.2.3); one is not met '
                         'or not established. Declare Level 2.'),
            'Supplied 2021 9.4.2.3, 9.2.2(e) (PDF 457–458, 469)', 'declaration')

    try:
        record = characterization_record(request)
        if record is None:
            status, reason = 'requires_review', ('No 9.3.6 characterization is recorded; the entered a and c are used as the '
                                                 'assessment dimensions without a recorded derivation.')
        elif not record['matches_inputs']:
            status, reason = 'requires_review', (f"The recorded characterization gives a = {record['depth']:.6g} and c = "
                                                 f"{record['half_length']:.6g} {record['unit']}, which differ from the entered "
                                                 'dimensions. The entered dimensions are used; reapply or remove the characterization.')
        elif not record['applicable']:
            status, reason = 'not_satisfied', 'The characterized flaw is outside the implemented surface-flaw solutions: '+record['notes'][-1]
        else:
            status, reason = 'satisfied', ('Entered a and c follow the recorded characterization ('+', '.join(record['clauses'])+
                                           '). Measured values and the inspection basis are user supplied.')
    except ValueError as exc:
        status, reason = 'not_satisfied', 'Characterization inputs are invalid: '+str(exc)
    add('characterization', 'Flaw characterization · 9.3.6', status, reason,
        'Supplied 2021 Part 9, 9.3.6.2–9.3.6.6 (PDF 462–466, 488–498)')
    from .characterization import embedded_recategorization
    rec = embedded_recategorization(request)
    if rec is not None:
        dims = (f" Recategorized: 2c_s = 2c + 2d = {rec['surface_length']:.6g}, a_s = 2a + d = {rec['surface_depth']:.6g} (Eqs. 9.8/9.9)."
                if 'surface_length' in rec else '')
        if rec['must']:
            add('embedded_recategorization', 'Embedded flaw near the surface · 9.3.6.6(b)(1)', 'not_satisfied',
                f"Ligament d = {rec['ligament']:.6g} < 0.4a = {rec['limit']:.6g}: the flaw shall be recategorized as a surface flaw and assessed "
                'with a surface solution.' + dims, 'Supplied 2021 9.3.6.6(b)(1)(i), Figure 9.9(a) (PDF 465–466, 498)', 'result_check')
        else:
            add('embedded_recategorization', 'Embedded flaw near the surface · 9.3.6.6(b)(1)', 'satisfied',
                f"Ligament d = {rec['ligament']:.6g} ≥ 0.4a = {rec['limit']:.6g}: assessed as embedded; it may be recategorized (9.3.6.6(b)(1)(ii))." + dims,
                'Supplied 2021 9.3.6.6(b)(1)(ii), Figure 9.9(a) (PDF 465–466, 498)')

    if example['surface'] == 'outside' and example.get('generic') and circ is None and sph is None and plt is None and emb is None:
        add('outside_surface_family', 'Outside-surface family coordinate basis', 'satisfied',
            'x is measured from the outside (cracked) surface (9B.2.2.3): Table 9B.13 G0/G1 rows, pressure by Eq. 9B.188 with no crack-face pressure, '
            'Pb = -p/2 (Eq. 9C.50) or the polynomial Pb in Eq. 9C.85; residual and secondary profiles use the same coordinate (Annex 9D profiles '
            'reflected by their reference surface). Checked against the longitudinal crack calculator (EDR-C132); independent review of the implementation remains.',
            'Supplied 2021 9B.5.10–9B.5.11, 9C.5.10–9C.5.11 (PDF 550–551, 790)')
    elif example['surface'] == 'outside' and circ is None and sph is None and plt is None and emb is None:
        add('outside_coordinate_source', 'Outside-surface physical stress coordinates', 'requires_review',
            'Only the original report geometry and primary polynomial substitutions are reproduced. '
            'No coordinate transformation is performed. The physical origin, bending sign and general '
            'outside-surface solution domain require governing-source verification; user declarations cannot close this gate.',
            example['source'], 'source_requirement')

    infinite = request.crack_length == 'infinite'
    if fwj is not None:
        add('geometry', 'Implemented fillet-weld crack geometry bounds', 'satisfied',
            'The check below enforces a/t ≤ 0.8, a/c ≤ 1, 0.01 ≤ rw/t ≤ 0.07, 30° ≤ α ≤ 60° and 0.16 ≤ L/t ≤ 4 without extrapolation; full assessment eligibility remains open.',
            'Supplied 2021 9B.12.1 and Table 9B.22 (PDF 563–564, 748)')
        try:
            validate_fillet_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = fillet_solution.fillet(fillet_spec(request, values))
            add('coefficient_binding', 'Fillet-weld solution (KFWSCE1) and domain', 'satisfied',
                f"{solved['solution']}, a/t = {solved['a_over_t']:.6g}, a/c = {solved['a_over_c']:.6g}, rw/t = {solved['rw_over_t']:.6g}, "
                f"L/t = {solved['l_over_t']:.6g}. Independent review remains.",
                'Supplied 2021 Eqs. 9B.250–9B.260 with Table 9B.22 and 9C.3.4.1')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Fillet-weld solution and domain', 'not_satisfied', str(exc), 'Supplied 2021 9B.12.1 and 9C.12.1')
    elif rng is not None:
        add('geometry', 'Implemented ring-stiffened crack geometry bounds', 'satisfied',
            'The check below enforces 0.2 ≤ a/t ≤ 0.8, 1 ≤ Ar/t² ≤ 32 and the Ri/t 10–300 table clamp without extrapolation; full assessment eligibility remains open.',
            'Supplied 2021 9B.9.1/9B.9.2 and Table 9B.21 (PDF 559–560, 741–747)')
        try:
            validate_ring_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = ring_solution.ring(ring_spec(request, values))
            add('coefficient_binding', f"Ring-stiffened solution ({solved['solution'].split(' / ')[0]}) and domain", 'satisfied',
                f"{solved['solution']}, Ri/t = {solved['ri_over_t']:.6g} (table entry {solved['table_lookup']['ri_over_t_used']:g}), "
                f"Ar/t² = {solved['ar_over_t2']:.6g}, a/t = {solved['a_over_t']:.6g}. Independent review remains.",
                'Supplied 2021 Table 9B.21 and Eqs. 9C.114/9C.115 with 9C.5.8.1')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Ring-stiffened solution and domain', 'not_satisfied', str(exc), 'Supplied 2021 9B.9 and 9C.9')
    elif bar is not None:
        add('geometry', 'Implemented bar and bolt crack geometry bounds', 'satisfied',
            'The check below enforces the printed ζ limits of 9B.11.1–9B.11.4 (KBSCL ζ < 1; KBSCS 0.0625–0.625; KBSCC ≤ 0.6; KBSC 0.004–0.5) and ω > 0 for RBSCS; full assessment eligibility remains open.',
            'Supplied 2021 9B.11 and 9C.11 (PDF 560–562, 797–799)')
        try:
            validate_bar_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = bar_solution.bar(bar_spec(request, values))
            add('coefficient_binding', f"Bar or bolt solution ({solved['solution'].split(' / ')[0]}) and domain", 'satisfied',
                f"{solved['solution']}, ζ = {solved['points'][0]['factors']['zeta']:.6g}, a/R = {solved['a_over_r']:.6g}. Independent review remains.",
                'Supplied 2021 Eqs. 9B.228–9B.249 and 9C.116–9C.123')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Bar or bolt solution and domain', 'not_satisfied', str(exc), 'Supplied 2021 9B.11 and 9C.11')
    elif noz is not None:
        add('geometry', 'Implemented nozzle corner-crack geometry bounds', 'satisfied',
            'The check below enforces a < min(t, tn), tn < dn, ktn ≥ 1 and, for KNCC2, a/t and a/tn ≤ 0.5 (9B.8.2.2(b)); full assessment eligibility remains open.',
            'Supplied 2021 9B.8.1/9B.8.2, 9C.8.1/9C.8.2 (PDF 557–558, 796)')
        try:
            validate_nozzle_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = nozzle_solution.nozzle(nozzle_spec(request, values))
            add('coefficient_binding', f"Nozzle corner-crack solution ({solved['solution'].split(' / ')[0]}) and domain", 'satisfied',
                f"{solved['solution']}, a/t = {solved['a_over_t']:.6g}, a/tn = {solved['a_over_tn']:.6g}. Independent review remains.",
                'Supplied 2021 Eqs. 9B.216–9B.224 and 9C.111–9C.113')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Nozzle corner-crack solution and domain', 'not_satisfied', str(exc), 'Supplied 2021 9B.8 and 9C.8')
    elif emb is not None:
        add('geometry', 'Implemented embedded crack geometry bounds', 'satisfied',
            'The check below enforces 0.1 ≤ d1/t ≤ 0.9, the crack inside the wall, the table ranges (a/d1, a/c), the KPECE1 ligament limits, '
            'c/W < 1 and Ri/t ≥ 5 for shells without extrapolation; full assessment eligibility remains open.',
            'Supplied 2021 9B.3.7–9B.3.9, 9C.3.7–9C.3.9 (PDF 536–539, 783)')
        try:
            validate_embedded_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = embedded_solution.embedded(embedded_spec(request, values))
            add('coefficient_binding', f'Embedded-crack solution ({solved["plate_solution"]}) and domain', 'satisfied',
                f"{solved['solution']}, d1/t = {solved['d1_over_t']:.6g}, a/t = {solved['a_over_t']:.6g}"
                + (f", a/c = {solved['a_over_c']:.6g}" if solved['a_over_c'] is not None else '') + '. Independent review remains.',
                'Supplied 2021 Tables 9B.4/9B.5 and Eqs. 9B.72–9B.89')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Embedded-crack solution and domain', 'not_satisfied', str(exc), 'Supplied 2021 9B.3.7–9B.3.9 and 9C.3.7–9C.3.9')
    elif arb is not None:                                            # 0.99.9 (EDR-H48): the 9B.14 arbitrary-stress solutions
        add('geometry', 'Implemented weight-function geometry bounds', 'satisfied',
            "The check below enforces the family's table ranges (t/Ri, a/t, a/c) without extrapolation, 0 < a < t and stress points spanning the wall; "
            'full assessment eligibility remains open.', 'Supplied 2021 9B.14 and the family clauses (PDF 529–569)')
        try:
            validate_arbitrary_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = wf_solution.weight_function(arbitrary_spec(request, values))
            add('coefficient_binding', f"Weight-function solution ({solved['solution'].split(' / ')[0]}) and domain", 'satisfied',
                f"{solved['solution']}, a/t = {solved['a_over_t']:.6g}" + (f", a/c = {solved['a_over_c']:.6g}" if solved['a_over_c'] is not None else '')
                + '. Independent review remains.', f"Supplied 2021 {solved['clause']}")
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Weight-function solution and domain', 'not_satisfied', str(exc), 'Supplied 2021 9B.14 and the family clauses')
    elif hol is not None:                                            # 0.99.8 (EDR-H47): a crack at a hole in a plate
        name = {'tc1': 'KPHTC1 closed form (Eqs. 9B.97–9B.102)', 'tc2': 'KPHTC2 closed form (Eqs. 9B.103–9B.108)', 'sc1': 'KPHSC1 (Eqs. 9B.109–9B.120)', 'sc2': 'KPHSC2 (Eqs. 9B.121–9B.156)'}[hol.shape]
        add('geometry', 'Implemented plate-with-hole crack geometry bounds', 'satisfied',
            'The check below enforces 0 < a/t < 1 (a/t ≤ 0.8 under bending for the corner crack), 0.2 ≤ a/c ≤ 2, 0.5 ≤ Rh/t ≤ 2, (Rh + c)/W < 0.5 and the '
            'finite-width factor domain without extrapolation; full assessment eligibility remains open.', 'Supplied 2021 9B.4.1–9B.4.4, 9C.4.1–9C.4.4 (PDF 539–545, 784–785)')
        try:
            validate_hole_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = hole_solution.hole(hole_spec(request, values))
            add('coefficient_binding', f'Plate-with-hole solution ({name}) and domain', 'satisfied',
                f"{solved['solution']}, Rh/t = {solved['rh_over_t']:.6g}" + (f", ζ = {solved['zeta']:.6g}" if solved['zeta'] is not None else '')
                + (f", a/t = {solved['a_over_t']:.6g}, a/c = {solved['a_over_c']:.6g}" if solved['a_over_t'] is not None else '')
                + '. Independent review remains.', f'Supplied 2021 {name}')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', f'Plate-with-hole solution ({name}) and domain', 'not_satisfied', str(exc), 'Supplied 2021 9B.4 and the paired 9C.4 solution')
    elif plt is not None:
        name = {'through_wall': 'KPTC closed form', 'infinite': 'Table 9B.2 equation form', 'semi_elliptical': 'Newman–Raju / Table 9B.12 at t/Ri = 0'}[plt.shape]
        add('geometry', 'Implemented plate crack geometry bounds', 'satisfied',
            'The check below enforces a/t ≤ 0.8, the a/c range, c/W < 1 and the finite-width factor domain without extrapolation; '
            'full assessment eligibility remains open.', 'Supplied 2021 9B.3.1–9B.3.5, 9C.3.1–9C.3.5 (PDF 528–533, 781–782)')
        try:
            validate_plate_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = plate_solution.plate(plate_spec(request, values))
            add('coefficient_binding', f'Plate solution ({name}) and domain', 'satisfied',
                f"{solved['solution']}" + (f", a/t = {solved['a_over_t']:.6g}" if solved['a_over_t'] is not None else '')
                + (f", a/c = {solved['a_over_c']:.6g}" if solved['a_over_c'] is not None else '')
                + (f", c/W = {solved['c_over_w']:.6g}" if solved['c_over_w'] is not None else ', infinite width')
                + '. Independent review remains.', f'Supplied 2021 {name}')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', f'Plate solution ({name}) and domain', 'not_satisfied', str(exc), 'Supplied 2021 9B.3 and the paired 9C.3 solution')
    elif sph is not None:
        tables = 'Tables 9B.16/9B.17' if sph.shape == 'through_wall' else 'Table 9B.18' if sph.shape == '360' else ('Table 9B.19' if sph.surface == 'inside' else 'Table 9B.20')
        add('geometry', 'Implemented sphere crack geometry bounds', 'satisfied',
            'The check below enforces the table t/Ri, a/t and a/c ranges, the unprinted blocks, the KSTC λ project limits and the Mt range '
            'without extrapolation; full assessment eligibility remains open.', 'Supplied 2021 9B.6.1–9B.6.6, 9C.6.1–9C.6.6 (PDF 554–556, 794–795)')
        try:
            validate_sphere_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = sphere_solution.sphere(sphere_spec(request, values))
            add('coefficient_binding', f'{tables} influence coefficients and domain', 'satisfied',
                f"{solved['solution']} at t/Ri = {solved['t_over_ri']:.6g}"
                + (f", a/t = {solved['a_over_t']:.6g}" if solved['a_over_t'] is not None else '')
                + (f", a/c = {solved['a_over_c']:.6g}" if solved['a_over_c'] is not None else '')
                + '. Transcription and interpolation remain pending independent review.', f'Supplied 2021 {tables}')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', f'{tables} influence coefficients and domain', 'not_satisfied', str(exc),
                f'Supplied 2021 {tables} and the paired 9C.6 solution')
    elif circ is not None:
        tables = 'Table 9B.11' if circ.shape == '360' else ('Table 9B.14' if circ.surface == 'inside' else 'Table 9B.15')
        add('geometry', 'Implemented circumferential crack geometry bounds', 'satisfied',
            'Input schema checks 0 < a < t and a/c ≤ 1. The check below enforces 0 < a/t ≤ 0.8, the table t/Ri and a/c ranges, the '
            '">360°" table entries and the reference-stress Ri/t limits without extrapolation; full assessment eligibility remains open.',
            'Supplied 2021 9B.5.7.2, 9B.5.14.2, 9C.5.7, 9C.5.13 (PDF 548–553, 788–792)')
        try:
            validate_circumferential_selection(request, example)
            values = to_us(request.inputs)
            resolve_properties(request, values, example['method'])
            solved = circumferential_solution.circumferential(circumferential_spec(request, values))
            add('coefficient_binding', f'{tables} influence coefficients and domain', 'satisfied',
                f"{solved['solution']} at t/Ri = {solved['t_over_ri']:.6g}, a/t = {solved['a_over_t']:.6g}"
                + (f", a/c = {solved['a_over_c']:.6g}" if solved['a_over_c'] is not None else '')
                + '. Transcription and interpolation remain pending independent review.',
                f'Supplied 2021 {tables}')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', f'{tables} influence coefficients and domain', 'not_satisfied', str(exc),
                f'Supplied 2021 {tables} and the paired 9C solution')
    elif request.crack_type == 'through_wall':
        add('geometry', 'Implemented through-wall crack geometry bounds', 'satisfied',
            'Tables 9B.6/9B.7 cover 0.01 ≤ t/Ri ≤ 1 without extrapolation; the λ ≤ 9 project limit applies (checked below). The entered '
            'depth a is not used; full assessment eligibility remains open.', 'Supplied 2021 PDF 545–546, 591–592, 9B.5.1')
        try:
            validate_through_wall_selection(request, example)
            v = to_us(request.inputs)
            lam = 1.818*v['half_length']/math.sqrt(v['inside_radius']*v['thickness'])
            for surface in ('inside', 'outside'):
                through_wall_influence(surface, v['thickness']/v['inside_radius'], lam)
            add('coefficient_binding', 'Tables 9B.6/9B.7 influence coefficients and domain', 'satisfied',
                f"G0, G1, Gp interpolated at t/Ri = {v['thickness']/v['inside_radius']:.6g}, λ = {lam:.6g}. Transcription and interpolation "
                'remain pending independent review.', 'Supplied 2021 Tables 9B.6/9B.7 (PDF 591–592)')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Tables 9B.6/9B.7 influence coefficients and domain', 'not_satisfied', str(exc),
                'Supplied 2021 9B.5.1 and Tables 9B.6/9B.7')
    elif infinite:
        add('geometry', 'Implemented infinite-length crack geometry bounds', 'satisfied',
            'Input schema checks 0 < a < t. The Table 9B.10 check below enforces 0 < a/t ≤ 0.8 and 0.001 ≤ t/Ri ≤ 3 without '
            'extrapolation (9B.5.4.2(c)). The entered half-length c is not used; full assessment eligibility remains open.',
            'Supplied 2021 PDF 548, 9B.5.4.2(c), inherited by 9B.5.5.2(a)')
        try:
            validate_infinite_selection(request, example)
            solved = solve(infinite_spec(example, to_us(request.inputs)))
            add('coefficient_binding', 'Table 9B.10 influence coefficients and domain', 'satisfied',
                f"G0–G4 interpolated from Table 9B.10 at t/Ri = {solved['t_over_ri']:.6g}, a/t = {solved['a_over_t']:.6g}. "
                'Transcription and interpolation remain pending independent review.',
                'Supplied 2021 Table 9B.10 (PDF 595–596)')
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Table 9B.10 influence coefficients and domain', 'not_satisfied', str(exc),
                'Supplied 2021 9B.5.4.2 and Table 9B.10')
    else:
        add('geometry', 'Implemented surface-flaw geometry bounds', 'satisfied',
            'Input schema checks 0 < a < t. The coefficient-provider check below enforces a/t ≤ 0.8, a/c ≤ 2.0 (Q by Eq. 9B.16 above 1; the '
            '9B.5.10.2(e) long-crack blend below 0.03125) and t/Ri ≤ 3 (0.99.60, EDR-H97); full assessment eligibility remains open.',
            'Supplied 2021 PDF 550, 9B.5.10.2(d)-(e), inherited by 9B.5.11.2(a)')
        try:
            values = to_us(request.inputs)
            resolved = resolve_coefficients(request, example, values)
            add('coefficient_binding', 'Coefficient binding and endpoint checks', 'satisfied',
                'The provider matches the selected method and geometry; endpoint G0/G1 are finite and positive. Independent data review remains separate.',
                resolved.provenance['source'] if request.coefficients.mode == 'table_9b' else example['coefficient_source'])
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            add('coefficient_binding', 'Coefficient binding and endpoint checks', 'not_satisfied', str(exc),
                'Selected coefficient-provider contract')
    try:
        resolve_properties(request, to_us(request.inputs), example['method'])
        add('property_inputs', 'Material/profile numerical prerequisites', 'satisfied',
            'Selected provider inputs are numerically valid. This does not verify material or weld eligibility.',
            'Selected provider limits; MATERIAL_STRESS_METHODS.md')
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        add('property_inputs', 'Material/profile numerical prerequisites', 'not_satisfied', str(exc),
            'Selected provider limits')

    tee = getattr(request, 'tee_junction', None)
    if tee is not None:
        add('tee_junction_general_solution', '9B.12.2 general solution at a tee-junction fillet weld', 'requires_review',
            f'The {tee.junction.replace("_", " ")} tee-junction route of 9B.12.2 is declared: the stress distribution normal to the crack '
            'plane must come from the uncracked junction including the fillet-weld geometry (Figure 9B.33(b)), and the result is '
            'conservative only while the crack does not significantly reduce the junction stiffness. Both are user statements: '
            f'"{tee.stress_basis}"' + (f'; stiffness: "{tee.stiffness_note}"' if tee.stiffness_note else '; stiffness not addressed') + '.',
            'Supplied 2021 Annex 9B, 9B.12.2 (PDF 565)')
    residual = request.stress_profiles.residual
    if residual.mode == 'annex_9d' and residual.weld == 'repair':
        add('residual_profile_basis', 'Annex 9D residual profile basis', 'requires_review',
            ('Selected 9D.12.1 repair-weld profile (Eqs. 9D.64/9D.65). That the flaw lies in the repair on the side of its last pass and that '
             'the repair is deep enough to dominate the through-thickness distribution (no depth criterion is printed) are user statements. '
             if (residual.repair_basis or 'repair_dominant') == 'repair_dominant' else
             'Selected 9D.12.1(a) original as-welded distribution modified by yield over the repair depth (shallow repair or flaw opposite the '
             'repair). The original joint and its reference side are user statements; "modified by yield" is read as max(original, σys_r) over '
             'the repair depth (project interpretation). ')+
            'The repair depth tw, the yield basis and the distance from the weld are user statements. The fourth-order fit over the crack face '
            '(or the uniform maximum) is a project choice. Profiles apply remote from geometric discontinuities (9D.12.1(a)).',
            'Supplied 2021 Annex 9D, 9D.2, 9D.3.3 and 9D.12 (PDF 821–823, 833)')
    elif residual.mode == 'annex_9d':
        clause = '9D.4.1' if residual.condition == 'pwht_uniform' else ('9D.6.1' if residual.weld == 'longitudinal_seam' else '9D.5.2')
        add('residual_profile_basis', 'Annex 9D residual profile basis', 'requires_review',
            f'Selected {clause} profile. The weld type and that the flaw lies at it, the reference side (opposite the widest groove or last '
            'pass, 9D.2.6), the yield basis, the distance from the weld and, for PWHT, that uniform PWHT per the original construction '
            'code is established (9D.4.1(b)) are user statements. Profiles apply remote from geometric discontinuities to ferritic and '
            'stainless weldments (9D.2.3); pressure-test reductions (9D.4.2) are not applied.',
            'Supplied 2021 Annex 9D, 9D.2–9D.6 (PDF 821–826)')

    for rule in REVIEW_RULES:
        review = request.applicability.reviews.get(rule['id'])
        status, reason = 'requires_review', 'No completed review recorded.'
        stale = bool(review and review.bound_scope and review.bound_scope != scope)
        if review and review.status == 'not_satisfied':
            status, reason = 'not_satisfied', 'Recorded review identifies an unresolved condition.'
            if stale:
                reason += ' It refers to earlier inputs and must be reassessed.'
        elif review and review.status == 'satisfied':
            if not review.reviewer.strip() or not review.evidence.strip():
                reason = 'A reviewer name and supporting evidence are required.'
            elif review.bound_scope != scope:
                reason = 'Review is stale or unbound. Recheck it against the current inputs and declarations.'
            else:
                status, reason = 'satisfied', 'User-recorded review is bound to these inputs; identity and evidence are not independently verified by the application.'
        add(rule['id'], rule['title'], status, reason, rule['reference'], 'engineering_review',
            requirement=rule['requirement'], evidence=review.evidence if review else '',
            reviewer=review.reviewer if review else '', bound_scope=review.bound_scope if review else None, stale=stale)

    add('governing_source', 'Governing clauses and complete method domain', 'requires_review',
        'The supplied December 2021 PDF is registered, but its FOR ASME COMMITTEE USE ONLY footer leaves publication status unverified. '
        'The official 2023 errata (record 23-879) is applied; the 9.4.3.1 cross-reference is applied literally by owner policy (EDR-H73) pending PE confirmation. '
        'Complete clause mapping and independent engineering review remain open. User attestations cannot close this source requirement.',
        'API 579-1 / ASME FFS-1:2021, Part 9 and dependencies; supplied source registered, qualification pending',
        'source_requirement', source_record=dict(GOVERNING_SOURCE))
    fad = result.get('fad') if result else None
    if result is None:
        status, reason = 'requires_review', 'Run the calculation to check the numerical FAD prerequisites.'
    elif fad is None or not fad['complete']:
        status, reason = 'requires_review', 'Current numerical FAD is disabled or has missing interaction inputs.'
    elif fad['status'] != 'within_envelope':
        status, reason = 'not_satisfied', 'The calculated point is outside the selected numerical envelope/cut-off.'
    else:
        status, reason = 'satisfied', 'All calculated points lie within the selected numerical envelope. This alone does not establish equipment acceptance.'
    add('numerical_fad', 'Numerical FAD completion and envelope', status, reason,
        'Selected Eq. 9.22 / cut-off workflow reproduced from PTB-14:2023 p. 9-21', 'result_check')
    counts = {state: sum(r['status'] == state for r in rows) for state in ('satisfied', 'not_satisfied', 'requires_review')}
    blocking = [r['id'] for r in rows if r['status'] == 'not_satisfied' and r['kind'] not in ('result_check', 'level_2_eligibility')]
    part9 = [r['status'] for r in rows if r['id'].startswith('part9_') and not r['id'].startswith('part9_scope_')]
    return {'register_version': REGISTER_VERSION, 'scope_fingerprint': scope,
            'status': 'not_satisfied' if counts['not_satisfied'] else 'requires_review',
            'calculation_allowed': not blocking, 'blocking_checks': blocking,
            'assessment_complete': False, 'disposition': 'not_evaluated',
            'counts': counts, 'checks': rows,
            'level_2_eligibility': {
                'part_9_2_2_a_to_d': summary_state(part9),
                'literal_9_4_3_1_cross_reference': level2['state'],
                'state': level2_state, 'required_level': 3 if level2_state == 'not_eligible' else None,
                'interpretation': LEVEL2_POLICY, 'policy': 'EDR-H73', 'note': CROSS_REFERENCE_NOTE},
            'part9_basis': [{'clause': c, 'statement': s} for c, s in PART9_BASIS],
            'scope': 'Selected cylinder screening register. Full governing applicability and final FFS acceptance remain unestablished.'}


def part9_scope_rows(request):
    """0.99.15 (EDR-H54): the 9.1/9.2 scope declarations and the 9.2.3 Level 3 indication. Declared exclusions block calculation."""
    d = request.applicability.declarations
    rows = []
    ref = 'Supplied 2021 Part 9, {} (PDF {}); declaration is user supplied'

    def row(key, title, status, reason, clause, pages, kind='declaration'):
        rows.append(('part9_scope_' + key, title, status, reason, ref.format(clause, pages), kind))

    flaw = d.flaw_type
    if flaw == 'unknown':
        row('flaw_type', 'Crack-like flaw type', 'requires_review', 'Not declared. Part 9 covers planar flaws with a sharp root: cracks, lack of fusion or '
            'penetration, sharp groove-like corrosion and branched environmental cracks (9.1.3).', '9.1.3', '456')
    elif flaw == 'groove_notch':
        row('flaw_type', 'Crack-like flaw type', 'not_satisfied', 'A notch at the base of a groove-like flaw is assessed with Part 12 (9.2.4), not Part 9.', '9.2.4', '458')
    elif flaw == 'volumetric_as_planar':
        row('flaw_type', 'Crack-like flaw type', 'satisfied', 'Volumetric flaw treated as planar (9.1.4): conservative where it may contain micro-cracks at its '
            'root that NDE cannot exclude.', '9.1.4', '456')
    else:
        row('flaw_type', 'Crack-like flaw type', 'satisfied', f'Declared {flaw.replace("_", " ")} (9.1.3).', '9.1.3', '456')
    mech = d.damage_mechanism
    decides = '; '.join(MECHANISM_DECISIONS)
    if mech == 'unknown':
        row('damage_mechanism', 'Damage mechanism', 'requires_review', 'Not declared. Knowledge of the mechanism (Annex 2B) affects ' + decides + ' (9.1.6(b)).',
            '9.1.6(a)–(b)', '456')
    else:
        row('damage_mechanism', 'Damage mechanism', 'satisfied', f'Declared {mech.replace("_", " ")}. It governs ' + decides + ' (9.1.6(b)).', '9.1.6(a)–(b)', '456')
        if mech in GROWING_MECHANISMS and d.crack_growth == 'no_growth_expected':
            row('mechanism_growth', 'Mechanism and the no-growth declaration', 'requires_review',
                f'{mech.replace("_", " ").capitalize()} normally grows a crack in service, but no growth is declared under 9.2.2(d): record why the flaw will not grow, '
                'or declare growth and add the remaining-life evaluation.', '9.1.6(b), 9.2.2(d)', '456–457', 'automatic')
    pred = d.predominant_crack
    multiple = flaw == 'branched_environmental' or mech in ('stress_corrosion', 'hydrogen')
    if pred == 'not_identifiable':
        row('predominant_crack', 'Predominant crack', 'not_satisfied', 'No predominant crack can be identified even after re-characterization: the Part 9 '
            'procedures do not apply; damage-mechanics methods outside this Standard are needed (9.1.6(c)).', '9.1.6(c)', '457')
    elif pred == 'unknown':
        row('predominant_crack', 'Predominant crack', 'requires_review' if multiple else 'satisfied',
            ('Environmental cracks are usually multiple or branched: declare the predominant crack identified by 9.3.6 (9.1.6(c)).' if multiple else
             'Not declared; required when the cracking is multiple or branched (9.1.6(c)).'), '9.1.6(c)', '457')
    else:
        row('predominant_crack', 'Predominant crack', 'satisfied', 'Single flaw.' if pred == 'single_flaw' else
            'Predominant crack identified by the 9.3.6 characterization (9.1.6(c)).', '9.1.6(c)', '457')
    code = d.design_code
    row('design_code', 'Pressurized component to a recognized code', {'unknown': 'requires_review', 'recognized_code': 'satisfied', 'other': 'not_satisfied'}[code],
        {'unknown': 'Not declared. Part 9 covers pressure vessels, piping and tanks designed to a recognized code or industry standard (9.2.1).',
         'recognized_code': 'Declared designed to a recognized code or standard (9.2.1).',
         'other': 'Part 9 covers pressurized components designed to a recognized code or industry standard (9.2.1); this component is declared otherwise.'}[code],
        '9.2.1', '457')
    reasons = []
    if d.crack_growth == 'growth_expected' or request.remaining_life is not None:
        reasons.append('the flaw is expected to grow or its remaining life is evaluated (9.2.3(b))')
    if d.high_gradients == 'present':
        reasons.append('high gradients of stress, toughness or strength are declared at the flaw (9.2.3(c))')
    if d.creep_range == 'in_creep_range' or d.dynamic_loading == 'significant' or d.design_basis == 'other':
        reasons.append('a 9.2.2(a)–(c) condition of Levels 1 and 2 is declared not met')
    if not reasons:
        row('level3_indicated', 'Level 3 indication', 'satisfied', 'No 9.2.3 condition is declared; Level 1 or Level 2 may apply.', '9.2.3', '458', 'automatic')
    elif request.level3 is not None:
        row('level3_indicated', 'Level 3 indication', 'satisfied', 'Level 3 is indicated because ' + '; '.join(reasons) + '. The run carries the Level 3 record (9.4.4).',
            '9.2.3', '458', 'automatic')
    else:
        row('level3_indicated', 'Level 3 indication', 'requires_review', 'Level 3 is indicated because ' + '; '.join(reasons) + '. Record the Level 3 method (9.4.4).',
            '9.2.3', '458', 'automatic')
    return rows


def level2_eligibility_state(request, declarations, cross_state):
    """0.99.34 (EDR-H73): eligible / not_eligible / indeterminate for a Level 2 run; not_applicable when the run carries the Level 3
    record (9.4.4) or is declared Level 1 (9.4.2.3 has its own row)."""
    if request.level3 is not None or declarations.assessment_level == 'level_1':
        return 'not_applicable'
    return {'met': 'eligible', 'not_met': 'not_eligible'}.get(cross_state, 'indeterminate')


def summary_state(statuses):
    if 'not_satisfied' in statuses:
        return 'not_met'
    return 'met' if statuses and all(x == 'satisfied' for x in statuses) else 'incomplete'


def route_component_and_flaw(request):
    """0.99.41 (EDR-H82, review R-53/R36-04): the component and the flaw form of the route the request actually takes — never a declaration.
    Flaw form: 'surface', 'through_wall', 'embedded' or 'corner'."""
    if request.ring is not None:
        return 'cylinder (ring-stiffened)', 'surface'
    if request.nozzle is not None:
        return f'{request.nozzle.shell} with a nozzle', 'corner'
    if request.fillet is not None:
        return 'flat plate with a fillet-welded attachment', 'surface'
    hole = getattr(request, 'hole', None)
    if hole is not None:
        return 'flat plate with a hole', {'tc1': 'through_wall', 'tc2': 'through_wall', 'sc1': 'surface', 'sc2': 'corner'}[hole.shape]
    if request.embedded is not None:
        return {'plate': 'flat plate'}.get(request.embedded.component, request.embedded.component), 'embedded'
    if request.plate is not None:
        return 'flat plate', 'through_wall' if request.plate.shape == 'through_wall' else 'surface'
    if request.sphere is not None:
        return 'sphere', 'through_wall' if request.sphere.shape == 'through_wall' else 'surface'
    if request.arbitrary is not None:                                   # the eight 9B.14 families are surface cracks
        fam = request.arbitrary.family
        return 'flat plate' if fam.startswith('plate') else 'sphere' if fam.startswith('sphere') else 'cylinder', 'surface'
    if request.circumferential is not None:
        return 'cylinder', 'through_wall' if request.circumferential.shape == 'through_wall' else 'surface'
    return 'cylinder', 'through_wall' if request.crack_type == 'through_wall' else 'surface'


FLAW_FORM_WORDS = {'surface': 'a surface crack', 'through_wall': 'a through-thickness crack', 'embedded': 'an embedded crack', 'corner': 'a corner crack'}


def level2_cross_reference(request):
    """9.2.2(e)(1)(i)-(v) limits, as cross-referenced by 9.4.3.1 (literal reading).

    Limits use the source value for the request's unit system: 38 mm / 1.5 in and
    200 mm / 8 in, as printed. 0.99.41 (EDR-H82, R-53): (e)(1)(i) and the flaw-form condition of (iv) — "the crack-like flaw geometry
    can be of the surface or through-thickness type" (PDF 457) — are checked from the route actually taken. An embedded flaw does not meet
    (iv); whether a corner crack is of the surface type is not stated and is left for review. The orientation part of (v) remains the
    orientation declaration (the cylinder and sphere routes are axial or circumferential by construction); the Level 1 depth limits that
    (iv) refers to (9.4.2) do not apply to Level 2.
    """
    v = request.inputs
    si = v.unit_system == 'SI'
    unit = 'mm' if si else 'in'
    r, t, c = v.inside_radius, v.thickness, v.half_length
    thickness_limit, length_limit = (38.0, 200.0) if si else (1.5, 8.0)
    rows, states = [], []

    def check(key, title, met, detail):
        status = 'satisfied' if met else 'not_satisfied'
        reason = (f'{detail} Meets the literal cross-referenced limit.' if met else
                  f'{detail} Does not meet the limit: under the literal policy (EDR-H73) the component is not eligible for a Level 2 '
                  'Assessment; a Level 3 Assessment (9.4.4) is required. Not closable by review.')
        rows.append(('level2_'+key, title, status, reason, CROSS_REFERENCE_SOURCE))
        states.append(status)

    if request.bar is None:
        component, form = route_component_and_flaw(request)
        check('component', 'Component type · 9.2.2(e)(1)(i)', True,
              f'The route assesses a {component}; (i) limits Level 1 and, by 9.4.3.1, Level 2 to a flat plate, cylinder or sphere '
              '(an attachment, hole or nozzle is a structural discontinuity assessed under (v)).')
        if form == 'corner':
            rows.append(('level2_flaw_form', 'Flaw type · 9.2.2(e)(1)(iv)', 'requires_review',
                         'A corner crack breaks two surfaces; (iv) permits "the surface or through-thickness type" and does not state whether a '
                         'corner crack is of the surface type. Engineering review required.', CROSS_REFERENCE_SOURCE))
            states.append('requires_review')
        else:
            check('flaw_form', 'Flaw type · 9.2.2(e)(1)(iv)', form in ('surface', 'through_wall'),
                  f'The route assesses {FLAW_FORM_WORDS[form]}; (iv) permits the surface or through-thickness type.'
                  + (' An embedded flaw is assessed as embedded; no 9.3.6 recharacterization to a surface flaw is part of this assessment.'
                     if form == 'embedded' else ''))

    if request.ring is not None:
        # A cylinder, so R/t and thickness apply; the 360° crack and the ring attachment fail the literal crack-length and Lmsd rows (EDR-C66).
        check('radius_thickness', 'Radius-to-thickness ratio · 9.2.2(e)(1)(ii)', r/t >= 5,
              f'R/t = {r/t:.6g} (R inside radius, t current thickness); limit R/t ≥ 5.')
        check('wall_thickness', 'Wall thickness at the flaw · 9.2.2(e)(1)(iii)', t < thickness_limit, f't = {t:.6g} {unit}; limit t < {thickness_limit:g} {unit}.')
        check('crack_length', 'Crack length · 9.2.2(e)(1)(iv)', False, f'360° crack at the ring toe (full circumference); limit 2c ≤ {length_limit:g} {unit}.')
        check('discontinuity_distance', 'Distance to major structural discontinuity · 9.2.2(e)(1)(v)', False,
              'The crack is at the fillet weld of a ring stiffener, a major structural discontinuity (Lmsd = 0).')
        return {'rows': rows, 'state': summary_state(states)}
    if request.bar is not None:
        # The 9.2.2(e)(1) limits (R/t, wall thickness, crack length, Lmsd) are written for shells and plates (EDR-C61).
        rows.append(('level2_bar_scope', 'Level 2 limits of 9.2.2(e)(1) for a round bar or bolt', 'requires_review',
                     'The cross-referenced limits address pressure-boundary shells and plates; their meaning for a bar or bolt is not established.',
                     CROSS_REFERENCE_SOURCE))
        states.append('requires_review')
        return {'rows': rows, 'state': summary_state(states)}
    if request.nozzle is not None:
        # A nozzle corner is itself a major structural discontinuity; the crack length row does not apply to a corner crack (EDR-C57).
        if request.nozzle.shell != 'plate':
            check('radius_thickness', 'Radius-to-thickness ratio · 9.2.2(e)(1)(ii)', r/t >= 5,
                  f'R/t = {r/t:.6g} (R shell inside radius, t shell thickness); limit R/t ≥ 5.')
        check('wall_thickness', 'Wall thickness at the flaw · 9.2.2(e)(1)(iii)', t < thickness_limit, f't = {t:.6g} {unit}; limit t < {thickness_limit:g} {unit}.')
        check('discontinuity_distance', 'Distance to major structural discontinuity · 9.2.2(e)(1)(v)', False,
              'The crack is at a nozzle corner, a major structural discontinuity (Lmsd = 0).')
        return {'rows': rows, 'state': summary_state(states)}
    if request.fillet is not None:
        # Plate-like rows plus the attachment: a fillet-welded tee is itself a structural discontinuity (EDR-C70).
        check('wall_thickness', 'Wall thickness at the flaw · 9.2.2(e)(1)(iii)', t < thickness_limit, f't = {t:.6g} {unit}; limit t < {thickness_limit:g} {unit}.')
        check('crack_length', 'Crack length · 9.2.2(e)(1)(iv)', 2*c <= length_limit, f'2c = {2*c:.6g} {unit}; limit 2c ≤ {length_limit:g} {unit}.')
        check('discontinuity_distance', 'Distance to major structural discontinuity · 9.2.2(e)(1)(v)', False,
              'The crack is at the weld toe of a fillet-welded attachment, a major structural discontinuity (Lmsd = 0).')
        return {'rows': rows, 'state': summary_state(states)}
    if getattr(request, 'hole', None) is not None:
        # Plate rows plus the hole: a hole is itself a major structural discontinuity (0.99.8, EDR-H47).
        check('wall_thickness', 'Wall thickness at the flaw · 9.2.2(e)(1)(iii)', t < thickness_limit, f't = {t:.6g} {unit}; limit t < {thickness_limit:g} {unit}.')
        check('crack_length', 'Crack length · 9.2.2(e)(1)(iv)', 2*c <= length_limit, f'2c = {2*c:.6g} {unit}; limit 2c ≤ {length_limit:g} {unit}.')
        check('discontinuity_distance', 'Distance to major structural discontinuity · 9.2.2(e)(1)(v)', False,
              'The crack is at a hole in the plate, a major structural discontinuity (Lmsd = 0).')
        return {'rows': rows, 'state': summary_state(states)}
    arb_family = request.arbitrary.family if request.arbitrary is not None else ''
    plate_like = request.plate is not None or (request.embedded is not None and request.embedded.component == 'plate') or arb_family.startswith('plate')
    infinite_embedded = (request.embedded is not None and request.embedded.shape == 'infinite') or arb_family in ('plate_infinite', 'cyl_long_infinite')
    if plate_like:
        infinite = (request.plate is not None and request.plate.shape == 'infinite') or infinite_embedded
        check('wall_thickness', 'Wall thickness at the flaw · 9.2.2(e)(1)(iii)', t < thickness_limit, f't = {t:.6g} {unit}; limit t < {thickness_limit:g} {unit}.')
        if infinite:
            check('crack_length', 'Crack length · 9.2.2(e)(1)(iv)', False, f'Infinite-length crack (2c unbounded); limit 2c ≤ {length_limit:g} {unit}.')
        else:
            check('crack_length', 'Crack length · 9.2.2(e)(1)(iv)', 2*c <= length_limit, f'2c = {2*c:.6g} {unit}; limit 2c ≤ {length_limit:g} {unit}.')
        return {'rows': rows, 'state': summary_state(states)}
    check('radius_thickness', 'Radius-to-thickness ratio · 9.2.2(e)(1)(ii)', r/t >= 5,
          f'R/t = {r/t:.6g} (R inside radius, t current thickness); limit R/t ≥ 5.')
    check('wall_thickness', 'Wall thickness at the flaw · 9.2.2(e)(1)(iii)', t < thickness_limit,
          f't = {t:.6g} {unit}; limit t < {thickness_limit:g} {unit}.')
    if request.crack_length == 'infinite' or infinite_embedded:
        check('crack_length', 'Crack length · 9.2.2(e)(1)(iv)', False,
              f'Infinite-length crack (2c unbounded); limit 2c ≤ {length_limit:g} {unit}.')
    elif (request.circumferential is not None and request.circumferential.shape == '360') or (request.sphere is not None and request.sphere.shape == '360') or arb_family.endswith('360'):
        check('crack_length', 'Crack length · 9.2.2(e)(1)(iv)', False,
              f'360° circumferential crack (full circumference); limit 2c ≤ {length_limit:g} {unit}.')
    else:
        check('crack_length', 'Crack length · 9.2.2(e)(1)(iv)', 2*c <= length_limit,
              f'2c = {2*c:.6g} {unit}; limit 2c ≤ {length_limit:g} {unit}.')
    distance = request.applicability.declarations.discontinuity_distance
    required = 1.8*math.sqrt(2*r*t)
    if distance is None:
        rows.append(('level2_discontinuity_distance', 'Distance to major structural discontinuity · 9.2.2(e)(1)(v)',
                     'requires_review', f'Lmsd not recorded. Limit Lmsd ≥ 1.8√(Dt) = {required:.6g} {unit} with D = 2R.',
                     CROSS_REFERENCE_SOURCE))
        states.append('requires_review')
    else:
        check('discontinuity_distance', 'Distance to major structural discontinuity · 9.2.2(e)(1)(v)', distance >= required,
              f'Lmsd = {distance:.6g} {unit}; limit Lmsd ≥ 1.8√(Dt) = {required:.6g} {unit} with D = 2R.')
    return {'rows': rows, 'state': summary_state(states)}


def enforce_declared_scope(request):
    screening = evaluate_applicability(request)
    # Existing numerical provider validators retain their precise errors/classes.
    blockers = [r for r in screening['checks'] if r['status'] == 'not_satisfied'
                and r['kind'] in ('declaration', 'engineering_review')]
    if blockers:
        raise ValueError('Applicability check not satisfied: '+ '; '.join(f"{r['title']}: {r['reason']}" for r in blockers))
