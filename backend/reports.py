"""Reports render saved evidence only; opening a report never reruns the engine."""
from html import escape

from .ffs.fad_points import interior_point
from .report_qualification import qualification_table

RUN_REPORT_VERSION = '1.5.0'  # 1.5.0: the crack-front interior maximum table (0.99.41, R-52); 1.4.0: LBB limitations, leak rate and STEP 6 declarations (0.99.20); 1.3.0: Eq. 9B.188 pressure terms (a/Ro) and no-crack-face-pressure note for the outside families (0.99.5); 1.2.1: the rendition line names the issued package (0.99.2, R-17); 1.2.0: issuance line (0.99.0); 1.1.0: source and method qualification block (0.96.1, E-03)


# Display labels for recorded paired reference-stress evidence; keys stay as archived.
REFERENCE_LABELS = {
    'pm': 'Primary membrane stress, Pm (9C.48)', 'pb': 'Primary bending stress, Pb (9C.49)',
    'lambda_a': 'Shell parameter, λa (9C.19)', 'mt': 'Through-wall correction, Mt(λa) (9C.8)',
    'ms': 'Surface correction, Ms (9C.18)', 'alpha': 'Flaw parameter, α (9C.86)',
    'g': 'Bending parameter, g (9C.32)', 'sigma_ref': 'Reference stress, σref (9C.85)',
    'f_ref': 'Heavy-wall geometry factor, F_ref (Table 9C.2)', 'pressure': 'Internal pressure, p'}
HEAVY_LABELS = {**REFERENCE_LABELS, 'sigma_ref': 'Reference stress, σref = F_ref·p (9C.124)'}


def eligibility_rows(summary):
    # Registers before 0.6.0 recorded no Part 9 eligibility summary; nothing is inferred.
    if not summary:
        return []
    word = lambda value: value.replace('_', ' ')
    return [('Part 9 9.2.2(a)–(d) declarations', word(summary['part_9_2_2_a_to_d'])),
            ('Literal 9.4.3.1 → 9.2.2(e)(1) limits', word(summary['literal_9_4_3_1_cross_reference'])),
            *([('Level 2 eligibility', word(summary['state']) + ('; Level 3 required' if summary.get('required_level') == 3 else ''))] if summary.get('state') else []),
            ('Level 2 cross-reference interpretation', word(summary['interpretation'])+'. '+summary['note'])]


def text(value):
    return escape(str(value), quote=True)


def number(value):
    return f'{value:.9g}'


def table(headers, rows, *, numeric_columns=(), class_name=''):
    head = ''.join(f'<th>{text(h)}</th>' for h in headers)
    body = ''.join('<tr>'+''.join(
        f'<td class="numeric">{text(cell)}</td>' if index in numeric_columns else f'<td>{text(cell)}</td>'
        for index, cell in enumerate(row))+'</tr>' for row in rows)
    return f'<table class="{text(class_name)}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


REPORT_STYLE = ('.review-line{margin:6px 0 14px;font-size:13px}.review-line .ok{color:#1f8a4c}.review-line .warn{color:#c2410c}'
                '.comments-appendix{margin:18px 0}.comments-appendix ol{padding-left:18px}.comments-appendix li{margin:8px 0}.comments-appendix .comment-body{margin:2px 0}'
                '.comments-appendix .comment-reply{margin:2px 0 2px 14px;color:#6e6e73}.comments-appendix .comment-resolved{margin:2px 0;color:#1f8a4c}.comments-appendix .comment-open{margin:2px 0;color:#c2410c}') + '''body{font:14px/1.6 BlinkMacSystemFont,-apple-system,'SF Pro Text','Helvetica Neue','Segoe UI',Helvetica,Arial,sans-serif;color:#1d1d1f;background:#f5f5f7;margin:0;-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
main{max-width:1050px;padding:48px 56px;margin:24px auto;background:white;box-shadow:0 1px 2px #0000000d,0 18px 44px -14px #00000024}h1{font-size:30px;line-height:1.15;letter-spacing:-.022em;margin:.2em 0}h2{font-size:18px;letter-spacing:-.012em;margin-top:36px;padding-bottom:6px;border-bottom:1.5px solid #1d1d1f}h3{font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#6e6e73}
.eyebrow{letter-spacing:.14em;font-size:11px;font-weight:600;color:#0a66ff}.notice{border:0;border-left:3px solid #c2410c;border-radius:0 8px 8px 0;background:#fff7ed;color:#3a3a3c;padding:14px 18px}
table{border-collapse:collapse;width:100%;font-size:12.5px;margin:14px 0}th,td{border-bottom:1px solid #e5e5ea;text-align:left;padding:8px 9px;vertical-align:top;overflow-wrap:anywhere;white-space:pre-wrap}th{background:#f5f5f7;color:#6e6e73;font-weight:600;font-size:11.5px;overflow-wrap:normal}
td.numeric{white-space:nowrap;overflow-wrap:normal}
.applicability-summary{table-layout:fixed}.applicability-summary th:nth-child(1){width:30%}.applicability-checks{table-layout:fixed}.applicability-checks th:nth-child(1){width:24%}.applicability-checks th:nth-child(2){width:17%}
.muted{color:#6e6e73}a{color:#0a66ff;text-decoration:none}footer{margin-top:30px;font-size:11px;color:#6e6e73;border-top:1px solid #e5e5ea;padding-top:12px}
@page{margin:16mm}@media print{body{background:white}main{margin:0;padding:0;max-width:none;box-shadow:none}.toolbar{display:none}thead{display:table-header-group}tr{break-inside:avoid}h2,h3{break-after:avoid}}'''


def report_document(title, body, *, extra_style=''):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{text(title)}</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>
{REPORT_STYLE}{extra_style}
</style></head><body><main>{body}</main></body></html>'''


def input_rows(request, result=None):
    inputs = request['inputs']
    si = inputs['unit_system'] == 'SI'
    length, stress, temperature, toughness = ('mm', 'MPa', '°C', 'MPa√m') if si else ('in', 'psi', '°F', 'psi√in')
    loading = (result or {}).get('primary_loading')
    input_rows = []
    for key, value in inputs.items():
        if key == 'unit_system':
            continue
        unit = length if key in ('inside_radius', 'thickness', 'depth', 'half_length') else stress
        if key == 'temperature':
            unit = temperature
        elif key == 'toughness':
            unit = toughness
        if isinstance(value, list):
            unused = (' (stored, unused by the circumferential crack)' if request.get('circumferential') else
                      ' (stored, unused by the sphere crack)' if request.get('sphere') else
                      ' (stored, unused by the plate crack)' if request.get('plate') else
                      ' (stored, unused by the embedded crack)' if request.get('embedded') else
                      ' (stored, unused by the nozzle corner crack)' if request.get('nozzle') else
                      ' (stored, unused by the bar or bolt crack)' if request.get('bar') else
                      ' (stored, unused by the ring-stiffened crack)' if request.get('ring') else
                      ' (stored, unused by the fillet-weld crack)' if request.get('fillet') else '')
            input_rows.extend((f'Primary stress σ{i}{unused}', number(v), unit) for i, v in enumerate(value))
        else:
            label = key.replace('_', ' ').capitalize()
            if key == 'pressure' and request.get('ring'):
                label = 'Internal pressure p (Eq. 9B.226/9B.227)'
            if key == 'thickness' and request.get('bar'):
                label = 'Bar diameter D = 2Ro (2Rth for a bolt)'
            if key == 'depth' and request.get('nozzle'):
                label = 'Corner crack radius a (nozzle)'
            if key == 'thickness' and request.get('nozzle'):
                label = 'Shell thickness t (nozzle corner)'
            if key == 'depth' and request.get('embedded'):
                label = 'Crack half-height a (embedded crack)'
            if key == 'pressure' and loading and loading['surface'] == 'outside':
                label = 'Assessment pressure (context only; crack-face pressure is zero)'
            elif key == 'pressure' and result is None:
                label = 'Recorded assessment pressure (crack-face pressure not inferred)'
            if ((key == 'toughness' and request.get('material', {}).get('mode', 'supplied') != 'supplied') or
                (key == 'residual_stress' and request.get('stress_profiles', {}).get('residual', {}).get('mode', 'uniform') != 'uniform') or
                (key == 'half_length' and request.get('crack_length') == 'infinite') or
                (key == 'depth' and request.get('crack_type') == 'through_wall') or
                (key == 'half_length' and ((request.get('circumferential') or {}).get('shape') == '360' or (request.get('sphere') or {}).get('shape') == '360')) or
                (key == 'depth' and (request.get('sphere') or {}).get('shape') == 'through_wall') or
                (request.get('fillet') and key in ('pressure', 'inside_radius')) or
                (request.get('ring') and key == 'half_length') or
                (request.get('bar') and key in ('pressure', 'half_length', 'inside_radius')) or
                (request.get('nozzle') and (key in ('pressure', 'half_length') or (key == 'inside_radius' and request['nozzle']['shell'] == 'plate'))) or
                (request.get('embedded') and (key == 'pressure' or (key == 'inside_radius' and request['embedded']['component'] == 'plate')
                                              or (key == 'half_length' and request['embedded']['shape'] == 'infinite'))) or
                (request.get('plate') and (key in ('inside_radius', 'pressure') or (key == 'depth' and request['plate']['shape'] == 'through_wall')
                                           or (key == 'half_length' and request['plate']['shape'] == 'infinite')))):
                label += ' (stored, unused by active method)'
            input_rows.append((label, 'not entered (not used by this route)' if value is None else number(value), unit))
    fwj = request.get('fillet')
    if fwj:
        input_rows.append(('Fillet-weld tee-joint crack (KFWSCE1)', fwj.get('restraint', 'pin_jointed'), 'restraint'))
        input_rows += [('Weld-toe radius rw', number(fwj['weld_toe_radius']), length), ('Weld angle α', number(fwj['weld_angle_degrees']), '°'),
                       ('Attachment footprint length L', number(fwj['attachment_length']), length)]
        if fwj.get('half_width'):
            input_rows.append(('Plate half-width W', number(fwj['half_width']), length))
        input_rows += [('Membrane stress σm', number(fwj.get('membrane_stress', 0)), stress), ('Bending stress σb (tension at the toe)', number(fwj.get('bending_stress', 0)), stress),
                       ('Crack-face pressure pc', number(fwj.get('crack_face_pressure', 0)), stress), ('Tee-joint stress source', fwj.get('stress_source', ''), '')]
    rng = request.get('ring')
    if rng:
        input_rows.append(('Ring-stiffened cylinder crack (fillet-weld toes)', rng['cracks'], ''))
        input_rows += [('Ring cross-sectional area Ar', number(rng['ring_area']), length+'²'),
                       ('Axial stress at the ring, inside surface σs,ID', number(rng.get('stress_id', 0)), stress),
                       ('Axial stress at the ring, outside surface σs,OD', number(rng.get('stress_od', 0)), stress),
                       ('Ring stress source', rng.get('stress_source', ''), '')]
    bar = request.get('bar')
    if bar:
        input_rows.append(('Round bar or bolt crack (shape / loading)', f"{bar['shape']} / {bar['loading']}", ''))
        if bar['loading'] == 'force_moment':
            si = (request.get('inputs') or {}).get('unit_system') == 'SI'
            input_rows += [('Axial force F', number(bar.get('axial_force', 0)), 'N' if si else 'lbf'), ('Bending moment M', number(bar.get('bending_moment', 0)), 'N·mm' if si else 'lbf·in')]
        else:
            input_rows += [('Membrane stress σm', number(bar.get('membrane_stress', 0)), stress), ('Outer-fibre bending stress σb', number(bar.get('bending_stress', 0)), stress)]
        input_rows.append(('Bar stress source', bar.get('stress_source', ''), ''))
    noz = request.get('nozzle')
    if noz:
        input_rows.append(('Nozzle corner crack (shell / loading)', f"{noz['shell']} / {noz['loading']}", ''))
        input_rows += [('Nozzle thickness tn', number(noz['nozzle_thickness']), length), ('Nozzle diameter dn (between wall mid-planes)', number(noz['nozzle_diameter']), length)]
        if noz['loading'] == 'membrane':
            input_rows += [('Nominal membrane stress σnom', number(noz.get('nominal_stress', 0)), stress), ('Stress concentration factor ktn', number(noz.get('scf', 1)), '')]
        else:
            input_rows.extend((f'Corner stress σ{i} (x along the bisector)', number(v), stress + (f'/{length}' if i == 1 else f'/{length}^{i}' if i else '')) for i, v in enumerate(noz['stress']))
        if noz.get('reference_membrane_stress') is not None:
            input_rows.append(('Entered Pm for the reference stress', number(noz['reference_membrane_stress']), stress))
        input_rows += [('Crack-face pressure pc', number(noz.get('crack_face_pressure', 0)), stress), ('Corner stress source', noz.get('stress_source', ''), '')]
    emb = request.get('embedded')
    if emb:
        input_rows.append(('Embedded crack (component / orientation / shape / loading)', f"{emb['component']} / {emb.get('orientation', '')} / {emb['shape']} / {emb['loading']}", ''))
        input_rows.append(('Crack-centre depth from x = 0, d1', number(emb['d1']), length))
        if emb.get('half_width'):
            input_rows.append(('Plate half-width W', number(emb['half_width']), length))
        if emb.get('stress'):
            input_rows.extend((f'Embedded-crack stress σ{i} (x from the reference surface)', number(v), stress) for i, v in enumerate(emb['stress']))
        if emb['loading'] == 'membrane_bending':
            input_rows += [('Membrane stress σm', number(emb.get('membrane_stress', 0)), stress), ('Bending stress σb (tension at x = t)', number(emb.get('bending_stress', 0)), stress)]
        input_rows += [('Crack-face pressure pc', number(emb.get('crack_face_pressure', 0)), stress), ('Embedded-crack stress source', emb.get('stress_source', ''), '')]
    plt = request.get('plate')
    if plt:
        input_rows.append(('Plate crack (shape / loading / restraint)', f"{plt['shape']} / {plt['loading']} / {plt.get('restraint', 'pin_jointed')}", ''))
        input_rows.append(('Plate half-width W', number(plt['half_width']) if plt.get('half_width') else 'infinite', length if plt.get('half_width') else ''))
        if plt.get('stress'):
            input_rows.extend((f'Plate stress σ{i} (from the cracked surface)', number(v), stress) for i, v in enumerate(plt['stress']))
        if plt['loading'] == 'membrane_bending':
            input_rows += [('Membrane stress σm', number(plt.get('membrane_stress', 0)), stress), ('Bending stress σb', number(plt.get('bending_stress', 0)), stress)]
        input_rows += [('Crack-face pressure pc', number(plt.get('crack_face_pressure', 0)), stress), ('Plate stress source', plt.get('stress_source', ''), '')]
    sph = request.get('sphere')
    if sph:
        input_rows.append(('Sphere crack (shape / surface / loading)', f"{sph['shape']} / {sph.get('surface', 'inside')} / {sph['loading']}", ''))
        if sph.get('stress'):
            input_rows.extend((f'Sphere stress σ{i} (from the cracked surface)', number(v), stress) for i, v in enumerate(sph['stress']))
        if sph['loading'] == 'membrane_bending':
            input_rows += [('Membrane stress σm', number(sph.get('membrane_stress', 0)), stress), ('Bending stress σb', number(sph.get('bending_stress', 0)), stress)]
        if sph.get('stress_source'):
            input_rows.append(('Sphere stress source', sph['stress_source'], ''))
    circ = request.get('circumferential')
    if circ:
        force, moment = ('N', 'N·mm') if si else ('lbf', 'lbf·in')
        input_rows.append(('Circumferential crack (shape / surface / loading)', f"{circ['shape']} / {circ['surface']} / {circ['loading']}", ''))
        input_rows.append(('Net-section axial force F', number(circ.get('axial_force', 0)), force))
        for key, label in (('moment', 'Net-section moment M'), ('moment_x', 'Net-section moment Mx'), ('moment_y', 'Net-section moment My')):
            if circ.get(key):
                input_rows.append((label, number(circ[key]), moment))
        if circ.get('axial_stress'):
            input_rows.extend((f'Axial stress σ{i} (from the cracked surface)', number(v), stress) for i, v in enumerate(circ['axial_stress']))
            input_rows.append(('Axial stress polynomial includes end-cap/axial-force stress', 'yes' if circ.get('polynomial_includes_axial', True) else 'no', ''))
            input_rows.append(('Axial stress source', circ.get('stress_source', ''), ''))
    return input_rows


def calculation_evidence(request, result):
    """Render archived calculation sections, independent of run/study identity."""
    inputs = request['inputs']
    temperature = '°C' if inputs['unit_system'] == 'SI' else '°F'
    loading = result.get('primary_loading')
    loading_note = (loading['description'] if loading else
                    'Legacy inside-surface branch: σ(x) = Σ σi (x/t)^i, x = 0 at the inside surface. '
                    'The pressure-only branch derives its loading from pressure; its stored polynomial is unused.')
    through_wall = result.get('crack_type') == 'through_wall'
    points = [(p['position'] + (f" ({p['location'].replace('_', ' ')})" if p.get('location') else ''),
               '—' if p['angle'] is None else p['angle'], number(p['kp']), number(p['k_residual']),
               number(p.get('k_secondary', 0)), number(p.get('k_sr', p['k_residual']))) for p in result['points']]
    trace = [(r['name'], r['symbol'], number(r['value']), r['unit'], r['reference']) for r in result['trace']]
    coefficients = [(p['position'], *[number(g) for g in p['gi']]) for p in result['points']]
    characterization = result.get('characterization')
    characterization_html = ''
    if characterization:
        word = lambda v: {'principal': 'perpendicular to σ1 (c = cm)', 'option_1': 'Option 1 (c = cm)',
                          'option_2': 'Option 2 (projection)'}.get(v, v)
        spec = request.get('characterization') or {}
        rows = [('Clauses applied', ', '.join(characterization['clauses'])),
                ('Equations', ', '.join(characterization['equations']) or 'None'),
                ('Measured length 2cm', number(spec.get('measured_length', 2*characterization['measured_half_length']))+' '+characterization['unit']),
                ('Length method', word(spec.get('length_method', ''))),
                *([('Flaw angle α', number(spec['alpha'])+'°'), ('σ1, σ2', number(spec['sigma1'])+', '+number(spec['sigma2'])),
                   ('Projection plane', spec.get('projection_plane', '')), ('Biaxiality B (Eq. 9.3)', number(characterization['biaxiality'])),
                   ('c / cm', number(characterization['length_ratio']))] if 'biaxiality' in characterization else []),
                ('Depth method', spec.get('depth_method', '')),
                *([('Measured depth am', number(spec['measured_depth'])+' '+characterization['unit'])] if spec.get('measured_depth') else []),
                *([('Flaw angle θ', number(spec['theta'])+'°'), ('W (Eqs. 9.6/9.7)', number(characterization['w']))] if 'w' in characterization else []),
                ('Assessment half-length c', number(characterization['half_length'])+' '+characterization['unit']),
                ('Assessment depth a', number(characterization['depth'])+' '+characterization['unit']),
                ('a/t', number(characterization['a_over_t'])), ('Category', characterization['category']),
                ('Matches entered a and c', 'Yes' if characterization['matches_inputs'] else 'No: entered dimensions were used'),
                ('Inspection / source reference', characterization.get('source') or 'Not recorded'),
                ('Notes', '\n'.join(characterization['notes']))]
        characterization_html = '<h2>Recorded flaw characterization (9.3.6)</h2>'+table(('Field', 'Recorded value'), rows)
        group = characterization.get('multiple_flaws')
        if group:
            entries = (spec.get('flaw_group') or {}).get('flaws', [])
            characterization_html += '<h3>Multiple flaws (9.3.6.5)</h3>'+table(
                ('#', 'Label', 'Plane', 'Start', '2c', 'a'),
                [(i+1, f.get('label') or '—', number(f['plane_offset']), number(f['start']), number(f['length']), number(f['depth']))
                 for i, f in enumerate(entries)], numeric_columns=(2, 3, 4, 5))
            characterization_html += table(('Resulting flaw', 'Flaws', '2c', 'a', 'Rule', 'Selected'), [
                (i+1, ', '.join(str(m+1) for m in r['members']), number(r['length']), number(r['depth']), r['rule'],
                 'Yes' if i == group['selected'] else '') for i, r in enumerate(group['groups'])], numeric_columns=(2, 3))
            characterization_html += '<p class="muted">Coplanar spacing '+number(group['coplanar_spacing'])+' '+text(group['unit'])+'. '+text(' '.join(group['notes']))+'</p>'
    pressure_evidence = result.get('pressure_solution')
    pressure_html = ''
    if pressure_evidence:
        source = pressure_evidence['source']
        pressure_html = '<h2>Recorded full pressure solution</h2>'+table(('Field', 'Recorded evidence'), [
            ('Mode / equation', pressure_evidence['mode']+' / '+pressure_evidence['equation']),
            ('Source PDF page', pressure_evidence['pdf_page']),
            ('Source PDF SHA-256', source['sha256']),
            ('Publication status', source['publication_status']),
            ('Reference-stress branch', pressure_evidence['branch']),
            ('Reference equations', ', '.join(pressure_evidence['reference_equations'])),
            ('Reference PDF pages', ', '.join(map(str, pressure_evidence['reference_pdf_pages']))),
            ('Implemented scope', pressure_evidence['scope']),
            ('Crack-face pressure', 'None: outside-surface crack (Eq. 9B.188).' if pressure_evidence['equation'] == '9B.188' else 'Already included in Eq. 9B.187; not added again.')])
        outside = pressure_evidence['equation'] == '9B.188'          # 0.99.5: the outside families' Eq. 9B.188 terms are in a/Ro with positive signs
        ratio_key, ratio_label = ('a_over_ro', 'a/Ro') if outside else ('a_over_ri', 'a/Ri')
        term_labels = (('2G0', '+2G1(a/Ro)', '+3G2(a/Ro)²', '+4G3(a/Ro)³', '+5G4(a/Ro)⁴') if outside else
                       ('2G0', '−2G1(a/Ri)', '+3G2(a/Ri)²', '−4G3(a/Ri)³', '+5G4(a/Ri)⁴'))
        for point in pressure_evidence['points']:
            pressure_html += '<h3>Pressure terms · '+text(point['position'])+'</h3>'+table(('Dimensionless term', 'Recorded value'), [
                (ratio_label, number(point[ratio_key])),
                *[(label, number(value)) for label, value in zip(term_labels, point['terms'])],
                ('Bracket sum', number(point['bracket']))], numeric_columns=(1,))
        reference = pressure_evidence['reference_stress']
        labels = HEAVY_LABELS if 'f_ref' in reference else REFERENCE_LABELS
        pressure_html += '<h3>Paired reference-stress calculation</h3>'+table(('Quantity', 'Recorded value', 'Unit'), [
            (labels.get(key, key), number(value), reference['stress_unit'] if key in ('pm', 'pb', 'sigma_ref', 'pressure') else 'ratio')
            for key, value in reference.items() if key not in ('stress_unit', 'lookup')], numeric_columns=(1,2))
        lookup = reference.get('lookup')
        if lookup:
            pressure_html += '<h3>Recorded Table 9C.2 lookup</h3>'+table(('Field', 'Recorded evidence'), [
                ('Dataset / version', lookup['dataset_id']+' / '+lookup['dataset_version']),
                ('Dataset SHA-256', lookup['dataset_sha256']), ('Column', lookup['column']),
                ('Source pages', '–'.join(map(str, lookup['source']['pdf_pages']))+' (table range)'),
                ('Publication status', lookup['source']['publication_status']),
                ('Interpolation', lookup['interpolation']), ('Verification', lookup['verification']),
                ('Requested t/Ri, a/c, a/t', ', '.join(number(lookup['requested'][k]) for k in lookup['axis_order'])),
                ('Evaluated t/Ri, a/c, a/t', ', '.join(number(lookup['evaluated'][k]) for k in lookup['axis_order']))])
            pressure_html += table(('t/Ri', 'a/c', 'a/t', 'Printed F_ref', 'PDF page', 'Weight'), [
                (*map(number, corner['ratios']), number(corner['f_ref']), corner['pdf_page'], number(corner['weight']))
                for corner in lookup['corners']], numeric_columns=(0, 1, 2, 3, 5), class_name='coefficient-lookup-table')
    limitations = ''.join(f'<li>{text(item)}</li>' for item in result['limitations'])
    lbb = result.get('lbb')
    lbb_html = ''
    if lbb:
        step2, crit, flaw = lbb['steps']['step_2'], lbb.get('leak_area_critical'), lbb['lbb_flaw']
        comparison = lbb['steps']['step_4'].get('comparison')
        rows = [('LBB flaw (Eq. 9.21)', f"c_LBB = {number(flaw['half_length'])} {lbb['length_unit']}; Lr = {number(flaw['lr'])}; "
                                        f"{flaw['fad_status'].replace('_', ' ')}"),
                ('STEP 1 · initial flaw', lbb['steps']['step_1']['status'].replace('_', ' ') + ' — ' + lbb['steps']['step_1']['note']),
                ('STEP 2 · critical through-wall half-length', (f"{number(step2['critical_half_length'])} {lbb['length_unit']}" if step2['critical_half_length']
                                                                 else step2['status'].replace('_', ' ')) + ' — ' + step2['note']),
                ('STEP 3 · leak area at critical length', f"{number(crit['leak_area'])} {lbb['area_unit']} ({'plasticity-corrected' if crit['plasticity_applied'] else 'elastic'}, smaller surface)"
                 if crit else 'Not determined'),
                ('Leak area at c_LBB', f"{number(lbb['leak_area_lbb_flaw']['leak_area'])} {lbb['area_unit']}"),
                ('STEP 4 · detectability', (f"Leak area at critical length versus detectable {number(comparison['detectable_area'])} {lbb['area_unit']}: "
                                            f"{comparison['criterion'].replace('_', ' ')}. " if comparison else '') + lbb['steps']['step_4']['note']),
                ('Loading basis', lbb.get('loading_basis', ''))]
        s4 = lbb['steps'].get('step_4_leak_rate')        # 0.99.20 (EDR-H59)
        if s4:
            rows.append(('STEP 4 · leak rate (9.5.2.6)', (f"{number(s4['leak_rate'])} versus detectable {number(s4['detectable_leak_rate'])} {s4['unit']}: "
                                                          f"{s4['status'].replace('_', ' ')} · {s4['basis']}. " if s4.get('leak_rate') is not None and s4.get('detectable_leak_rate') is not None
                                                          else '') + s4['note']))
        if lbb.get('critical_leak_length'):
            rows.append(('Critical leak length (9.5.2.7)', lbb['critical_leak_length']['note']))
        limits = (''.join(f"<li>{text(item['statement'])} — {text(item['status'].replace('_', ' '))}</li>" for item in lbb['limitations'])
                  if isinstance(lbb.get('limitations'), list) else ''.join(f'<li>{text(item)}</li>' for item in lbb.get('limitations_not_evaluated', [])))
        lbb_html = ('<h2>Leak-before-break · 9.5.2</h2><p>Numerical steps only; leak-before-break is not concluded.</p>'
                    + table(('Item', 'Recorded result'), rows)
                    + '<h3>Limitations (9.5.2.2)</h3><ul>' + limits + '</ul>')
    rl = result.get('remaining_life')
    if rl:
        st = rl['steps']
        s6 = st['step_6']
        cmp_ = s6['comparison']
        law = rl.get('law') or {}
        tl = rl.get('time_law') or {}
        rows = [('Mechanism', f"{rl['mechanism_name']} ({rl['clauses']})"),
                ('STEP 1 · initial size', st['step_1']['status'].replace('_', ' ') + ' — ' + st['step_1']['note']),
                ('STEP 2 · data source', st['step_2']['data_basis']), ('STEP 2 · environment', st['step_2']['environment']),
                *([('Cyclic law', (f"{law['law']} (9F.5, custom constants: " + ', '.join(f'{k} {v}' for k, v in law['annex_law'].items() if k != 'law' and v is not None) + f") · rate in {law['rate_unit']}"
                                   if law.get('annex_law') else
                                   f"{law['law']} · C = {number(law['c'])} {law['rate_unit']} · n = {number(law['n'])} · threshold {law['threshold_mode']}"
                                   + (f" {number(law['threshold'])}" if law.get('threshold') is not None and law['threshold_mode'] == 'constant' else '')))] if law else []),
                *([('Time-dependent law', f"Eq. {tl['equation']} · D = {number(tl['d'])} {tl['rate_unit']} · n = {number(tl['n'])} · Kth = {number(tl['k_threshold'])} · "
                    f"K upper = {number(tl['k_upper'])} {tl['k_unit']} ({tl['k_upper_basis']}) · sustained factor {number(tl['sustained_load_factor'])} · "
                    f"elapsed {number(tl['elapsed_hours'])} h")] if tl else []),
                *([('Cycle duration (stress-corrosion term)', f"{number(rl['cycle_period_hours'])} h")] if rl.get('cycle_period_hours') else []),
                ('STEP 3 · future conditions', st['step_3']['future_conditions']), ('STEP 3 · loading model', st['step_3']['loading']),
                ('STEP 4', st['step_4']['note']),
                ('STEP 5 · stop', f"{rl['stop'].replace('_', ' ')} — {st['step_5']['basis']}"),
                ('Initial / final a, c', f"{number(rl['initial']['a'])}, {number(rl['initial']['c'])} → {number(rl['final']['a'])}, {number(rl['final']['c'])} {rl['length_unit']}"),
                ('STEP 6 · life', f"{number(s6['life'])} {rl['life_unit']} · {s6['status'].replace('_', ' ')}"
                 + (f" · required {number(cmp_['required'])} × margin {number(cmp_['margin'])}: {cmp_['criterion'].replace('_', ' ')} (numerical)" if cmp_ else '')),
                ('STEP 6 · monitoring', s6['monitoring']), ('STEP 7', st['step_7']['note']),
                ('Workflow version', rl['workflow_version'])]
        lbb_html += ('<h2>Remaining life · 9.5.1</h2><p>Numerical growth steps only; the remaining-life disposition is not evaluated.</p>'
                     + table(('Item', 'Recorded result'), rows)
                     + table((f"Life ({rl['life_unit']})", f"a ({rl['length_unit']})", f"c ({rl['length_unit']})", 'Lr', 'FAD'),
                             [(number(h['cycles']), number(h['a']), number(h['c']), number(h['lr']) if h.get('lr') is not None else '—',
                               (h.get('fad_status') or ('limit step' if h.get('stop_step') else '—')).replace('_', ' ')) for h in rl['history']],
                             numeric_columns=(0, 1, 2, 3), class_name='coefficient-lookup-table')
                     + '<h3>STEP 6 conditions</h3><ul>' + ''.join(f'<li>{text(item["statement"] + " — " + item["status"].replace("_", " ")) if isinstance(item, dict) else text(item)}</li>'
                                                                  for item in (s6.get('conditions') if s6.get('conditions') is not None else s6.get('conditions_not_evaluated', [])))
                     + ''.join(f'<li>{text(item)}</li>' for item in rl['notes']) + '</ul>')
    if result.get('crack_type') == 'through_wall':
        coefficient_note = ('Through-wall crack: Tables 9B.6/9B.7 G0, G1, Gp at the inside (base) and outside (edge) surfaces; '
                            + ('Eq. 9B.159 includes crack-face pressure.' if result['primary_loading']['equation'] == '9B.159'
                               else 'Eq. 9B.157 adds crack-face pressure to σm.'))
    elif result.get('crack_length') == 'infinite':
        coefficient_note = ('Infinite-length crack: Table 9B.10 G0–G4 at the deepest point, reported as the base position. '
                            + ('Eq. 9B.176 includes crack-face pressure.' if result['method'] == 'KCSCLL1' else 'Eq. 9B.178 adds crack-face pressure to σ0.'))
    elif pressure_evidence:
        coefficient_note = 'Full Eq. 9B.187 uses G0–G4 at the base and edge; crack-face pressure is already included.'
    else:
        coefficient_note = 'Only G0 is used in the pressure-only KCSCLE1 branch; other entries in that branch are placeholders.'
    provider = result.get('coefficient_provenance')
    provider_html = ''
    screening = result.get('applicability')
    applicability_html = '<h2>Applicability</h2><p>This archived engine did not record structured applicability checks. No review status has been inferred.</p>'
    if screening:
        applicability_html = '<h2>Applicability screening</h2><p>'+text(screening['scope'])+'</p>'
        applicability_html += table(('Field', 'Recorded value'), [
            ('Register version', screening['register_version']),
            ('Status', screening['status'].replace('_', ' ').capitalize()),
            ('Complete assessment', 'No'), ('Scope fingerprint', screening['scope_fingerprint']),
            *eligibility_rows(screening.get('level_2_eligibility'))], class_name='applicability-summary')
        applicability_html += table(('Check / type', 'Status', 'Requirement, source and review evidence'), [
            (r['title']+'\nType: '+r['kind'].replace('_', ' '), r['status'].replace('_', ' ').capitalize(),
             r['reason']+' '+r.get('requirement', '')+'\nSource: '+r['reference']+
             ('\nReviewer: '+r['reviewer'] if r.get('reviewer') else '')+
             ('\nEvidence: '+r['evidence'] if r.get('evidence') else '')+
             ('\nBound scope: '+r['bound_scope'] if r.get('bound_scope') else '')) for r in screening['checks']],
             class_name='applicability-checks')
        applicability_html += '<p>Review names and evidence are user-entered records, not authenticated approval signatures. Full governing-source requirements remain open.</p>'
    property_html = ''
    for title, record_data in [('Resolved toughness method', result.get('material')),
                               ('Residual stress method', result.get('stress_profiles', {}).get('residual')),
                               ('Secondary stress method', result.get('stress_profiles', {}).get('secondary'))]:
        if record_data:
            rows = []
            items = []
            for key, value in record_data.items():
                # Nested evidence (for example the Annex 9D record) is listed field by field.
                if isinstance(value, dict):
                    items.extend((key+' · '+sub, subvalue) for sub, subvalue in value.items())
                else:
                    items.append((key, value))
            for key, value in items:
                if value is None:
                    display = 'Not supplied'
                elif isinstance(value, bool):
                    display = 'Yes' if value else 'No'
                elif isinstance(value, list):
                    display = ', '.join(number(v) if isinstance(v, (int, float)) else str(v) for v in value)
                elif isinstance(value, (float, int)):
                    display = number(value)
                    if key in ('reference_temperature', 'assessment_temperature'):
                        display += ' ' + record_data.get('temperature_unit', temperature)
                else:
                    display = value
                rows.append((key.replace('_', ' ').capitalize(), display))
            property_html += '<h2>'+text(title)+'</h2>'+table(('Field', 'Resolved value / evidence'), rows)
    if provider and provider['mode'] in ('table_9b_6_7', 'table_9b_8_9'):
        circ = provider['mode'] == 'table_9b_8_9'                       # 0.99.7: circumferential through-wall KCTCC1/2 (Tables 9B.8/9B.9, G0/G1/G5)
        solution = result.get('through_wall_solution', {})
        reference = solution.get('reference_stress', {})
        third = 'G5' if circ else 'Gp'
        provider_html = '<h2>Through-wall crack influence coefficients</h2>'+table(('Field', 'Recorded value'), [
            ('Mode', 'Automatic Tables 9B.8/9B.9 lookup' if circ else 'Automatic Tables 9B.6/9B.7 lookup'), ('Method', provider['method']), ('Source', provider['source']),
            ('Verification', provider['verification']), *[(key, number(value)) for key, value in provider['geometry'].items()],
            ('λ project limit', number(solution.get('lambda_max', 0)))])
        provider_html += table(('Surface', 'Table', 't/Ri', 'Label', 'PDF page', 'Weight', 'G0', 'G1', third), [
            (lookup['surface'], lookup['table'], number(corner['t_over_ri']), corner['label'], corner['pdf_page'], number(corner['weight']),
             number(corner['G0']), number(corner['G1']), number(corner[third]))
            for lookup in provider['through_wall_lookup'] for corner in lookup['corners']],
            numeric_columns=(2, 4, 5, 6, 7, 8), class_name='coefficient-lookup-table')
        su = reference.get('stress_unit', '')
        extra = ([('Z (9C.52)', number(reference.get('z', 0))), ('θ, α (9C.55/9C.56)', number(reference.get('theta', 0))+', '+number(reference.get('alpha', 0)))]
                 + ([('U (9C.99/9C.100 at a/t = 1)', number(reference['u']))] if reference.get('u') is not None else [])
                 + ([('σgb (9B.175)', number(reference['sigma_gb'])+' '+su)] if reference.get('sigma_gb') else [])) if circ else [('Mt (9C.8)', number(reference.get('mt', 0)))]
        provider_html += '<h3>Reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Equations', ', '.join(reference.get('equations', []))), ('Pm', number(reference.get('pm', 0))+' '+su),
            ('Pb', number(reference.get('pb', 0))+' '+su), *extra,
            ('σref', number(reference.get('sigma_ref', 0))+' '+su),
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] in ('table_9b_11', 'table_9b_14_15'):
        lookup = provider['table_lookup']
        solution = result.get('circumferential_solution', {})
        reference = solution.get('reference_stress', {})
        su = solution.get('stress_unit', '')
        provider_html = '<h2>Circumferential crack influence coefficients</h2>'+table(('Field', 'Recorded value'), [
            ('Mode', f"Automatic Table {lookup['table']} lookup"), ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')}"),
            ('Shape / surface / loading', f"{solution.get('shape', '')} / {solution.get('surface', '')} / {solution.get('loading', '')}"),
            ('Source', provider['source']), ('Verification', provider['verification']), ('Dataset SHA-256', lookup['dataset_sha256']),
            ('Interpolation', lookup['interpolation']),
            *[(key, number(value)) for key, value in provider['geometry'].items() if value is not None],
            *([('Q (Eq. 9B.15)', number(solution['q']))] if solution.get('q') is not None else []),
            *([('Printed label discrepancies (EDR-A17)', str(len(lookup['label_discrepancies'])) + ' in the table; ratios from the block sequence')]
              if lookup.get('label_discrepancies') else [])])
        if lookup['table'] == '9B.11':
            provider_html += table(('t/Ri', 'a/t', 'PDF page', 'Weight', 'G0', 'G1', 'G2', 'G3', 'G4'), [
                (number(c['t_over_ri']), number(c['a_over_t']), c['pdf_page'], number(c['weight']), *map(number, c['g'])) for c in lookup['corners']],
                numeric_columns=range(9), class_name='coefficient-lookup-table')
        else:
            provider_html += table(('t/Ri', 'a/c', 'a/t', 'PDF page', 'Weight'), [
                (*map(number, c['ratios']), c['pdf_page'], number(c['weight'])) for c in lookup['corners']],
                numeric_columns=range(5), class_name='coefficient-lookup-table')
        keys = ('G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6') if lookup['table'] != '9B.11' else ('G0', 'G1', 'G2', 'G3', 'G4')
        provider_html += '<h3>Crack-front points</h3>'+table(('Point', *keys, 'KP', 'KR', 'KS'), [
            (pt['position'] + (' (edge)' if pt['position'] == solution.get('edge_tip') else ' (base)' if pt['position'] == 'deepest' else ''),
             *[number(pt['g'][k]) for k in keys], number(pt['kp']), number(pt['k_residual']), number(pt.get('k_secondary', 0)))
            for pt in solution.get('points', [])], numeric_columns=range(1, len(keys)+4), class_name='coefficient-lookup-table')
        provider_html += f"<p>K in {text(solution.get('k_unit', ''))}.</p>"
        provider_html += '<h3>Paired reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Stress-intensity equation', 'Eq. '+solution.get('k_equation', '')), ('Reference-stress branch', reference.get('branch', '')),
            ('Equations', ', '.join(reference.get('equations', []))),
            *[(key, number(value) + ('' if key in ('z', 'u', 'alpha', 'tau', 'A', 'psi', 'theta', 'beta', 'weight') else ' '+su))
              for key, value in reference.items() if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'fillet_solution':
        solution = result.get('fillet_solution', {})
        reference = solution.get('reference_stress', {})
        su, lu = solution.get('stress_unit', ''), solution.get('length_unit', '')
        provider_html = '<h2>Fillet-weld tee-joint crack solution</h2>'+table(('Field', 'Recorded value'), [
            ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')}"),
            ('Coefficients', provider['table']), ('Source', provider['source']), ('Verification', provider['verification']),
            ('Weld-toe radius rw / weld angle α', f"{number(solution.get('weld_toe_radius', 0))} {lu} / {number(solution.get('weld_angle_degrees', 0))}°"),
            ('Attachment length L', number(solution.get('attachment_length', 0)) + ' ' + lu),
            ('Plate half-width W', (number(solution['half_width']) + ' ' + lu) if solution.get('half_width') else 'Infinite (fw = 1)'),
            ('σm / σb', f"{number(solution.get('membrane_stress', 0))} / {number(solution.get('bending_stress', 0))} {su}"),
            ('Restraint', solution.get('restraint', '')), ('Q / fw', f"{number(solution.get('q', 0))} / {number(solution.get('fw', 0))}"),
            *[(key, number(value)) for key, value in provider['geometry'].items()]])
        provider_html += '<h3>Crack-front points</h3>'+table(('Point', 'Mkm', 'Mkb', 'Mm', 'Mb', 'KP', 'KR', 'KS'), [
            (pt['position'], number(pt['mkm']['mk']), number(pt['mkb']['mk']), number(pt['mm']), number(pt['mb']),
             number(pt['kp']), number(pt['k_residual']), number(pt.get('k_secondary', 0)))
            for pt in solution.get('points', [])], numeric_columns=(1, 2, 3, 4, 5, 6, 7), class_name='coefficient-lookup-table')
        provider_html += f"<p>K in {text(solution.get('k_unit', ''))}.</p>"
        provider_html += '<h3>Reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Branch', reference.get('branch', '')), ('Equations', ', '.join(reference.get('equations', []))),
            *[(key, number(value) + (' '+su if key in ('pm', 'pb', 'sigma_ref') else '')) for key, value in reference.items()
              if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'ring_solution':
        solution = result.get('ring_solution', {})
        reference = solution.get('reference_stress', {})
        su, lu = solution.get('stress_unit', ''), solution.get('length_unit', '')
        pt = (solution.get('points') or [{}])[0]
        provider_html = '<h2>Ring-stiffened cylinder crack solution</h2>'+table(('Field', 'Recorded value'), [
            ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')}"),
            ('Cracks', solution.get('cracks', '')), ('Coefficients', provider['table']), ('Source', provider['source']), ('Verification', provider['verification']),
            ('Ring cross-sectional area Ar', number(solution.get('ring_area', 0)) + ' ' + lu + '²'),
            ('Ring surface stresses σs,ID / σs,OD', f"{number(solution.get('stress_id', 0))} / {number(solution.get('stress_od', 0))} {su}"),
            *[(key, number(value)) for key, value in provider['geometry'].items()],
            ('Mp (Table 9B.21) / residual G0', f"{number(pt.get('mp', 0))} / {number(pt.get('g0_residual', 0))}"),
            ('KP / KR / KS', f"{number(pt.get('kp', 0))} / {number(pt.get('k_residual', 0))} / {number(pt.get('k_secondary', 0))} {text(solution.get('k_unit', ''))}")])
        provider_html += '<h3>Reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Equations', ', '.join(reference.get('equations', []))),
            *[(key, number(value) + (' '+su if key in ('pm', 'pb', 'sigma_mc', 'sigma_m_eq', 'sigma_ref') else '')) for key, value in reference.items()
              if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'bar_solution':
        solution = result.get('bar_solution', {})
        reference = solution.get('reference_stress', {})
        su, lu = solution.get('stress_unit', ''), solution.get('length_unit', '')
        pt = (solution.get('points') or [{}])[0]
        provider_html = '<h2>Round bar or bolt crack solution</h2>'+table(('Field', 'Recorded value'), [
            ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')}"),
            ('Shape / loading', f"{solution.get('shape', '')} / {solution.get('loading', '')}"),
            ('Equations', provider['table']), ('Source', provider['source']), ('Verification', provider['verification']),
            ('Radius (D/2)', number(solution.get('radius', 0)) + ' ' + lu),
            ('σm / σb', f"{number(solution.get('membrane_stress', 0))} / {number(solution.get('bending_stress', 0))} {su}"),
            *[(key, number(value)) for key, value in (pt.get('factors') or {}).items()],
            ('KP / KR / KS', f"{number(pt.get('kp', 0))} / {number(pt.get('k_residual', 0))} / {number(pt.get('k_secondary', 0))} {text(solution.get('k_unit', ''))}")])
        provider_html += '<h3>Reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Equations', ', '.join(reference.get('equations', []))),
            *[(key, number(value) + (' '+su if key in ('pm', 'pbg', 'nr', 'mr', 'sigma_ref') else '')) for key, value in reference.items()
              if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'nozzle_solution':
        solution = result.get('nozzle_solution', {})
        reference = solution.get('reference_stress', {})
        su, lu = solution.get('stress_unit', ''), solution.get('length_unit', '')
        provider_html = '<h2>Nozzle corner crack solution</h2>'+table(('Field', 'Recorded value'), [
            ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')}"),
            ('Shell / loading', f"{solution.get('shell', '')} / {solution.get('loading', '')}"),
            ('Equations', provider['table']), ('Source', provider['source']), ('Verification', provider['verification']),
            ('Nozzle thickness tn', number(solution.get('nozzle_thickness', 0)) + ' ' + lu),
            ('Nozzle diameter dn (between wall mid-planes)', number(solution.get('nozzle_diameter', 0)) + ' ' + lu),
            *([('σnom / ktn', f"{number(solution.get('nominal_stress', 0))} {su} / {number(solution.get('scf', 1))}")] if solution.get('loading') == 'membrane' else []),
            *[(key, number(value)) for key, value in provider['geometry'].items()]])
        provider_html += '<h3>Crack-front points</h3>'+table(('Point', 'Factors', 'KP', 'KR', 'KS'), [
            (pt['position'], ', '.join(f'{k} {number(v)}' for k, v in pt['factors'].items() if isinstance(v, (int, float))) or
             ', '.join(number(v) for v in pt['factors'].get('terms', [])), number(pt['kp']), number(pt['k_residual']), number(pt.get('k_secondary', 0)))
            for pt in solution.get('points', [])], numeric_columns=(2, 3, 4), class_name='coefficient-lookup-table')
        provider_html += f"<p>K in {text(solution.get('k_unit', ''))}.</p>"
        provider_html += '<h3>Reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Equations', ', '.join(reference.get('equations', []))), ('Pm basis', reference.get('pm_basis', '')),
            *[(key, number(value) + (' '+su if key in ('pm', 'sigma_ref') else '')) for key, value in reference.items()
              if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'embedded_solution':
        solution = result.get('embedded_solution', {})
        reference = solution.get('reference_stress', {})
        su = solution.get('stress_unit', '')
        provider_html = '<h2>Embedded crack solution</h2>'+table(('Field', 'Recorded value'), [
            ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')} (plate solution {solution.get('plate_solution', '')})"),
            ('Component / orientation / shape / loading', f"{solution.get('component', '')} / {solution.get('orientation', '')} / {solution.get('shape', '')} / {solution.get('loading', '')}"),
            ('Influence coefficients', provider['table']), ('Source', provider['source']), ('Verification', provider['verification']),
            ('Crack-centre depth d1', number(solution.get('d1', 0)) + ' ' + solution.get('length_unit', '')),
            ('Reversed stress field (d1/t > 0.5)', 'yes' if solution.get('reversed_field') else 'no'),
            *[(key, number(value)) for key, value in provider['geometry'].items()],
            *([('Q', number(solution['q'])), ('fw', number(solution['fw']))] if solution.get('q') is not None else []),
            ('Governing tip reported as base', solution.get('base_tip', ''))])
        provider_html += '<h3>Crack-front points</h3>'+table(('Point', 'Factors', 'KP', 'KR', 'KS'), [
            (pt['position'], ', '.join(f'{k} {number(v)}' for k, v in pt['g'].items()), number(pt['kp']), number(pt['k_residual']), number(pt.get('k_secondary', 0)))
            for pt in solution.get('points', [])], numeric_columns=(2, 3, 4), class_name='coefficient-lookup-table')
        provider_html += f"<p>K in {text(solution.get('k_unit', ''))}.</p>"
        provider_html += '<h3>Paired reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Equations', ', '.join(reference.get('equations', []))), ('Branch', reference.get('branch', '')),
            *[(key, number(value) + (' '+su if key in ('pm', 'pb', 'sigma_ref') else '')) for key, value in reference.items()
              if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'plate_solution':
        solution = result.get('plate_solution', {})
        reference = solution.get('reference_stress', {})
        su = solution.get('stress_unit', '')
        provider_html = '<h2>Plate crack solution</h2>'+table(('Field', 'Recorded value'), [
            ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')}"),
            ('Shape / loading', f"{solution.get('shape', '')} / {solution.get('loading', '')}"),
            ('Influence coefficients', provider['table']), ('Source', provider['source']), ('Verification', provider['verification']),
            ('Plate half-width W', number(solution['half_width']) + ' ' + solution.get('length_unit', '') if solution.get('half_width') else 'infinite'),
            *[(key, number(value)) for key, value in provider['geometry'].items()],
            *([('Q (Eqs. 9B.15/9B.16)', number(solution['q']))] if solution.get('q') is not None else []),
            ('fw', number(solution.get('fw', 1.0)))])
        lookup = (provider.get('table_lookup') or {}).get('table_9b_12_t_over_ri_0')
        if lookup:
            provider_html += table(('t/Ri', 'a/c', 'a/t', 'PDF page', 'Weight'), [(*map(number, c['ratios']), c['pdf_page'], number(c['weight'])) for c in lookup['corners']],
                                   numeric_columns=range(5), class_name='coefficient-lookup-table')
        provider_html += '<h3>Crack-front points</h3>'+table(('Point', 'Factors', 'KP', 'KR'), [
            (pt['position'], ', '.join(f'{k} {number(v)}' for k, v in pt['g'].items()), number(pt['kp']), number(pt['k_residual'])) for pt in solution.get('points', [])],
            numeric_columns=(2, 3), class_name='coefficient-lookup-table')
        provider_html += f"<p>K in {text(solution.get('k_unit', ''))}.</p>"
        provider_html += '<h3>Paired reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Stress-intensity equation', 'Eq. '+solution.get('k_equation', '')), ('Reference-stress branch', reference.get('branch', '')),
            ('Equations', ', '.join(reference.get('equations', []))), *([('Restraint', reference['restraint'].replace('_', ' '))] if reference.get('restraint') else []),
            *[(key, number(value) + (' '+su if key in ('pm', 'pb', 'sigma_ref') else '')) for key, value in reference.items()
              if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'weight_function':          # 0.99.9: the 9B.14 arbitrary-stress solutions
        solution = result.get('arbitrary_solution', {})
        reference = solution.get('reference_stress', {})
        su = solution.get('stress_unit', '')
        provider_html = '<h2>Arbitrary-stress solution (9B.14 weight function)</h2>'+table(('Field', 'Recorded value'), [
            ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')} ({solution.get('clause', '')})"),
            ('Family / surface', f"{solution.get('family', '')} / {solution.get('surface', '')}"),
            ('Influence coefficients', provider['table']), ('Source', provider['source']), ('Verification', provider['verification']),
            *[(key, number(value)) for key, value in provider['geometry'].items()],
            *([('Q (Eqs. 9B.15/9B.16)', number(solution['q']))] if solution.get('q') is not None else []),
            ('fw', number(solution.get('fw', 1.0))),
            ('Pm, Pb of σ(x) (Eqs. 9C.1/9C.2)', number(solution.get('pm', 0)) + ', ' + number(solution.get('pb', 0)) + ' ' + ('MPa' if su == 'MPa' else 'ksi'))])
        provider_html += '<h3>Entered stress distribution σ(x)</h3>'+table(('x/t', 'σ (' + su + ')'), [(number(x), number(s)) for x, s in solution.get('stress_points', [])],
                                                                            numeric_columns=(0, 1), class_name='coefficient-lookup-table')
        provider_html += '<h3>Crack-front points</h3>'+table(('Point', 'G0, G1', 'M1, M2, M3', 'KP', 'KR', 'KS'), [
            (pt['position'], number(pt['g0']) + ', ' + number(pt['g1']), ', '.join(number(pt['wf'][k]) for k in ('m1', 'm2', 'm3')),
             number(pt['kp']), number(pt['k_residual']), number(pt['k_secondary'])) for pt in solution.get('points', [])],
            numeric_columns=(3, 4, 5), class_name='coefficient-lookup-table')
        provider_html += f"<p>K in {text(solution.get('k_unit', ''))} (calculator units).</p>"
        provider_html += '<h3>Paired reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Stress-intensity equation', 'Eq. 9B.261'), ('Reference-stress branch', reference.get('branch', '')),
            ('Equations', ', '.join(reference.get('equations', []))),
            *[(key, number(value) + (' '+su if key in ('pm', 'pb', 'sigma_ref', 'sigma_mc', 'sigma_m_eq') else '')) for key, value in reference.items()
              if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'hole_solution':            # 0.99.8: a crack at a hole in a plate
        solution = result.get('hole_solution', {})
        reference = solution.get('reference_stress', {})
        su = solution.get('stress_unit', '')
        provider_html = '<h2>Crack at a hole in a plate</h2>'+table(('Field', 'Recorded value'), [
            ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')}"),
            ('Solution / cracks', f"{solution.get('shape', '')} / {solution.get('cracks', '')}"),
            ('Closed-form factors', provider['table']), ('Source', provider['source']), ('Verification', provider['verification']),
            ('Hole radius Rh', number(solution.get('hole_radius', 0)) + ' ' + solution.get('length_unit', '')),
            ('Plate half-width W', number(solution['half_width']) + ' ' + solution.get('length_unit', '') if solution.get('half_width') else 'wide plate (fw = 1)'),
            ('Biaxiality ratio B', number(solution.get('biaxiality', 0))),
            *[(key, number(value)) for key, value in provider['geometry'].items()],
            *([('Q (Eqs. 9B.15/9B.16)', number(solution['q']))] if solution.get('q') is not None else []),
            ('Residual / secondary membrane equivalents', number(solution.get('residual_membrane', 0)) + ' / ' + number(solution.get('secondary_membrane', 0)) + ' ' + su)])
        provider_html += '<h3>Crack-front points</h3>'+table(('Point', 'Factors', 'KP', 'KR', 'KS'), [
            (pt['position'], ', '.join(f'{k} {number(v)}' for k, v in pt['factors'].items() if isinstance(v, (int, float))), number(pt['kp']), number(pt['k_residual']), number(pt.get('k_secondary', 0)))
            for pt in solution.get('points', [])], numeric_columns=(2, 3, 4), class_name='coefficient-lookup-table')
        provider_html += f"<p>K in {text(solution.get('k_unit', ''))}.</p>"
        provider_html += '<h3>Paired reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Stress-intensity equation', 'Eq. '+solution.get('k_equation', '')), ('Reference-stress branch', reference.get('branch', '')),
            ('Equations', ', '.join(reference.get('equations', []))),
            *[(key, number(value) + (' '+su if key in ('pm', 'pb', 'sigma_ref') else '')) for key, value in reference.items()
              if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'sphere_tables':
        solution = result.get('sphere_solution', {})
        reference = solution.get('reference_stress', {})
        su = solution.get('stress_unit', '')
        lookup = provider['table_lookup']
        provider_html = '<h2>Sphere crack influence coefficients</h2>'+table(('Field', 'Recorded value'), [
            ('Mode', f"Automatic Table {provider['table']} lookup"), ('Method', f"{solution.get('method', '')} / {solution.get('reference_method', '')}"),
            ('Shape / surface / loading', f"{solution.get('shape', '')} / {solution.get('surface', '')} / {solution.get('loading', '')}"),
            ('Source', provider['source']), ('Verification', provider['verification']),
            *[(key, number(value)) for key, value in provider['geometry'].items()],
            *([('Q (Eq. 9B.15)', number(solution['q']))] if solution.get('q') is not None else [])])
        if isinstance(lookup, list):
            provider_html += table(('Table', 't/Ri row', 'PDF page', 'Weight', 'λ', 'λ limit'), [
                (lk['table'], c['label'], c['pdf_page'], number(c['weight']), number(lk['lambda']), number(lk['lambda_max'])) for lk in lookup for c in lk['corners']],
                numeric_columns=(2, 3, 4, 5), class_name='coefficient-lookup-table')
        elif lookup.get('table') == '9B.18':
            provider_html += table(('t/Ri', 'a/t', 'PDF page', 'Weight', 'G0', 'G1', 'G2', 'G3', 'G4'), [
                (number(c['t_over_ri']), number(c['a_over_t']), c['pdf_page'], number(c['weight']), *map(number, c['g'])) for c in lookup['corners']],
                numeric_columns=range(9), class_name='coefficient-lookup-table')
        else:
            provider_html += table(('t/Ri', 'a/c', 'a/t', 'PDF page', 'Weight'), [
                (*map(number, c['ratios']), c['pdf_page'], number(c['weight'])) for c in lookup['corners']],
                numeric_columns=range(5), class_name='coefficient-lookup-table')
        keys = ('G0', 'G1', 'Gp') if solution.get('shape') == 'through_wall' else ('G0', 'G1', 'G2', 'G3', 'G4')
        provider_html += '<h3>Crack-front points</h3>'+table(('Point', *keys, 'KP', 'KR'), [
            (pt['position'], *[number(pt['g'][k]) for k in keys], number(pt['kp']), number(pt['k_residual'])) for pt in solution.get('points', [])],
            numeric_columns=range(1, len(keys)+3), class_name='coefficient-lookup-table')
        provider_html += f"<p>K in {text(solution.get('k_unit', ''))}.</p>"
        provider_html += '<h3>Paired reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Stress-intensity equation', 'Eq. '+solution.get('k_equation', '')), ('Reference-stress branch', reference.get('branch', '')),
            ('Equations', ', '.join(reference.get('equations', []))),
            *[(key, number(value) + (' '+su if key in ('pm', 'pb', 'sigma_ref') else ''))
              for key, value in reference.items() if isinstance(value, (int, float)) and not isinstance(value, bool)],
            ('Calculator version', solution.get('calculator_version', ''))])
    elif provider and provider['mode'] == 'table_9b_10':
        lookup = provider['table_lookup']
        provider_html = '<h2>Infinite-length solution influence coefficients</h2>'+table(('Field', 'Recorded value'), [
            ('Mode', 'Automatic Table 9B.10 lookup'), ('Method', provider['method']), ('Source', provider['source']),
            ('Verification', provider['verification']), ('Dataset SHA-256', lookup['dataset_sha256']),
            ('Interpolation', lookup['interpolation']), *[(key, number(value)) for key, value in provider['geometry'].items()]])
        provider_html += table(('t/Ri', 'a/t', 'PDF page', 'Weight', 'G0', 'G1', 'G2', 'G3', 'G4'), [
            (*map(number, corner['ratios']), corner['pdf_page'], number(corner['weight']), *map(number, corner['value']))
            for corner in lookup['corners']], numeric_columns=(0, 1, 2, 3, 4, 5, 6, 7, 8), class_name='coefficient-lookup-table')
        solution = result.get('infinite_length_solution', {})
        reference = solution.get('reference_stress', {})
        provider_html += '<h3>Paired reference stress</h3>'+table(('Field', 'Recorded value'), [
            ('Stress-intensity equation', 'Eq. '+solution.get('k_equation', '')), ('Reference-stress branch', reference.get('branch', '')),
            ('Equations', ', '.join(reference.get('equations', []))),
            *([('F_ref (Table 9C.1)', number(reference['f_ref']))] if 'f_ref' in reference else []),
            ('σref', number(reference.get('sigma_ref', 0))+' '+reference.get('stress_unit', '')),
            ('Note', reference.get('note', '—')), ('Calculator version', solution.get('calculator_version', ''))])
    elif provider:
        provider_rows = [('Mode', provider['mode']), ('Method', provider['method']),
                         ('Source', provider['source']), ('Entered by', provider.get('entered_by', 'Automatic table lookup' if provider['mode'] == 'table_9b' else 'Published example')),
                         ('Verification', provider['verification'])]
        if 'surface' in provider:
            provider_rows.extend([('Surface', provider['surface']), ('Coefficient table', provider['table'])])
        provider_rows.extend((key, number(value)) for key, value in provider['geometry'].items())
        provider_html = '<h2>Coefficient input and geometry binding</h2>'+table(('Field', 'Recorded value'), provider_rows)
        vector_keys = [key for key in ('a0', 'a1') if provider.get(key) is not None]
        vectors = [(j, *[number(provider[key][j]) for key in vector_keys]) for j in range(7)]
        provider_html += table(('Coefficient index j', *[key.upper() for key in vector_keys]), vectors,
                               numeric_columns=range(len(vector_keys)+1))
        lookup = provider.get('lookup')
        if lookup:
            source = lookup['source']
            provider_html += '<h2>Recorded cylinder coefficient lookup</h2>'+table(('Field', 'Recorded evidence'), [
                ('Dataset', lookup['dataset_id']), ('Dataset version', lookup['dataset_version']),
                ('Dataset SHA-256', lookup['dataset_sha256']), ('Source PDF SHA-256', source['sha256']),
                ('Source pages', '–'.join(map(str, source['pdf_pages']))+' (table range)'),
                ('Publication status', source['publication_status']), ('Publication note', source['publication_note']),
                ('Interpolation', lookup['interpolation']), ('Axis convention', lookup['axis_convention']),
                ('Numerically snapped axes', ', '.join(lookup['snapped_axes']) or 'None'),
                ('Snap tolerance', f"relative {lookup['snap_tolerance']['relative']}; absolute {lookup['snap_tolerance']['absolute']}"),
                ('Verification', lookup['verification']), ('Header notes', '\n'.join(lookup['source_header_notes']))])
            provider_html += table(('Ratio', 'Requested', 'Evaluated'), [
                (key, number(lookup['requested'][key]), number(lookup['evaluated'][key])) for key in lookup['axis_order']], numeric_columns=(1,2))
            for index, corner in enumerate(lookup['corners'], 1):
                provider_html += '<h3>Coefficient corner '+str(index)+'</h3>'+table(('Field', 'Recorded value'), [
                    ('PDF page', corner['pdf_page']), ('Weight', number(corner['weight'])),
                    *[(key, number(value)) for key, value in zip(lookup['axis_order'], corner['ratios'])],
                    ('Printed radius-ratio labels', ' '.join(corner['t_over_ri_labels']))])
                provider_html += table(('Coefficient index j', 'A0', 'A1'), [
                    (j, number(corner['a0'][j]), number(corner['a1'][j])) for j in range(7)], numeric_columns=(0,1,2))
    fad = result.get('fad')
    fad_html = '<p>Current-input FAD evaluation was not requested for this saved run.</p>'
    if fad:
        def optional(value):
            return 'Pending' if value is None else number(value)
        effective_rows = [(p['position'], p['constraint'].replace('_', ' '), number(p['effective_length'])+' '+p['length_unit'],
                           number(p['phi0']), number(p['kj'])) for p in fad['points']]
        interaction_rows = [(p['position'], optional(p['x']), optional(p['xi']), optional(p['phi']), optional(p['kr'])) for p in fad['points']]
        fad_html = f"<h2>Numerical FAD envelope check</h2><p><strong>{text(fad['status'].replace('_', ' ').upper())}</strong> — {text(fad['scope'])}</p>"
        fad_html += table(('Lr', 'Lr cut-off', 'Kr boundary', 'Governing point'), [(number(fad['lr']), number(fad['lr_max']), optional(fad['kr_limit']), fad['governing_position'] or 'Not determined')], numeric_columns=(0, 1, 2))
        fad_html += table(('Point', 'Constraint', 'Effective length', 'Φ0', f"KJ ({result['sif_unit']})"), effective_rows, numeric_columns=(2, 3, 4))
        fad_html += table(('Point', 'X', 'ξ', 'Φ', 'Kr'), interaction_rows, numeric_columns=(1, 2, 3, 4))
        interior = interior_point(fad)
        if interior:                                         # 0.99.41 (R-52): the crack front's interior maximum decides the status too
            fad_html += table(('Crack-front interior maximum', 'Kr', 'Within the envelope'),
                              [(f"φ = {number(interior['angle'])}°", number(interior['kr']), 'Yes' if interior['within_envelope'] else 'No')], numeric_columns=(1,))
        fad_html += table(('Point', 'Lookup source or missing input'), [(p['position'], p['missing'] or p['xi_source']) for p in fad['points']])
        for point in fad['points']:
            lookup = point.get('xi_lookup')
            if not lookup:
                continue
            source = lookup['source']
            fad_html += '<h3>Recorded Table 9.3 lookup · '+text(point['position'])+'</h3>'
            fad_html += table(('Evidence', 'Recorded value'), [
                ('Dataset / version', lookup['dataset_id']+' / '+lookup['dataset_version']),
                ('Dataset SHA-256', lookup['dataset_sha256']),
                ('Source SHA-256', source['sha256']),
                ('Source page', source['table']+' · printed '+source['printed_page']+' · PDF '+str(source['pdf_page'])),
                ('Publication status', source['publication_status']+' · '+source['visible_footer']),
                ('Interpolation', lookup['interpolation']),
                ('Requested Lr / X', str(lookup['requested']['lr'])+' / '+str(lookup['requested']['x'])),
                ('Evaluated Lr / X', str(lookup['evaluated']['lr'])+' / '+str(lookup['evaluated']['x'])),
                ('Terminal bins used', 'Lr ≥ 2: '+str(lookup['terminal_bins_used']['lr'])+'; X ≥ 5: '+str(lookup['terminal_bins_used']['x'])),
            ])
            fad_html += table(('Corner Lr', 'Corner X', 'Printed ξ', 'Weight'),
                              [(number(c['lr']), number(c['x']), number(c['xi']), number(c['weight'])) for c in lookup['corners']],
                              numeric_columns=(0, 1, 2, 3))
        manual_rows = []
        for position in ('base', 'edge'):
            entry = (request.get('fad') or {}).get(position)
            if entry:
                manual_rows.append((position, optional(entry['xi']), optional(entry['bound_lr']), optional(entry['bound_x']), entry['source']))
        if manual_rows:
            label = 'Recorded manual ξ inputs' if (request.get('fad') or {}).get('interaction_mode') == 'manual' else 'Recorded inactive manual ξ inputs (not used)'
            fad_html += '<h3>'+label+'</h3>'+table(('Point', 'Entered ξ', 'Bound Lr', 'Bound X', 'Source'), manual_rows, numeric_columns=(1, 2, 3))
        fad_html += f"<p>{text(fad['cutoff_basis'])} {text(fad['curve_reference'])}</p>"
    return f'''{applicability_html}
<h2>Inputs · {text(inputs['unit_system'])}</h2>{table(('Input','Value','Unit'), input_rows(request, result), numeric_columns=(1,))}
<p class="muted">{text(loading_note)} Resolved method records below identify effective toughness and profiles; stored inactive scalar inputs are not used. Legacy runs without these records used supplied toughness and uniform residual stress.</p>
{property_html}
{provider_html}
{characterization_html}{pressure_html}
<h2>Partial results</h2><p>Load ratio Lr = <strong>{number(result['lr'])}</strong>. Full FFS disposition: <strong>not evaluated</strong>.</p>
{table(('Position','Angle (°)',f"Primary K ({result['sif_unit']})",f"Residual K ({result['sif_unit']})",f"Secondary K ({result['sif_unit']})",f"Combined KSR ({result['sif_unit']})"), points, numeric_columns=(1, 2, 3, 4, 5))}
{fad_html}
<h2>Calculation trace</h2>{table(('Quantity','Symbol','Value','Unit','Reference'), trace, numeric_columns=(2,3))}
<p>{text(result.get('reference_stress_basis', 'Reference stress follows the archived example branch.'))}</p>
<h2>Influence coefficients</h2>{table(('Position','G0','G1','Gp') if through_wall else ('Position','G0','G1','G2','G3','G4'), coefficients, numeric_columns=(1, 2, 3) if through_wall else (1, 2, 3, 4, 5))}
{lbb_html}
<p class="muted">{coefficient_note}</p>
<h2>Source and limitations</h2><p>{text(result['source'])}</p><p>{text(result['coefficient_source'])}</p><ul>{limitations}</ul>
'''


def comments_appendix(comments):
    from .comments import appendix_html
    return appendix_html(comments or [])


def review_line(review, saved_by=None):
    from .reviews import mark
    state = (review or {}).get('state', 'unreviewed')
    cls = 'ok' if state == 'accepted' else 'warn'
    return (f'<p class="review-line"><b class="{cls}">Engineering review: {text(mark(review))}</b>' + (f' · {text(review["notes"])}' if (review or {}).get('notes') else '')
            + (f' · Saved by {text(saved_by)}' if saved_by else '') + '</p>')


def issued_at(issuance):
    """0.99.2 (Codex R-16): the generation time printed in an issued package is the issuance time, so the canonical bytes do not drift with the clock."""
    return (issuance['created_at'][:16].replace('T', ' ') + ' UTC') if issuance else None


def issuance_line(issuance, rendition=None, canonical=True):
    """0.99.0: the ISSUED / RENDITION / SUPERSEDED line and the binding of an issued package, printed under the review line. `canonical`
    is False for a report format other than the issued package (0.99.2, Codex R-17): the line then says which package was compared."""
    if not issuance:
        return ''
    from .issuance import band_rows, mark, short
    rows = ''.join(f'<tr><th>{text(label)}</th><td>{text(value)}</td></tr>' for label, value in band_rows(issuance) if label != '__note__')
    note_text = next((value for label, value in band_rows(issuance) if label == '__note__'), '')
    if rendition is not None and not canonical:
        line = (f"RENDITION in the saved-run format — not the issued package (which is the engineering report {short(issuance['id'])}); "
                + ('a re-render of that issued package today is byte-identical to the issued bytes.' if rendition.get('identical')
                   else 'a re-render of that issued package today differs from the issued bytes.'))
    else:
        line = mark(issuance, rendition=rendition)
    return (f'<p class="review-line"><b class="ok">{text(line)}</b></p>'
            f'<details class="issuance" open><summary>Issuance</summary><table>{rows}</table><p class="muted">{text(note_text)}</p></details>')


def render_report(record, review=None, comments=(), saved_by=None, issuance=None, rendition=None):
    result, request = record['result'], record['request']
    context = record.get('context', {})
    metadata = [
        ('Run ID', record['id']), ('Saved at (UTC)', record['created_at']),
        ('Standard / edition', f"{result['standard']}:{result['edition']}"),
        ('Engine version', result['engine_version']), ('Example coefficient set', request['example_id']),
        ('Project', context.get('project_name', 'Standalone snapshot')),
        ('Draft revision', context.get('draft_revision', 'Not linked')),
        ('Calculation fingerprint', result['input_hash']),
    ]
    basis = context.get('basis', {})
    basis_rows = [(key.replace('_', ' ').capitalize(), value or 'Not recorded') for key, value in basis.items()]
    body = f'''<div class="toolbar"><a href="/">Back to workspace</a> · Use your browser’s Print / Save as PDF command.</div>
<p class="eyebrow">FFS WORKBENCH / SAVED CALCULATION RECORD</p><h1>{text(record['name'])}</h1>{review_line(review, saved_by)}{issuance_line(issuance, rendition, canonical=False)}
<p class="notice"><strong>Partial calculation — fitness-for-service acceptance NOT EVALUATED.</strong><br>
This record evaluates a selected cylinder solution branch using recorded coefficient inputs. It is not a complete Part 9 assessment. A numerical FAD comparison does not establish code applicability or equipment acceptance.</p>
<h2>Run provenance</h2>{table(('Field','Recorded value'), metadata)}
<h2>Assessment basis</h2>{table(('Field','Recorded value'), basis_rows) if basis_rows else '<p>No project basis was recorded for this standalone snapshot.</p>'}
<p class="muted">Basis statements are user-entered evidence notes; the engine has not verified them.</p>
{calculation_evidence(request, result)}{comments_appendix(comments)}{qualification_table('saved-run report', RUN_REPORT_VERSION)}<footer>Rendered from immutable saved run {text(record['id'])}. No calculation was rerun to create this report. The fingerprint identifies calculation inputs and coefficients; it is not a review signature.</footer>
'''
    return report_document(record['name']+' · Calculation record', body)
