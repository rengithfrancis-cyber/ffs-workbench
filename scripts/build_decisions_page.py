"""Render docs/ENGINEERING_DECISIONS_REGISTER.md as a standalone, filterable HTML page.

Usage: python3 scripts/build_decisions_page.py <output.html>
The Markdown register stays the source of truth; this page is a read-only view of it.
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'docs/ENGINEERING_DECISIONS_REGISTER.md'


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    return re.sub(r'\[(.+?)\]\((.+?)\)', r'\1', text)


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def effect_class(value):
    v = value.lower()
    if 'non-conservative' in v:
        return 'risk'
    if v.startswith('conservative') or v.startswith('generally conservative'):
        return 'safe'
    if v.startswith('neutral'):
        return 'neutral'
    if v.startswith('per source') or v.startswith('per example'):
        return 'source'
    return 'unknown'


def parse(text):
    head = text.split('\n---\n', 1)[0]
    meta = re.search(r'covers application \*\*(.+?)\*\* \((.+?)\)', head)
    sections, current, header = [], None, None
    for line in text.splitlines():
        m = re.match(r'^## ([A-H])\. (.+)$', line)
        if m:
            current = {'key': m.group(1), 'title': m.group(2), 'rows': []}
            sections.append(current)
            header = None
            continue
        if line.startswith('## '):
            current = None
            continue
        if current is not None and line.startswith('| ') and not line.startswith('|---'):
            row = cells(line)
            if row[0] == 'ID':
                header = row
            elif header and row[0].startswith('EDR-'):
                current['rows'].append(dict(zip(header, row)))
    return (meta.group(1) if meta else ''), (meta.group(2) if meta else ''), sections


def render(app, versions, sections):
    rows = [r for s in sections for r in s['rows']]
    counts = {k: sum(effect_class(r.get('Effect', 'Unknown')) == k for r in rows) for k in ('risk', 'safe', 'unknown', 'neutral', 'source')}
    labels = {'risk': 'Non-conservative possible', 'safe': 'Conservative', 'unknown': 'Unknown direction',
              'neutral': 'Neutral', 'source': 'Per source'}
    nav = ''.join(f'<a href="#sec-{s["key"]}"><span>{s["key"]}</span>{inline(s["title"])}<b>{len(s["rows"])}</b></a>' for s in sections)
    body = []
    for s in sections:
        items = []
        for r in s['rows']:
            effect = r.get('Effect', '—')
            cls = effect_class(effect) if 'Effect' in r else 'neutral'
            fields = [('Source', r.get('Source')), ('Decision / assumption', r.get('Decision / assumption taken') or r.get('Decision')),
                      ('Verification needed', r.get('Verification needed')), ('Evidence', r.get('Evidence'))]
            search = ' '.join(v for v in r.values()).lower()
            dl = ''.join(f'<div class="f f-{i}"><dt>{k}</dt><dd>{inline(v)}</dd></div>' for i, (k, v) in enumerate(fields) if v)
            items.append(f'''<article class="entry" data-effect="{cls}" data-search="{html.escape(search)}" id="{html.escape(r['ID'])}">
  <header><span class="id">{html.escape(r['ID'])}</span><h3>{inline(r.get('Item', ''))}</h3>
  {'<span class="effect e-'+cls+'">'+inline(effect)+'</span>' if 'Effect' in r else ''}<span class="status">Open</span></header>
  <dl>{dl}</dl></article>''')
        body.append(f'<section class="group" id="sec-{s["key"]}"><h2><span>{s["key"]}</span>{inline(s["title"])}</h2>{"".join(items)}</section>')
    chips = ''.join(f'<button type="button" class="chip e-{k}" data-filter="{k}" aria-pressed="false">{labels[k]} <b>{counts[k]}</b></button>' for k in ('risk', 'unknown', 'safe', 'source', 'neutral'))
    return TEMPLATE.replace('%APP%', html.escape(app)).replace('%VERSIONS%', html.escape(versions)).replace('%TOTAL%', str(len(rows))) \
        .replace('%RISK%', str(counts['risk'])).replace('%NAV%', nav).replace('%CHIPS%', chips).replace('%BODY%', ''.join(body))


TEMPLATE = '''<title>FFS Decisions Register</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Condensed:wght@500;600&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
/* Layout: an inspection-dossier register — sticky filter bar, section index, one entry per decision with its clause and verification ask. */
:root{
  --bg:#f3f5f4;--paper:#ffffff;--ink:#1d2b2a;--muted:#5d6f6c;--line:#d8e0dd;--accent:#14705f;
  --risk:#b03a2e;--risk-bg:#fbeceb;--safe:#1f7a4d;--safe-bg:#e7f4ec;--unk:#6b6457;--unk-bg:#efede8;--src:#2d5d8a;--src-bg:#e8f0f8;--neu:#58666a;--neu-bg:#edf1f2;
  --open:#9a6510;--open-bg:#fbf1df;
  --display:"IBM Plex Sans Condensed","Arial Narrow",sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --bg:#111816;--paper:#18211f;--ink:#e3ebe8;--muted:#9aaba7;--line:#2b3936;--accent:#5cc4a8;
  --risk:#f08a7e;--risk-bg:#3a1f1c;--safe:#7fd3a3;--safe-bg:#18301f;--unk:#c9c0ae;--unk-bg:#2a2823;--src:#8fbbe6;--src-bg:#1b2a38;--neu:#aab8bb;--neu-bg:#222b2d;
  --open:#f0c070;--open-bg:#33281a;color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#111816;--paper:#18211f;--ink:#e3ebe8;--muted:#9aaba7;--line:#2b3936;--accent:#5cc4a8;
  --risk:#f08a7e;--risk-bg:#3a1f1c;--safe:#7fd3a3;--safe-bg:#18301f;--unk:#c9c0ae;--unk-bg:#2a2823;--src:#8fbbe6;--src-bg:#1b2a38;--neu:#aab8bb;--neu-bg:#222b2d;
  --open:#f0c070;--open-bg:#33281a;color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--ink);font:15px/1.55 var(--body);padding-inline:16px;padding-block:0 48px}
.wrap{max-width:1180px;margin:0 auto}
.masthead{padding-block:36px 20px;display:grid;gap:14px;border-bottom:1px solid var(--line)}
.kicker{font:500 12px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}
h1{font:600 clamp(28px,4.4vw,42px)/1.08 var(--display);margin:0;text-wrap:balance;letter-spacing:-.01em}
.lede{max-width:68ch;color:var(--muted);margin:0}
.facts{display:flex;flex-wrap:wrap;gap:10px 28px;font:13px/1.4 var(--mono);color:var(--muted)}
.facts b{color:var(--ink);font-weight:500}
.facts .warn b{color:var(--risk)}
.bar{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;background:var(--bg);padding-block:12px;border-bottom:1px solid var(--line);display:grid;gap:10px}
.bar input{width:100%;font:15px var(--body);padding:10px 12px;border:1px solid var(--line);border-radius:6px;background:var(--paper);color:var(--ink)}
.bar input:focus-visible,.chip:focus-visible,.index a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{font:500 12.5px/1 var(--body);padding:7px 10px;border-radius:999px;border:1px solid var(--line);background:var(--paper);color:var(--ink);cursor:pointer}
.chip b{font:500 12px var(--mono);margin-left:4px;color:var(--muted)}
.chip[aria-pressed="true"]{border-color:currentColor;box-shadow:inset 0 0 0 1px currentColor}
.chip.e-risk[aria-pressed="true"]{color:var(--risk);background:var(--risk-bg)}
.chip.e-safe[aria-pressed="true"]{color:var(--safe);background:var(--safe-bg)}
.chip.e-unknown[aria-pressed="true"]{color:var(--unk);background:var(--unk-bg)}
.chip.e-source[aria-pressed="true"]{color:var(--src);background:var(--src-bg)}
.chip.e-neutral[aria-pressed="true"]{color:var(--neu);background:var(--neu-bg)}
.shown{font:12.5px var(--mono);color:var(--muted)}
.layout{display:grid;grid-template-columns:240px minmax(0,1fr);gap:32px;padding-top:24px}
.index{position:sticky;top:150px;align-self:start;display:grid;gap:2px}
.index a{display:grid;grid-template-columns:22px 1fr auto;gap:8px;align-items:baseline;padding:7px 8px;border-radius:6px;color:var(--ink);text-decoration:none;font-size:13.5px}
.index a:hover{background:var(--paper)}
.index a span{font:600 13px var(--mono);color:var(--accent)}
.index a b{font:400 12px var(--mono);color:var(--muted)}
.group{display:grid;gap:12px;margin-bottom:36px;scroll-margin-top:150px}
.group h2{font:600 22px/1.2 var(--display);margin:0 0 4px;display:flex;gap:12px;align-items:baseline;text-wrap:balance}
.group h2 span{font:600 15px var(--mono);color:var(--accent)}
.entry{background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:16px 18px;display:grid;gap:12px;scroll-margin-top:150px}
.entry header{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 12px}
.entry h3{font:600 16px/1.35 var(--body);margin:0;flex:1 1 300px;min-width:0}
.id{font:500 12.5px var(--mono);color:var(--muted)}
.effect,.status{font:500 11.5px/1 var(--body);padding:5px 8px;border-radius:4px;white-space:nowrap}
.status{color:var(--open);background:var(--open-bg);text-transform:uppercase;letter-spacing:.06em}
.e-risk{color:var(--risk);background:var(--risk-bg)}.e-safe{color:var(--safe);background:var(--safe-bg)}.e-unknown{color:var(--unk);background:var(--unk-bg)}
.e-source{color:var(--src);background:var(--src-bg)}.e-neutral{color:var(--neu);background:var(--neu-bg)}
.chip.e-risk,.chip.e-safe,.chip.e-unknown,.chip.e-source,.chip.e-neutral{background:var(--paper);color:var(--ink)}
dl{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 24px}
.f-1{grid-column:1/-1}
dt{font:500 11px/1.2 var(--mono);text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin-bottom:4px}
dd{margin:0;max-width:75ch;overflow-wrap:anywhere}
code{font:13px var(--mono);background:var(--bg);padding:1px 4px;border-radius:3px}
.empty{padding:24px;border:1px dashed var(--line);border-radius:8px;color:var(--muted)}
.howto{display:grid;gap:8px;max-width:75ch;color:var(--muted);font-size:14px;padding-block:8px 0}
.howto h2{font:600 20px var(--display);color:var(--ink);margin:0}
@media (max-width:860px){.layout{grid-template-columns:1fr}.index{position:static;grid-template-columns:repeat(auto-fill,minmax(180px,1fr))}dl{grid-template-columns:1fr}}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
</style>
<div class="wrap">
  <header class="masthead">
    <div class="kicker">API 579-1/ASME FFS-1:2021 · Part 9 · FFS Workbench</div>
    <h1>Engineering decisions and assumptions awaiting verification</h1>
    <p class="lede">Every source interpretation, project choice and simplifying assumption in the FFS Workbench that a qualified engineer must verify before results are relied on. Every entry is open: none has been independently reviewed, and every calculation keeps the disposition “not evaluated”.</p>
    <div class="facts"><span>Application <b>%APP%</b></span><span><b>%VERSIONS%</b></span><span>Entries <b>%TOTAL%</b></span><span class="warn">Could be non-conservative <b>%RISK%</b></span><span>Source PDF publication status <b>unverified</b></span></div>
  </header>
  <div class="bar">
    <label class="shown" for="q">Search by ID, clause, table or keyword</label>
    <input id="q" type="search" placeholder="e.g. Table 9C.1, discontinuity, EDR-E10, interpolation" autocomplete="off">
    <div class="chips" role="group" aria-label="Filter by effect">%CHIPS%</div>
    <div class="shown" id="shown" aria-live="polite"></div>
  </div>
  <div class="layout">
    <nav class="index" aria-label="Sections">%NAV%</nav>
    <main>%BODY%<p class="empty" id="none" hidden>No entries match. Clear the search or the effect filters.</p>
      <section class="howto"><h2>Recording a verification</h2>
        <p>Record the reviewer, date, decision (accept, modify or reject) and evidence against the entry ID in the verification log of <code>docs/ENGINEERING_DECISIONS_REGISTER.md</code>. A rejected or modified entry needs a code change, a new increment and the listed tests re-run. This page is generated from that file.</p>
        <p>Effect is the likely direction of each choice: conservative overstates driving force or understates capacity; non-conservative possible may understate risk in some cases; neutral affects scope or presentation only.</p></section>
    </main>
  </div>
</div>
<script>
(function(){
  const q=document.getElementById('q'),chips=[...document.querySelectorAll('.chip')],entries=[...document.querySelectorAll('.entry')];
  const groups=[...document.querySelectorAll('.group')],shown=document.getElementById('shown'),none=document.getElementById('none');
  function apply(){
    const term=q.value.trim().toLowerCase(),active=chips.filter(c=>c.getAttribute('aria-pressed')==='true').map(c=>c.dataset.filter);
    let n=0;
    entries.forEach(e=>{const ok=(!term||e.dataset.search.includes(term))&&(!active.length||active.includes(e.dataset.effect));e.hidden=!ok;if(ok)n++;});
    groups.forEach(g=>{g.hidden=!g.querySelector('.entry:not([hidden])');});
    none.hidden=n>0;
    shown.textContent=n===entries.length?`Showing all ${n} entries`:`Showing ${n} of ${entries.length} entries`;
  }
  q.addEventListener('input',apply);
  chips.forEach(c=>c.addEventListener('click',()=>{c.setAttribute('aria-pressed',c.getAttribute('aria-pressed')==='true'?'false':'true');apply();}));
  apply();
})();
</script>
'''


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'.work/decisions-register.html'
    app, versions, sections = parse(SOURCE.read_text())
    out.write_text(render(app, versions, sections))
    print(out, sum(len(s['rows']) for s in sections), 'entries')
