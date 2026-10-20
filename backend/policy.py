"""Organisation policy layer (0.85.0, EDR-H22): one policy document per workspace, kept as an append-only history; the latest
revision is in force. A policy turns review flags and evidence rules into requirements that gate saving, accepting and printing.
The default policy requires nothing, so a workspace behaves as before until an approver sets one. Policy results are derived
from the request, the recorded basis and the current policy at the time of the check; records themselves never change."""
from .review_flags import review_flags

POLICY_VERSION = '1.1.0'
BASIS_FIELDS = ('equipment_tag', 'component', 'material', 'author', 'purpose', 'load_source', 'material_source', 'inspection_source')
OPTIONS = {
    'residual_at_welds': ('any', 'sourced_or_annex_9d'),
    'toughness': ('any', 'annex_9f_or_sourced'),
    'cutoff_basis': ('any', 'figure_9_19_only'),
    'save_with_open_flags': ('allow', 'block'),
    'accept_with_open_comments': ('allow', 'block'),
    'print_unaccepted': ('mark', 'block'),
    'review_independence': ('author_approver', 'author_checker_approver', 'none'),   # 0.98.0 (E-04)
}
DEFAULT_POLICY = {'name': 'Default (no requirements)', 'required_basis_fields': [], 'residual_at_welds': 'any', 'toughness': 'any',
                  'cutoff_basis': 'any', 'save_with_open_flags': 'allow', 'accept_with_open_comments': 'allow', 'print_unaccepted': 'mark',
                  'review_independence': 'author_approver', 'require_sign_in': False, 'notes': ''}
DEMO_POLICY = {'name': 'Recommended: every STEP input with a recorded basis', 'required_basis_fields': ['load_source', 'material_source', 'inspection_source'],
               'residual_at_welds': 'sourced_or_annex_9d', 'toughness': 'annex_9f_or_sourced', 'cutoff_basis': 'figure_9_19_only',
               'save_with_open_flags': 'block', 'accept_with_open_comments': 'block', 'print_unaccepted': 'mark', 'review_independence': 'author_approver',
               'require_sign_in': True, 'notes': 'Every saved record carries a recorded basis for each STEP input.'}
FIELD_TITLES = {'equipment_tag': 'Equipment tag', 'component': 'Component', 'material': 'Material', 'author': 'Author', 'purpose': 'Purpose',
                'load_source': 'Load evidence (STEP 1)', 'material_source': 'Material evidence (STEP 3/4)', 'inspection_source': 'Inspection evidence (STEP 5)',
                'applicability_notes': 'Applicability checks and open questions'}


def independence_rule(policy):
    """0.98.0: the review independence rule in force; a policy revision written before 0.98.0 carries the default."""
    return (policy or {}).get('review_independence') or 'author_approver'


def default_record():
    return {'sequence': 0, 'created_at': None, 'created_by': None, 'policy': dict(DEFAULT_POLICY), 'source': 'default'}


def evaluate(policy, request, basis):
    """Policy checks as applicability-style rows (kind 'policy'): one per rule in force, satisfied or not."""
    basis = basis or {}
    flags = review_flags(request or {}, basis)
    codes = {f['code']: f for f in flags}
    checks = []

    def add(rule, title, ok, reason, reference, gate='save'):
        checks.append({'id': f'policy_{rule}', 'title': title, 'status': 'satisfied' if ok else 'not_satisfied', 'reason': reason,
                       'reference': reference, 'kind': 'policy', 'rule': rule, 'gate': gate})

    for field in policy.get('required_basis_fields') or []:
        value = (basis.get(field) or '').strip() if isinstance(basis.get(field), str) else basis.get(field)
        add(f'basis_{field}', f'Required evidence: {FIELD_TITLES.get(field, field)}', bool(value),
            f'"{FIELD_TITLES.get(field, field)}" is recorded.' if value else f'The policy requires "{FIELD_TITLES.get(field, field)}" to be recorded on the assessment basis.',
            'Workspace policy · 9.1.4 documentation')
    if policy.get('residual_at_welds') == 'sourced_or_annex_9d':
        bad = [codes[c] for c in ('residual_not_sourced', 'residual_zero') if c in codes]
        add('residual_at_welds', 'Residual stress at welds follows Annex 9D or a sourced value', not bad,
            bad[0]['detail'] if bad else 'The residual stress input carries its basis.', 'Workspace policy · 9.3.4.3(c), Annex 9D')
    if policy.get('toughness') == 'annex_9f_or_sourced':
        bad = codes.get('toughness_evidence_missing')
        add('toughness', 'Toughness comes from an Annex 9F route or sourced data', not bad,
            bad['detail'] if bad else 'The toughness input carries its basis.', 'Workspace policy · 9.3.5, Annex 9F')
    if policy.get('cutoff_basis') == 'figure_9_19_only':
        bad = codes.get('cutoff_entered')
        add('cutoff_basis', 'Lr cut-off follows Figure 9.19 note 2', not bad,
            bad['detail'] if bad else 'The cut-off basis is a Figure 9.19 class.', 'Workspace policy · Figure 9.19 note 2')
    if policy.get('save_with_open_flags') == 'block':
        add('open_flags', 'No open review flag at save', not flags,
            'Every STEP input carries a recorded basis.' if not flags else 'Open review flags: ' + ', '.join(f'STEP {f["step"]} {f["code"]}' for f in flags),
            'Workspace policy · review flags (0.81.0)')
    checks += procedure_checks(policy, basis)
    return checks


def procedure_checks(policy, basis):
    """0.95.0: the company checklist steps of the policy, each satisfied by a confirmation or by the basis field it names."""
    out = []
    confirmed = (basis or {}).get('procedure') or {}
    for step in policy.get('procedure_steps') or []:
        when = 'before acceptance' if step.get('gate') == 'accept' else 'before saving'
        if step.get('kind') == 'basis_field':
            field = step.get('basis_field')
            value = (basis or {}).get(field)
            ok = bool(value.strip() if isinstance(value, str) else value)
            reason = (f'"{FIELD_TITLES.get(field, field)}" is recorded.' if ok
                      else f'Company checklist: "{step["title"]}" needs "{FIELD_TITLES.get(field, field)}" on the basis {when}.')
        else:
            entry = confirmed.get(step['id'])
            ok = bool(entry)
            reason = (f'Confirmed by {entry["by"]} on {entry["at"][:10]}.' if ok else f'Company checklist: "{step["title"]}" is not confirmed ({when}).')
        out.append({'id': f'procedure_{step["id"]}', 'title': step['title'], 'status': 'satisfied' if ok else 'not_satisfied', 'reason': reason,
                    'reference': 'Company checklist · workspace policy', 'kind': 'procedure', 'rule': f'procedure_{step["id"]}',
                    'gate': step.get('gate', 'save'), 'step': step['id'], 'detail': step.get('detail', '')})
    return out


def blocking(checks):
    return [c for c in checks if c['status'] == 'not_satisfied']


def refusal(policy, checks):
    bad = [c for c in blocking(checks) if c.get('gate', 'save') == 'save']
    return (f'Workspace policy "{policy.get("name")}" refuses this save: ' + ' '.join(c['reason'] for c in bad)) if bad else None


def acceptance_refusal(policy, basis):
    """0.95.0: the company checklist steps that must be done before a record is accepted."""
    bad = [c for c in procedure_checks(policy, basis) if c['gate'] == 'accept' and c['status'] != 'satisfied']
    return (f'Workspace policy "{policy.get("name")}" does not accept this record yet: ' + ' '.join(c['reason'] for c in bad)) if bad else None
