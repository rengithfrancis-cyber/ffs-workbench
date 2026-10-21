"""Printable report for one immutable tool-run record (P1-4). Rendered from the stored payload only —
nothing is recalculated — and every note and limitation prints regardless of any on-screen disclosure.

1.1.0 (Codex review 0.68–0.73 finding F2): the request and the result print **completely**. Nested
dictionaries, arrays of points (stress profiles, growth history, crack-front points) and long text all
render as structured tables; floats print as their shortest round-trip text (repr), never rounded, so the
printed request is the stored request. Only the FAD figure (drawn), the fingerprint and the tool key
(both in the record header) are presented outside the structured sections.
"""
import html
import json

from .report_qualification import qualification_table
from .reports import issued_at as _issued_at, comments_appendix, issuance_line, review_line

TOOL_REPORT_VERSION = '1.4.1'  # 1.4.1: qualification time frozen to the issuance (0.99.2, R-16); 1.4.0: issuance line (0.99.0); 1.3.0: source and method qualification block (0.96.1, E-03)

# Column captions for arrays of fixed-width numeric rows whose meaning the key makes clear.
PAIR_HEADERS = {'stress_points': ('Position (distance from the cracked surface)', 'Stress'),
                'entered_points': ('Strain', 'Stress'), 'true_curve': ('True strain', 'True stress'),
                'ordinates': ('Lr', 'Kr'), 'history_points': ('Cycle', 'Depth')}
HIDDEN_RESULT_KEYS = ('fad_svg', 'fingerprint', 'tool')


def _esc(value):
    return html.escape(str(value), quote=True)


def scalar_text(value):
    """Exact printed form of a stored scalar: repr for floats (shortest round-trip), JSON words for booleans."""
    if value is None:
        return '—'
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, float):
        return repr(value)
    return str(value)


def _is_scalar(value):
    return value is None or isinstance(value, (bool, int, float, str))


def render_value(value, key=None, depth=0):
    """Structured HTML for any stored JSON value; complete, escaped, recursion-bounded."""
    if _is_scalar(value):
        return _esc(scalar_text(value))
    if depth > 8:
        return f'<pre class="mono">{_esc(json.dumps(value, sort_keys=True))}</pre>'
    if isinstance(value, dict):
        if not value:
            return '<span class="na">empty</span>'
        return '<table class="nest">' + ''.join(
            f'<tr><th>{_esc(k)}</th><td>{render_value(v, k, depth+1)}</td></tr>' for k, v in value.items()) + '</table>'
    if isinstance(value, list):
        if not value:
            return '<span class="na">none</span>'
        if all(_is_scalar(v) for v in value):
            return _esc(', '.join(scalar_text(v) for v in value))
        if all(isinstance(v, list) and v and all(_is_scalar(x) for x in v) for v in value) and len({len(v) for v in value}) == 1:
            width = len(value[0])
            heads = PAIR_HEADERS.get(key) if key in PAIR_HEADERS and len(PAIR_HEADERS[key]) == width else tuple(f'Value {n}' for n in range(1, width+1))
            return ('<table class="nest grid"><tr><th>#</th>' + ''.join(f'<th>{_esc(h)}</th>' for h in heads) + '</tr>'
                    + ''.join(f'<tr><td>{n}</td>' + ''.join(f'<td>{_esc(scalar_text(x))}</td>' for x in row) + '</tr>'
                              for n, row in enumerate(value, 1)) + '</table>')
        if all(isinstance(v, dict) for v in value):
            columns = []
            for row in value:
                columns += [k for k in row if k not in columns]
            return ('<table class="nest grid"><tr><th>#</th>' + ''.join(f'<th>{_esc(c)}</th>' for c in columns) + '</tr>'
                    + ''.join(f'<tr><td>{n}</td>' + ''.join(f'<td>{render_value(row.get(c), c, depth+1) if c in row else ""}</td>' for c in columns) + '</tr>'
                              for n, row in enumerate(value, 1)) + '</table>')
        return '<ol class="nest">' + ''.join(f'<li>{render_value(v, key, depth+1)}</li>' for v in value) + '</ol>'
    return _esc(json.dumps(value))


def _wide(value):
    """Arrays of rows print full-width under their key instead of inside the narrow value cell."""
    return (isinstance(value, list) and len(value) > 0
            and (all(isinstance(v, dict) for v in value) or all(isinstance(v, list) for v in value)))


def _rows(mapping):
    out = []
    for key, value in mapping.items():
        if _wide(value):
            out.append(f'<tr><th colspan="2" class="wide-key">{_esc(key)}</th></tr>'
                       f'<tr><td colspan="2" class="wide"><div class="scroll">{render_value(value, key)}</div></td></tr>')
        else:
            out.append(f'<tr><th>{_esc(key)}</th><td>{render_value(value, key)}</td></tr>')
    return ''.join(out)


def tool_run_report(record, review=None, comments=(), saved_by=None, issuance=None, rendition=None):
    result = record.get('result', {})
    request = record.get('request') or {}
    fad = result.get('fad')
    fad_status = result.get('fad_status') or (fad.get('status') if isinstance(fad, dict) else None)
    notes = result.get('notes') or []
    head = {'Record': record.get('id'), 'Record version': record.get('record_version'),
            'Tool': f"{record.get('tool_name')} ({record.get('tool')})",
            'Project': record.get('project_name') or record.get('project_id'),
            'Saved (UTC)': record.get('created_at'), 'Application': record.get('app_version'),
            'Fingerprint (SHA-256)': record.get('fingerprint'),
            'Disposition': record.get('disposition', 'not_evaluated'),
            'Input source / notes': record.get('source') or None}
    head.update({f'Calculator · {key}': value for key, value in (record.get('calculator_versions') or {}).items()})
    head = {key: value for key, value in head.items() if value is not None}
    summary = {key: value for key, value in result.items()
               if isinstance(value, (int, float, str, bool)) and key not in HIDDEN_RESULT_KEYS
               and not (isinstance(value, str) and len(value) > 120)}
    detail = {key: value for key, value in result.items()
              if key not in HIDDEN_RESULT_KEYS and key != 'notes' and key not in summary}
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>{_esc(record.get('title'))} · Tool run</title>
<style>
body{{font:13px/1.5 BlinkMacSystemFont,-apple-system,'SF Pro Text','Helvetica Neue','Segoe UI',Helvetica,Arial,sans-serif;color:#1d1d1f;margin:40px auto;max-width:760px;padding:0 16px;-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}}
h1{{font-size:24px;letter-spacing:-.02em;margin:0 0 2px}} h2{{font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#6e6e73;margin:28px 0 8px;padding-bottom:6px;border-bottom:1.5px solid #1d1d1f}}
p.sub{{color:#6e6e73;margin:0 0 14px}}
table{{border-collapse:collapse;width:100%;font-size:12.5px}} th,td{{border:0;border-bottom:1px solid #e5e5ea;padding:5px 8px;text-align:left;vertical-align:top}}
th{{color:#6e6e73;font-weight:500;width:34%;padding-left:0}} td:last-child{{padding-right:0}}
.caveat{{background:#fff7ed;border-left:3px solid #c2410c;border-radius:0 8px 8px 0;padding:10px 14px;margin:14px 0;font-size:12.5px;color:#3a3a3c}}
table.nest{{margin:0;font-size:12px}} table.nest th{{width:30%;color:#6e6e73;font-weight:500}} table.grid th{{width:auto;text-align:right;font-size:11px;font-weight:600;background:#f5f5f7;color:#6e6e73}} table.grid td{{text-align:right}}
ol.nest{{margin:0;padding-left:18px}} .na{{color:#8e8e93}} th.wide-key{{width:auto;color:#1d1d1f;font-weight:600;background:#f5f5f7;padding-left:8px}} td.wide{{padding:0}}
.scroll{{overflow-x:auto}} td.wide table.nest{{font-size:11.5px}} td.wide td,td.wide th{{padding:3px 8px;white-space:nowrap}}
.chart svg{{display:block;max-width:620px;margin:8px auto}}
.comments-appendix{{margin:18px 0}}.comments-appendix .comment-reply{{margin:2px 0 2px 14px;color:#6e6e73}}.comments-appendix .comment-resolved{{color:#1f8a4c}}.comments-appendix .comment-open{{color:#c2410c}}
.notes p{{margin:4px 0;color:#3a3a3c}} .mono{{font-family:ui-monospace,"SF Mono",Menlo,monospace;font-size:11.5px;white-space:pre-wrap;color:#6e6e73}}
@media print{{body{{margin:0 auto}} .scroll{{overflow:visible}} td.wide td,td.wide th{{white-space:normal;font-size:9.5px}}}}
</style></head><body>
<h1>{_esc(record.get('title'))}</h1>{review_line(review, saved_by)}{issuance_line(issuance, rendition)}
<p class="sub">Tool-run record · template {TOOL_REPORT_VERSION} · rendered from the stored record without recalculation.</p>
<div class="caveat"><b>Disposition: not evaluated.</b> This record is a numerical tool result with its original scope;
it is not a fitness-for-service assessment, an applicability determination or an engineering approval.</div>
<h2>Record</h2><table>{_rows(head)}</table>
<h2>Request (complete, as validated and recalculated at save)</h2><table>{_rows(request) or '<tr><td class="na">The stored request is empty.</td></tr>'}</table>
<p class="na">Every stored request field prints above, nested settings included; numbers are the stored values written exactly (shortest round-trip form), not rounded displays.</p>
<h2>Result summary</h2><table>{_rows({'FAD status': fad_status, **summary})}</table>
{f'<div class="chart">{result.get("fad_svg")}</div>' if result.get('fad_svg') else ''}
<h2>Result detail (complete, as stored)</h2><table>{_rows(detail) or '<tr><td class="na">The stored result has no structured blocks beyond the summary.</td></tr>'}</table>
<h2>Notes and limitations (complete)</h2><div class="notes">{''.join(f'<p>{_esc(n)}</p>' for n in notes) or '<p>The stored result carries no notes.</p>'}</div>
{comments_appendix(comments)}{qualification_table('tool-run report', TOOL_REPORT_VERSION, generated=_issued_at(issuance))}<p class="mono">Exact JSON: /api/tool-runs/{_esc(record.get('id'))}</p>
</body></html>'''
