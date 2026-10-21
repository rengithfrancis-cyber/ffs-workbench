"""Remediation, in-service monitoring and documentation (0.99.21, EDR-H60): 9.6, 9.7 and 9.8 (supplied 2021 PDF 479–482).

The remediation plan and the monitoring plan are part of the assessment basis; 9.8.3 asks every remediation method to be documented with its type
and the reason for it, and 9.8.4 lists the documents to keep for a monitoring or leak-detection system. The 9.8.2(a)–(k) documentation checklist is
derived from the run and its basis: each item is shown as recorded (from the calculation), recorded (from the basis), not recorded, or not applicable
to the level. Nothing here changes a result; it documents."""
METHODS = {
    'removal_or_repair': ('9.6.2.1', 'Method 1 – removal or repair of the crack (blend grinding; the groove repaired with PWHT per the inspection code, or '
                                      'assessed with Part 5 instead of repair)'),
    'crack_arrest': ('9.6.2.2', 'Method 2 – a crack-arresting detail or device (drilled crack-tip holes for non-pressure-boundary parts; arrest devices, '
                                'Annex 9A reference [44])'),
    'process_change': ('9.6.2.3', 'Method 3 – physical changes to the process stream (Part 4, 4.6.2.1): lower pressure, or warm start-up/shut-down for '
                                  'toughness at the highest stress'),
    'barrier_lining': ('9.6.2.4', 'Method 4 – solid barrier linings or coatings isolating the metal from the environment (Part 4, 4.6.2.2)'),
    'injection': ('9.6.2.5', 'Method 5 – continuous injection of water or chemicals to modify the environment (Part 4, 4.6.2.3)'),
    'weld_overlay': ('9.6.2.6', 'Method 6 – weld overlay on the surface opposite the cracks for a compressive residual stress and extra thickness '
                                '(Part 4, 4.6.2.4; Annex 9A reference [9])'),
    'leak_monitoring': ('9.6.2.7', 'Method 7 – leak monitoring and leak-sealing devices'),
}
OBJECTIVE = ('9.6.1: remediation, leak-before-break (9.5.2) and in-service monitoring (9.7) may be combined to give assurance that the component '
             'can operate until the next scheduled inspection when the growth rate in the service environment is not known.')
MONITORING_DOCS = [('specification', '9.8.4(a) specification for the system'), ('installation', '9.8.4(b) procedures for installation'),
                   ('validation_calibration', '9.8.4(c) system validation and calibration'), ('recording', '9.8.4(d) procedures for recording data'),
                   ('data_location', '9.8.4(e) where all in-service data readings are kept')]


def plans(request, result, basis):
    """The remediation and monitoring records with their checks (9.6, 9.7, 9.8.3, 9.8.4)."""
    basis = basis or {}
    rem = basis.get('remediation_plan') or {}
    mon = basis.get('monitoring_plan') or {}
    methods = [{'method': m['method'], 'clause': METHODS[m['method']][0], 'title': METHODS[m['method']][1], 'reason': m.get('reason', ''),
                'documented': bool((m.get('reason') or '').strip())} for m in rem.get('methods', [])]
    growing = (result or {}).get('remaining_life') is not None or ((request.get('applicability') or {}).get('declarations') or {}).get('crack_growth') == 'growth_expected'
    lbb = (result or {}).get('lbb') is not None
    notes = []
    if any(not m['documented'] for m in methods):
        notes.append('9.8.3: every remediation method is documented with the reason it is applied.')
    if growing and not mon.get('nde_method'):
        notes.append('9.7.1: where subcritical growth is permitted, monitoring of the growth by NDE (in service or at shutdowns) may be required; none is recorded.')
    if mon and mon.get('nde_method') and not (mon.get('validation') or '').strip():
        notes.append('9.7.2: validate the monitoring method before return to service, so it can detect the flaw size under service conditions.')
    limiting = (result or {}).get('limiting_flaw')
    allowance = mon.get('sizing_allowance')
    maximum = None
    # 0.99.24 (Codex R-34): the governing dimension of the search — c for a through-wall flaw, a otherwise — and only for a limiting size found.
    if limiting and limiting.get('status') == 'limiting_flaw_found' and allowance is not None:
        if limiting.get('mode') == 'length' and limiting.get('half_length') is not None:
            maximum = {'dimension': 'half_length', 'value': max(limiting['half_length'] - allowance, 0.0),
                       'basis': '9.7.2: limiting half-length c of the through-wall flaw from 9.4.3.5 less the NDE sizing allowance'}
        elif limiting.get('mode') in ('both', 'depth') and limiting.get('depth') is not None:
            maximum = {'dimension': 'depth', 'value': max(limiting['depth'] - allowance, 0.0),
                       'basis': '9.7.2: limiting depth a from 9.4.3.5 less the NDE sizing allowance'}
    elif limiting and allowance is not None:
        notes.append('9.7.2: the limiting-flaw search did not find a limiting size (' + limiting.get('status', '').replace('_', ' ')
                     + '); no maximum size for continued operation is derived.')
    docs_required = bool(mon.get('nde_method')) and (growing or lbb)
    docs = [{'id': k, 'statement': t, 'recorded': bool((mon.get('documents') or {}).get(k, '').strip())} for k, t in MONITORING_DOCS]
    if docs_required and not all(d['recorded'] for d in docs):
        notes.append('9.8.4: keep the specification, installation, validation and calibration, recording procedures and data of the monitoring system '
                     'with the equipment files.')
    return {'objective': OBJECTIVE, 'methods': methods, 'monitoring': {k: v for k, v in mon.items() if k != 'documents'}, 'monitoring_documents': docs,
            'monitoring_documents_required': docs_required, 'maximum_size_for_operation': maximum, 'notes': notes}


def documentation_checklist(request, result, basis):
    """9.8.2(a)–(k): what the record documents, by item and level (from the calculation, from the basis, or not recorded)."""
    basis = basis or {}
    ds = basis.get('datasheet') or {}
    level = ((result or {}).get('level_outcome') or {}).get('level', 2)
    fad = (result or {}).get('fad') or {}
    l3 = request.get('level3') or {}

    def row(key, title, levels, state, detail):
        return {'id': key, 'title': title, 'levels': levels, 'applies': level in levels, 'state': state, 'detail': detail}
    rows = [
        row('a', 'Loading conditions, stress analysis method and stress categorization', (1, 2, 3),
            'basis' if (basis.get('load_source') or '').strip() and ds.get('stress_method') else 'missing',
            'Load basis and datasheet stress method; primary, secondary and residual inputs are separate in the calculation.'),
        row('b', 'Material properties, data source and environment', (1, 2, 3),
            'basis' if (basis.get('material_source') or '').strip() and ds.get('base_material_spec') else 'missing',
            'Material source, specification and process environment.'),
        row('c', 'Flaw characterization, NDE method and sizing allowance', (1, 2, 3),
            'basis' if (basis.get('inspection_source') or '').strip() and ds.get('sizing_uncertainty') else 'missing',
            'Inspection basis, sizing uncertainty and any 9.3.6 characterization (' + ('recorded' if (result or {}).get('characterization') else 'none recorded') + ').'),
        row('d', 'Assessment level, results, assumptions and deviations', (1, 2, 3), 'calculation' if (result or {}).get('level_outcome') else 'missing',
            'The level outcome and the run record.'),
        row('e', 'Partial safety factors', (3,), 'basis' if (l3.get('uncertainty') == 'partial_safety_factors' and l3.get('uncertainty_reference')) else 'missing',
            'Level 3 uncertainty treatment with its reference.'),
        row('f', 'Reference stress solution source and local/global collapse', (2, 3), 'calculation' if (result or {}).get('reference_stress_basis') or (result or {}).get('method') else 'missing',
            'The route\'s Annex 9C solution recorded with the run.'),
        row('g', 'Stress intensity factor solution source', (2, 3), 'calculation' if (result or {}).get('method') else 'missing', 'The route\'s Annex 9B solution.'),
        row('h', 'FAD used (Level 2 curve, material curve, J-analysis curve)', (3,), 'calculation' if fad else 'missing',
            fad.get('curve_reference', 'No FAD recorded.')),
        row('i', 'Flaw growth allowance, model and constants', (3,), 'calculation' if (result or {}).get('remaining_life') else 'not_used',
            'Remaining-life evaluation with its growth model.' if (result or {}).get('remaining_life') else 'No growth allowance in this run.'),
        row('j', 'In-service margins for each loading condition on the FAD', (3,), 'calculation' if (result or {}).get('load_cases') or fad else 'missing',
            'FAD points of the run' + (' and its load cases.' if (result or {}).get('load_cases') else '.')),
        row('k', 'Sensitivity analysis inputs and results', (2, 3), 'basis' if (l3.get('uncertainty') == 'sensitivity_analysis' or ds.get('uncertainty_treatment')) else 'missing',
            'Uncertainty treatment (9.3.1.2) and any linked study.'),
    ]
    missing = [r for r in rows if r['applies'] and r['state'] == 'missing']
    return {'clause': '9.8.1, 9.8.2', 'level': level, 'rows': rows, 'missing': [r['id'] for r in missing], 'complete': not missing,
            'statement': '9.8.1: the documentation also includes the information of Part 2, 2.8 (not reproduced here).'}
