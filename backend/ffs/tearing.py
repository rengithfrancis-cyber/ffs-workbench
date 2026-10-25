"""Level 3 (0.90.0): Method D ductile tearing (9.4.4.1(d), Figure 9.20) with Table 9F.3 / 9F.3M J-R curves, and the Level 3
record (9.4.4.1 methods, 9.4.4.2 uncertainty treatment, 9.4.4.3 documentation; EDR-C101, EDR-F05)."""
import math

from .fad_points import governing_kr
from .properties import k_from_j

# Table 9F.3 (US: °F, in, in·lb/in², (in·lb/in²)/in^nR) and 9F.3M (SI: °C, mm, kJ/m², (kJ/m²)/mm^nR); PDF 918, checked on the rendered page.
TABLE_9F3 = {
    'generic_cs_1':      ('Generic CS-1', (550, 1.0, 350, 1808, 0.277), (288, 25, 61, 129, 0.277)),
    'generic_cs_2':      ('Generic CS-2', (550, 1.0, 600, 2563, 0.274), (288, 25, 105, 185, 0.274)),
    'generic_cs_3':      ('Generic CS-3', (550, 1.0, 1050, 5400, 0.344), (288, 25, 184, 311, 0.344)),
    't304_ss':           ('T 304 SS', (75, 1.0, 6500, 32758, 0.519), (24, 25, 1138, 1070, 0.519)),
    'generic_ss_smaw':   ('Generic SS/SMAW', (550, 1.0, 990, 6033, 0.391), (288, 25, 173, 298, 0.391)),
    'generic_ss_saw':    ('Generic SS/SAW', (550, 1.0, 650, 4448, 0.431), (288, 25, 114, 193, 0.431)),
    'a508_cl3':          ('A508 Cl3', (550, 1.378, 446, 3443, 0.329), (288, 35, 78, 208, 0.329)),
    'a106_grb_nps8':     ('A106 Gr B (NPS 8 inch pipe)', (120, 0.54, 2900, 13008, 0.334), (49, 14, 508, 773, 0.334)),
    'tp304_ss_nps4':     ('TP 304 SS (NPS 4 inch pipe)', (75, 0.34, 8000, 33642, 0.435), (24, 9, 1401, 1443, 0.435)),
}
TABLE_NOTE = 'Table 9F.3/9F.3M note 1: typical values for the stated temperature and wall thickness; actual values should be used when available.'

METHODS_OUT_OF_SCOPE = {}   # 0.99.22 (EDR-H61): Method C from the engineer's FE J results (Annex 9G.4.2); Method E as a documented alternative
METHOD_NOTES = {
    'C': 'Method C builds the FAD from the engineer\'s elastic-plastic finite element J results (Annex 9G.4.2); the product evaluates STEPs 4–14 but '
         'performs no finite element analysis.',
    'E': 'Method E uses another recognized procedure (BS 7910, R-6, SSM 2008:01, WES 2805, DPFAD, EPFM J-integral, J-T); the procedure and its result are '
         'recorded as documentation; the product implements only the API 579-1 Part 9 calculation.'}


def jr_curve(spec, si):
    """(C_R, n_R, J_i, label, table row) for the request's J-R curve in the input unit system."""
    if spec.jr_source == 'table_9f3':
        name, us, sim = TABLE_9F3[spec.table_material]
        row = sim if si else us
        return row[3], row[4], row[2], f'Table {"9F.3M" if si else "9F.3"} · {name}', {'temperature': row[0], 'thickness': row[1]}
    return spec.jr_c, spec.jr_n, spec.jr_initiation, 'Supplied J-R curve', None


def extensions(spec):
    if spec.increments:
        out, total = [], 0.0
        for d in spec.increments:
            total += d
            out.append(total)
        return out
    return [spec.max_extension*k/spec.steps for k in range(1, spec.steps + 1)]


def classify(inside):
    """Figure 9.20(b) outcomes from the sequence of assessment points inside (True) or outside (False) the FAD."""
    if all(inside):
        return 'no_instability', 'All assessment points fall inside the FAD: unstable crack growth will not occur (9.4.4.1(d) STEP 4).'
    if not any(inside):
        return 'ductile_instability', 'All assessment points fall outside the FAD: ductile instability is predicted.'
    first_in = inside.index(True)
    if first_in > 0 and all(inside[first_in:]):
        return 'stable_tearing', 'The first points fall outside and the later points inside the FAD: a finite amount of stable ductile tearing occurs.'
    return 'instability_after_tearing', ('The locus leaves the FAD after points inside it: the tangency (instability) lies between the last point '
                                         'inside and the next point outside; ductile instability is predicted at that extension.')


def tearing_block(request, result, calculate_fn):
    """Method D STEP 3/4: assessment points at a_i + Δa (and c + Δa for surface and embedded flaws) with Kmat from J_R(Δa)."""
    from .models import CalculationRequest
    from pydantic import ValidationError
    spec = request.ductile_tearing
    si = request.inputs.unit_system == 'SI'
    c, n, j_i, label, table_row = jr_curve(spec, si)
    # 0.99.12 (Codex R-26, EDR-H51): the extension is bound to the crack dimension the selected solution uses. A through-wall crack (any
    # representation) has no depth in its solution: each tip extends by Δa, so c becomes c + Δa and the depth is left unchanged. A depth-only
    # extension of a through-wall crack would credit J_R without changing the crack and is refused.
    from .engine import through_wall_selected
    through_wall = through_wall_selected(request)
    if through_wall and not spec.apply_to_length:
        raise ValueError('Method D for a through-wall crack extends its length (c + Δa at each tip); the depth is not used by the through-wall '
                         'solutions. Apply the extension to the length.')
    points = []
    for da in extensions(spec):
        j = c*da**n
        k = k_from_j(j, spec.modulus, spec.poisson, si)
        data = request.model_dump()
        if not through_wall:
            data['inputs']['depth'] = request.inputs.depth + da
        if spec.apply_to_length:
            data['inputs']['half_length'] = request.inputs.half_length + da
        data['inputs']['toughness'] = k
        data['material'] = {'mode': 'supplied'}
        for key in ('ductile_tearing', 'load_cases', 'remaining_life', 'solution_selection', 'level3', 'lbb'):
            data[key] = None
        row = {'extension': da, 'depth': data['inputs']['depth'], 'half_length': data['inputs']['half_length'], 'j_r': j, 'k_mat': k}
        try:
            res = calculate_fn(CalculationRequest.model_validate(data))
        except (ValueError, ValidationError) as exc:
            row.update(blocked=str(exc)[:300])
            points.append(row)
            break
        fad = res['fad']
        kr = governing_kr(fad)                         # 0.99.41 (R-52): the whole crack front where it was evaluated
        row.update(lr=res['lr'], kr=kr, status=fad['status'], inside=fad['status'] == 'within_envelope',
                   governing_position=fad.get('governing_position'))
        points.append(row)
    evaluated = [p for p in points if 'inside' in p]
    outcome, text = classify([p['inside'] for p in evaluated]) if evaluated else ('blocked', 'No assessment point could be evaluated.')
    if any(p.get('blocked') for p in points):
        text += ' The series stopped where the extended flaw left the solution domain: ' + points[-1]['blocked']
        # 0.99.25 (Codex R-38, EDR-H64): an inside (or stable) prefix says nothing about the unassessed continuation; only a demonstrated
        # instability stands. The requested series is incomplete otherwise.
        if outcome in ('no_instability', 'stable_tearing'):
            outcome = 'incomplete_series'
            text = ('The requested crack extensions could not all be assessed: the points evaluated show no instability, but the series stopped '
                    'before its end, so no conclusion is drawn for the requested extent. ' + text)
    stable = None
    if outcome == 'stable_tearing':
        stable = next(p['extension'] for p in evaluated if p['inside'])
    unit = 'mm' if si else 'in'
    return {'method': 'D', 'jr_curve': {'source': label, 'c_r': c, 'n_r': n, 'j_initiation': j_i, 'table_row': table_row,
                                        'equation': 'J_R = C_R(Δa)^n_R (Table 9F.3 note 2)', 'j_unit': 'kJ/m²' if si else 'in·lb/in²',
                                        'note': TABLE_NOTE if spec.jr_source == 'table_9f3' else spec.basis},
            'modulus': spec.modulus, 'poisson': spec.poisson, 'conversion': 'K = (J·E/(1 − ν²))^½, Eq. 9F.36',
            'apply_to_length': spec.apply_to_length,
            'extension_applied_to': ('half-length c (through-wall crack; the depth is not used)' if through_wall else
                                     'depth a and half-length c' if spec.apply_to_length else 'depth a'),
            'length_unit': unit, 'k_unit': 'MPa√m' if si else 'psi√in',
            'points': points, 'outcome': outcome, 'outcome_text': text, 'stable_extension': stable,
            'fad': 'material-specific curve (Method B)' if request.fad_curve is not None else 'Part 9 curve, Eq. 9.22 (Method A)',
            'basis': spec.basis}


def level3_record(request, result):
    """9.4.4: the method, its consistency with the request, the uncertainty treatment (9.4.4.2) and the documentation (9.4.4.3)."""
    l3 = request.level3
    method = l3.method
    if method == 'B' and request.fad_curve is None:
        raise ValueError('Level 3 Method B needs the material-specific FAD curve (9.4.4.1(b)); enter the stress–strain data.')
    if method == 'A' and request.fad_curve is not None:
        raise ValueError('A material-specific FAD curve is Method B (9.4.4.1(b)); record the method as B.')
    if method == 'D' and request.ductile_tearing is None:
        raise ValueError('Level 3 Method D needs the ductile tearing analysis (J-R curve and crack extensions, 9.4.4.1(d)).')
    if method != 'D' and request.ductile_tearing is not None:
        raise ValueError('A ductile tearing analysis is Method D (9.4.4.1(d)); record the method as D.')
    if method == 'C' and getattr(request, 'method_c', None) is None:
        raise ValueError('Level 3 Method C needs the finite element J results of the configuration (Annex 9G.4.2).')
    if method != 'C' and getattr(request, 'method_c', None) is not None:
        raise ValueError('A J-based FAD from finite element results is Method C (9.4.4.1(c)); record the method as C.')
    if method == 'E' and not (l3.method_e_procedure or '').strip():
        raise ValueError('Level 3 Method E records the recognized procedure used, its basis and its result (9.4.4.1(e)).')
    return {'method': method, 'method_text': {'A': 'Method A: Level 2 procedure with the FAD of Figure 9.19',
                                              'B': 'Method B: Level 2 procedure with the material-specific FAD (Eqs. 9.19/9.20)',
                                              'C': 'Method C: Level 2 procedure with the J-based FAD of the configuration (Annex 9G.4.2)',
                                              'D': 'Method D: ductile tearing analysis with a J-R curve (Figure 9.20)',
                                              'E': 'Method E: another recognized procedure, documented with this record'}[method],
            **({'method_note': METHOD_NOTES[method]} if method in METHOD_NOTES else {}),
            **({'method_e_procedure': l3.method_e_procedure} if method == 'E' else {}),
            'fad_basis_for_d': l3.tearing_fad if method == 'D' else None,
            'uncertainty': {'approach': l3.uncertainty, 'reference': l3.uncertainty_reference, 'study_id': l3.study_id,
                            'clause': '9.4.4.2: a sensitivity analysis, partial safety factors or a probabilistic analysis shall be used to evaluate uncertainties in the input parameters.'},
            'documentation': l3.documentation,
            'documentation_clause': '9.4.4.3: the Engineer meets the limitations of the selected method and documents the method, assumptions, parameters, results and conclusions.',
            'not_available': METHODS_OUT_OF_SCOPE,
            'note': 'Recording a Level 3 method does not make the record acceptable; the application\'s disposition stays "not evaluated".'}
