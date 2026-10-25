"""Printable evidence from immutable studies, with no engine or schema dependency."""
from urllib.parse import quote

from .ffs.fad_points import interior_point
from .report_qualification import qualification_table
from .reports import issued_at as _issued_at, calculation_evidence, comments_appendix, input_rows, issuance_line, number, report_document, review_line, table, text


STUDY_REPORT_VERSION = '1.4.0'  # 1.4.0: the crack-front interior Kr column (0.99.41, R-52); 1.3.1: qualification time frozen to the issuance (0.99.2, R-16); 1.3.0: issuance line (0.99.0); 1.2.0: source and method qualification block (0.96.1, E-03)
STUDY_STYLE = '''
.study-overview{table-layout:fixed}.study-overview th:first-child{width:28%}
.study-case{border-top:2px solid #9db8aa;margin-top:40px;padding-top:12px}
.case-heading{font-size:24px}.case-status{font-weight:600}.case-navigation{padding-left:22px}
.record-settings{table-layout:fixed}.record-settings th:first-child{width:42%}
@media print{.study-case{break-before:page;border-top:0;padding-top:0;margin-top:0}.case-heading{break-after:avoid}}
@media screen and (max-width:720px){main{margin:0;padding:16px}.overview-scroll,.study-case{overflow-x:auto}.study-overview{min-width:650px}}
'''


def _front_kr(fad):
    """The interior crack-front maximum, or why there is none (0.99.41, R-52)."""
    if not fad or 'crack_front' not in fad:
        return 'Endpoints only'
    interior = interior_point(fad)
    return _optional(interior['kr']) if interior else 'Front incomplete'


def _paired_cases(preview):
    """Match evidence by case ID, never by an assumed result-array position."""
    requested, results = preview['request']['cases'], preview['cases']
    by_id = {case['id']: case for case in results}
    if (len(by_id) != len(results) or len({case['id'] for case in requested}) != len(requested)
            or set(by_id) != {case['id'] for case in requested}):
        raise ValueError('Saved study case inputs and results do not match; report unavailable.')
    paired = []
    for case in requested:
        entry = by_id[case['id']]
        if (case['label'] != entry['label'] or entry['status'] not in ('calculated', 'incomplete', 'blocked')
                or (entry['status'] == 'blocked') != (entry['result'] is None)):
            raise ValueError('Saved study case evidence is inconsistent; report unavailable.')
        paired.append((case, entry))
    return paired


def _optional(value):
    return 'Not available' if value is None else number(value)


def _settings(value, prefix=''):
    """Flatten blocked-case options as recorded, without filling current defaults."""
    if isinstance(value, dict) and value:
        for key, item in value.items():
            yield from _settings(item, f'{prefix} / {key}' if prefix else key)
    elif isinstance(value, list) and value:
        for index, item in enumerate(value):
            yield from _settings(item, f'{prefix} [{index}]')
    else:
        display = ('None recorded' if isinstance(value, (dict, list)) else
                   'Not supplied' if value is None else 'true' if value is True else
                   'false' if value is False else str(value))
        yield prefix, display


def _extremum(observation, *, position=False):
    if observation is None:
        return 'None available'
    point = f" / {observation['position']}" if position else ''
    return f"{number(observation['value'])} — {observation['label']} ({observation['case_id']}{point})"


def render_study_report(record, review=None, comments=(), saved_by=None, issuance=None, rendition=None):
    preview = record['preview']
    paired = _paired_cases(preview)
    summary = preview['summary']
    counts = summary['counts']
    metadata = [
        ('Study ID', record['id']), ('Saved at (UTC)', record['created_at']),
        ('Project at save time', record.get('project_name') or 'Standalone'),
        ('Project ID', record.get('project_id') or 'Not linked'),
        ('Copied from study', record.get('source_study_id') or 'Original study'),
        ('Standard / edition', f"{preview['standard']}:{preview['edition']}"),
        ('Archived engine version', preview['engine_version']),
        ('Study / archive version', f"{preview['study_version']} / {record['record_version']}"),
        ('Report template version', STUDY_REPORT_VERSION),
        ('Study fingerprint', preview['study_hash']),
    ]
    overview, sections, navigation = [], [], []
    for index, (case, entry) in enumerate(paired, 1):
        request, result = case['calculation'], entry['result']
        fad = (result or {}).get('fad')
        points = {point['position']: point for point in fad['points']} if fad else {}
        status = entry['status']
        overview.append((f"{index}. {case['label']}\n{case['id']}", status,
                         _optional(result['lr'] if result else None),
                         _optional(points.get('base', {}).get('kr')),
                         _optional(points.get('edge', {}).get('kr')),
                         _front_kr(fad),                                              # 0.99.41 (R-52): the crack front's interior maximum
                         fad['status'].replace('_', ' ') if fad else 'Not available'))
        anchor = f'case-{index}'  # Do not put user-supplied case IDs in URL fragments.
        navigation.append(f'<li><a href="#{anchor}">{text(case["label"])} · {text(status)}</a></li>')
        case_metadata = [('Case ID', case['id']), ('Recorded status', status),
                         ('Example / method family', request['example_id']),
                         ('Input units', request['inputs']['unit_system'])]
        if request.get('crack_type') == 'through_wall':
            case_metadata.append(('Crack type', 'Through-wall longitudinal · KCTCL'))
        if request.get('lbb'):
            case_metadata.append(('Leak-before-break', 'Numerical steps included (9.5.2)'))
        if request.get('crack_length') == 'infinite':
            case_metadata.append(('Crack length', 'Infinite-length longitudinal'+(f" · {result['method']}" if result else '')))
        if result:
            case_metadata.extend([('Archived engine version', result['engine_version']),
                                  ('Calculation fingerprint', result['input_hash'])])
            evidence = calculation_evidence(request, result)
        else:
            error = entry.get('error') or {}
            # A blocked calculation has input evidence, but no numerical results.
            settings = {key: value for key, value in request.items() if key not in ('inputs', 'example_id')}
            evidence = f'''<h3>Why this case was blocked</h3>
<p class="notice">{text(error.get('message', 'No calculation result was archived.'))}</p>
<p>No Lr, stress intensity, FAD result or crack-face pressure is inferred for this case.</p>
<h3>Recorded inputs · {text(request['inputs']['unit_system'])}</h3>
{table(('Input', 'Value', 'Unit'), input_rows(request), numeric_columns=(1, 2))}
<h3>Recorded method settings</h3>
<p>These are the submitted options and bindings, including any stale or unsupported values. They are not validated results. Dimensional values use the input unit system; ratios and interaction values are dimensionless.</p>
{table(('Setting', 'Recorded value'), list(_settings(settings)), class_name='record-settings')}'''
        sections.append(f'''<section class="study-case" id="{anchor}" data-case-id="{text(case['id'])}" data-status="{text(status)}">
<h2 class="case-heading">{index}. {text(case['label'])}</h2>
<p class="case-status">{text(status.upper())} · FFS acceptance not evaluated</p>
{table(('Field', 'Recorded value'), case_metadata)}
{evidence}</section>''')

    limitations = []
    for limitation in preview.get('limitations', []):
        original_note = limitation.startswith('This preview is not saved to the workspace database.')
        prefix = '<strong>Original preview note (before archiving):</strong> ' if original_note else ''
        limitations.append(f'<li>{prefix}{text(limitation)}</li>')
    url = '/api/studies/' + quote(record['id'], safe='')
    body = f'''<div class="toolbar"><a href="/">Back to workspace</a> · <a href="{text(url)}" target="_blank" rel="noopener">Exact archived JSON</a> · Use your browser’s Print / Save as PDF command.</div>
<p class="eyebrow">FFS WORKBENCH / SAVED IMMUTABLE STUDY</p><h1>{text(preview['name'])}</h1>{review_line(review, saved_by)}{issuance_line(issuance, rendition)}
<p class="notice"><strong>Partial numerical study — fitness-for-service acceptance NOT EVALUATED.</strong><br>
Only the explicitly supplied cases were evaluated. This report does not determine a governing engineering case, safe operating limit, maximum acceptable flaw or remaining life.</p>
<h2>Study provenance</h2>{table(('Field', 'Recorded value'), metadata)}
<h2>Archived study summary</h2>
{table(('Calculated', 'Incomplete', 'Blocked', 'Total'), [(counts['calculated'], counts['incomplete'], counts['blocked'], summary['total_cases'])], numeric_columns=(0, 1, 2, 3))}
{table(('Field', 'Archived value'), [('Numerically complete', 'Yes' if summary['numerical_complete'] else 'No'), ('Numerical envelope', summary['envelope_status'].replace('_', ' ')), ('FFS disposition', preview['disposition'].replace('_', ' ')), ('Highest observed Lr', _extremum(summary['max_lr'])), ('Highest observed Kr', _extremum(summary['max_kr'], position=True))])}
<p>Highest Lr and Kr are separate observations over available results. Blocked or incomplete cases remain part of the study. No missing result is treated as zero. Review every case’s applicability and limitations below.</p>
<ul>{''.join(limitations)}</ul>
<h2>Case overview</h2><p>Lr and Kr are dimensionless. Each case retains its original input and result units in the detailed evidence.</p>
<div class="overview-scroll">{table(('Case', 'Status', 'Lr', 'Kr base', 'Kr edge', 'Kr front interior', 'Envelope'), overview, numeric_columns=(2, 3, 4, 5), class_name='study-overview')}</div>
<ol class="case-navigation">{''.join(navigation)}</ol>
{''.join(sections)}
{comments_appendix(comments)}{qualification_table('saved study report', STUDY_REPORT_VERSION, generated=_issued_at(issuance))}<footer>Rendered from immutable saved study {text(record['id'])}. No calculation was rerun and no current engineering defaults were applied. Display values use up to nine significant digits; exact archived inputs and results remain available in the JSON record. The study fingerprint is not a review signature.</footer>'''
    return report_document(preview['name']+' · Saved study report', body, extra_style=STUDY_STYLE)
