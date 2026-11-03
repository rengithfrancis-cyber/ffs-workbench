"""Read-only development and tracking data for the in-app Development area.

Sources: the frozen evidence manifests (docs/evidence/*.json), the engineering decisions register
(docs/ENGINEERING_DECISIONS_REGISTER.md) and the roadmap (docs/roadmap.json). Nothing here is written.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT/'docs'
REGISTER = DOCS/'ENGINEERING_DECISIONS_REGISTER.md'
REGISTER_PAGE = 'https://claude.ai/artifact/RGFNwQMNWvwqeGf7zZEr56'


def _version_key(version):
    return tuple(int(part) for part in re.findall(r'\d+', version or '0'))


def releases():
    """One row per frozen increment manifest that records an application version and scope."""
    rows = []
    for path in sorted((DOCS/'evidence').glob('*.json')):
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or 'application_version' not in data or 'scope' not in data:
            continue
        checks = data.get('checks', {})
        browser = checks.get('browser', {}) if isinstance(checks.get('browser'), dict) else {}
        rows.append({'version': data['application_version'], 'engine': data.get('engine_version'),
                     'captured': data.get('captured_at_utc'), 'scope': data['scope'],
                     'python': (checks.get('python') or {}).get('passed'), 'javascript': (checks.get('javascript') or {}).get('passed'),
                     'browser': browser.get('expected') or browser.get('browser_error_logs_empty'),
                     'known_limits': data.get('known_limits', ''), 'manifest': f'docs/evidence/{path.name}',
                     'authorship': data.get('authorship', '')})
    rows.sort(key=lambda r: _version_key(r['version']), reverse=True)
    return rows


def effect_class(value):
    v = (value or '').lower()
    if 'non-conservative' in v:
        return 'risk'
    if v.startswith('conservative') or v.startswith('generally conservative'):
        return 'safe'
    if v.startswith('neutral'):
        return 'neutral'
    if v.startswith('per source') or v.startswith('per example'):
        return 'source'
    return 'unknown'


def parse_register(text):
    """Sections and rows of the decisions register (Markdown tables with an ID column)."""
    meta = re.search(r'covers application \*\*(.+?)\*\* \((.+?)\)', text.split('\n---\n', 1)[0])
    sections, current, header = [], None, None
    for line in text.splitlines():
        match = re.match(r'^## ([A-H])\. (.+)$', line)
        if match:
            current = {'key': match.group(1), 'title': match.group(2), 'rows': []}
            sections.append(current)
            header = None
            continue
        if line.startswith('## '):
            current = None
            continue
        if current is not None and line.startswith('| ') and not line.startswith('|---'):
            row = [c.strip() for c in line.strip().strip('|').split('|')]
            if row[0] == 'ID':
                header = row
            elif header and row[0].startswith('EDR-'):
                current['rows'].append(dict(zip(header, row)))
    return (meta.group(1) if meta else ''), (meta.group(2) if meta else ''), sections


def decisions():
    try:
        app, versions, sections = parse_register(REGISTER.read_text())
    except OSError:
        return None
    rows = [r for s in sections for r in s['rows']]
    counts = {}
    for r in rows:
        key = effect_class(r.get('Effect', 'Neutral'))
        counts[key] = counts.get(key, 0) + 1
    attention = [{'id': r['ID'], 'item': r.get('Item', ''), 'effect': r.get('Effect', '')} for r in rows if effect_class(r.get('Effect')) == 'risk']
    return {'covers': app, 'versions': versions, 'total': len(rows), 'by_effect': counts, 'status': 'all open',
            'sections': [{'key': s['key'], 'title': s['title'], 'count': len(s['rows'])} for s in sections],
            'needs_attention': attention, 'file': 'docs/ENGINEERING_DECISIONS_REGISTER.md', 'page': REGISTER_PAGE}


def roadmap():
    try:
        return json.loads((DOCS/'roadmap.json').read_text())
    except (OSError, ValueError):
        return None


CHANGELOG_LINE = re.compile(r'^\*\*(\d+\.\d+\.\d+)\s+(.+?)(?:\s+\(([^()]*(?:\([^()]*\)[^()]*)*)\))?:\*\*\s*(.+)$')
LINK = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')


def changelog(limit=200):   # 0.98.13: more than 40 per-version paragraphs; 0.99.34: more than 80; 0.99.74: more than 120
    """What's new (P2-4): the README's per-version paragraphs, newest first, with the increment record they link to."""
    items = []
    for line in (ROOT/'README.md').read_text().splitlines():
        m = CHANGELOG_LINE.match(line.strip())
        if not m:
            continue
        version, title, context, body = m.groups()
        links = LINK.findall(body)
        summary = LINK.sub(lambda k: k.group(1), body)
        summary = re.sub(r'\s+', ' ', summary).strip()
        if len(summary) > 420:
            summary = summary[:417].rsplit(' ', 1)[0] + '…'
        items.append({'version': version, 'title': title.strip(), 'context': (context or '').strip(), 'summary': summary,
                      'doc': next((href for _, href in links if href.startswith('docs/')), None)})
    items.sort(key=lambda it: tuple(int(n) for n in it['version'].split('.')), reverse=True)
    return items[:limit]


def development_summary(versions, coverage):
    history = releases()
    latest = history[0] if history else None
    return {'versions': versions, 'latest_verification': latest, 'releases': history, 'decisions': decisions(),
            'roadmap': roadmap(), 'coverage': coverage, 'changelog': changelog(),
            'verification_note': 'Automated checks run by the development team on this release. They verify the implementation; they are not an independent validation, which remains with the firm.'}
