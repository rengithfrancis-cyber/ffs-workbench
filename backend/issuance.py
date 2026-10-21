"""Issuance of a reviewed record (0.99.0, review-and-issuance design §6, EDR-H39).

An issuance fixes a deliverable: an append-only row bound to the record (id and calculation fingerprint), the engine, datasets and
governing source, the report template, the review state (the accepting event and the history length), the policy revision and the
checks frozen at issuance, the comment threads, the recorded basis, the issuer, the firm reference and the engineer-authored
conclusion, plus the SHA-256 of the HTML package (and of the PDF when a renderer is available); both are stored as bytes.
Rules: only an accepted record can be issued; the issuer is an approver who, under the independence rule in force, did not save the
record; open comment threads block issuance when the policy blocks acceptance with open threads. A later issuance of the same
record supersedes the earlier one with a stated reason; both stay retrievable. The issued package prints ISSUED in the running
footer; a later print is a RENDITION that states whether its bytes match the issued package; a superseded package prints
SUPERSEDED. The application's disposition stays not_evaluated; the conclusion is the engineer's text.
"""
import hashlib
from datetime import datetime, timezone

ISSUANCE_VERSION = '1.1.0'  # 1.1.0 (0.99.2, Codex R-12–R-18): snapshot commit, unique sequence, archived provenance, stable band, author guard
RECORD_TYPES = ('assessment', 'tool_run', 'study')
CONCLUSIONS = ('fit_for_service', 'fit_with_conditions', 'not_fit', 'further_assessment', 'other')
CONCLUSION_TITLES = {'fit_for_service': 'Fit for service', 'fit_with_conditions': 'Fit for service with conditions', 'not_fit': 'Not fit for service',
                     'further_assessment': 'Further assessment required', 'other': 'Other (see the conclusion text)'}
MAX_PACKAGE_BYTES = 15*1024*1024


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def short(issuance_id):
    return issuance_id[:8].upper()


def check_issuable(review, history, actor, author_user_id, rule, policy, comments_summary, author_required=False):
    """Raise ValueError when the record cannot be issued; return the acceptance binding otherwise. `author_required` (0.99.2, Codex R-18,
    the R-06 backstop) refuses a record that carries no author although it was saved after accounts existed."""
    if (review or {}).get('state') != 'accepted':
        raise ValueError('Only an accepted record can be issued; the record is ' + ((review or {}).get('state') or 'unreviewed') + '.')
    if actor is not None and 'approver' not in str(actor.get('role', '')).split(','):
        raise ValueError(f"A {actor['role']} cannot issue; only an approver issues an accepted record (design D-5).")
    if actor is not None and rule != 'none' and author_user_id and actor['id'] == author_user_id:
        raise ValueError(f'You saved this record; the workspace policy "{policy.get("name", "")}" requires another approver to issue it.')
    if actor is not None and rule != 'none' and author_user_id is None and author_required:
        raise ValueError('This record carries no author attribution although it was saved after accounts existed; it cannot be issued. '
                         'Save it again as a new run and have it reviewed.')
    if (policy.get('accept_with_open_comments') == 'block') and comments_summary.get('open'):
        raise ValueError(f'Workspace policy "{policy.get("name", "")}" does not issue a record with open comment threads ({comments_summary["open"]} open); resolve them first.')
    accepting = next((h for h in reversed(history) if h.get('state') == 'accepted'), review)
    return {'accepted_sequence': accepting.get('sequence'), 'accepted_at': accepting.get('created_at'), 'accepted_by': accepting.get('reviewer_name'),
            'accepted_user_id': accepting.get('user_id'), 'history_length': len(history),
            'independence': (accepting.get('independence') or {}).get('statement')}


def independence_statement(actor, author_user_id, rule):
    if actor is None:
        return {'verified': False, 'statement': 'Not verifiable: open workspace, the issuer name was typed.'}
    if rule == 'none':
        return {'verified': False, 'statement': 'Not required by the workspace policy.'}
    if not author_user_id:
        return {'verified': False, 'statement': 'Not verifiable: the record was saved without an account.'}
    return {'verified': True, 'statement': 'Verified: the issuer is not the account that saved the record.'}


def mark(issuance, *, rendition=None):
    """Running-footer text: ISSUED for the issued package, RENDITION (identical or differing) for a later print, SUPERSEDED for an earlier issuance."""
    if not issuance:
        return ''
    base = f"ISSUED {short(issuance['id'])} · {issuance['issuer_name']} · {issuance['created_at'][:10]}"
    if issuance.get('superseded_by'):
        base = f"SUPERSEDED by {short(issuance['superseded_by'])} — was " + base
    if rendition is None:
        return base
    return (('RENDITION, bytes identical to the issued package' if rendition.get('identical') else 'RENDITION, differs from the issued package')
            + f" (SHA-256 {issuance['html_sha256'][:12]}) — " + base)


def archived_provenance(record_type, record):
    """0.99.2 (Codex R-14): the provenance the immutable record itself carries — never today's installation."""
    if record_type == 'assessment':
        result = record.get('result') or {}
        return {'engine_version': result.get('engine_version') or 'not recorded', 'standard': result.get('standard'), 'edition': result.get('edition'),
                'fingerprint': result.get('input_hash'), 'source': 'the archived result of the saved run'}
    if record_type == 'tool_run':
        return {'engine_version': None, 'application_version': record.get('app_version') or 'not recorded', 'calculator_versions': record.get('calculator_versions') or {},
                'record_version': record.get('record_version'), 'fingerprint': record.get('fingerprint'), 'source': 'the saved tool-run record'}
    preview = record.get('preview') or {}
    return {'engine_version': preview.get('engine_version') or 'not recorded', 'study_version': preview.get('study_version'), 'standard': preview.get('standard'),
            'edition': preview.get('edition'), 'fingerprint': record.get('save_request_hash'), 'source': 'the saved study record'}


def payload(*, record_type, record_id, record_label, fingerprint, versions, template_version, acceptance, policy_record, policy_checks, comments_summary,
            basis, actor, issuer_name, firm_reference, conclusion, conclusion_text, independence, supersedes=None, supersede_reason='', archived=None):
    archived = archived or {}
    return {'issuance_version': ISSUANCE_VERSION, 'record_type': record_type, 'record_id': record_id, 'record_label': record_label, 'fingerprint': fingerprint,
            'archived': archived, 'engine_version': archived.get('engine_version'),
            'renderer': {'application_version': versions.get('application'), 'engine_version_installed': versions.get('engine'), 'report_template': template_version,
                         'governing_source': versions.get('governing_source'), 'note': 'the installation that rendered and stored this package; the calculation provenance is the archived record\'s'},
            'application_version': versions.get('application'), 'governing_source': versions.get('governing_source'),
            'versions': {k: v for k, v in versions.items() if k not in ('governing_source',)}, 'report_template': template_version,
            'review': acceptance, 'policy': {'name': policy_record['policy'].get('name'), 'sequence': policy_record.get('sequence'),
                                             'checks': policy_checks, 'not_met': [c['id'] for c in policy_checks if c['status'] == 'not_satisfied']},
            'comments': comments_summary, 'basis': basis, 'issuer_user_id': actor['id'] if actor else None, 'issuer_name': issuer_name,
            'issuer_role': 'approver' if actor else 'typed', 'firm_reference': firm_reference, 'conclusion': conclusion,
            'conclusion_title': CONCLUSION_TITLES[conclusion], 'conclusion_text': conclusion_text, 'independence': independence,
            'supersedes': supersedes, 'supersede_reason': supersede_reason, 'disposition': 'not_evaluated',
            'statement': ('The conclusion is the issuing engineer\'s; the application evaluated no fitness-for-service acceptance and its '
                          'disposition remains "not evaluated".')}


def _archived_text(issuance):
    a = issuance.get('archived') or {}
    if not a:
        return f"engine {issuance.get('engine_version') or 'not recorded'} (issuance before 1.1.0: provenance not separated from the renderer)"
    if issuance['record_type'] == 'tool_run':
        calcs = ', '.join(f'{k} {v}' for k, v in (a.get('calculator_versions') or {}).items()) or 'not recorded'
        return f"application {a.get('application_version')} at the save, calculators {calcs}, record version {a.get('record_version')}; from {a.get('source')}"
    return (f"engine {a.get('engine_version')}" + (f", {a.get('standard')}:{a.get('edition')}" if a.get('standard') else '')
            + (f", study version {a.get('study_version')}" if a.get('study_version') else '') + f"; from {a.get('source')}")


def band_rows(issuance):
    """(label, plain text) rows for the Issuance band of a printed package."""
    rows = [('Issuance', f"{short(issuance['id'])} ({issuance['id']}), {issuance['created_at'][:19].replace('T', ' ')} UTC"),
            ('Issued by', f"{issuance['issuer_name']} ({issuance['issuer_role']})" + (f" · {issuance['independence']['statement']}" if issuance.get('independence') else '')),
            ('Firm reference', issuance.get('firm_reference') or 'None recorded'),
            ('Conclusion', f"{issuance['conclusion_title']}" + (f" — {issuance['conclusion_text']}" if issuance.get('conclusion_text') else '')),
            ('Bound to', f"record {issuance['record_id']}, fingerprint {issuance['fingerprint']}"),
            ('Archived provenance', _archived_text(issuance)),
            ('Renderer', f"application {issuance['application_version']}, report template {issuance['report_template']}, installed engine "
                         f"{(issuance.get('renderer') or {}).get('engine_version_installed', 'n/a')}, governing source SHA-256 "
                         f"{(issuance.get('governing_source') or {}).get('sha256', 'n/a')} (the installation that rendered this package, not the calculation's provenance)"),
            ('Review at issuance', f"accepted by {issuance['review']['accepted_by']} (event {issuance['review']['accepted_sequence']} of {issuance['review']['history_length']})"),
            ('Policy at issuance', f"{issuance['policy']['name']} (revision {issuance['policy']['sequence']}): {len(issuance['policy']['checks'])} requirement(s) evaluated, "
                                   + ('all met' if not issuance['policy']['not_met'] else f"{len(issuance['policy']['not_met'])} not met")),
            ('Comments at issuance', f"{issuance['comments'].get('threads', 0)} thread(s), {issuance['comments'].get('open', 0)} open"),
            ('Package', 'The SHA-256 of this HTML package, and of its PDF when one was produced at issuance, are recorded in the issuance row and served '
                        'with the stored bytes; they cannot be printed inside the bytes they hash.')]
    if issuance.get('supersedes'):
        rows.append(('Supersedes', f"{short(issuance['supersedes'])} — {issuance.get('supersede_reason') or ''}"))
    if issuance.get('superseded_by'):
        rows.append(('Superseded by', short(issuance['superseded_by'])))
    rows.append(('__note__', issuance['statement']))
    return rows


def with_supersession(rows):
    """Derive `superseded_by` on each issuance of a record from the later rows."""
    out = [dict(r) for r in rows]
    for i, r in enumerate(out):
        later = [s for s in out[i + 1:] if s.get('supersedes') == r['id']]
        r['superseded_by'] = later[0]['id'] if later else None
        r['current'] = not later and i == len(out) - 1
    return out
