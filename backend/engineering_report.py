"""Engineering calculation package in the layout of a commercial Part 9 report, paginated into letter-size sheets.

Rendered from immutable saved runs and studies only; the engine is never called. Each Level 2 STEP (9.4.3.2) is
written as an equation with the recorded values substituted, for every implemented branch (KCSCLE1 example and
Eq. 9B.187, KCSCLE2, KCSCLL1/2, KCTCL, KCSCCE1/2, KCSCCL1/2, KSTC, KSSCCL1/2, KSSCCE1/2, KPTC, KPSCL1, KPSCE1/2, embedded KPECL/KPECE1/KPECE2 and the shell embedded identifiers), together with the Annex 2C shell values and the Part 3 brittle fracture
steps when they were recorded. Every substituted result is re-evaluated here from the recorded inputs and must
reproduce the recorded engine output (relative 1e-6); otherwise the substitutions are withheld and only the
recorded values are shown.

Pagination: content is laid out server-side into sheets of a fixed printable height using conservative height
estimates, so the table of contents carries page numbers and each sheet prints "n/N". A browser check measures
that no sheet overflows for the demo reports.
"""
import math
import re
from datetime import datetime, timezone

from .figures import ACCENT, BASE_COLOR, EDGE_COLOR, FIGURE_VERSION, SANS, caption, fad_chart, figure_payload, selection
from .ffs.component import cylinder, figure_3_5, temperature_reduction
from .ffs.plate import g_from_newman_raju, g_table_9b_3, newman_raju, shell_surface_correction, width_factor_membrane
from .ffs.hole import hole_reference, one_crack_factor, sc1_mm, sc2_factors, tc_factors
from .ffs import weight_function as wfm
from .ffs.fad_points import interior_point
from .ffs.arbitrary_engine import PAIRED_FIGURE, profile_points
from .report_qualification import qualification_rows
from .reports import number, report_document, text
from .review_flags import review_flags
from .comments import appendix_html as comments_appendix, threads as comment_threads
from .reviews import label as review_label, mark as review_mark, unreviewed as review_unreviewed

ENGINEERING_REPORT_VERSION = '2.43.0'  # 2.43.0: the crack-front interior maximum plotted and listed with the endpoints (0.99.41, R-52); 2.42.0: the crack-front evaluation row (0.99.36); 2.41.0: selected Level 3 method governs the level outcome; Method C not-evaluated state; monitoring dimension (0.99.24); 2.40.0: STEPs 8/9 negative K set to zero (0.99.23); 2.39.0: Level 3 Methods C and E (0.99.22); 2.38.0: remediation, monitoring and the 9.8.2 checklist (0.99.21); 2.37.0: declared STEP 6 conditions (0.99.20); 2.36.0: Annex 9I averaged-K band (0.99.19); 2.35.0: assessment level outcome and the limiting flaw size (0.99.18); 2.34.0: Table 9.1 datasheet and 9.3 data-requirements band (0.99.16); 2.33.0: Part 9 scope and basis band (0.99.15); 2.32.0: Eq. 9.23 FAD option and the Figure 9.20(a) tearing locus (0.99.14); 2.31.0: through-wall flaws in every representation never format the blank depth (KCTCC1/2, KPHTC1/2) and the Method D extension row (0.99.12, Codex R-26/R-27); 2.30.0: the 9B.14 arbitrary-stress solutions (0.99.9); 2.29.0: cracks at a hole in a plate (KPHTC1/2, KPHSC1/2) derivation (0.99.8); 2.28.0: circumferential through-wall KCTCC1/2 derivation (0.99.7); 2.27.0: plate options in saved assessments — Table 9B.3 fits, Eq. 9B.41/9B.42 membrane width factor, 9B.3.4.2(d) shell Ms (0.99.6); 2.26.0: outside-surface families — Eq. 9B.188/9B.177 forms, Pb = -p/2 (9C.50), external Table 9C.2 column (0.99.5); 2.25.0: issuance band and ISSUED/RENDITION/SUPERSEDED marks (0.99.0); 2.24.0: source and method qualification band (0.96.1, E-03)
TOLERANCE = 1e-6

# Page geometry (CSS px at 96 dpi): letter, 0.5 in margins → 7.5 in × 10 in printable.
PAGE_WIDTH, PAGE_HEIGHT = 720, 960
HEADER, FOOTER = 38, 30
BUDGET = PAGE_HEIGHT - HEADER - FOOTER - 16  # safety margin below the printable body
CHAR = 6.6      # conservative mean glyph width at 12 px (San Francisco measures about 5.7, Helvetica 5.4)
LINE = 17.5     # 12 px × 1.45 line height
GAP = 12        # space after a block
MPA_PER_PSI = 0.006894757293168361

STYLE = f'''
body{{font:12px/1.45 {SANS};color:#1d1d1f;background:#f5f5f7;margin:0;-webkit-print-color-adjust:exact;print-color-adjust:exact;-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}}
main{{max-width:none;padding:0;margin:0;background:transparent}}
.toolbar{{max-width:8.5in;margin:14px auto 0;font-size:11px;color:#6e6e73}}.toolbar a{{color:{ACCENT};text-decoration:none;font-weight:500}}
.sheet{{width:8.5in;height:11in;box-sizing:border-box;padding:.5in;margin:16px auto;background:#fff;box-shadow:0 1px 2px #0000000d,0 18px 44px -14px #00000024;display:flex;flex-direction:column}}
.sheet-head{{height:30px;flex:none;display:flex;justify-content:space-between;align-items:flex-start;font-size:10px;color:#6e6e73;letter-spacing:.02em;border-bottom:1px solid #e5e5ea;margin-bottom:8px}}
.sheet-body{{flex:1;overflow:hidden}}
.sheet-foot{{height:30px;flex:none;display:flex;justify-content:space-between;align-items:flex-end;font-size:10px;color:#8e8e93;border-top:1px solid #e5e5ea}}
.page-number{{color:#1d1d1f;font-weight:500}}
h1{{font-size:30px;line-height:1.1;letter-spacing:-.022em;font-weight:700;margin:0 0 6px}}
h2.flaw{{font-size:16px;font-weight:700;letter-spacing:-.012em;text-align:left;margin:3px 0 11px}}
.cover{{padding:10px 0 20px;margin-bottom:18px;border-bottom:1px solid #d2d2d7}}.cover .eyebrow{{color:{ACCENT};letter-spacing:.14em;font-size:10.5px;font-weight:600}}
.cover p{{color:#6e6e73;font-size:13px;margin:4px 0 0}}
.cover dl{{display:grid;grid-template-columns:150px 1fr;gap:7px 18px;margin:18px 0 0}}.cover dt{{color:#6e6e73;font-weight:500}}.cover dd{{margin:0}}
.toc a{{display:flex;gap:8px;color:#1d1d1f;text-decoration:none;padding:5px 0;border-bottom:1px solid #e5e5ea}}.toc a::after{{content:"";flex:1;order:1}}.toc a span{{order:2;color:#6e6e73}}
table.band{{border-collapse:collapse;margin:0 0 12px;width:100%;table-layout:fixed;font-size:12px}}
table.band th,table.band td{{white-space:normal;overflow-wrap:anywhere;padding:3px 8px;border:0;border-bottom:1px solid #e5e5ea;vertical-align:top;text-align:left;background:none;line-height:1.45}}
table.band th:first-child,table.band td:first-child{{padding-left:0}}table.band th:last-child,table.band td:last-child{{padding-right:0}}
table.band th.band{{color:#1d1d1f;font-weight:700;text-align:left;border-bottom:1.5px solid #1d1d1f;padding-left:0;padding-right:0}}
table.band th.sub{{background:#f5f5f7;color:#6e6e73;font-weight:600;font-size:11px;text-align:left}}table.band th.sub.col{{text-align:right}}
table.band td.label{{color:#6e6e73;font-weight:500}}table.band td.value{{text-align:left}}
table.band td.num,table.band td.ref{{text-align:right}}table.band td.ref{{font-weight:600}}
sup,sub{{line-height:0}}
.step{{display:flex;align-items:center;gap:10px;height:18px;margin:4px 0 6px;font-size:10.5px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:{ACCENT}}}.step::after{{content:"";flex:1;height:1px;background:#e5e5ea}}
.ok{{color:#1f8a4c;font-weight:600}}.warn{{color:#c2410c;font-weight:600}}.na{{color:#8e8e93}}
figure{{margin:0 0 12px;border:0}}figure svg{{display:block;width:100%;height:auto}}
figure.fad svg{{width:540px;margin:0 auto}}figure.flaw svg{{width:520px;margin:0 auto}}
figure figcaption{{font-size:10.5px;line-height:1.4;padding:6px 0;border-top:1px solid #e5e5ea;border-bottom:1px solid #e5e5ea;color:#6e6e73}}
.figure-head{{color:#1d1d1f;font-weight:700;text-align:left;padding:3px 0;height:18px;border-bottom:1.5px solid #1d1d1f;margin-bottom:6px}}
.prototype{{border:0;border-left:3px solid #c2410c;border-radius:0 8px 8px 0;background:#fff7ed;color:#3a3a3c;padding:8px 12px;margin:0 0 12px;font-size:11.5px;line-height:1.45}}
.fineprint{{font-size:10.5px;color:#6e6e73;line-height:1.4;margin:0 0 10px}}
a{{color:{ACCENT}}}
@page{{size:letter;margin:.5in}}
@media print{{body{{background:#fff}}.toolbar{{display:none}}.sheet{{width:7.5in;height:10in;padding:0;margin:0;box-shadow:none;break-after:page}}.sheet:last-child{{break-after:auto}}}}
@media screen and (max-width:860px){{.sheet{{width:100%;height:auto;padding:16px}}.sheet-body{{overflow:visible}}}}
.comments-appendix{{margin:10px 0 14px}}.comments-appendix h2{{font-size:13px;margin:0 0 4px}}.comments-appendix ol{{margin:0;padding-left:18px}}.comments-appendix li{{margin:6px 0;font-size:11.5px;line-height:1.45}}.comments-appendix .comment-body{{margin:2px 0}}.comments-appendix .comment-reply{{margin:2px 0 2px 12px;color:#6e6e73}}.comments-appendix .comment-resolved{{margin:2px 0;color:#1f8a4c}}.comments-appendix .comment-open{{margin:2px 0;color:#c2410c}}
'''


def _close(a, b):
    if a is None or b is None:
        return False
    return math.isclose(a, b, rel_tol=TOLERANCE, abs_tol=1e-9)


def fi(value):
    """A value inside an expression: grouped, no trailing zeros, negatives in parentheses."""
    value = value + 0.0   # no "-0"
    s = format(value, ',.10g')
    return f'({s})' if value < 0 else s


def fv(value):
    return format(value, ',.10g')


def qty(value, unit):
    """A recorded input with its unit; a blank input (0.94.0: not used by the route) prints as such."""
    return 'Not entered (not used by this route)' if value is None else f'{fv(value)} {unit}'


def fs(value):
    value = value + 0.0 if abs(value) >= 5e-13 else 0.0   # no "-0"
    return f'{value:,.0f}' if abs(value) >= 1000 else f'{value:.1f}' if abs(value) >= 100 else f'{value:.4g}'


def fk(value):
    return f'{value:,.2f}'


def fr(value):
    return f'{value:.4f}'


def fg(value):
    """A coefficient inside an expression: four decimals, negatives in parentheses."""
    return f'({value:.4f})' if value < 0 else f'{value:.4f}'


def fl(value):
    """A life in cycles or hours: grouped integer, or four significant figures below 100."""
    return f'{value:,.0f}' if abs(value) >= 100 else f'{value:.4g}'


def ft(value):
    return f'{value:.1f}'


def units(request):
    si = request['inputs']['unit_system'] == 'SI'
    return {'si': si, 'length': 'mm' if si else 'in', 'stress': 'MPa' if si else 'psi', 'temperature': '°C' if si else '°F',
            'k': 'MPa√m' if si else 'psi√in', 'k_scale': 1.0 if si else 1000.0,
            'k_length_scale': 0.001 if si else 1.0, 'trace_stress_scale': 1.0 if si else 1000.0}


# ---------------------------------------------------------------- blocks and height estimates

def _visible(html):
    return re.sub(r'<[^>]+>', '', html).replace('&gt;', '>').replace('&lt;', '<').replace('&amp;', '&').replace('&nbsp;', ' ')


def _lines(html, width):
    return max(1, math.ceil((len(_visible(html))*CHAR + 16)/max(width, 40)))


class Table:
    """A titled table that can be split across sheets by rows."""

    def __init__(self, title, rows, *, sub=None, header=None, widths=(0.38, 0.62), classes=None):
        self.title, self.rows, self.sub, self.header = title, rows, sub, header
        self.widths = widths
        self.classes = classes or ['label', 'value']

    def _row_height(self, row):
        if row[0] in ('__sub__', '__note__'):
            return _lines(row[1], PAGE_WIDTH)*LINE + 8
        return max(_lines(cell, w*PAGE_WIDTH) for cell, w in zip(row, self.widths))*LINE + 8

    def head_height(self):
        h = _lines(self.title, PAGE_WIDTH)*LINE + 8
        if self.sub:
            for part in self.sub.split('<br>'):
                h += _lines(part, PAGE_WIDTH)*LINE
            h += 8
        if self.header:
            h += self._row_height(self.header)
        return h

    def height(self, rows=None):
        return self.head_height() + sum(self._row_height(r) for r in (self.rows if rows is None else rows)) + GAP

    def html(self, rows=None, continued=False):
        n = len(self.widths)
        cols = ''.join(f'<col style="width:{w*100:.2f}%">' for w in self.widths)
        title = self.title + (' (continued)' if continued else '')
        head = f'<tr><th class="band" colspan="{n}">{title}</th></tr>'
        if self.sub:
            head += f'<tr><th class="sub" colspan="{n}">{self.sub}</th></tr>'
        if self.header:
            head += '<tr>' + ''.join(f'<th class="sub col">{h}</th>' for h in self.header) + '</tr>'
        body = []
        for row in (self.rows if rows is None else rows):
            if row[0] == '__sub__':
                body.append(f'<tr><th class="sub" colspan="{n}">{row[1]}</th></tr>')
            elif row[0] == '__note__':
                body.append(f'<tr><td colspan="{n}"><i>{row[1]}</i></td></tr>')
            else:
                body.append('<tr>' + ''.join(f'<td class="{c}">{cell}</td>' for cell, c in zip(row, self.classes)) + '</tr>')
        return f'<table class="band"><colgroup>{cols}</colgroup>{head}{"".join(body)}</table>'


class Html:
    def __init__(self, html, height):
        self.content, self._height = html, height

    def height(self):
        return self._height

    def html(self):
        return self.content


def band(title, rows, *, sub=None):
    return Table(title, rows, sub=sub, widths=(0.38, 0.62), classes=['label', 'value'])


def eqs(title, rows, *, sub=None):
    return Table(title, rows, sub=sub, widths=(0.79, 0.21), classes=['eq', 'ref'])


def grid(title, headers, rows, *, sub=None):
    n = len(headers)
    return Table(title, rows, sub=sub, header=headers, widths=tuple([1/n]*n), classes=['num']*n)


def step(n):
    return Html(f'<p class="step">Step {n}</p>', 28)


def note(html):
    return Html(f'<p class="fineprint">{html}</p>', _lines(html, PAGE_WIDTH*1.1)*15 + 12)


def figure_block(head, svg, caption_text, height, cls=''):
    cap = _lines(caption_text, PAGE_WIDTH*1.1)*14.7 + 12
    return Html(f'<figure class="{cls}"><div class="figure-head">{head}</div>{svg}<figcaption>{caption_text}</figcaption></figure>',
                26 + height + cap + GAP + 4)


# ---------------------------------------------------------------- shared helpers

def trace_value(result, symbol):
    for row in result.get('trace', []):
        if row['symbol'] == symbol:
            return row['value']
    return None


def status_word(within):
    if within is None:
        return '<span class="na">Not determined</span>'
    return '<span class="ok">Inside FAD envelope</span>' if within else '<span class="warn">Outside FAD envelope</span>'


def run_selection(request, result):
    inputs = request['inputs']
    surface = (result.get('primary_loading') or {}).get('surface', 'inside')
    method = result.get('method', '')
    crack_type = 'through_wall' if result.get('crack_type') == 'through_wall' else 'surface'
    fwj = request.get('fillet')
    if result.get('component_geometry') == 'fillet' and fwj:
        return selection(method='KFWSCE1', component='fillet', inside_radius=fwj.get('half_width'), thickness=inputs['thickness'], depth=inputs['depth'],
                         half_length=inputs['half_length'], nozzle_thickness=fwj['weld_toe_radius'], unit=units(request)['length'])
    rng = request.get('ring')
    if result.get('component_geometry') == 'ring' and rng:
        return selection(method=method, component='ring', inside_radius=inputs['inside_radius'], thickness=inputs['thickness'], depth=inputs['depth'], unit=units(request)['length'])
    bar = request.get('bar')
    if result.get('component_geometry') == 'bar' and bar:
        return selection(method=method, component='bar', inside_radius=inputs['thickness']/2, depth=inputs['depth'], unit=units(request)['length'])
    noz = request.get('nozzle')
    if result.get('component_geometry') == 'nozzle' and noz:
        return selection(method=method, component='nozzle', inside_radius=noz['nozzle_diameter'], thickness=inputs['thickness'], depth=inputs['depth'],
                         nozzle_thickness=noz['nozzle_thickness'], unit=units(request)['length'])
    emb = request.get('embedded')
    if result.get('component_geometry') == 'embedded' and emb:
        return selection(method=method, component='embedded', orientation=emb.get('orientation', 'longitudinal'),
                         crack_length='infinite' if emb['shape'] == 'infinite' else 'finite', inside_radius=emb['d1'], thickness=inputs['thickness'],
                         depth=inputs['depth'], half_length=inputs['half_length'] if emb['shape'] == 'elliptical' else None, unit=units(request)['length'])
    arb = request.get('arbitrary')
    if result.get('component_geometry') == 'arbitrary' and arb:
        fam = arb['family']
        sel = selection(surface=arb.get('surface', 'inside'), inside_radius=None if fam.startswith('plate') else inputs['inside_radius'], thickness=inputs['thickness'],
                        depth=inputs['depth'], half_length=inputs['half_length'] if fam.endswith('semi') else None, unit=units(request)['length'], **PAIRED_FIGURE[fam])
        method_, rmethod, clause = wfm.FAMILIES[fam]
        kc, rc = clause.split(' / ')
        sel.update(solution=method_, solution_clause=kc, reference_solution=rmethod, reference_clause=rc,
                   loading='through-wall arbitrary stress distribution (9B.14 weight function)')
        return sel
    hol = request.get('hole')
    if result.get('component_geometry') == 'hole' and hol:
        through = hol['shape'] in ('tc1', 'tc2')
        return selection(method=method, component='hole', inside_radius=hol['hole_radius'], thickness=inputs['thickness'],
                         depth=None if through else inputs['depth'], half_length=inputs['half_length'], unit=units(request)['length'])
    plt = request.get('plate')
    if result.get('component_geometry') == 'plate' and plt:
        return selection(method=method, component='plate', crack_type='through_wall' if plt['shape'] == 'through_wall' else 'surface',
                         crack_length='infinite' if plt['shape'] == 'infinite' else 'finite', inside_radius=plt.get('half_width'),
                         thickness=inputs['thickness'], depth=None if plt['shape'] == 'through_wall' else inputs['depth'],
                         half_length=None if plt['shape'] == 'infinite' else inputs['half_length'], unit=units(request)['length'])
    sph = request.get('sphere')
    if result.get('component_geometry') == 'sphere' and sph:
        return selection(method=method, component='sphere', crack_type='through_wall' if sph['shape'] == 'through_wall' else 'surface',
                         crack_length='infinite' if sph['shape'] == '360' else 'finite', surface=sph.get('surface', 'inside'),
                         inside_radius=inputs['inside_radius'], thickness=inputs['thickness'],
                         depth=None if sph['shape'] == 'through_wall' else inputs['depth'],
                         half_length=None if sph['shape'] == '360' else inputs['half_length'], unit=units(request)['length'])
    circ = request.get('circumferential')
    if result.get('crack_orientation') == 'circumferential' and circ:
        through = circ['shape'] == 'through_wall'                     # 0.99.12 (Codex R-27): KCTCC1/KCTCC2 have no depth
        return selection(method=method, orientation='circumferential', crack_length='infinite' if circ['shape'] == '360' else 'finite',
                         crack_type='through_wall' if through else 'surface', surface=circ['surface'], inside_radius=inputs['inside_radius'],
                         thickness=inputs['thickness'], depth=None if through else inputs['depth'],
                         half_length=None if circ['shape'] == '360' else inputs['half_length'], unit=units(request)['length'])
    if crack_type == 'through_wall' or method in ('KCSCLL1', 'KCSCLL2', 'KCTCL'):
        method = 'KCSCLE1' if method == 'KCSCLL1' else 'KCSCLE2'
    return selection(method=method, crack_type=crack_type, crack_length=result.get('crack_length', 'finite'),
                     surface='inside' if surface == 'through_wall' else surface,
                     inside_radius=inputs['inside_radius'], thickness=inputs['thickness'], depth=inputs['depth'],
                     half_length=inputs['half_length'], unit=units(request)['length'])


class Work:
    """Accumulates blocks and (derived, recorded) checks; the derivation is used only if every check reproduces."""

    def __init__(self):
        self.blocks, self.checks = [], []

    def add(self, *blocks):
        self.blocks.extend(blocks)

    def check(self, mine, recorded):
        self.checks.append((mine, recorded))
        return mine

    def ok(self):
        return all(_close(m, r) or (abs(m) < 1e-9 and abs(r or 0) < 1e-9) for m, r in self.checks)


# ---------------------------------------------------------------- material (STEP 4)

def material_blocks(request, result, u, w, basis=None):
    m = result.get('material') or {}
    basis = basis or {}
    kmat = trace_value(result, 'Kmat')*u['k_scale']
    if m.get('mode') == 'indexed_curve':
        si = u['si']
        t_, tref = m['assessment_temperature'], m['reference_temperature']
        tf, treff = (t_*9/5+32, tref*9/5+32) if si else (t_, tref)
        if m['curve'] == 'KIR':
            title = 'Lower Bound for Ferritic Materials – Dynamic Initiation or Crack Arrest – 9F.4.2'
            form, eq, c0, c1, k, shift = 'K<sub>IR</sub> = (26.8 + 1.223·exp(0.0144·(T − T<sub>ref</sub> + 160)))·10<sup>3</sup>', '9F.47', 26.8, 1.223, .0144, 160
        else:
            title = 'Lower Bound for Ferritic Materials – Crack Initiation – 9F.4.2'
            form, eq, c0, c1, k, shift = 'K<sub>IC</sub> = (33.2 + 2.806·exp(0.02·(T − T<sub>ref</sub> + 100)))·10<sup>3</sup>', '9F.45', 33.2, 2.806, .02, 100
        raw = 1000*(c0+c1*math.exp(k*(tf-treff+shift)))
        raw_disp = raw*MPA_PER_PSI*0.0254**0.5 if si else raw
        w.check(raw_disp, m.get('uncapped_toughness'))
        sym = f'K<sub>{m["curve"][1:]}</sub>'
        rows = [(f'Assessment temperature, T = {fv(t_)} {u["temperature"]}' + (f' = {fv(round(tf, 4))} °F' if si else ''), ''),
                (f'T<sub>ref</sub> = {fv(tref)} {u["temperature"]}' + (f' = {fv(round(treff, 4))} °F' if si else '')
                 + f' <span class="fineprint">({text(m.get("source", ""))})</span>', ''),
                *([(f'T<sub>ref</sub> from Part 9 Table 9.2{"M" if si else ""} (the Level 1 reference temperature, 9F.2.4.4), curve {text(m["tref_derivation"]["exemption_curve"])}, '
                    f'{text(m["tref_derivation"]["steel_type"]).replace("_", " ")} steel, σ<sub>msys</sub> = {fv(m["tref_derivation"]["smys"])} {text(m["tref_derivation"].get("smys_unit", "MPa" if si else "ksi"))}: '
                    f'rows ({fv(m["tref_derivation"]["rows"][0][0])}, {fv(m["tref_derivation"]["rows"][0][1])}) and ({fv(m["tref_derivation"]["rows"][1][0])}, {fv(m["tref_derivation"]["rows"][1][1])}), '
                    f'weight {fv(round(m["tref_derivation"]["weight"], 4))}; T<sub>ref</sub> = {fv(round(m["tref_derivation"]["tref"], 4))} {u["temperature"]}', 'Table 9.2, 9F.30–9F.33')]
                  if m.get('tref_derivation', {}).get('basis') == 'table_9_2' else []),
                *([(f'T<sub>ref</sub> from the ASME exemption curve {text(m["tref_derivation"]["exemption_curve"])} Charpy transition (9F.2.4.2–9F.2.4.3): '
                    f'D = {fv(m["tref_derivation"]["D"])}, C = {fv(m["tref_derivation"]["C"])}, C<sub>V-US</sub> = {fv(round(m["tref_derivation"]["cv_upper"], 4))}, '
                    f'C<sub>V-LS</sub> = {fv(round(m["tref_derivation"]["cv_lower"], 4))}, C<sub>V</sub> = {fv(m["tref_derivation"]["cv"])} ({text(m["tref_derivation"]["cv_basis"])}); '
                    'T<sub>ref</sub> = D + (C/2)·ln[(C<sub>V</sub> − C<sub>V-LS</sub>)/(C<sub>V-US</sub> − C<sub>V</sub>)]', '9F.22–9F.29')]
                  if m.get('tref_derivation', {}).get('basis', 'charpy_exemption') == 'charpy_exemption' and m.get('tref_derivation') else []),
                *([('Curve selection', text(m['hydrogen_rule']))] if m.get('hydrogen_rule') else []),
                (form + (' psi√in (US form)' if si else ''), eq),
                (f'{sym} = ({c0} + {c1}·exp({k}·({fi(round(tf, 6))} − {fi(round(treff, 6))} + {shift})))·10<sup>3</sup> =', f'{fk(raw)} psi√in'),
                *([('Converted to SI', f'{fk(raw_disp)} MPa√m')] if si else [])]
        if m.get('cap_applied'):
            rows.append((f'Upper-shelf cap applied: K<sub>mat</sub> = min({sym}, {fk(m["upper_shelf_toughness"])})', f'{fk(kmat)} {u["k"]}'))
        rows.append((f'K<sub>mat</sub> = {sym} =' if not m.get('cap_applied') else 'K<sub>mat</sub> =', f'{fk(kmat)} {u["k"]}'))
        return [eqs('Material Toughness', rows, sub=title)]
    if m.get('mode') == 'upper_shelf_charpy' and m.get('option') == 'B':
        rows = [(text(m['equation']), f'{fk(kmat)} {u["k"]}'), ('Basis', text(m.get('source', '')) + ' · ' + text(m.get('applicability_note', '')))]
        return [eqs('Material Toughness', rows, sub='Upper Shelf Fracture Toughness – 9F.4.4.2 Option B')]
    if m.get('mode') in ('asme_viii', 'test_data'):
        rows = [(text(m['equation']), f'{fk(kmat)} {u["k"]}'), ('Basis', text(m.get('source', '')) + ' · ' + text(m.get('applicability_note', '')))]
        if m.get('size_note'):
            rows.append(('Thickness', text(m['size_note'])))
        sub = ('ASME B&PV Code, Section VIII Division 1 and 2 Fracture Toughness – 9F.3.5' if m['mode'] == 'asme_viii'
               else 'Fracture Toughness from a Test Result – 9F.76 to 9F.78')
        return [eqs('Material Toughness', rows, sub=sub)]
    if m.get('mode') in ('upper_shelf_charpy', 'austenitic_table'):
        S, K = u['stress'], u['k']
        if m['mode'] == 'upper_shelf_charpy':
            rows = [(f'Upper-shelf Charpy energy (full size), C<sub>V-US</sub> = {fv(m["cv_upper_shelf"])} {text(m["cv_unit"])} · {text(m["correlation"].replace("_", " "))} correlation', ''),
                    (f'J<sub>1mm</sub> = {"0.74" if m["cv_unit"] == "J" and m["correlation"] == "median" else "0.53" if m["cv_unit"] == "J" else "6.248" if m["correlation"] == "median" else "4.482"}·C<sub>V-US</sub><sup>1.28</sup> =', f'{fv(round(m["j1mm"], 4))} {text(m["j_unit"])} <i>({text(m["equations"][0])})</i>'),
                    (f'J<sub>crit</sub> = 0.7·J<sub>1mm</sub> =', f'{fv(round(m["j_crit"], 4))} {text(m["j_unit"])} <i>(9F.90)</i>'),
                    (f'K<sub>mat-US</sub> = (J<sub>crit</sub>·E/(1 − ν<sup>2</sup>))<sup>1/2</sup> with E = {fv(m["modulus"])} {S}, ν = {fv(m["poisson"])} <i>(9F.36)</i> =', f'{fk(kmat)} {K}'),
                    ('Basis', text(m.get('source', '')) + ' · ' + text(m.get('applicability_note', '')))]
            return [eqs('Material Toughness', rows, sub='Upper Shelf Fracture Toughness – Wallin J-integral correlation – 9F.4.4.2 Option A')]
        rows = [(f'Table {"9F.2M" if m["j_unit"] == "kJ/m²" else "9F.2"}: {text(m["condition"].replace("_", " "))}, {text(m["bound"].replace("_", " "))}, '
                 f'T = {fv(round(m["temperature"], 2))} {text(m["temperature_unit"])} ({text(m["band_basis"])}): J<sub>c</sub> =', f'{fv(round(m["j_c"], 4))} {text(m["j_unit"])}'),
                (f'K<sub>JC</sub> = (J<sub>c</sub>·E/(1 − ν<sup>2</sup>))<sup>1/2</sup> with E = {fv(m["modulus"])} {S}, ν = {fv(m["poisson"])} <i>(9F.36)</i> =', f'{fk(kmat)} {K}'),
                ('Basis', text(m.get('source', '')) + ' · ' + text(m.get('applicability_note', '')))]
        return [eqs('Material Toughness', rows, sub='Fracture Toughness of Austenitic Stainless Steel – 9F.4.12 (Types 304, 308, 309, 316, 321, 347)')]
    if m.get('mode') == 'supplied' or not m:
        evidence = (basis.get('material_source') or '').strip()
        rows = [('K<sub>mat</sub> from fracture toughness data for the component (9.4.3.2 STEP 4, 9.3.5.2), as recorded', f'{fk(kmat)} {u["k"]}'),
                ('Toughness evidence', text(evidence) if evidence else
                 '<span class="warn">No toughness evidence recorded. STEP 4 takes actual data for the component or an Annex 9F estimate '
                 '(9F.4.2 lower bound, 9F.4.3 transition, 9F.4.4 upper shelf, 9F.4.5 dynamic/arrest, 9F.4.12 austenitic) — engineering review.</span>')]
        return [eqs('Material Toughness', rows, sub='Supplied value; not an Annex 9F estimate')]
    rows = [(text(k.replace('_', ' ').capitalize()), text(number(v) if isinstance(v, float) else v))
            for k, v in m.items() if not isinstance(v, (dict, list)) and v is not None]
    rows.append(('K<sub>mat</sub> (resolved)', f'{fk(kmat)} {u["k"]}'))
    blocks = [band('Material Toughness', rows, sub=text(m.get('equation', m.get('mode', ''))))]
    adj = m.get('t0_adjustment')
    if adj:
        T = text(m.get('temperature_unit', ''))
        arows = [('Master Curve T<sub>0</sub> before adjustment (9F.4.3.2)', f'{fv(round(adj["t0_static"], 3))} {T}')]
        for st in adj['steps'][1:]:
            eq = ', '.join(e for e in st.get('equations', []) if e)
            if 'shift' in st and 'gamma' in st:
                detail = (f'Γ = {fr(st["gamma"])}, K̇ = {fv(st["k_rate_dynamic"])} vs {fv(st["k_rate_static"])}, σ<sub>ysA</sub> = {fv(round(st["yield_strength"], 3))}: '
                          f'ΔT<sub>s</sub> = {fv(round(st["shift"], 3))} {T}')
            elif 'shift' in st and 'concentration_ppm' in st:
                detail = f'H = {fv(st["concentration_ppm"])} ppm: shift {fv(round(st["shift"], 3))} {T} — {text(st["note"])}'
            elif 'shift' in st:
                detail = (f'σ<sub>ysA</sub> = {fv(round(st["yield_strength"], 3))}' + (f', Ni = {fv(st["nickel_percent"])} %' if st.get('nickel_percent') is not None else '')
                          + f': ΔT<sub>s</sub> = {fv(round(st["shift"], 3))} {T}')
            else:
                detail = (f'{text(st["parameter"])} = {fv(round(st["value"], 3))} ({text(st["basis"])}), FATT = {fv(round(st["fatt"], 3))} {T}, '
                          f'T<sub>0</sub> = {fv(round(st["t0_embrittled"], 3))} {T} — {text(st["rule"])}')
            arows.append((text(st['step']) + (f' <i>({text(eq)})</i>' if eq else ''), detail + f' → T<sub>0</sub> = {fv(round(st["t0"], 3))} {T}'))
        arows.append(('T<sub>0</sub> used for K<sub>mat</sub> (9F.4.3.3)', f'{fv(round(adj["t0_used"], 3))} {T} · {text(adj["loading_rate"])} toughness'))
        arows.append(('Basis', text(adj['basis'])))
        arows.append(('__note__', text(adj['order']) + '. ' + text(adj['yield_note'])))
        blocks.append(band('Master Curve T0 Adjustments (9F.4.5–9F.4.7)', arows))
    c9 = m.get('constraint_9h')
    if c9:
        T = text(m.get('temperature_unit', '')); S = u['stress']
        st = c9['stresses']
        def ms(k):
            d = st[k]
            return f'σ<sub>m</sub> = {fv(round(d["membrane"], 3))}, σ<sub>b</sub> = {fv(round(d["bending"], 3))} {S}' + (
                f' (deviation from the line over 0–a {d["deviation"]:.1%})' if d.get('deviation') is not None else f' ({text(d.get("basis", ""))})')
        crow = [('STEP 1 · primary (9H.1/9H.2)', ms('primary')), ('STEP 1 · secondary', ms('secondary')), ('STEP 1 · residual', ms('residual')),
                (f'STEP 2 · {text(c9["table"])}', f'c/a = {fr(c9["c_over_a"])}, a/t = {fr(c9["a_over_t"])}' + (f', t/R<sub>i</sub> = {fr(c9["t_over_ri"])}' if c9.get('t_over_ri') else '')
                 + f': τ<sub>m</sub> = {fr(c9["tau_m"])}, τ<sub>b</sub> = {fr(c9["tau_b"])} · {text(c9["interpolation"])}'),
                ('STEPs 3–5 · T-stress (9H.3–9H.7)', f'T<sup>P</sup> = {fv(round(c9["t_primary"], 2))}, T<sup>SR</sup> = max(T<sup>S</sup> + T<sup>R</sup>, −0.4σ<sub>ys</sub>) = {fv(round(c9["t_secondary_residual"], 2))}, '
                 f'T<sub>σ</sub> = {fv(round(c9["t_sigma"], 2))} {S}'),
                ('STEPs 6–7 · ΔT<sub>0</sub>, T<sub>0</sub><sup>CM</sup> (9H.8–9H.12)', f'ΔT<sub>0</sub> = {fv(round(c9["delta_t0"], 3))} {T}; T<sub>0</sub><sup>CM</sup> = {fv(round(c9["t0"], 3))} + ΔT<sub>0</sub> = {fv(round(c9["t0_cm"], 3))} {T}'),
                ('STEPs 8–10 · K<sub>mat</sub> (9H.13–9H.17)', f'K<sub>median</sub> = {fk(c9["k_median"])}, L = {fv(round(c9["crack_front_length"], 4))}, P<sub>f</sub> = {fv(c9["probability"])}: '
                 f'K<sub>mat</sub> = {fk(c9["k_mat"])}' + (' — capped at the upper shelf' if c9['cap_applied'] else '') + f' {u["k"]}'),
                ('Limits (9H.1.2)', text(c9['limits']) + ' Material: ' + text(c9['statements']['material']) + ' Linearity: ' + text(c9['statements']['linearity']))]
        blocks.append(band('Constraint-Modified Toughness, Annex 9H', crow))
    return blocks


# ---------------------------------------------------------------- reference stress forms

def ms_rows(r, a, c, t, lam, mt, ms, alpha, g):
    return [('__sub__', 'Surface Correction Factor for Surface Crack, M<sub>s</sub>'),
            ('λ<sub>a</sub> = 1.818·c / (R<sub>i</sub>·a)<sup>1/2</sup>', '9C.19'),
            (f'λ<sub>a</sub> = 1.818·{fi(c)} / ({fi(r)}·{fi(a)})<sup>1/2</sup> =', fr(lam)),
            ('M<sub>t</sub>(λ<sub>a</sub>) = [(1.02 + 0.4411λ<sub>a</sub><sup>2</sup> + 0.006124λ<sub>a</sub><sup>4</sup>) / (1 + 0.02642λ<sub>a</sub><sup>2</sup> + 1.533·10<sup>−6</sup>λ<sub>a</sub><sup>4</sup>)]<sup>1/2</sup>', '9C.8'),
            (f'M<sub>t</sub> = [(1.02 + 0.4411·{fr(lam)}<sup>2</sup> + 0.006124·{fr(lam)}<sup>4</sup>) / (1 + 0.02642·{fr(lam)}<sup>2</sup> + 1.533·10<sup>−6</sup>·{fr(lam)}<sup>4</sup>)]<sup>1/2</sup> =', fr(mt)),
            ('M<sub>s</sub> = 1 / [1 − (a/t) + (a/t)(1/M<sub>t</sub>(λ<sub>a</sub>))]', '9C.18'),
            (f'M<sub>s</sub> = 1 / [1 − ({fi(a)}/{fi(t)}) + ({fi(a)}/{fi(t)})(1/{fr(mt)})] =', fr(ms)),
            ('__note__', 'The surface correction factor is based on net-section collapse, 9C.2.3.3(b)(1).'),
            ('α = (a/t) / (1 + t/c)', '9C.86'),
            (f'α = ({fi(a)}/{fi(t)}) / (1 + {fi(t)}/{fi(c)}) =', fr(alpha)),
            ('g = 1 − 20·(a/2c)<sup>0.75</sup>·α<sup>3</sup>', '9C.32'),
            (f'g = 1 − 20·({fi(a)}/(2·{fi(c)}))<sup>0.75</sup>·{fr(alpha)}<sup>3</sup> =', fr(g))]


def sigma_ref_rows(pm, pb, ms, alpha, g, st, ref):
    return [('σ<sub>ref</sub> = {gP<sub>b</sub> + [(gP<sub>b</sub>)<sup>2</sup> + 9(M<sub>s</sub>P<sub>m</sub>(1 − α)<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>} / [3(1 − α)<sup>2</sup>]', '9C.85'),
            (f'σ<sub>ref</sub> = {{{fr(g)}·{fs(pb)} + [({fr(g)}·{fs(pb)})<sup>2</sup> + 9({fr(ms)}·{fs(pm)}·(1 − {fr(alpha)})<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>}} / [3(1 − {fr(alpha)})<sup>2</sup>] =', f'{fs(ref)} {st}')]


def lr_block(ref, sy, lr, st):
    return eqs('Load Ratio or the Abscissa of the FAD', [
        ('σ<sub>ref</sub> =', f'{fs(ref)} {st}'), ('σ<sub>ys</sub> =', f'{fv(sy)} {st}'),
        ('L<sub>r</sub><sup>P</sup> = σ<sub>ref</sub> / σ<sub>ys</sub>', '9.11'),
        (f'L<sub>r</sub><sup>P</sup> = {fs(ref)} / {fv(sy)} =', fr(lr))])


def poly_pm_pb(s):
    return (s[0] + s[1]/2 + s[2]/3 + s[3]/4 + s[4]/5, -s[1]/2 - s[2]/2 - 9*s[3]/20 - 6*s[4]/15)


def poly_rows(s, pm, pb, st, eq_pm='9C.4', eq_pb='9C.5'):
    return [('P(x) = P<sub>0</sub> + P<sub>1</sub>(x/t) + P<sub>2</sub>(x/t)<sup>2</sup> + P<sub>3</sub>(x/t)<sup>3</sup> + P<sub>4</sub>(x/t)<sup>4</sup>', '9C.3'),
            ('P<sub>m</sub> = P<sub>0</sub> + P<sub>1</sub>/2 + P<sub>2</sub>/3 + P<sub>3</sub>/4 + P<sub>4</sub>/5', eq_pm),
            (f'P<sub>m</sub> = {fi(s[0])} + {fi(s[1])}/2 + {fi(s[2])}/3 + {fi(s[3])}/4 + {fi(s[4])}/5 =', f'{fs(pm)} {st}'),
            ('P<sub>b</sub> = −P<sub>1</sub>/2 − P<sub>2</sub>/2 − 9P<sub>3</sub>/20 − 6P<sub>4</sub>/15', eq_pb),
            (f'P<sub>b</sub> = −{fi(s[1])}/2 − {fi(s[2])}/2 − 9·{fi(s[3])}/20 − 6·{fi(s[4])}/15 =', f'{fs(pb)} {st}')]


def pressure_rows(p, r, t, pm, pb, st, pb_neglected=False, outside=False):
    rows = [('P<sub>m</sub> = p·R<sub>i</sub>/t', '9C.48'), (f'P<sub>m</sub> = {fi(p)}·{fi(r)}/{fi(t)} =', f'{fs(pm)} {st}')]
    if pb_neglected:
        rows.append(('P<sub>b</sub> neglected: P<sub>b</sub>/P<sub>m</sub> &lt; 1 % (Example 9.5 simplification)', f'0 {st}'))
    elif outside:
        rows += [('P<sub>b</sub> = −p/2 (outside surface)', '9C.50'), (f'P<sub>b</sub> = −{fi(p)}/2 =', f'{fs(pb)} {st}')]
    else:
        rows += [('P<sub>b</sub> = p/2', '9C.49'), (f'P<sub>b</sub> = {fi(p)}/2 =', f'{fs(pb)} {st}')]
    return rows


# ---------------------------------------------------------------- influence coefficients (semi-elliptical)

def coefficient_blocks(result, gi_by_position, q, a, c, w):
    provider = result.get('coefficient_provenance') or {}
    geometry = provider.get('geometry') or {}
    blocks = []
    if provider.get('a0'):
        table_name = provider.get('table') or (provider.get('lookup') or {}).get('table', '')
        head = ['t/R<sub>i</sub>', 'a/c', 'a/t', 'G<sub>i</sub>'] + [f'A<sub>{j}</sub>' for j in range(7)]
        ratios = [f'{geometry.get(k, 0):.4g}' for k in ('t_over_ri', 'a_over_c', 'a_over_t')]
        rows = [ratios + ['G<sub>0</sub>'] + [f'{v:.6f}' for v in provider['a0']]]
        if provider.get('a1'):
            rows.append(['', '', '', 'G<sub>1</sub>'] + [f'{v:.6f}' for v in provider['a1']])
        how = {'table_9b': 'Interpolated from Table ' + table_name, 'example': 'Published for the Example', 'manual': 'Entered manually'}.get(
            provider.get('mode'), text(provider.get('mode', '')))
        surface = text((result.get('primary_loading') or {}).get('surface', 'inside').capitalize())
        blocks.append(Table(f'Influence Coefficients · {how}', rows, header=head, widths=tuple([0.075]*4 + [0.1]*7),
                            classes=['num']*11, sub=f'Longitudinal Semi-Elliptical Surface Crack in a Cylinder – {surface} Surface'))
    has_a1 = bool(provider.get('a1'))
    for position, phi_label, beta in (('base', 'Crack Base, φ = π/2', 1), ('edge', 'Crack Edge, φ = 0', 0)):
        gi, P = gi_by_position[position], ('Base' if position == 'base' else 'Edge')
        if provider.get('a0'):
            w.check(sum(provider['a0']) if beta else provider['a0'][0], gi[0])
            if has_a1:
                w.check(sum(provider['a1']) if beta else provider['a1'][0], gi[1])
        rows = [('β = 2φ/π', '9B.96'), (f'β = {beta}', str(beta)),
                (f'G<sub>0</sub><sup>{P}</sup> = Σ A<sub>j0</sub>β<sup>j</sup>', '9B.189'), (f'G<sub>0</sub><sup>{P}</sup> =', fr(gi[0]))]
        if has_a1:
            rows += [(f'G<sub>1</sub><sup>{P}</sup> = Σ A<sub>j1</sub>β<sup>j</sup>', '9B.190'), (f'G<sub>1</sub><sup>{P}</sup> =', fr(gi[1]))]
        if position == 'base':
            rows += [('Q = 1 + 1.464(a/c)<sup>1.65</sup>', '9B.15'), (f'Q = 1 + 1.464({fi(a)}/{fi(c)})<sup>1.65</sup> =', fr(q))]
        if has_a1 and position == 'base':
            m1 = 2*math.pi/math.sqrt(2*q)*(3*gi[1]-gi[0]) - 24/5
            m3 = 6*math.pi/math.sqrt(2*q)*(gi[0]-2*gi[1]) + 8/5
            sc = math.sqrt(2*q)/math.pi
            w.check(sc*(16/15+m1/3+16*3/105+m3/12), gi[2]); w.check(sc*(32/35+m1/4+32*3/315+m3/20), gi[3]); w.check(sc*(256/315+m1/5+256*3/3465+m3/30), gi[4])
            rows += [('M<sub>1</sub> = (2π/(2Q)<sup>1/2</sup>)(3G<sub>1</sub> − G<sub>0</sub>) − 24/5', '9B.267'), ('M<sub>1</sub> =', fr(m1)),
                     ('M<sub>2</sub> = 3', '9B.268'),
                     ('M<sub>3</sub> = (6π/(2Q)<sup>1/2</sup>)(G<sub>0</sub> − 2G<sub>1</sub>) + 8/5', '9B.269'), ('M<sub>3</sub> =', fr(m3)),
                     ('G<sub>2</sub><sup>Base</sup> = ((2Q)<sup>1/2</sup>/π)(16/15 + M<sub>1</sub>/3 + 16M<sub>2</sub>/105 + M<sub>3</sub>/12)', '9B.275'), ('G<sub>2</sub><sup>Base</sup> =', fr(gi[2])),
                     ('G<sub>3</sub><sup>Base</sup> = ((2Q)<sup>1/2</sup>/π)(32/35 + M<sub>1</sub>/4 + 32M<sub>2</sub>/315 + M<sub>3</sub>/20)', '9B.276'), ('G<sub>3</sub><sup>Base</sup> =', fr(gi[3])),
                     ('G<sub>4</sub><sup>Base</sup> = ((2Q)<sup>1/2</sup>/π)(256/315 + M<sub>1</sub>/5 + 256M<sub>2</sub>/3465 + M<sub>3</sub>/30)', '9B.277'), ('G<sub>4</sub><sup>Base</sup> =', fr(gi[4]))]
        elif has_a1:
            n1 = 3*math.pi/math.sqrt(q)*(2*gi[0]-5*gi[1]) - 8
            n2 = 15*math.pi/math.sqrt(q)*(3*gi[1]-gi[0]) + 15
            n3 = 3*math.pi/math.sqrt(q)*(3*gi[0]-10*gi[1]) - 8
            sc = math.sqrt(q)/math.pi
            w.check(sc*(4/5+2*n1/3+4*n2/7+n3/2), gi[2]); w.check(sc*(4/7+n1/2+4*n2/9+2*n3/5), gi[3]); w.check(sc*(4/9+2*n1/5+4*n2/11+n3/3), gi[4])
            rows += [('N<sub>1</sub> = (3π/Q<sup>1/2</sup>)(2G<sub>0</sub> − 5G<sub>1</sub>) − 8', '9B.270'), ('N<sub>1</sub> =', fr(n1)),
                     ('N<sub>2</sub> = (15π/Q<sup>1/2</sup>)(3G<sub>1</sub> − G<sub>0</sub>) + 15', '9B.271'), ('N<sub>2</sub> =', fr(n2)),
                     ('N<sub>3</sub> = (3π/Q<sup>1/2</sup>)(3G<sub>0</sub> − 10G<sub>1</sub>) − 8', '9B.272'), ('N<sub>3</sub> =', fr(n3)),
                     ('G<sub>2</sub><sup>Edge</sup> = (Q<sup>1/2</sup>/π)(4/5 + 2N<sub>1</sub>/3 + 4N<sub>2</sub>/7 + N<sub>3</sub>/2)', '9B.278'), ('G<sub>2</sub><sup>Edge</sup> =', fr(gi[2])),
                     ('G<sub>3</sub><sup>Edge</sup> = (Q<sup>1/2</sup>/π)(4/7 + N<sub>1</sub>/2 + 4N<sub>2</sub>/9 + 2N<sub>3</sub>/5)', '9B.279'), ('G<sub>3</sub><sup>Edge</sup> =', fr(gi[3])),
                     ('G<sub>4</sub><sup>Edge</sup> = (Q<sup>1/2</sup>/π)(4/9 + 2N<sub>1</sub>/5 + 4N<sub>2</sub>/11 + N<sub>3</sub>/3)', '9B.280'), ('G<sub>4</sub><sup>Edge</sup> =', fr(gi[4]))]
        blocks.append(eqs(f'Influence Coefficients ({phi_label})', rows))
    return blocks


def polynomial_k_rows(kind, coefficients, gi, a, t, value, k_unit, *, pc=None, label='', root_symbol='(πa/Q)', root_expr='', equation='9B.193'):
    s0 = f'({fi(coefficients[0])} + {fi(pc)})' if pc is not None else fi(coefficients[0])
    return [(f'K<sub>I</sub><sup>{kind}{label}</sup> = [G<sub>0</sub>(σ<sub>0</sub>{" + p<sub>c</sub>" if pc is not None else ""}) + G<sub>1</sub>σ<sub>1</sub>(a/t) + G<sub>2</sub>σ<sub>2</sub>(a/t)<sup>2</sup> + G<sub>3</sub>σ<sub>3</sub>(a/t)<sup>3</sup> + G<sub>4</sub>σ<sub>4</sub>(a/t)<sup>4</sup>]·{root_symbol}<sup>1/2</sup>', equation),
            (f'K<sub>I</sub><sup>{kind}{label}</sup> = [{fr(gi[0])}·{s0} + {fr(gi[1])}·{fi(coefficients[1])}·({fi(a)}/{fi(t)}) + {fr(gi[2])}·{fi(coefficients[2])}·({fi(a)}/{fi(t)})<sup>2</sup> + '
             f'{fr(gi[3])}·{fi(coefficients[3])}·({fi(a)}/{fi(t)})<sup>3</sup> + {fr(gi[4])}·{fi(coefficients[4])}·({fi(a)}/{fi(t)})<sup>4</sup>]·{root_expr}<sup>1/2</sup> =', f'{fk(value)} {k_unit}')]


def poly_k(gi, coefficients, a, t, root, add=0.0):
    return (gi[0]*(coefficients[0]+add) + sum(gi[k]*coefficients[k]*(a/t)**k for k in range(1, 5)))*root


def pressure_bracket_rows(P, p, r, ro, g, ratio, a_k, q_text, value, k_unit, equation, root_symbol, outside=False):
    if outside:   # Eq. 9B.188 / 9B.177: p·Ri²/(Ro² − Ri²)·[2G0 + 2G1(a/Ro) + 3G2(a/Ro)² + 4G3(a/Ro)³ + 5G4(a/Ro)⁴]·√(…); no crack-face pressure
        return [(f'K<sub>I</sub><sup>P{P}</sup> = [pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>)]·[2G<sub>0</sub> + 2G<sub>1</sub>(a/R<sub>o</sub>) + 3G<sub>2</sub>(a/R<sub>o</sub>)<sup>2</sup> + 4G<sub>3</sub>(a/R<sub>o</sub>)<sup>3</sup> + 5G<sub>4</sub>(a/R<sub>o</sub>)<sup>4</sup>]·{root_symbol}<sup>1/2</sup>', equation),
                (f'K<sub>I</sub><sup>P{P}</sup> = [{fi(p)}·{fi(r)}<sup>2</sup>/({fi(ro)}<sup>2</sup> − {fi(r)}<sup>2</sup>)]·[2·{fr(g[0])} + 2·{fr(g[1])}·{ratio:.5f} + 3·{fr(g[2])}·{ratio:.5f}<sup>2</sup> + 4·{fr(g[3])}·{ratio:.5f}<sup>3</sup> + 5·{fr(g[4])}·{ratio:.5f}<sup>4</sup>]·(π·{fi(a_k)}{q_text})<sup>1/2</sup> =', f'{fk(value)} {k_unit}')]
    return [(f'K<sub>I</sub><sup>P{P}</sup> = [pR<sub>o</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>)]·[2G<sub>0</sub> − 2G<sub>1</sub>(a/R<sub>i</sub>) + 3G<sub>2</sub>(a/R<sub>i</sub>)<sup>2</sup> − 4G<sub>3</sub>(a/R<sub>i</sub>)<sup>3</sup> + 5G<sub>4</sub>(a/R<sub>i</sub>)<sup>4</sup>]·{root_symbol}<sup>1/2</sup>', equation),
            (f'K<sub>I</sub><sup>P{P}</sup> = [{fi(p)}·{fi(ro)}<sup>2</sup>/({fi(ro)}<sup>2</sup> − {fi(r)}<sup>2</sup>)]·[2·{fr(g[0])} − 2·{fr(g[1])}·{ratio:.5f} + 3·{fr(g[2])}·{ratio:.5f}<sup>2</sup> − 4·{fr(g[3])}·{ratio:.5f}<sup>3</sup> + 5·{fr(g[4])}·{ratio:.5f}<sup>4</sup>]·(π·{fi(a_k)}{q_text})<sup>1/2</sup> =', f'{fk(value)} {k_unit}')]


# ---------------------------------------------------------------- interaction (STEPS 10–11) and FAD (STEP 12)

def interaction_blocks(result, u, w, lr, sy, lengths):
    """lengths: {position: (symbol, length in input units)}."""
    fad = result['fad']
    kmat = trace_value(result, 'Kmat')*u['k_scale']
    points = {p['position']: p for p in result['points']}
    rows, kr_rows, lookups = [], [('K<sub>mat</sub> =', f'{fk(kmat)} {u["k"]}')], []
    names = {'base': 'Base', 'edge': 'Edge'} if len(fad['points']) > 1 else {'base': 'Deepest'}
    chosen = '; '.join(f'{names.get(f["position"], f["position"]).lower()} point: {"plane strain (Eq. 9.13, 1/(6π))" if f["constraint"] == "plane_strain" else "plane stress (Eq. 9.14, 1/(2π))"}'
                       for f in fad['points'])
    rows.append(('Crack-tip constraint, selected by the user on Method & coefficients (plane strain or plane stress at each point): ' + chosen, '9.4.3.2 STEP 10.1'))
    for f in fad['points']:
        pos = f['position']
        P = names.get(pos, pos)
        sym, length = lengths[pos]
        p = points[pos]
        kp, ksr = max(p['kp'], 0.0)*u['k_scale'], max(p['k_sr'], 0.0)*u['k_scale']      # 0.99.23 (EDR-H62): STEPs 8/9
        if f.get('step_8_9'):
            rows.append(('__note__', f'{P}: {text(f["step_8_9"])} (9.4.3.2 STEPs 8/9); the K values recorded above are as computed.'))
        divisor = 6 if f['constraint'] == 'plane_strain' else 2
        eff = (length*u['k_length_scale'] + (ksr/sy)**2/(divisor*math.pi))/u['k_length_scale']
        w.check(eff, f['effective_length'])
        phi0 = w.check(math.sqrt(eff/length), f['phi0'])
        kj = w.check(phi0*ksr, f['kj']*u['k_scale'])
        eq_no, cond = ('9.13', 'Plane Strain Conditions') if divisor == 6 else ('9.14', 'Plane Stress Conditions')
        conv = '·10<sup>3</sup>' if u['si'] else ''
        rows += [('__sub__', f'Effective Dimension and Φ<sub>0</sub> ({P})'),
                 (f'{sym}<sub>eff</sub> = {sym} + (1/({divisor}π))(K<sub>I</sub><sup>SR-{P}</sup>/σ<sub>ys</sub>)<sup>2</sup> <i>({cond})</i>', eq_no),
                 (f'{sym}<sub>eff</sub> = {fi(length)} + (1/({divisor}π))({fk(ksr)}/{fv(sy)})<sup>2</sup>{conv} =', f'{eff:.4f} {u["length"]}'),
                 (f'Φ<sub>0</sub><sup>{P}</sup> = ({sym}<sub>eff</sub>/{sym})<sup>1/2</sup> = ({eff:.4f}/{fi(length)})<sup>1/2</sup> <i>(Eq. 9.12)</i> =', fr(phi0)),
                 (f'K<sub>J</sub><sup>SR-{P}</sup> = Φ<sub>0</sub>·K<sub>I</sub><sup>SR-{P}</sup> = {fr(phi0)}·{fk(ksr)} <i>(Eq. 9.15)</i> =', f'{fk(kj)} {u["k"]}'),
                 ('__sub__', f'Plasticity Interaction Factor, Φ ({P})')]
        if f['xi'] is None:
            rows.append(('ξ not determined: ' + text(f.get('missing') or ''), '—'))
            continue
        if ksr == 0:
            rows.append(('K<sub>I</sub><sup>SR</sup> = 0: no secondary or residual contribution; ξ = 1', '1.0000'))
        elif kp == 0:
            rows.append(('K<sub>I</sub><sup>P</sup> = 0: Φ = Φ<sub>0</sub> (9.4.3.2(j)(3)); Table 9.3 bypassed', '1.0000'))
        else:
            x = w.check(kj*lr/kp, f['x'])
            rows += [(f'K<sub>I</sub><sup>P-{P}</sup> &gt; 0 ({fk(kp)} &gt; 0)', '9.4.3.2(j)(3)'),
                     (f'X<sup>{P}</sup> = K<sub>J</sub><sup>SR-{P}</sup>·(L<sub>r</sub><sup>P</sup>/K<sub>I</sub><sup>P-{P}</sup>) = {fk(kj)}·({fr(lr)}/{fk(kp)}) <i>(Eq. 9.16)</i> =', fr(x)),
                     (f'ξ<sup>{P}</sup> from Table 9.3' + (' (bilinear interpolation, corners below)' if f.get('xi_lookup') else
                                                           f' <span class="fineprint">({text(f.get("xi_source") or "")})</span>'), fr(f['xi']))]
            if f.get('xi_lookup'):
                lookups.append((P, f['xi_lookup']))
        phi = w.check(phi0*f['xi'], f['phi'])
        rows.append((f'Φ<sup>{P}</sup> = ξ<sup>{P}</sup>·Φ<sub>0</sub><sup>{P}</sup> = {fr(f["xi"])}·{fr(phi0)} <i>(Eq. 9.17)</i> =', fr(phi)))
        kr = w.check((kp + phi*ksr)/kmat, f['kr'])
        kr_rows += [(f'K<sub>r</sub><sup>{P}</sup> = (K<sub>I</sub><sup>P-{P}</sup> + Φ<sup>{P}</sup>·K<sub>I</sub><sup>SR-{P}</sup>) / K<sub>mat</sub>', '9.18'),
                    (f'K<sub>r</sub><sup>{P}</sup> = ({fk(kp)} + {fr(phi)}·{fk(ksr)}) / {fk(kmat)} =', fr(kr))]
    blocks = [step(10), eqs('Plasticity Interaction Factor, Φ', rows)]
    if lookups:
        blocks.append(grid('Table 9.3 Interpolation Corners', ['Point', 'L<sub>r</sub>', 'X', 'ξ (printed)', 'Weight'],
                           [(P, f'{c["lr"]:g}', f'{c["x"]:g}', f'{c["xi"]:g}', f'{c["weight"]:.4f}') for P, lk in lookups for c in lk['corners']]))
    blocks += [step(11), eqs('Toughness Ratio', kr_rows)]
    return blocks


def fad_blocks(result, u=None):
    fad = result.get('fad')
    if not fad:
        return [step(12), note('<span class="na">FAD evaluation was not requested for this run.</span>')]
    material = fad.get('material_curve')
    names = {'base': ('Base', 'square', BASE_COLOR), 'edge': ('Edge', 'triangle', EDGE_COLOR)}
    series = []
    for p in fad['points']:
        label, marker, color = names.get(p['position'], (p['position'].capitalize(), 'square', BASE_COLOR))
        if len(fad['points']) == 1:
            label = 'Deepest point'
        series.append({'label': label, 'marker': marker, 'color': color, 'points': [(fad['lr'], p['kr'], None)]})
    interior = interior_point(fad)                                    # 0.99.41 (R-52): the crack front's interior maximum is plotted too
    if interior:
        series.append({'label': f"Front φ = {interior['angle']:.4g}°", 'marker': 'cross', 'color': '#e5484d', 'points': [(fad['lr'], interior['kr'], None)]})
    limit = fad['kr_limit']
    rows = [(f'L<sub>r</sub><sup>P</sup> (From Step 7); L<sub>r</sub> cut-off{" (effective, see Method B basis)" if material else ""}',
             f'{fr(fad["lr"])}; {fad["lr_max"]:g}'),
            ('Cut-off basis (STEP 12.1, Figure 9.19 note 2)', text(fad.get('cutoff_basis', '')))]
    if limit is not None:
        if material:
            rows.append(('K<sub>r</sub>(max) = [Eε<sub>ref</sub>/(L<sub>r</sub>σ<sub>ys</sub>) + L<sub>r</sub><sup>3</sup>σ<sub>ys</sub>/(2Eε<sub>ref</sub>)]<sup>−1/2</sup> '
                         '<i>(Eq. 9.19, material-specific curve; Eq. 9.20 fixes K<sub>r</sub> = 1 at L<sub>r</sub> = 0)</i>', fr(limit)))
        elif fad.get('curve') == 'eq_9_23':
            rows.append(('K<sub>r</sub>(max) = (1 − L<sub>r</sub><sup>2.5</sup>)<sup>0.20</sup> <i>(Eq. 9.23, Figure 9.19 note 4, L<sub>r</sub>(max) = 1.0)</i>', fr(limit)))
        else:
            rows.append(('K<sub>r</sub>(max) = (1 − 0.14L<sub>r</sub><sup>2</sup>)(0.3 + 0.7exp(−0.65L<sub>r</sub><sup>6</sup>)) <i>(Eq. 9.22)</i>', fr(limit)))
    for p, s in zip(fad['points'], series):
        lhs = (f'{fr(p["kr"])} ≤ {fr(limit)}' if (p['kr'] is not None and limit is not None) else
               'L<sub>r</sub> beyond cut-off' if limit is None else 'K<sub>r</sub> not determined')
        rows.append((f'K<sub>r</sub><sup>{s["label"]}</sup> ≤ K<sub>r</sub>(max): {lhs}', status_word(p.get('within_envelope'))))
    if interior:
        rows.append((f'K<sub>r</sub> at the crack-front interior maximum φ = {fr(interior["angle"])}° ≤ K<sub>r</sub>(max): '
                     + (f'{fr(interior["kr"])} ≤ {fr(limit)}' if limit is not None else 'L<sub>r</sub> beyond cut-off'), status_word(interior['within_envelope'])))
    if material:
        # Level 3 Method B record (EDR-C85/C86): the envelope is the archived Eq. 9.19/9.20 ordinates, never a
        # fresh general curve, clipped to the recorded effective cut-off.
        chart = fad_chart(series, lr_max=fad['lr_max'], title='Failure assessment diagram, Method B material-specific curve',
                          curve=material['ordinates'], curve_label='Eqs. 9.19/9.20 material curve (archived)')
        caption_text = (f'FAD curve: Level 3 Method B material-specific curve, Eqs. 9.19/9.20 (9.4.4.1(b)), plotted from the archived '
                        f'ordinates recorded with this run (curve fingerprint {text(material["fingerprint"][:16])}…); not the general Eq. 9.22 curve. '
                        'A point inside the envelope is a numerical comparison only; the 9.4.4.2 sensitivity/uncertainty treatment was not '
                        'performed and no Level 3 acceptance is claimed.')
    elif fad.get('curve') == 'eq_9_23':
        from .ffs.fad import fad_ordinate_923
        chart = fad_chart(series, lr_max=fad['lr_max'], title='Failure assessment diagram, Eq. 9.23',
                          curve=[[i/120, fad_ordinate_923(i/120)] for i in range(121)], curve_label='Eq. 9.23 (Figure 9.19 note 4)')
        caption_text = ('FAD curve: Part 9 Eq. 9.23, selected under Figure 9.19 note 4 with Lr,max = 1.0. A point inside the envelope is a numerical '
                        'comparison only; it is not a fitness-for-service acceptance.')
    else:
        chart = fad_chart(series, lr_max=fad['lr_max'], title='Failure assessment diagram')
        caption_text = 'FAD curve: Part 9 Eq. 9.22. A point inside the envelope is a numerical comparison only; it is not a fitness-for-service acceptance.'
    blocks = [step(12), figure_block('Failure Assessment Diagram, FAD', chart, caption_text, 540*400/620, cls='fad'),
              Table('FAD Evaluation', rows, widths=(0.68, 0.32), classes=['eq', 'ref'])]
    if material:
        blocks += material_curve_blocks(material, fad, u)
    return blocks


def material_curve_blocks(material, fad, u=None):
    """Recorded basis of a Method B curve: provenance, conversion, strength data, cut-off composition,
    fingerprint and the uncertainty limitation — rendered from the stored block only."""
    st = u['stress'] if u else ''
    basis = {'engineering': 'Engineering stress–strain data', 'true': 'True stress–strain data (total true strain)'}.get(material['data_type'], material['data_type'])
    rows = [('Metal', text(material['metal'].capitalize())),
            ('Entered data', text(basis)),
            ('Conversion', text(material['conversion'])),
            ('Curve 0.2 % offset yield strength, σ<sub>ys</sub> (equals the assessment yield used for L<sub>r</sub>)', f'{fv(material["yield_strength"])} {st}'),
            ('Tensile strength, σ<sub>uts</sub>', f'{fv(material["tensile_strength"])} {st}'),
            ('Elastic modulus, E', f'{fv(material["modulus"])} {st}'),
            ('Flow stress, σ<sub>f</sub> = (σ<sub>ys</sub> + σ<sub>uts</sub>)/2 <i>(Eq. 2E.9)</i>', f'{fv(material["flow_stress"])} {st}'),
            ('L<sub>r,max</sub>(material)', f'{material["lr_max_material"]:.6g}'),
            ('Cut-off composition', text(fad.get('cutoff_basis', material['cutoff_basis']))),
            ('Provenance (as entered)', text(material.get('source') or 'Not recorded')),
            ('Curve reference', text(fad.get('curve_reference', ''))),
            ('Provider', f'material_fad {text(material["provider_version"])}; equations {text(", ".join(material["equations"]))}; PDF pp. {text(", ".join(str(p) for p in material["pdf_pages"]))}'),
            ('Curve fingerprint (SHA-256)', f'<span class="fineprint">{text(material["fingerprint"])}</span>'),
            ('Uncertainty limitation', text(fad.get('scope', '')))]
    for n in material.get('notes', []):
        rows.append(('Recorded note', text(n)))
    entered, true = material['entered_points'], material['true_curve']
    data_rows = [(str(n), f'{e:.6g}', fv(s), f'{et:.6g}', fv(stt))
                 for n, ((e, s), (et, stt)) in enumerate(zip(entered, true), 1)]
    return [band('Method B Material Curve — Recorded Basis', rows),
            grid('Recorded Stress–Strain Data (entered and true, as archived)',
                 ['Pt', 'ε entered', f'σ entered ({st})', 'ε true (total)', f'σ true ({st})'], data_rows)]


# ---------------------------------------------------------------- branch derivations (STEPS 6–9)

def ksr_zero_block(u):
    """STEP 9 when no residual or secondary stress is recorded: K_I^SR is stated explicitly, with the review flag of 9.3.4.3(c)."""
    return eqs('Stress Intensity Factor for Secondary and Residual Stress', [
        ('K<sub>I</sub><sup>SR</sup> = K<sub>I</sub><sup>R</sup> + K<sub>I</sub><sup>S</sup>: no residual or secondary stress is recorded for this run, so', f'0 {u["k"]}'),
        ('<span class="warn">9.3.4.3(c) requires the welding residual stress per Annex 9D unless the flaw is remote from all welds, and 9.3.4.3(b) any secondary stress — engineering review.</span>', '')],
        sub='STEP 9 (9.4.3.2(i)): K<sub>I</sub><sup>SR</sup> at the same crack-front points as K<sub>I</sub><sup>P</sup>')


def residual_secondary_blocks(result, u, w, *, a, t, root, root_symbol, root_expr, equation, labels=None):
    profiles = result['stress_profiles']
    w.add(step(9))
    if not any(profiles['residual']['coefficients']) and not any(profiles['secondary']['coefficients']):
        for pt in result['points']:
            w.check(0.0, pt['k_residual']); w.check(0.0, pt.get('k_secondary', 0))
        w.add(ksr_zero_block(u))
        return
    for kind, key, label in (('R', 'residual', 'Residual Stress'), ('S', 'secondary', 'Secondary Stress')):
        coefficients = profiles[key]['coefficients']
        if key == 'secondary' and not any(coefficients):
            continue
        rows = []
        for pt in result['points']:
            gi = pt['gi']
            P = {'base': 'Base', 'edge': 'Edge'}[pt['position']] if len(result['points']) > 1 else 'Deepest'
            recorded = (pt['k_residual'] if key == 'residual' else pt.get('k_secondary', 0))*u['k_scale']
            value = w.check(poly_k(gi, coefficients, a, t, root), recorded)
            rows.append(('__sub__', (labels or {}).get(pt['position']) if labels and len(result['points']) > 1 else
                         {'Base': 'Crack Base, φ = π/2', 'Edge': 'Crack Edge, φ = 0', 'Deepest': 'Deepest Point'}[P]))
            rows += polynomial_k_rows(kind, coefficients, gi, a, t, value, u['k'], label='-'+P,
                                      root_symbol=root_symbol, root_expr=root_expr, equation=equation)
        w.add(eqs(f'Stress Intensity Factor for {label}', rows, sub=text(profiles[key].get('source', ''))))


def derive_surface(request, result, u, w):
    """KCSCLE2 polynomial and KCSCLE1 pressure (example G0 form and full Eq. 9B.187), finite semi-elliptical surface crack."""
    i = request['inputs']
    r, t, a, c, sy, p = i['inside_radius'], i['thickness'], i['depth'], i['half_length'], i['yield_strength'], i['pressure']
    s = list(i['primary_stress'])
    st, K = u['stress'], u['k']
    method = result['method']
    pc = result['primary_loading']['crack_face_pressure']
    q = w.check(1+1.464*(a/c)**1.65, trace_value(result, 'Q'))
    a_k = a*u['k_length_scale']
    root = math.sqrt(math.pi*a_k/q)
    pressure_solution = result.get('pressure_solution')
    heavy = bool(pressure_solution and 'f_ref' in pressure_solution['reference_stress'])
    outside = result['primary_loading'].get('surface') == 'outside'      # 0.99.5: the outside families (Eq. 9B.188, Pb = -p/2, external Table 9C.2 column)
    extra = []
    if method == 'KCSCLE2':
        pm, pb = poly_pm_pb(s)
        rows = poly_rows(s, pm, pb, st)
        sub = 'RCSCLE2 Cylinder Surface Crack, Longitudinal Direction, Semi-Elliptical Shape<br>Through-Wall Fourth Order Polynomial Stress Distribution'
        title = 'Reference Stress Solution, 9C.5.11'
    else:
        pm = p*r/t
        neglected = abs(trace_value(result, 'Pb')) < 1e-12
        pb = 0.0 if neglected else (-p/2 if outside else p/2)
        rows = pressure_rows(p, r, t, pm, pb, st, neglected, outside=outside)
        sub = 'RCSCLE1 Cylinder Surface Crack, Longitudinal Direction, Semi-Elliptical Shape<br>Internal Pressure'
        title = 'Reference Stress Solution, 9C.5.10'
    w.check(pm, trace_value(result, 'Pm')*u['trace_stress_scale'])
    w.check(pb, trace_value(result, 'Pb')*u['trace_stress_scale'])
    if heavy:
        ref_rec = pressure_solution['reference_stress']
        f_ref = ref_rec['f_ref']
        ref = f_ref*p
        rows = [('__note__', 'Heavy wall (1 ≤ t/R<sub>i</sub> ≤ 3): σ<sub>ref</sub> = F<sub>ref</sub>·p (9C.14); P<sub>m</sub>, P<sub>b</sub> and M<sub>s</sub> are not used.'),
                (f"F<sub>ref</sub> from Table 9C.2 ({'external' if outside else 'internal'} crack), trilinear interpolation", fr(f_ref)),
                ('σ<sub>ref</sub> = F<sub>ref</sub>·p', '9C.124'), (f'σ<sub>ref</sub> = {fr(f_ref)}·{fi(p)} =', f'{fs(ref)} {st}')]
        title, sub = 'Reference Stress Solution, 9C.14 (heavy wall)', f"{'External' if outside else 'Internal'} crack, Table 9C.2"
        extra = [grid('Table 9C.2 Interpolation Corners', ['t/R<sub>i</sub>', 'a/c', 'a/t', 'F<sub>ref</sub>', 'PDF page', 'Weight'],
                      [(*[f'{v:g}' for v in corner['ratios']], fr(corner['f_ref']), str(corner['pdf_page']), f'{corner["weight"]:.4f}')
                       for corner in ref_rec['lookup']['corners']])]
    else:
        lam = 1.818*c/math.sqrt(r*a)
        mt = math.sqrt((1.02+0.4411*lam**2+0.006124*lam**4)/(1+0.02642*lam**2+1.533e-6*lam**4))
        ms = w.check(1/(1-a/t+(a/t)/mt), trace_value(result, 'Ms'))
        alpha = (a/t)/(1+t/c)
        g = 1-20*(a/(2*c))**0.75*alpha**3
        ref = (g*pb+math.sqrt((g*pb)**2+9*(ms*pm*(1-alpha)**2)**2))/(3*(1-alpha)**2)
        rows += ms_rows(r, a, c, t, lam, mt, ms, alpha, g) + sigma_ref_rows(pm, pb, ms, alpha, g, st, ref)
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs(title, rows, sub=sub), *extra, step(7), lr_block(ref, sy, lr, st), step(8))
    w.add(*coefficient_blocks(result, {pt['position']: pt['gi'] for pt in result['points']}, q, a, c, w))
    k_rows = []
    ro = r + t
    for pt in result['points']:
        gi, P = pt['gi'], ('Base' if pt['position'] == 'base' else 'Edge')
        recorded = pt['kp']*u['k_scale']
        k_rows.append(('__sub__', 'Crack Base, φ = π/2' if P == 'Base' else 'Crack Edge, φ = 0'))
        if method == 'KCSCLE2':
            kp = w.check(poly_k(gi, s, a, t, root, pc), recorded)
            k_rows += polynomial_k_rows('P', s, gi, a, t, kp, K, pc=pc, label='-'+P, root_expr=f'(π·{fi(a_k)}/{fr(q)})')
        elif pressure_solution and outside:
            ratio = a/ro
            bracket = 2*gi[0] + 2*gi[1]*ratio + 3*gi[2]*ratio**2 + 4*gi[3]*ratio**3 + 5*gi[4]*ratio**4
            kp = w.check(p*r**2/(ro**2 - r**2)*bracket*root, recorded)
            k_rows += pressure_bracket_rows('-'+P, p, r, ro, gi, ratio, a_k, f'/{fr(q)}', kp, K, '9B.188', '(πa/Q)', outside=True)
        elif pressure_solution:
            ratio = a/r
            bracket = 2*gi[0] - 2*gi[1]*ratio + 3*gi[2]*ratio**2 - 4*gi[3]*ratio**3 + 5*gi[4]*ratio**4
            kp = w.check(p*ro**2/(ro**2 - r**2)*bracket*root, recorded)
            k_rows += pressure_bracket_rows('-'+P, p, r, ro, gi, ratio, a_k, f'/{fr(q)}', kp, K, '9B.187', '(πa/Q)')
        else:
            kp = w.check(2*p*ro**2/(ro**2 - r**2)*gi[0]*root, recorded)
            k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = [2pR<sub>o</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>)]·G<sub>0</sub>·(πa/Q)<sup>1/2</sup>', 'G<sub>0</sub> form'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = [2·{fi(p)}·{fi(ro)}<sup>2</sup>/({fi(ro)}<sup>2</sup> − {fi(r)}<sup>2</sup>)]·{fr(gi[0])}·(π·{fi(a_k)}/{fr(q)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    if method == 'KCSCLE2':
        sub = 'KCSCLE2 Cylinder Surface Crack, Longitudinal Direction, Semi-Elliptical Shape<br>Through-Wall Fourth Order Polynomial Stress Distribution'
        title = 'Stress Intensity Factor for Primary Stress, 9B.5.11'
    elif pressure_solution:
        sub, title = (('KCSCLE1 Cylinder Surface Crack, Longitudinal Direction, Semi-Elliptical Shape, Outside Surface<br>Internal Pressure (Eq. 9B.188; no crack-face pressure)' if outside else
                       'KCSCLE1 Cylinder Surface Crack, Longitudinal Direction, Semi-Elliptical Shape<br>Internal Pressure (Eq. 9B.187; crack-face pressure included)'),
                      'Stress Intensity Factor for Primary Stress, 9B.5.10')
    else:
        sub, title = ('KCSCLE1, Internal Pressure — worked-example G<sub>0</sub> form<br>(first term of Eq. 9B.187, as reproduced in PTB-14 Example 9.5)',
                      'Stress Intensity Factor for Primary Stress, 9B.5.10')
    w.add(eqs(title, k_rows, sub=sub))
    residual_secondary_blocks(result, u, w, a=a, t=t, root=root, root_symbol='(πa/Q)', root_expr=f'(π·{fi(a_k)}/{fr(q)})', equation='9B.193')
    return {'base': ('a', a), 'edge': ('c', c)}, lr, sy


def derive_infinite(request, result, u, w):
    i = request['inputs']
    r, t, a, sy, p = i['inside_radius'], i['thickness'], i['depth'], i['yield_strength'], i['pressure']
    s = list(i['primary_stress'])
    st, K = u['stress'], u['k']
    solution = result['infinite_length_solution']
    reference = solution['reference_stress']
    method = solution['method']
    pt = result['points'][0]
    g = pt['gi']
    a_k = a*u['k_length_scale']
    root = math.sqrt(math.pi*a_k)
    outside = result['primary_loading'].get('surface') == 'outside'      # 0.99.5: the outside families (Eq. 9B.177, Pb = -p/2, external Table 9C.1 column)
    if 'f_ref' in reference:
        ref = reference['f_ref']*p
        rows = [('__note__', f"Heavy wall (1 ≤ t/R<sub>i</sub> ≤ 3): σ<sub>ref</sub> = F<sub>ref</sub>·p (9C.14) with Table 9C.1 ({'external' if outside else 'internal'} column; \"a/c\" column read as a/t, register EDR-A13)."),
                ('F<sub>ref</sub> from Table 9C.1, bilinear interpolation', fr(reference['f_ref'])),
                ('σ<sub>ref</sub> = F<sub>ref</sub>·p', '9C.124'), (f'σ<sub>ref</sub> = {fr(reference["f_ref"])}·{fi(p)} =', f'{fs(ref)} {st}')]
    else:
        if method == 'KCSCLL2':
            pm, pb = poly_pm_pb(s)
            rows = poly_rows(s, pm, pb, st)
        else:
            pm, pb = p*r/t, (-p/2 if outside else p/2)
            rows = pressure_rows(p, r, t, pm, pb, st, outside=outside)
        w.check(pm, trace_value(result, 'Pm')*u['trace_stress_scale'])
        w.check(pb, trace_value(result, 'Pb')*u['trace_stress_scale'])
        alpha, ms = a/t, 1/(1-a/t)
        w.check(ms, trace_value(result, 'Ms'))
        ref = (pb + math.sqrt(pb**2 + 9*(ms*pm*(1-alpha)**2)**2))/(3*(1-alpha)**2)
        rows += [('α = a/t', '9C.66'), (f'α = {fi(a)}/{fi(t)} =', fr(alpha)),
                 ('M<sub>s</sub> = 1/(1 − a/t)', '9C.65'), (f'M<sub>s</sub> = 1/(1 − {fr(alpha)}) =', fr(ms)),
                 ('σ<sub>ref</sub> = {P<sub>b</sub> + [P<sub>b</sub><sup>2</sup> + 9(M<sub>s</sub>P<sub>m</sub>(1 − α)<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>} / [3(1 − α)<sup>2</sup>]', '9C.64'),
                 (f'σ<sub>ref</sub> = {{{fs(pb)} + [{fs(pb)}<sup>2</sup> + 9({fr(ms)}·{fs(pm)}·(1 − {fr(alpha)})<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>}} / [3(1 − {fr(alpha)})<sup>2</sup>] =', f'{fs(ref)} {st}')]
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    clause = '9C.5.5' if method == 'KCSCLL2' else '9C.5.4'
    w.add(step(6), eqs(f'Reference Stress Solution, {clause}', rows, sub=f'R{method[1:]} Cylinder Surface Crack, Longitudinal Direction, Infinite Length'),
          step(7), lr_block(ref, sy, lr, st), step(8))
    lookup = solution['g_lookup']
    w.add(grid('Influence Coefficients Interpolated from Table 9B.10', ['t/R<sub>i</sub>', 'a/t', 'PDF', 'Weight', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>2</sub>', 'G<sub>3</sub>', 'G<sub>4</sub>'],
               [(f'{c["ratios"][0]:g}', f'{c["ratios"][1]:g}', str(c['pdf_page']), f'{c["weight"]:.4f}', *[f'{v:.5f}' for v in c['value']]) for c in lookup['corners']]
               + [('Interpolated', '', '', '', *[f'{v:.5f}' for v in g])], sub=f"Infinite-Length Surface Crack in a Cylinder – {'Outside' if outside else 'Inside'} Surface"))
    recorded = pt['kp']*u['k_scale']
    if method == 'KCSCLL2':
        pc = result['primary_loading']['crack_face_pressure']
        kp = w.check(poly_k(g, s, a, t, root, pc), recorded)
        k_rows = polynomial_k_rows('P', s, g, a, t, kp, K, pc=pc, root_symbol='(πa)', root_expr=f'(π·{fi(a_k)})', equation='9B.178')
    elif outside:
        ro = r + t
        ratio = a/ro
        bracket = 2*g[0] + 2*g[1]*ratio + 3*g[2]*ratio**2 + 4*g[3]*ratio**3 + 5*g[4]*ratio**4
        kp = w.check(p*r**2/(ro**2 - r**2)*bracket*root, recorded)
        k_rows = pressure_bracket_rows('', p, r, ro, g, ratio, a_k, '', kp, K, '9B.177', '(πa)', outside=True)
    else:
        ro = r + t
        ratio = a/r
        bracket = 2*g[0] - 2*g[1]*ratio + 3*g[2]*ratio**2 - 4*g[3]*ratio**3 + 5*g[4]*ratio**4
        kp = w.check(p*ro**2/(ro**2 - r**2)*bracket*root, recorded)
        k_rows = pressure_bracket_rows('', p, r, ro, g, ratio, a_k, '', kp, K, '9B.176', '(πa)')
    w.add(eqs(f'Stress Intensity Factor for Primary Stress, {"9B.5.5" if method == "KCSCLL2" else "9B.5.4"}', k_rows,
              sub=f'{method} Cylinder Surface Crack, Longitudinal Direction, Infinite Length — Deepest Point'))
    residual_secondary_blocks(result, u, w, a=a, t=t, root=root, root_symbol='(πa)', root_expr=f'(π·{fi(a_k)})', equation='9B.178')
    return {'base': ('a', a)}, lr, sy


def derive_circ_through_wall(request, result, u, w):
    """KCTCC1/KCTCC2 with RCTCC1/RCTCC2 (0.99.7): the circumferential through-wall crack of 9B.5.2/9B.5.3 and 9C.5.2/9C.5.3."""
    i, o = request['inputs'], request['circumferential']
    r, t, c, sy, p = i['inside_radius'], i['thickness'], i['half_length'], i['yield_strength'], i['pressure']
    st, K = u['stress'], u['k']
    F, Mu = ('N', 'N·mm') if u['si'] else ('lbf', 'lbf·in')
    solution = result['through_wall_solution']
    rec = solution['reference_stress']
    pressure_mode = o.get('loading', 'pressure') == 'pressure'
    force, moment = (o.get('axial_force', 0.0) if pressure_mode else 0.0), o.get('moment', 0.0)
    ro, rm = r + t, r + t/2
    lam = w.check(1.818*c/math.sqrt(r*t), solution['lambda'])
    rows = [('λ = 1.818c/(R<sub>i</sub>t)<sup>1/2</sup>', '9B.166/9B.172'), (f'λ = 1.818·{fi(c)}/({fi(r)}·{fi(t)})<sup>1/2</sup> =', fr(lam))]
    theta = w.check(c/rm, rec['theta']); alpha = w.check(c/(math.pi*rm), rec['alpha']); tau = w.check(t/ro, rec['tau'])
    psi = w.check(math.acos(math.sin(theta)/2), rec['psi'])
    z = w.check(math.pi*(ro**2 - r**2)/((2 - tau)*ro*t*(2*psi - theta)), rec['z'])
    area = math.pi*(ro**2 - r**2)
    rows += [('θ = c/R<sub>m</sub>; α = c/(πR<sub>m</sub>); τ = t/R<sub>o</sub>; ψ = arccos(sin θ / 2)', '9C.53–9C.56'),
             (f'θ = {fr(theta)}; α = {fr(alpha)}; τ = {fr(tau)}; ψ = {fr(psi)}', 'rad / ratio'),
             ('Z = π(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>) / [(2 − τ)R<sub>o</sub>t(2ψ − θ)]', '9C.52'), ('Z =', fr(z))]
    if pressure_mode:
        sml = p*r**2/(ro**2 - r**2) + force/area
        smc = p*r/t
        pm_eq = math.sqrt(((smc - sml)**2 + smc**2 + sml**2)/2)
        from .ffs.through_wall import u_factor
        uf = w.check(u_factor(r/t), rec['u'])
        pm, pb = uf*pm_eq, 0.0
        rows += [('σ<sub>ml</sub> = pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>) + F/A; σ<sub>mc</sub> = pR<sub>i</sub>/t', '9C.57/9C.58'),
                 (f'σ<sub>ml</sub> = {fs(sml)}, σ<sub>mc</sub> = {fs(smc)}', st),
                 ('P<sub>m,eq</sub> = {[(σ<sub>mc</sub> − σ<sub>ml</sub>)<sup>2</sup> + σ<sub>mc</sub><sup>2</sup> + σ<sub>ml</sub><sup>2</sup>]/2}<sup>1/2</sup>', '9C.59'), (f'P<sub>m,eq</sub> =', f'{fs(pm_eq)} {st}'),
                 ('U from Eqs. 9C.99/9C.100 at a/t = 1 (project reading, EDR-C30); P<sub>m</sub> = U·P<sub>m,eq</sub>, P<sub>b</sub> = 0', '9C.60'), (f'U = {fr(uf)}; P<sub>m</sub> =', f'{fs(pm)} {st}')]
    else:
        s_ = list(o['axial_stress'])
        pm, pb = poly_pm_pb(s_)
        rows += poly_rows(s_, pm, pb, st, '9B.4', '9B.5')
    ss = u['trace_stress_scale']                                      # the record's reference stresses are in the display unit (ksi / MPa)
    w.check(pm, rec['pm']*ss); w.check(pb, rec['pb']*ss)
    ref = (pb + math.sqrt(pb**2 + 9*(z*pm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)
    rows += [('σ<sub>ref</sub> = {P<sub>b</sub> + [P<sub>b</sub><sup>2</sup> + 9(ZP<sub>m</sub>(1 − α)<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>} / [3(1 − α)<sup>2</sup>]', '9C.51'),
             (f'σ<sub>ref</sub> = {{{fs(pb)} + [{fs(pb)}<sup>2</sup> + 9({fr(z)}·{fs(pm)}·(1 − {fr(alpha)})<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>}} / [3(1 − {fr(alpha)})<sup>2</sup>] =', f'{fs(ref)} {st}')]
    if moment:
        beta = w.check((sy*rm*t*theta + force/2)/(2*sy*rm*t - p*rm**2), rec['beta'])
        denominator = w.check(2*sy*rm**2*t*(2*math.cos(beta) - math.sin(theta)) - 2*p*rm**3*math.cos(beta), rec['moment_denominator'])
        ref_m = moment/denominator*sy
        ref += ref_m
        rows += [('β = (σ<sub>ys</sub>R<sub>m</sub>tθ + F/2) / (2σ<sub>ys</sub>R<sub>m</sub>t − pR<sub>m</sub><sup>2</sup>)', '9C.62'), ('β =', fr(beta)),
                 ('σ<sub>ref</sub> += M·σ<sub>ys</sub> / [2σ<sub>ys</sub>R<sub>m</sub><sup>2</sup>t(2cos β − sin θ) − 2pR<sub>m</sub><sup>3</sup>cos β]  (RCTCC2)', '9C.61'),
                 (f'moment term = {fi(moment)}·{fi(sy)} / {fr(denominator)} =', f'{fs(ref_m)} {st}')]
    w.check(ref, rec['sigma_ref']*ss)
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    rmethod = solution['reference_method']
    w.add(step(6), eqs(f"Reference Stress Solution, {'9C.5.3' if moment else '9C.5.2'}", rows, sub=f'{rmethod} Cylinder Through-Wall Crack, Circumferential Direction'),
          step(7), lr_block(ref, sy, lr, st), step(8))
    lookups = (result.get('coefficient_provenance') or {}).get('through_wall_lookup', [])
    w.add(grid('Influence Coefficients from Tables 9B.8/9B.9 at λ', ['Surface', 'Table', 't/R<sub>i</sub>', 'Weight', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>5</sub>'],
               [(lk['surface'].capitalize(), lk['table'], f'{cn["t_over_ri"]:g}', f'{cn["weight"]:.4f}', f'{cn["G0"]:.5f}', f'{cn["G1"]:.5f}', f'{cn["G5"]:.5f}')
                for lk in lookups for cn in lk['corners']]))
    c_k = c*u['k_length_scale']
    root = math.sqrt(math.pi*c_k)
    pc = result['primary_loading']['crack_face_pressure']
    sigma_gb = w.check(moment*ro/(0.25*math.pi*(ro**4 - r**4)), rec.get('sigma_gb', 0.0)*ss) if moment else 0.0
    k_rows = []
    for pt in result['points']:
        g0, g1, g5 = pt['gi']
        P = 'Base' if pt['position'] == 'base' else 'Edge'
        recorded = pt['kp']*u['k_scale']
        k_rows.append(('__sub__', 'Inside Surface (reported as base)' if P == 'Base' else 'Outside Surface (reported as edge)'))
        if pressure_mode:
            sm = p*r**2/(ro**2 - r**2) + force/area
            kp = w.check(((sm + p)*g0 + sigma_gb*g5)*root, recorded)
            k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = [(σ<sub>m</sub> + p)G<sub>0</sub>' + (' + σ<sub>gb</sub>G<sub>5</sub>' if moment else '') + ']·(πc)<sup>1/2</sup>; σ<sub>m</sub> = pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>) + F/A',
                        '9B.170 / 9B.173 / 9B.175' if moment else '9B.164 / 9B.167'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = [({fs(sm)} + {fi(p)})·{fr(g0)}' + (f' + {fs(sigma_gb)}·{fr(g5)}' if moment else '') + f']·(π·{fi(c_k)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
        else:
            kp = w.check(((pm + pc)*g0 + pb*(g0 - 2*g1))*root, recorded)
            k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = [(σ<sub>m</sub> + p<sub>c</sub>)G<sub>0</sub> + σ<sub>b</sub>(G<sub>0</sub> − 2G<sub>1</sub>)]·(πc)<sup>1/2</sup>', '9B.162'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = [({fs(pm)} + {fi(pc)})·{fr(g0)} + {fs(pb)}·({fr(g0)} − 2·{fr(g1)})]·(π·{fi(c_k)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    w.add(eqs(f"Stress Intensity Factor for Primary Stress, {'9B.5.3' if moment else '9B.5.2'}", k_rows, sub=f"{solution['method']} Cylinder Through-Wall Crack, Circumferential Direction"))
    w.add(step(9))
    for key, label in (('residual', 'Residual Stress'), ('secondary', 'Secondary Stress')):
        coefficients = result['stress_profiles'][key]['coefficients']
        if key == 'secondary' and not any(coefficients):
            continue
        sm_, sb_ = poly_pm_pb(coefficients)
        rows = [('σ<sub>m</sub> = σ<sub>0</sub> + σ<sub>1</sub>/2 + σ<sub>2</sub>/3 + σ<sub>3</sub>/4 + σ<sub>4</sub>/5; σ<sub>b</sub> = −σ<sub>1</sub>/2 − σ<sub>2</sub>/2 − 9σ<sub>3</sub>/20 − 6σ<sub>4</sub>/15', '9B.4/9B.5'),
                (f'σ<sub>m</sub> = {fs(sm_)}, σ<sub>b</sub> = {fs(sb_)}', st)]
        for pt in result['points']:
            g0, g1, _ = pt['gi']
            P = 'Base' if pt['position'] == 'base' else 'Edge'
            recorded_k = (pt['k_residual'] if key == 'residual' else pt.get('k_secondary', 0))*u['k_scale']
            val = w.check((sm_*g0 + sb_*(g0 - 2*g1))*root, recorded_k)
            rows.append((f'K<sub>I</sub><sup>{key[0].upper()}-{P}</sup> = [{fs(sm_)}·{fr(g0)} + {fs(sb_)}·({fr(g0)} − 2·{fr(g1)})]·(π·{fi(c_k)})<sup>1/2</sup> =', f'{fk(val)} {K}'))
        w.add(eqs(f'Stress Intensity Factor for {label} (membrane and bending equivalents)', rows))
    return {'base': ('c', c), 'edge': ('c', c)}, lr, sy


def derive_through_wall(request, result, u, w):
    i = request['inputs']
    r, t, c, sy, p = i['inside_radius'], i['thickness'], i['half_length'], i['yield_strength'], i['pressure']
    s = list(i['primary_stress'])
    st, K = u['stress'], u['k']
    solution = result['through_wall_solution']
    pressure_mode = result['primary_loading']['equation'] == '9B.159'
    lam = w.check(1.818*c/math.sqrt(r*t), solution['lambda'])
    rows = [('λ = 1.818c/(R<sub>i</sub>t)<sup>1/2</sup>', '9B.161'), (f'λ = 1.818·{fi(c)}/({fi(r)}·{fi(t)})<sup>1/2</sup> =', fr(lam))]
    if pressure_mode:
        pm, pb = p*r/t, p/2
        rows += pressure_rows(p, r, t, pm, pb, st)
    else:
        pm, pb = poly_pm_pb(s)
        rows += poly_rows(s, pm, pb, st, '9B.4', '9B.5')
    w.check(pm, trace_value(result, 'Pm')*u['trace_stress_scale'])
    w.check(pb, trace_value(result, 'Pb')*u['trace_stress_scale'])
    mt = w.check(math.sqrt((1.02+0.4411*lam**2+0.006124*lam**4)/(1+0.02642*lam**2+1.533e-6*lam**4)), trace_value(result, 'Mt'))
    ref = (pb + math.sqrt(pb**2 + 9*(mt*pm)**2))/3
    rows += [('M<sub>t</sub> = [(1.02 + 0.4411λ<sup>2</sup> + 0.006124λ<sup>4</sup>) / (1 + 0.02642λ<sup>2</sup> + 1.533·10<sup>−6</sup>λ<sup>4</sup>)]<sup>1/2</sup>', '9C.8'),
             (f'M<sub>t</sub> = [(1.02 + 0.4411·{fr(lam)}<sup>2</sup> + 0.006124·{fr(lam)}<sup>4</sup>) / (1 + 0.02642·{fr(lam)}<sup>2</sup> + 1.533·10<sup>−6</sup>·{fr(lam)}<sup>4</sup>)]<sup>1/2</sup> =', fr(mt)),
             ('σ<sub>ref</sub> = {P<sub>b</sub> + [P<sub>b</sub><sup>2</sup> + 9(M<sub>t</sub>P<sub>m</sub>)<sup>2</sup>]<sup>1/2</sup>} / 3', '9C.47'),
             (f'σ<sub>ref</sub> = {{{fs(pb)} + [{fs(pb)}<sup>2</sup> + 9({fr(mt)}·{fs(pm)})<sup>2</sup>]<sup>1/2</sup>}} / 3 =', f'{fs(ref)} {st}')]
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs('Reference Stress Solution, 9C.5.1', rows, sub='RCTCL Cylinder Through-Wall Crack, Longitudinal Direction'),
          step(7), lr_block(ref, sy, lr, st), step(8))
    lookups = (result.get('coefficient_provenance') or {}).get('through_wall_lookup', [])
    w.add(grid('Influence Coefficients from Tables 9B.6/9B.7 at λ', ['Surface', 'Table', 't/R<sub>i</sub>', 'Weight', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>p</sub>'],
               [(lk['surface'].capitalize(), lk['table'], f'{cn["t_over_ri"]:g}', f'{cn["weight"]:.4f}', f'{cn["G0"]:.5f}', f'{cn["G1"]:.5f}', f'{cn["Gp"]:.5f}')
                for lk in lookups for cn in lk['corners']]))
    c_k = c*u['k_length_scale']
    root = math.sqrt(math.pi*c_k)
    k_rows = []
    pc = result['primary_loading']['crack_face_pressure']
    ro = r + t
    for pt in result['points']:
        g0, g1, gp = pt['gi']
        P = 'Base' if pt['position'] == 'base' else 'Edge'
        recorded = pt['kp']*u['k_scale']
        k_rows.append(('__sub__', 'Inside Surface (reported as base)' if P == 'Base' else 'Outside Surface (reported as edge)'))
        if pressure_mode:
            kp = w.check(p*ro/t*gp*root, recorded)
            k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = (pR<sub>o</sub>/t)·G<sub>p</sub>·(πc)<sup>1/2</sup>', '9B.159'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = ({fi(p)}·{fi(ro)}/{fi(t)})·{fr(gp)}·(π·{fi(c_k)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
        else:
            kp = w.check(((pm + pc)*g0 + pb*(g0 - 2*g1))*root, recorded)
            k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = [(σ<sub>m</sub> + p<sub>c</sub>)G<sub>0</sub> + σ<sub>b</sub>(G<sub>0</sub> − 2G<sub>1</sub>)]·(πc)<sup>1/2</sup>', '9B.157'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = [({fs(pm)} + {fi(pc)})·{fr(g0)} + {fs(pb)}·({fr(g0)} − 2·{fr(g1)})]·(π·{fi(c_k)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    w.add(eqs('Stress Intensity Factor for Primary Stress, 9B.5.1', k_rows, sub='KCTCL Cylinder Through-Wall Crack, Longitudinal Direction'))
    w.add(step(9))
    for key, label in (('residual', 'Residual Stress'), ('secondary', 'Secondary Stress')):
        coefficients = result['stress_profiles'][key]['coefficients']
        if key == 'secondary' and not any(coefficients):
            continue
        sm, sb = poly_pm_pb(coefficients)
        rows = [('σ<sub>m</sub> = σ<sub>0</sub> + σ<sub>1</sub>/2 + σ<sub>2</sub>/3 + σ<sub>3</sub>/4 + σ<sub>4</sub>/5; σ<sub>b</sub> = −σ<sub>1</sub>/2 − σ<sub>2</sub>/2 − 9σ<sub>3</sub>/20 − 6σ<sub>4</sub>/15', '9B.4/9B.5'),
                (f'σ<sub>m</sub> = {fs(sm)}, σ<sub>b</sub> = {fs(sb)}', st)]
        for pt in result['points']:
            g0, g1, _ = pt['gi']
            P = 'Base' if pt['position'] == 'base' else 'Edge'
            recorded = (pt['k_residual'] if key == 'residual' else pt.get('k_secondary', 0))*u['k_scale']
            value = w.check((sm*g0 + sb*(g0 - 2*g1))*root, recorded)
            rows.append((f'K<sub>I</sub><sup>{key[0].upper()}-{P}</sup> = [σ<sub>m</sub>G<sub>0</sub> + σ<sub>b</sub>(G<sub>0</sub> − 2G<sub>1</sub>)]·(πc)<sup>1/2</sup> = '
                         f'[{fs(sm)}·{fr(g0)} + {fs(sb)}·({fr(g0)} − 2·{fr(g1)})]·(π·{fi(c_k)})<sup>1/2</sup> =', f'{fk(value)} {K}'))
        w.add(eqs(f'Stress Intensity Factor for {label} (membrane and bending equivalents)', rows))
    return {'base': ('c', c), 'edge': ('c', c)}, lr, sy


SPHERE_POINT = {'deepest': 'Deepest Point, φ = π/2', 'surface': 'Surface Point, φ = 0', 'inside_surface': 'Inside Surface', 'outside_surface': 'Outside Surface'}


def derive_sphere(request, result, u, w):
    """KSTC/RSTC, KSSCCL1/2 with RSSCCL1/2 and KSSCCE1/2 with RSSCCE1/2 (spherical shell)."""
    i, o = request['inputs'], request['sphere']
    sol = result['sphere_solution']
    rec = sol['reference_stress']
    ri, t, p, sy = i['inside_radius'], i['thickness'], i['pressure'], i['yield_strength']
    ro = ri + t
    st, K = u['stress'], u['k']
    shape, loading = o['shape'], o['loading']
    tw, ring, semi = shape == 'through_wall', shape == '360', shape == 'semi_elliptical'
    inside = o.get('surface', 'inside') == 'inside'
    pressure = loading == 'pressure'
    method, rmethod = sol['method'], sol['reference_method']
    rows = []
    if pressure:
        pm = p*ri**2/(ro**2 - ri**2)
        x = t/ri
        pb = p*ro**3/(ro**3 - ri**3)*(0.75*x - 1.5*x**2 + 2.25*x**3)
        rows += [('P<sub>m</sub> = pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>)', '9C.109'),
                 (f'P<sub>m</sub> = {fi(p)}·{fi(ri)}<sup>2</sup>/({fi(ro)}<sup>2</sup> − {fi(ri)}<sup>2</sup>) =', f'{fs(pm)} {st}'),
                 ('P<sub>b</sub> = [pR<sub>o</sub><sup>3</sup>/(R<sub>o</sub><sup>3</sup> − R<sub>i</sub><sup>3</sup>)]·[(3/4)(t/R<sub>i</sub>) − (3/2)(t/R<sub>i</sub>)<sup>2</sup> + (9/4)(t/R<sub>i</sub>)<sup>3</sup>]', '9C.110'),
                 (f'P<sub>b</sub> = [{fi(p)}·{fi(ro)}<sup>3</sup>/({fi(ro)}<sup>3</sup> − {fi(ri)}<sup>3</sup>)]·[(3/4)·{x:.5f} − (3/2)·{x:.5f}<sup>2</sup> + (9/4)·{x:.5f}<sup>3</sup>] =', f'{fs(pb)} {st}')]
    elif loading == 'membrane_bending':
        pm, pb = o.get('membrane_stress', 0.0), o.get('bending_stress', 0.0)
        rows += [('P<sub>m</sub> = σ<sub>m</sub>, P<sub>b</sub> = σ<sub>b</sub> (entered, 9C.2.2.3)', f'{fs(pm)}, {fs(pb)} {st}')]
    else:
        s = list(o['stress'])
        pm, pb = poly_pm_pb(s)
        rows += poly_rows(s, pm, pb, st)
    w.check(pm, rec['pm']); w.check(pb, rec['pb'])
    mt_fn = lambda lam: (1.0005 + 0.49001*lam + 0.32409*lam**2)/(1 + 0.50144*lam - 0.011067*lam**2)
    mt_row = lambda sym, lam, mt: [(f'M<sub>t</sub>({sym}) = (1.0005 + 0.49001{sym} + 0.32409{sym}<sup>2</sup>) / (1 + 0.50144{sym} − 0.011067{sym}<sup>2</sup>)', '9C.15'),
                                   (f'M<sub>t</sub> = (1.0005 + 0.49001·{fr(lam)} + 0.32409·{fr(lam)}<sup>2</sup>) / (1 + 0.50144·{fr(lam)} − 0.011067·{fr(lam)}<sup>2</sup>) =', fr(mt))]
    if tw:
        c = i['half_length']
        lam = w.check(1.818*c/math.sqrt(ri*t), rec['lambda'])
        mt = w.check(mt_fn(lam), rec['mt'])
        ref = (pb + math.sqrt(pb**2 + 9*(mt*pm)**2))/3
        rows += [('λ = 1.818c/(R<sub>i</sub>t)<sup>1/2</sup>', '9C.7'), (f'λ = 1.818·{fi(c)}/({fi(ri)}·{fi(t)})<sup>1/2</sup> =', fr(lam)), *mt_row('λ', lam, mt),
                 ('σ<sub>ref</sub> = {P<sub>b</sub> + [P<sub>b</sub><sup>2</sup> + 9(M<sub>t</sub>P<sub>m</sub>)<sup>2</sup>]<sup>1/2</sup>} / 3', '9C.47'),
                 (f'σ<sub>ref</sub> = {{{fs(pb)} + [{fs(pb)}<sup>2</sup> + 9({fr(mt)}·{fs(pm)})<sup>2</sup>]<sup>1/2</sup>}} / 3 =', f'{fs(ref)} {st}')]
        clause, sub = '9C.6.1 (9C.5.1.1)', 'RSTC Sphere Through-Wall Crack'
    elif ring:
        a = i['depth']
        al = a/t
        ms = w.check(1/(1 - al), rec['ms'])
        ref = (pb + math.sqrt(pb**2 + 9*(ms*pm*(1 - al)**2)**2))/(3*(1 - al)**2)
        rows += [('α = a/t', '9C.66'), (f'α = {fi(a)}/{fi(t)} =', fr(al)), ('M<sub>s</sub> = 1/(1 − α) (EDR-C37)', '9C.65'), (f'M<sub>s</sub> = 1/(1 − {fr(al)}) =', fr(ms)),
                 ('σ<sub>ref</sub> = {P<sub>b</sub> + [P<sub>b</sub><sup>2</sup> + 9(M<sub>s</sub>P<sub>m</sub>(1 − α)<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>} / [3(1 − α)<sup>2</sup>]', '9C.64'),
                 (f'σ<sub>ref</sub> = {{{fs(pb)} + [{fs(pb)}<sup>2</sup> + 9({fr(ms)}·{fs(pm)}·(1 − {fr(al)})<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>}} / [3(1 − {fr(al)})<sup>2</sup>] =', f'{fs(ref)} {st}')]
        clause, sub = '9C.6.2 (9C.5.4.1)', f'{rmethod} Sphere Surface Crack, Circumferential Direction, 360 Degrees'
    else:
        a, c = i['depth'], i['half_length']
        alpha = w.check((a/t)/(1 + t/c), rec['alpha'])
        lam_a = w.check(1.818*c/math.sqrt(ri*a), rec['lambda_a'])
        mt = w.check(mt_fn(lam_a), rec['mt'])
        ms = w.check(1/(1 - a/t + (a/t)/mt), rec['ms'])
        gg = w.check(1 - 20*(a/(2*c))**0.75*alpha**3, rec['g'])
        ref = (gg*pb + math.sqrt((gg*pb)**2 + 9*(ms*pm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)
        rows += [('λ<sub>a</sub> = 1.818c/(R<sub>i</sub>a)<sup>1/2</sup>', '9C.19'), (f'λ<sub>a</sub> = 1.818·{fi(c)}/({fi(ri)}·{fi(a)})<sup>1/2</sup> =', fr(lam_a)),
                 *mt_row('λ<sub>a</sub>', lam_a, mt),
                 ('M<sub>s</sub> = 1 / [1 − a/t + (a/t)(1/M<sub>t</sub>(λ<sub>a</sub>))]', '9C.18'), (f'M<sub>s</sub> = 1 / [1 − {fr(a/t)} + {fr(a/t)}/{fr(mt)}] =', fr(ms)),
                 ('α = (a/t)/(1 + t/c)', '9C.86'), (f'α = ({fi(a)}/{fi(t)})/(1 + {fi(t)}/{fi(c)}) =', fr(alpha)),
                 ('g = 1 − 20(a/2c)<sup>0.75</sup>α<sup>3</sup>', '9C.32'), (f'g = 1 − 20·({fi(a)}/(2·{fi(c)}))<sup>0.75</sup>·{fr(alpha)}<sup>3</sup> =', fr(gg)),
                 *sigma_ref_rows(pm, pb, ms, alpha, gg, st, ref)]
        clause, sub = '9C.6.5 (9C.5.10.1)', f'{rmethod} Sphere Surface Crack, Circumferential Direction, Semi-Elliptical Shape'
    w.check(ref, rec['sigma_ref'])
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs(f'Reference Stress Solution, {clause}', rows, sub=sub), step(7), lr_block(ref, sy, lr, st), step(8))

    lookup = result['coefficient_provenance']['table_lookup']
    recorded = {pt['position']: pt for pt in sol['points']}
    engine_points = {pt['crack_front_point']: pt for pt in result['points']}
    pc = result['primary_loading']['crack_face_pressure']
    k_rows = []
    if tw:
        c = i['half_length']
        c_k = c*u['k_length_scale']
        root, root_expr = math.sqrt(math.pi*c_k), f'(π·{fi(c_k)})'
        w.add(grid('Influence Coefficients from Tables 9B.16/9B.17 at λ (G = Σ A<sub>j</sub>λ<sup>j</sup>, Eq. 9B.206)',
                   ['Surface', 't/R<sub>i</sub> rows · weights', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>p</sub>'],
                   [(SPHERE_POINT[n], ', '.join(f'{cn["label"]} · {cn["weight"]:.4f}' for cn in lk['corners']),
                     f'{recorded[n]["g"]["G0"]:.5f}', f'{recorded[n]["g"]["G1"]:.5f}', f'{recorded[n]["g"]["Gp"]:.5f}')
                    for n, lk in zip(('inside_surface', 'outside_surface'), lookup)]))
        for n in ('inside_surface', 'outside_surface'):
            g = recorded[n]['g']
            P = 'Base' if n == 'inside_surface' else 'Edge'
            rec_k = engine_points[n]['kp']*u['k_scale']
            k_rows.append(('__sub__', SPHERE_POINT[n] + (' (reported as base)' if P == 'Base' else ' (reported as edge)')))
            if pressure:
                kp = w.check(p*ro**2/(ro**2 - ri**2)*g['Gp']*root, rec_k)
                k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = [pR<sub>o</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>)]·G<sub>p</sub>·(πc)<sup>1/2</sup>', '9B.205'),
                           (f'K<sub>I</sub><sup>P-{P}</sup> = [{fi(p)}·{fi(ro)}<sup>2</sup>/({fi(ro)}<sup>2</sup> − {fi(ri)}<sup>2</sup>)]·{fr(g["Gp"])}·{root_expr}<sup>1/2</sup> =', f'{fk(kp)} {K}')]
            else:
                kp = w.check(((pm + pc)*g['G0'] + pb*(g['G0'] - 2*g['G1']))*root, rec_k)
                k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = [(σ<sub>m</sub> + p<sub>c</sub>)G<sub>0</sub> + σ<sub>b</sub>(G<sub>0</sub> − 2G<sub>1</sub>)]·(πc)<sup>1/2</sup>', '9B.203'),
                           (f'K<sub>I</sub><sup>P-{P}</sup> = [({fs(pm)} + {fi(pc)})·{fr(g["G0"])} + {fs(pb)}·({fr(g["G0"])} − 2·{fr(g["G1"])})]·{root_expr}<sup>1/2</sup> =', f'{fk(kp)} {K}')]
        w.add(eqs('Stress Intensity Factor for Primary Stress, 9B.6.1', k_rows, sub='KSTC Sphere Through-Wall Crack'))
        w.add(step(9))
        for key, label in (('residual', 'Residual Stress'), ('secondary', 'Secondary Stress')):
            coefficients = result['stress_profiles'][key]['coefficients']
            if key == 'secondary' and not any(coefficients):
                continue
            sm, sb = poly_pm_pb(coefficients)
            rws = [('σ<sub>m</sub>, σ<sub>b</sub> (Eqs. 9B.4/9B.5)', f'{fs(sm)}, {fs(sb)} {st}')]
            for n in ('inside_surface', 'outside_surface'):
                g = recorded[n]['g']
                P = 'Base' if n == 'inside_surface' else 'Edge'
                recorded_k = (engine_points[n]['k_residual'] if key == 'residual' else engine_points[n].get('k_secondary', 0))*u['k_scale']
                val = w.check((sm*g['G0'] + sb*(g['G0'] - 2*g['G1']))*root, recorded_k)
                rws.append((f'K<sub>I</sub><sup>{key[0].upper()}-{P}</sup> = [{fs(sm)}·{fr(g["G0"])} + {fs(sb)}·({fr(g["G0"])} − 2·{fr(g["G1"])})]·{root_expr}<sup>1/2</sup> =', f'{fk(val)} {K}'))
            w.add(eqs(f'Stress Intensity Factor for {label} (membrane and bending equivalents)', rws))
        return {'base': ('c', c), 'edge': ('c', c)}, lr, sy
    a = i['depth']
    a_k = a*u['k_length_scale']
    if semi:
        c = i['half_length']
        q = w.check(1 + 1.464*(a/c)**1.65 if a <= c else 1 + 1.464*(c/a)**1.65, sol['q'])
        root, root_symbol, root_expr = math.sqrt(math.pi*a_k/q), '(πa/Q)', f'(π·{fi(a_k)}/{fr(q)})'
        w.add(eqs('Shape Factor', [('Q = 1 + 1.464(a/c)<sup>1.65</sup> (a ≤ c) or 1 + 1.464(c/a)<sup>1.65</sup> (a &gt; c)', '9B.15/9B.16'), ('Q =', fr(q))]))
        w.add(grid(f'Table {lookup["table"]} Interpolation Corners (A0–A6 for G0, G1)', ['t/R<sub>i</sub>', 'a/c', 'a/t', 'PDF', 'Weight'],
                   [(f'{cn["ratios"][0]:.4g}', f'{cn["ratios"][1]:g}', f'{cn["ratios"][2]:g}', str(cn['pdf_page']), f'{cn["weight"]:.4f}') for cn in lookup['corners']]))
        shown = ('deepest', 'surface')
    else:
        root, root_symbol, root_expr = math.sqrt(math.pi*a_k), '(πa)', f'(π·{fi(a_k)})'
        w.add(grid('Influence Coefficients Interpolated from Table 9B.18', ['t/R<sub>i</sub>', 'a/t', 'PDF', 'Weight', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>2</sub>', 'G<sub>3</sub>', 'G<sub>4</sub>'],
                   [(f'{cn["t_over_ri"]:.4g}', f'{cn["a_over_t"]:g}', str(cn['pdf_page']), f'{cn["weight"]:.4f}', *[f'{v:.5f}' for v in cn['g']]) for cn in lookup['corners']]
                   + [('Interpolated', '', '', '', *[f'{recorded["deepest"]["g"][f"G{k}"]:.5f}' for k in range(5)])]))
        shown = ('deepest',)
    if semi:
        w.add(grid('Influence Coefficients at the Crack-Front Points', ['Point', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>2</sub>', 'G<sub>3</sub>', 'G<sub>4</sub>'],
                   [(SPHERE_POINT[n], *[f'{recorded[n]["g"][f"G{k}"]:.5f}' for k in range(5)]) for n in shown],
                   sub='G0, G1 = Σ A<sub>j</sub>β<sup>j</sup>, β = 2φ/π (Eqs. 9B.213/9B.214); G2–G4 from 9B.14.3'))
    for n in shown:
        g = [recorded[n]['g'][f'G{k}'] for k in range(5)]
        P = 'Base' if n == 'deepest' else 'Edge'
        rec_k = engine_points[n]['kp']*u['k_scale']
        k_rows.append(('__sub__', SPHERE_POINT[n] + (f' (reported as {P.lower()})' if semi else '')))
        if pressure:
            R, ratio = (ri, a/ri) if inside else (ro, a/ro)
            pre = p*(ro**3 if inside else ri**3)/(ro**3 - ri**3)
            sg = '−' if inside else '+'
            bracket = 1.5*g[0] + (-1 if inside else 1)*1.5*g[1]*ratio + 3*g[2]*ratio**2 + (-1 if inside else 1)*5*g[3]*ratio**3 + 7.5*g[4]*ratio**4
            kp = w.check(pre*bracket*root, rec_k)
            Rs = 'R<sub>i</sub>' if inside else 'R<sub>o</sub>'
            eq = ('9B.211' if inside else '9B.212') if semi else ('9B.208' if inside else '9B.209')
            k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = [p{"R<sub>o</sub>" if inside else "R<sub>i</sub>"}<sup>3</sup>/(R<sub>o</sub><sup>3</sup> − R<sub>i</sub><sup>3</sup>)]·[1.5G<sub>0</sub> {sg} 1.5G<sub>1</sub>(a/{Rs}) + 3G<sub>2</sub>(a/{Rs})<sup>2</sup> {sg} 5G<sub>3</sub>(a/{Rs})<sup>3</sup> + 7.5G<sub>4</sub>(a/{Rs})<sup>4</sup>]·{root_symbol}<sup>1/2</sup>', eq),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = {fs(pre)}·[1.5·{fr(g[0])} {sg} 1.5·{fr(g[1])}·{ratio:.5f} + 3·{fr(g[2])}·{ratio:.5f}<sup>2</sup> {sg} 5·{fr(g[3])}·{ratio:.5f}<sup>3</sup> + 7.5·{fr(g[4])}·{ratio:.5f}<sup>4</sup>]·{root_expr}<sup>1/2</sup> =', f'{fk(kp)} {K}')]
        else:
            s = list(o['stress'])
            kp = w.check(poly_k(g, s, a, t, root, pc), rec_k)
            k_rows += polynomial_k_rows('P', s, g, a, t, kp, K, pc=pc, label='-'+P, root_symbol=root_symbol, root_expr=root_expr,
                                        equation='9B.215' if semi else '9B.210')
    w.add(eqs(f'Stress Intensity Factor for Primary Stress, {sol["clauses"][0]}', k_rows,
              sub=f'{method} Sphere Surface Crack, Circumferential Direction, ' + ('Semi-Elliptical Shape' if semi else '360 Degrees')))
    residual_secondary_blocks(result, u, w, a=a, t=t, root=root, root_symbol=root_symbol, root_expr=root_expr,
                              equation='9B.215' if semi else '9B.210', labels={'base': SPHERE_POINT['deepest'], 'edge': SPHERE_POINT['surface']})
    return ({'base': ('a', a), 'edge': ('c', i['half_length'])} if semi else {'base': ('a', a)}), lr, sy


EMB_POINT = {'A': 'Point A (tip nearer x = 0, φ = −π/2)', 'B': 'Point B (tip nearer x = t, φ = +π/2)', 'C': 'Point C (crack end, φ = 0)'}


def derive_fillet(request, result, u, w):
    """KFWSCE1/RFWSCE1 (9B.12.1, 9C.12.1): the 9C.3.4.1 reference stress, then the Mk-magnified Newman-Raju K at both points."""
    from .ffs.fillet import mk_factor
    from .ffs.plate import newman_raju, width_factor
    i, o = request['inputs'], request['fillet']
    sol = result['fillet_solution']
    rec = sol['reference_stress']
    t, a, c, sy = i['thickness'], i['depth'], i['half_length'], i['yield_strength']
    W = o.get('half_width')
    rw, length = o['weld_toe_radius'], o['attachment_length']
    alpha_w = math.radians(o['weld_angle_degrees'])
    sm, sb, pc = o.get('membrane_stress', 0.0), o.get('bending_stress', 0.0), o.get('crack_face_pressure', 0.0)
    st, K, L = u['stress'], u['k'], u['length']
    method, rmethod = sol['method'], sol['reference_method']
    fp = lambda v: f'({fs(v)})' if v < 0 else fs(v)
    w.check(sm, rec['pm']); w.check(sb, rec['pb'])
    alpha = (a/t)/(1 + t/c) if (W is None or W >= c + t) else (a/t)*(c/W)
    w.check(alpha, rec['alpha'])
    restraint = o.get('restraint', 'pin_jointed')
    rows = [('P<sub>m</sub> = σ<sub>m</sub>, P<sub>b</sub> = σ<sub>b</sub> (entered; the weld-toe factor is not applied to σ<sub>ref</sub>, EDR-C68)', f'{fp(sm)}, {fp(sb)} {st}'),
            (f'α ({"9C.33" if (W is None or W >= c + t) else "9C.34"}) =', fr(alpha))]
    if restraint == 'pin_jointed':
        x = sb + 3*sm*alpha
        ref = (x + math.sqrt(x**2 + 9*sm**2*(1 - alpha)**2))/(3*(1 - alpha)**2)
        rows += [('σ<sub>ref</sub> = {P<sub>b</sub> + 3P<sub>m</sub>α + [(P<sub>b</sub> + 3P<sub>m</sub>α)<sup>2</sup> + 9P<sub>m</sub><sup>2</sup>(1 − α)<sup>2</sup>]<sup>0.5</sup>} / [3(1 − α)<sup>2</sup>]', '9C.31'),
                 (f'σ<sub>ref</sub> =', f'{fs(ref)} {st}')]
    else:
        g = 1.0 if restraint == 'normal_restraint' else 1 - 20*(min(a/(2*c), 0.5))**0.75*alpha**3
        w.check(g, rec.get('g', g))
        ref = (g*sb + math.sqrt((g*sb)**2 + 9*sm**2*(1 - alpha)**2))/(3*(1 - alpha)**2)
        rows += [('g (9C.32; 1 for normal restraint)', fr(g)),
                 ('σ<sub>ref</sub> = {gP<sub>b</sub> + [(gP<sub>b</sub>)<sup>2</sup> + 9P<sub>m</sub><sup>2</sup>(1 − α)<sup>2</sup>]<sup>0.5</sup>} / [3(1 − α)<sup>2</sup>]', '9C.30'),
                 (f'σ<sub>ref</sub> =', f'{fs(ref)} {st}')]
    w.check(ref, rec['sigma_ref'])
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs('Reference Stress Solution, 9C.12.1 (→ 9C.3.4.1)', rows, sub=f'{rmethod} Fillet-Weld Tee Joint, Semi-Elliptical Surface Crack'),
          step(7), lr_block(ref, sy, lr, st), step(8))
    fw_factor = w.check(width_factor(c, a, t, W), sol['fw'])
    q = w.check(1 + 1.464*(a/c)**1.65, sol['q'])
    a_k = a*u['k_length_scale']
    root = math.sqrt(math.pi*a_k/q)
    recorded = {pt['position']: pt for pt in sol['points']}
    k_rows = [(f'Q = 1 + 1.464(a/c)<sup>1.65</sup> = {fr(q)} · f<sub>w</sub> (Eq. 9B.19) = {fr(fw_factor)} · r<sub>w</sub>/t = {fr(rw/t)} · α = {fv(o["weld_angle_degrees"])}° · L/t = {fr(length/t)}', '')]
    for name, phi, label in (('deepest', math.pi/2, 'Deepest Point (source B), φ = π/2'), ('surface', 0.0, 'Surface Point (source A), φ = 0')):
        nr = newman_raju(a, c, t, phi, fw_factor)
        mkm = mk_factor(name, 'mkm', a, c, t, rw, alpha_w, length)
        mkb = mk_factor(name, 'mkb', a, c, t, rw, alpha_w, length)
        w.check(nr['mm'], recorded[name]['mm']); w.check(nr['mb'], recorded[name]['mb'])
        w.check(mkm['mk'], recorded[name]['mkm']['mk']); w.check(mkb['mk'], recorded[name]['mkb']['mk'])
        kp = w.check((mkm['mk']*nr['mm']*(sm + pc) + mkb['mk']*nr['mb']*sb)*root, recorded[name]['kp'])
        k_rows += [('__sub__', label),
                   ('M<sub>m</sub>, M<sub>b</sub> (9B.3.4.1, Newman–Raju with f<sub>w</sub>)', f'{fr(nr["mm"])}, {fr(nr["mb"])}'),
                   ('M<sub>km</sub>: F<sub>1</sub>–F<sub>4</sub> (Eqs. 9B.253–9B.258/9B.259, Table 9B.22)',
                    f'{mkm["f1"]:.4f}, {mkm["f2"]:.4f}, {mkm["f3"]:.4f}, {mkm["f4"]:.4f} → M<sub>km</sub> = {fr(mkm["mk"])}'),
                   ('M<sub>kb</sub>: F<sub>1</sub>–F<sub>4</sub>',
                    f'{mkb["f1"]:.4f}, {mkb["f2"]:.4f}, {mkb["f3"]:.4f}, {mkb["f4"]:.4f} → M<sub>kb</sub> = {fr(mkb["mk"])}'),
                   ('K<sub>I</sub> = (M<sub>km</sub>M<sub>m</sub>(σ<sub>m</sub> + p<sub>c</sub>) + M<sub>kb</sub>M<sub>b</sub>σ<sub>b</sub>)(πa/Q)<sup>1/2</sup>', '9B.250'),
                   (f'K<sub>I</sub><sup>P</sup> = ({fr(mkm["mk"])}·{fr(nr["mm"])}·({fp(sm)} + {fi(pc)}) + {fr(mkb["mk"])}·{fr(nr["mb"])}·{fp(sb)})·(π·{fi(a_k)}/{fr(q)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    w.add(eqs('Stress Intensity Factor for Primary Stress, KFWSCE1 (Eq. 9B.250)', k_rows, sub=f'{method} Surface Crack at a Fillet-Weld Tee Joint'))
    w.add(step(9))
    from .ffs.residual_9d import membrane_bending
    profiles = result.get('stress_profiles') or {}
    if not any(sol.get(k) or sol.get(k + '_bending') for k in ('residual', 'secondary')):
        w.add(ksr_zero_block(u))
    for key, label, rk in (('residual', 'Residual Stress', 'k_residual'), ('secondary', 'Secondary Stress', 'k_secondary')):
        sr, srb = sol.get(key) or 0.0, sol.get(key + '_bending') or 0.0
        if not sr and not srb:
            continue
        sym = key[0]
        coefficients = (profiles.get(key) or {}).get('coefficients') or []
        if coefficients:
            rm, rb = membrane_bending(coefficients)
            w.check(rm, sr); w.check(rb, srb)
            rws = [(f'σ<sup>{sym}</sup>(x) = Σ σ<sub>i</sub>(x/t)<sup>i</sup>, x from the weld toe: σ<sub>0</sub>…σ<sub>4</sub> =', ', '.join(fp(v) for v in coefficients) + f' {st}'),
                   (f'σ<sub>m</sub><sup>{sym}</sup> = σ<sub>0</sub> + σ<sub>1</sub>/2 + σ<sub>2</sub>/3 + σ<sub>3</sub>/4 + σ<sub>4</sub>/5 (equivalent membrane)', '9B.4'),
                   (f'σ<sub>b</sub><sup>{sym}</sup> = −(σ<sub>1</sub>/2 + σ<sub>2</sub>/2 + 9σ<sub>3</sub>/20 + 2σ<sub>4</sub>/5) (equivalent bending, tension at the toe)', '9B.5'),
                   (f'σ<sub>m</sub><sup>{sym}</sup>, σ<sub>b</sub><sup>{sym}</sup> =', f'{fp(sr)}, {fp(srb)} {st}')]
        else:
            rws = [(f'Uniform σ<sup>{sym}</sup> (σ<sub>m</sub><sup>{sym}</sup> = σ<sup>{sym}</sup>, σ<sub>b</sub><sup>{sym}</sup> = 0) =', f'{fp(sr)} {st}')]
        rws.append((f'K<sub>I</sub><sup>{sym.upper()}</sup> = (M<sub>km</sub>M<sub>m</sub>σ<sub>m</sub><sup>{sym}</sup> + M<sub>kb</sub>M<sub>b</sub>σ<sub>b</sub><sup>{sym}</sup>)(πa/Q)<sup>1/2</sup> — the Eq. 9B.250 operators applied to the {label.lower()} (EDR-C67/C87)', ''))
        for name, phi in (('deepest', math.pi/2), ('surface', 0.0)):
            nr = newman_raju(a, c, t, phi, fw_factor)
            mkm = mk_factor(name, 'mkm', a, c, t, rw, alpha_w, length)
            mkb = mk_factor(name, 'mkb', a, c, t, rw, alpha_w, length)
            val = w.check((mkm['mk']*nr['mm']*sr + mkb['mk']*nr['mb']*srb)*root, recorded[name][rk])
            rws.append((f'K<sub>I</sub><sup>{sym.upper()}</sup> ({name}) = ({fr(mkm["mk"])}·{fr(nr["mm"])}·{fp(sr)} + {fr(mkb["mk"])}·{fr(nr["mb"])}·{fp(srb)})·(π·{fi(a_k)}/{fr(q)})<sup>1/2</sup> =', f'{fk(val)} {K}'))
        w.add(eqs(f'Stress Intensity Factor for {label}', rws))
    engine = {p['location']: p for p in result['points']}
    for name in ('deepest', 'surface'):
        w.check(recorded[name]['kp'], engine[name]['kp']*u['k_scale'])
    w.add(note("Reported points: the deepest point (the source's B) as the base and the surface point (A) as the edge."))
    return {'base': ('a', a), 'edge': ('c', c)}, lr, sy


def derive_ring(request, result, u, w):
    """KRCSCCL1/RRCSCCL1 and KRCSCCL2/RRCSCCL2 (9B.9, 9C.9): Table 9B.21 Mp, the RCSCCL2 reference stress, then K."""
    from .ffs.circumferential import table_9b_11, u_360
    from .ffs.ring import table_9b_21
    i, o = request['inputs'], request['ring']
    sol = result['ring_solution']
    rec = sol['reference_stress']
    ri, t, a, p, sy = i['inside_radius'], i['thickness'], i['depth'], i['pressure'], i['yield_strength']
    st, K, L = u['stress'], u['k'], u['length']
    both = o['cracks'] == 'both'
    method, rmethod = sol['method'], sol['reference_method']
    fp = lambda v: f'({fs(v)})' if v < 0 else fs(v)
    s_id, s_od = o['stress_id'], o['stress_od']
    pm = w.check((s_id + s_od)/2, rec['pm'])
    pb = w.check(abs(s_id - s_od)/2, rec['pb'])
    smc = w.check(p*ri/t, rec['sigma_mc'])
    ro = ri + t
    alpha, tau = a/t, t/ro
    z = w.check(1/(1 - alpha*((2 - 2*tau + alpha*tau)/(2 - tau))), rec['z'])
    sm = w.check(math.sqrt(((smc - z*pm)**2 + smc**2 + (z*pm)**2)/2), rec['sigma_m_eq'])
    uu = w.check(u_360(alpha, ri/t), rec['u'])
    ref = (pb + math.sqrt(pb**2 + 9*(uu*sm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)
    rows = [('P<sub>m</sub> = (σ<sub>s,ID</sub> + σ<sub>s,OD</sub>)/2', '9C.114'), (f'P<sub>m</sub> = ({fp(s_id)} + {fp(s_od)})/2 =', f'{fs(pm)} {st}'),
            ('P<sub>b</sub> = |σ<sub>s,ID</sub> − σ<sub>s,OD</sub>|/2', '9C.115'), (f'P<sub>b</sub> = |{fp(s_id)} − {fp(s_od)}|/2 =', f'{fs(pb)} {st}'),
            (f'σ<sub>mc</sub> = pR<sub>i</sub>/t = {fi(p)}·{fi(ri)}/{fi(t)} =', f'{fs(smc)} {st}'),
            ('Z = 1/{1 − α[(2 − 2τ + ατ)/(2 − τ)]} (α = a/t, τ = t/R<sub>o</sub>)', '9C.79'), (f'Z (α = {fr(alpha)}, τ = {tau:.5f}) =', fr(z)),
            ('σ<sub>m</sub> = {[(σ<sub>mc</sub> − ZP<sub>m</sub>)<sup>2</sup> + σ<sub>mc</sub><sup>2</sup> + (ZP<sub>m</sub>)<sup>2</sup>]/2}<sup>0.5</sup>', '9C.78'),
            (f'σ<sub>m</sub> =', f'{fs(sm)} {st}'),
            ('u = 1.3807 − 0.2978(a/t) + [0.003(a/t) − 0.0154]·min(R<sub>i</sub>/t, 20)', '9C.84'), ('u =', fr(uu)),
            ('σ<sub>ref</sub> = {P<sub>b</sub> + [P<sub>b</sub><sup>2</sup> + 9(uσ<sub>m</sub>(1 − α)<sup>2</sup>)<sup>2</sup>]<sup>0.5</sup>} / [3(1 − α)<sup>2</sup>]', '9C.77'),
            (f'σ<sub>ref</sub> = {{{fs(pb)} + [{fs(pb)}<sup>2</sup> + 9·({fr(uu)}·{fs(sm)}·{fr((1 - alpha)**2)})<sup>2</sup>]<sup>0.5</sup>}} / (3·{fr((1 - alpha)**2)}) =', f'{fs(ref)} {st}')]
    w.check(ref, rec['sigma_ref'])
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs('Reference Stress Solution, 9C.9 (RCSCCL2 form, Eqs. 9C.77–9C.84 with 9C.114/9C.115)', rows,
                       sub=f'{rmethod} Ring-Stiffened Cylinder, 360° Crack at {"Both Fillet-Weld Toes" if both else "One Fillet-Weld Toe"}'),
          step(7), lr_block(ref, sy, lr, st), step(8))
    recorded = sol['points'][0]
    lookup = table_9b_21(ri/t, sol['ar_over_t2'], a/t)
    mp = w.check(lookup['mp_2c'] if both else lookup['mp_1c'], recorded['mp'])
    a_k = a*u['k_length_scale']
    kp = w.check(p*mp*math.sqrt(math.pi*a_k), recorded['kp'])
    w.add(grid('Table 9B.21 Interpolation Corners (Mp by Ri/t, Ar/t², a/t)', ['R<sub>i</sub>/t', 'A<sub>r</sub>/t²', 'a/t', 'Mp<sup>1c</sup>', 'Mp<sup>2c</sup>', 'Weight'],
               [(f'{c_["ri_over_t"]:g}', f'{c_["ar_over_t"]:g}', f'{c_["a_over_t"]:g}', f'{c_["mp_1c"]:g}', f'{c_["mp_2c"]:g}', f'{c_["weight"]:.4f}') for c_ in lookup['corners']]))
    k_rows = [(f'R<sub>i</sub>/t = {fr(ri/t)}' + (f' (table entry {lookup["ri_over_t_used"]:g}, 9B.9.1.2(c)(3))' if lookup['ri_over_t_used'] != ri/t else '')
               + f' · A<sub>r</sub>/t² = {fi(o["ring_area"])}/{fi(t)}<sup>2</sup> = {fr(sol["ar_over_t2"])} (EDR-C63) · a/t = {fr(a/t)}', ''),
              (f'M<sub>p</sub><sup>{"2c" if both else "1c"}</sup> (Table 9B.21, trilinear) =', fr(mp)),
              ('K<sub>I</sub> = pM<sub>p</sub>(πa)<sup>1/2</sup> (fillet-weld effect included)', sol['k_equation']),
              (f'K<sub>I</sub><sup>P</sup> = {fi(p)}·{fr(mp)}·(π·{fi(a_k)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    w.add(eqs(f'Stress Intensity Factor for Primary Stress, {method} (Eq. {sol["k_equation"]})', k_rows,
              sub=f'{method} Ring-Stiffened Cylinder, Internal Ring, Internal Pressure'))
    w.add(step(9))
    surface = 'outside' if o.get('configuration') == 'external_vacuum' else 'inside'
    if not any(any(sol.get(k + '_profile') or [sol.get(k) or 0.0]) for k in ('residual', 'secondary')):
        w.add(ksr_zero_block(u))
    for key, label, rk in (('residual', 'Residual Stress', 'k_residual'), ('secondary', 'Secondary Stress', 'k_secondary')):
        prof = list(sol.get(key + '_profile') or [sol.get(key) or 0.0, 0.0, 0.0, 0.0, 0.0])
        if not any(prof):
            continue
        g = table_9b_11(surface, t/ri, a/t)[0]
        w.check(g[0], recorded['g0_residual'])
        val = w.check(sum(g[i]*prof[i]*(a/t)**i for i in range(5))*math.sqrt(math.pi*a_k), recorded[rk])
        sym = key[0]
        if any(prof[1:]):
            rws = [(f'σ<sup>{sym}</sup>(x) = Σ σ<sub>i</sub>(x/t)<sup>i</sup>, x from the cracked surface: σ<sub>0</sub>…σ<sub>4</sub> =', ', '.join(fp(v) for v in prof) + f' {st}'),
                   (f'G<sub>0</sub>…G<sub>4</sub> of the 360° circumferential crack (Table 9B.11, {surface}; EDR-C64/C88) =', ', '.join(fr(v) for v in g)),
                   (f'K<sub>I</sub><sup>{sym.upper()}</sup> = Σ G<sub>i</sub>σ<sub>i</sub>(a/t)<sup>i</sup>(πa)<sup>1/2</sup> = ({" + ".join(f"{fr(g[i])}·{fp(prof[i])}·{fr(a/t)}<sup>{i}</sup>" if i else f"{fr(g[i])}·{fp(prof[i])}" for i in range(5))})·(π·{fi(a_k)})<sup>1/2</sup> =', f'{fk(val)} {K}')]
        else:
            rws = [(f'Uniform σ<sub>{sym}</sub> through G<sub>0</sub> of the 360° circumferential crack (Table 9B.11, {surface}; EDR-C64) =', f'{fs(prof[0])} {st}'),
                   (f'K<sub>I</sub><sup>{sym.upper()}</sup> = {fr(g[0])}·{fp(prof[0])}·(π·{fi(a_k)})<sup>1/2</sup> =', f'{fk(val)} {K}')]
        w.add(eqs(f'Stress Intensity Factor for {label}', rws))
    w.check(recorded['kp'], result['points'][0]['kp']*u['k_scale'])
    w.add(note('Reported point: the 360° crack front at the fillet-weld toe' + ('s' if both else '') + ', as the base.'))
    return {'base': ('a', a)}, lr, sy


def derive_bar(request, result, u, w):
    """KBSCL/RBSCL, KBSCS/RBSCS, KBSCC/RBSCC and KBSC/RBSC (9B.11, 9C.11): reference stress, then K at the deepest point."""
    from .ffs.bar import factors
    i, o = request['inputs'], request['bar']
    sol = result['bar_solution']
    rec = sol['reference_stress']
    a, sy = i['depth'], i['yield_strength']
    r = w.check(i['thickness']/2, sol['radius'])
    st, K, L = u['stress'], u['k'], u['length']
    shape = o['shape']
    rn = 'R<sub>th</sub>' if shape == 'bolt' else 'R<sub>o</sub>'
    method, rmethod = sol['method'], sol['reference_method']
    fp = lambda v: f'({fs(v)})' if v < 0 else fs(v)
    rows = [(f'{rn} = D/2 (assessment thickness, EDR-C61) = {fi(i["thickness"])}/2 =', f'{fv(round(r, 6))} {L}')]
    if o['loading'] == 'force_moment':
        F, M = ('N', 'N·mm') if u['si'] else ('lbf', 'lbf·in')
        sm, sb = o['axial_force']/(math.pi*r**2), 4*o['bending_moment']/(math.pi*r**3)
        rows += [(f'P<sub>m</sub> = σ<sub>m</sub> = F/(π{rn}<sup>2</sup>) = {fv(o["axial_force"])} {F}/(π·{fi(r)}<sup>2</sup>) =', f'{fs(sm)} {st}'),
                 (f'P<sub>bg</sub> = σ<sub>b</sub> = 4M/(π{rn}<sup>3</sup>) = 4·{fv(o["bending_moment"])} {M}/(π·{fi(r)}<sup>3</sup>) =', f'{fs(sb)} {st}')]
    else:
        sm, sb = o['membrane_stress'], o['bending_stress']
        rows += [('P<sub>m</sub> = σ<sub>m</sub>, P<sub>bg</sub> = σ<sub>b</sub> (entered)', f'{fs(sm)}, {fs(sb)} {st}')]
    w.check(sm, rec['pm']); w.check(sb, rec['pbg'])
    if shape == '360':
        nr = sm*r**2/(r - a)**2
        mr = sb*3*math.pi/16*r**4/(r*(r - a)**3)
        ref = mr/2 + math.sqrt(nr**2 + mr**2/4)
        w.check(nr, rec['nr']); w.check(mr, rec['mr'])
        rows += [('N<sub>r</sub> = P<sub>m</sub>R<sub>o</sub><sup>2</sup>/(R<sub>o</sub> − a)<sup>2</sup>', '9C.117'),
                 (f'N<sub>r</sub> = {fp(sm)}·{fi(r)}<sup>2</sup>/({fi(r)} − {fi(a)})<sup>2</sup> =', f'{fs(nr)} {st}'),
                 ('M<sub>r</sub> = P<sub>bg</sub>(3π/16)[R<sub>o</sub><sup>4</sup>/(R<sub>o</sub>(R<sub>o</sub> − a)<sup>3</sup>)]', '9C.118'),
                 (f'M<sub>r</sub> = {fp(sb)}·(3π/16)·[{fi(r)}<sup>4</sup>/({fi(r)}·({fi(r)} − {fi(a)})<sup>3</sup>)] =', f'{fs(mr)} {st}'),
                 ('σ<sub>ref</sub> = M<sub>r</sub>/2 + (N<sub>r</sub><sup>2</sup> + M<sub>r</sub><sup>2</sup>/4)<sup>0.5</sup>', '9C.116'),
                 (f'σ<sub>ref</sub> = {fs(mr)}/2 + ({fs(nr)}<sup>2</sup> + {fs(mr)}<sup>2</sup>/4)<sup>0.5</sup> =', f'{fs(ref)} {st}')]
    else:
        beta = math.asin((r - a)/r)
        x = a/(2*r)
        omega = 1.0002 - 3.9927*x**1.5 + 5.8491*x**2.5 - 2.8550*x**3
        den = math.pi/2 + math.sin(2*beta)/2 + beta
        ref = math.pi*sm/den + 3*math.pi*sb/(16*omega)
        w.check(beta, rec['beta']); w.check(omega, rec['omega'])
        rows += [(f'β = arcsin[({rn} − a)/{rn}]', '9C.122'), (f'β = arcsin[({fi(r)} − {fi(a)})/{fi(r)}] =', f'{beta:.5f} rad'),
                 (f'ω = 1.0002 − 3.9927(a/2{rn})<sup>1.5</sup> + 5.8491(a/2{rn})<sup>2.5</sup> − 2.8550(a/2{rn})<sup>3</sup>', '9C.123'),
                 (f'ω (a/2{rn} = {fr(x)}) =', fr(omega)),
                 ('σ<sub>ref</sub> = πP<sub>m</sub>/(π/2 + sin(2β)/2 + β) + 3πP<sub>bg</sub>/(16ω)', '9C.121'),
                 (f'σ<sub>ref</sub> = π·{fp(sm)}/(π/2 + sin(2·{beta:.5f})/2 + {beta:.5f}) + 3π·{fp(sb)}/(16·{fr(omega)}) =', f'{fs(ref)} {st}')]
    w.check(ref, rec['sigma_ref'])
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    sub = {'360': 'Round Bar, Surface Crack – 360°', 'straight': 'Round Bar, Surface Crack, Straight Front',
           'semi_circular': 'Round Bar, Surface Crack, Semi-Circular (equivalent straight front for σ<sub>ref</sub>)', 'bolt': 'Bolt, Surface Crack at the Thread Root (R<sub>th</sub>)'}[shape]
    w.add(step(6), eqs('Reference Stress Solution, 9C.11', rows, sub=f'{rmethod} {sub}'), step(7), lr_block(ref, sy, lr, st), step(8))
    f = factors(shape, a, r)
    recorded = sol['points'][0]
    w.check(f['mm'], recorded['factors']['mm']); w.check(f['mb'], recorded['factors']['mb'])
    z = f['zeta']
    if shape == '360':
        k_rows = [(f'ζ = 1 − a/R<sub>o</sub> = 1 − {fi(a)}/{fi(r)} =', fr(z)),
                  ('M<sub>m</sub> = (0.50/ζ<sup>1.5</sup>)(1 + 0.5ζ + 0.375ζ<sup>2</sup> − 0.363ζ<sup>3</sup> + 0.731ζ<sup>4</sup>)', '9B.229'), ('M<sub>m</sub> =', fr(f['mm'])),
                  ('M<sub>b</sub> = (0.375/ζ<sup>2.5</sup>)(1 + 0.5ζ + 0.375ζ<sup>2</sup> + 0.313ζ<sup>3</sup> + 0.273ζ<sup>4</sup> + 0.537ζ<sup>5</sup>)', '9B.230'), ('M<sub>b</sub> =', fr(f['mb']))]
    elif shape == 'straight':
        k_rows = [(f'ζ = a/2R<sub>o</sub> = {fi(a)}/(2·{fi(r)}) =', fr(z)),
                  ('M<sub>m</sub> = 0.926 − 1.771ζ + 26.421ζ<sup>2</sup> − 78.481ζ<sup>3</sup> + 87.911ζ<sup>4</sup>', '9B.235'), ('M<sub>m</sub> =', fr(f['mm'])),
                  ('M<sub>b</sub> = 1.04 − 3.64ζ + 16.86ζ<sup>2</sup> − 32.59ζ<sup>3</sup> + 28.41ζ<sup>4</sup>', '9B.236'), ('M<sub>b</sub> =', fr(f['mb']))]
    elif shape == 'semi_circular':
        k_rows = [(f'ζ = a/2R<sub>o</sub> = {fi(a)}/(2·{fi(r)}) =', fr(z)), (f'ψ = πa/4R<sub>o</sub> = π·{fi(a)}/(4·{fi(r)}) =', fr(f['psi'])),
                  ('g = (1.84/π)(tan ψ/ψ)<sup>0.5</sup>/cos ψ', '9B.243'), ('g =', fr(f['g'])),
                  ('M<sub>m</sub> = g[0.752 + 2.02ζ + 0.37(1 − sin ψ)<sup>3</sup>]', '9B.241'), ('M<sub>m</sub> =', fr(f['mm'])),
                  ('M<sub>b</sub> = g[0.923 + 0.199(1 − sin ψ)<sup>4</sup>]', '9B.242'), ('M<sub>b</sub> =', fr(f['mb']))]
    else:
        k_rows = [(f'ζ = a/2R<sub>th</sub> = {fi(a)}/(2·{fi(r)}) =', fr(z)),
                  ('M<sub>m</sub> = 2.043e<sup>−31.332ζ</sup> + 0.6507 + 0.5367ζ + 3.0469ζ<sup>2</sup> − 19.504ζ<sup>3</sup> + 45.647ζ<sup>4</sup>', '9B.247'), ('M<sub>m</sub> =', fr(f['mm'])),
                  ('M<sub>b</sub> = 0.6301 + 0.03488ζ − 3.3365ζ<sup>2</sup> + 13.406ζ<sup>3</sup> − 6.0021ζ<sup>4</sup>', '9B.248'), ('M<sub>b</sub> =', fr(f['mb']))]
    a_k = a*u['k_length_scale']
    kp = w.check((f['mm']*sm + f['mb']*sb)*math.sqrt(math.pi*a_k), recorded['kp'])
    k_rows += [('K<sub>I</sub> = (M<sub>m</sub>σ<sub>m</sub> + M<sub>b</sub>σ<sub>b</sub>)(πa)<sup>1/2</sup>', sol['k_equation']),
               (f'K<sub>I</sub><sup>P</sup> = ({fr(f["mm"])}·{fp(sm)} + {fr(f["mb"])}·{fp(sb)})·(π·{fi(a_k)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    w.add(eqs(f'Stress Intensity Factor for Primary Stress, {method} (Eq. {sol["k_equation"]})', k_rows, sub=f'{method} {sub}'))
    w.add(step(9))
    if not any((sol.get(k) if not isinstance(sol.get(k), list) else any(sol.get(k))) for k in ('residual', 'secondary')):
        w.add(ksr_zero_block(u))
    for key, label, rk in (('residual', 'Residual Stress', 'k_residual'), ('secondary', 'Secondary Stress', 'k_secondary')):
        sr = sol.get(key) or 0.0
        if not sr:
            continue
        val = w.check(f['mm']*sr*math.sqrt(math.pi*a_k), recorded[rk])
        w.add(eqs(f'Stress Intensity Factor for {label}', [
            (f'Uniform σ<sub>{key[0]}</sub> through M<sub>m</sub> (EDR-C59) =', f'{fs(sr)} {st}'),
            (f'K<sub>I</sub><sup>{key[0].upper()}</sup> = {fr(f["mm"])}·{fp(sr)}·(π·{fi(a_k)})<sup>1/2</sup> =', f'{fk(val)} {K}')]))
    w.check(recorded['kp'], result['points'][0]['kp']*u['k_scale'])
    w.add(note('Reported point: ' + ('the most highly stressed point of the 360° crack front under bending' if shape == '360' else 'the deepest point') + ', as the base.'))
    return {'base': ('a', a)}, lr, sy


def derive_nozzle(request, result, u, w):
    """KNCC1/RNCC1 and KNCC2/RNCC2 (9B.8, 9C.8): reference stress, then K at the recorded points."""
    from .ffs.nozzle import kncc1_factors, kncc2_terms, B_CONSTANT, B_EQUATION
    i, o = request['inputs'], request['nozzle']
    sol = result['nozzle_solution']
    rec = sol['reference_stress']
    t, a, sy = i['thickness'], i['depth'], i['yield_strength']
    tn, dn = o['nozzle_thickness'], o['nozzle_diameter']
    st, K, L = u['stress'], u['k'], u['length']
    pc = o.get('crack_face_pressure', 0.0)
    method, rmethod = sol['method'], sol['reference_method']
    membrane = o['loading'] == 'membrane'
    fp = lambda v: f'({fs(v)})' if v < 0 else fs(v)
    rn = w.check((dn - tn)/2, rec['rn'])
    q = w.check(max(2*rn, rn + tn + t), rec['q'])
    area = 2.5*tn**2 + (q - rn)*t
    net = area - 0.25*math.pi*a**2
    rows = [('r<sub>n</sub> = (d<sub>n</sub> − t<sub>n</sub>)/2 (d<sub>n</sub> between the wall mid-planes, EDR-C53)', '9C.113'),
            (f'r<sub>n</sub> = ({fi(dn)} − {fi(tn)})/2 =', f'{fv(round(rn, 6))} {L}'),
            ('q = max[2r<sub>n</sub>, (r<sub>n</sub> + t<sub>n</sub> + t)]', '9C.112'),
            (f'q = max[{fi(2*rn)}, {fi(rn + tn + t)}] =', f'{fv(round(q, 6))} {L}')]
    if o.get('reference_membrane_stress') is not None:
        pm = o['reference_membrane_stress']
        rows.append(('P<sub>m</sub> entered (primary membrane stress at the nozzle)', f'{fs(pm)} {st}'))
    elif membrane:
        pm = o['nominal_stress']
        rows.append(('P<sub>m</sub> = σ<sub>nom</sub> (stress concentration neglected, 9C.8.1.2(b))', f'{fs(pm)} {st}'))
    else:
        s = o['stress']
        pm = sum(v*t**k/(k + 1) for k, v in enumerate(s))
        rows += [('P<sub>m</sub> = σ<sub>0</sub> + σ<sub>1</sub>t/2 + σ<sub>2</sub>t<sup>2</sup>/3 + σ<sub>3</sub>t<sup>3</sup>/4 (Eq. 9C.4 with P<sub>i</sub> = σ<sub>i</sub>t<sup>i</sup>, EDR-C55)', '9C.4'),
                 (f'P<sub>m</sub> = {fs(s[0])} + {fp(s[1])}·{fi(t)}/2 + {fp(s[2])}·{fi(t)}<sup>2</sup>/3 + {fp(s[3])}·{fi(t)}<sup>3</sup>/4 =', f'{fs(pm)} {st}')]
    w.check(pm, rec['pm'])
    ref = pm*area/net
    rows += [('σ<sub>ref</sub> = P<sub>m</sub>[2.5t<sub>n</sub><sup>2</sup> + (q − r<sub>n</sub>)t] / [2.5t<sub>n</sub><sup>2</sup> + (q − r<sub>n</sub>)t − 0.25πa<sup>2</sup>]', '9C.111'),
             (f'σ<sub>ref</sub> = {fs(pm)}·[2.5·{fi(tn)}<sup>2</sup> + ({fi(q)} − {fi(rn)})·{fi(t)}] / [2.5·{fi(tn)}<sup>2</sup> + ({fi(q)} − {fi(rn)})·{fi(t)} − 0.25π·{fi(a)}<sup>2</sup>] =', f'{fs(ref)} {st}')]
    w.check(ref, rec['sigma_ref'])
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs('Reference Stress Solution, 9C.8 (Eqs. 9C.111–9C.113)', rows, sub=f'{rmethod} Nozzle Corner Crack, Quarter-Circular Shape'), step(7), lr_block(ref, sy, lr, st), step(8))
    recorded = {pt['position']: pt for pt in sol['points']}
    a_k = a*u['k_length_scale']
    k_rows = []
    if membrane:
        ktn, snom = o['scf'], o['nominal_stress']
        b = B_CONSTANT[o['shell']] - 2*math.sqrt(tn/dn)
        k_rows += [(f'B = {B_CONSTANT[o["shell"]]:g} − 2(t<sub>n</sub>/d<sub>n</sub>)<sup>0.5</sup> (nozzle in a {o["shell"]})', B_EQUATION[o['shell']]),
                   (f'B = {B_CONSTANT[o["shell"]]:g} − 2({fi(tn)}/{fi(dn)})<sup>0.5</sup> =', fr(b)),
                   ('M<sub>b</sub> = 1 + 0.15[a/(t<sup>2</sup> + t<sub>n</sub><sup>2</sup>)<sup>0.5</sup>]<sup>2</sup>', '9B.218')]
        mb = 1 + 0.15*(a/math.sqrt(t*t + tn*tn))**2
        k_rows.append((f'M<sub>b</sub> = 1 + 0.15[{fi(a)}/({fi(t)}<sup>2</sup> + {fi(tn)}<sup>2</sup>)<sup>0.5</sup>]<sup>2</sup> =', fr(mb)))
        for name, phi, label in (('bisector', math.pi/4, 'Bisector, φ = π/4'), ('surface', 0.0, 'Wall Surfaces, φ = 0 and π/2')):
            f = kncc1_factors(a, t, tn, dn, ktn, o['shell'], phi)
            w.check(f['mf'], recorded[name]['factors']['mf']); w.check(f['kta'], recorded[name]['factors']['kta']); w.check(f['b'], b); w.check(f['mb'], mb)
            kp = w.check(f['mf']*mb*(f['kta']*snom + pc)*2*math.sqrt(math.pi*a_k)/math.pi, recorded[name]['kp'])
            sc = f['sin_plus_cos']
            k_rows += [('__sub__', label),
                       ('M<sub>f</sub> = 1.43 − 0.24(sin φ + cos φ)', '9B.217'), (f'M<sub>f</sub> = 1.43 − 0.24·{fr(sc)} =', fr(f['mf'])),
                       ('k<sub>ta</sub> = 1 + (k<sub>tn</sub> − 1)[1 + πa(sin φ + cos φ)/(2(d<sub>n</sub> − t<sub>n</sub>))]<sup>−B</sup>', '9B.219'),
                       (f'k<sub>ta</sub> = 1 + ({fi(ktn)} − 1)[1 + π·{fi(a)}·{fr(sc)}/(2·({fi(dn)} − {fi(tn)}))]<sup>−{fr(b)}</sup> =', fr(f['kta'])),
                       ('K<sub>I</sub> = M<sub>f</sub>M<sub>b</sub>(k<sub>ta</sub>σ<sub>nom</sub> + p<sub>c</sub>)·2(πa)<sup>1/2</sup>/π', '9B.216'),
                       (f'K<sub>I</sub><sup>P</sup> = {fr(f["mf"])}·{fr(mb)}·({fr(f["kta"])}·{fp(snom)} + {fi(pc)})·2(π·{fi(a_k)})<sup>1/2</sup>/π =', f'{fk(kp)} {K}')]
        w.add(eqs('Stress Intensity Factor for Primary Stress, KNCC1 (Eq. 9B.216)', k_rows, sub=f'{method} Nozzle Corner Crack, Membrane Stress at the Corner'))
        w.add(step(9))
        if not any((sol.get(k) if not isinstance(sol.get(k), list) else any(sol.get(k))) for k in ('residual', 'secondary')):
            w.add(ksr_zero_block(u))
        if sol.get('residual_mapping'):
            mp = sol['residual_mapping']
            w.add(note(f'Residual stress: the Annex 9D.10 through-thickness distribution is mapped onto the corner-crack bisector with the depth into the '
                       f'{text(mp["member"].replace("_", " "))} (t = {fv(mp["member_thickness"])} {L}) taken as x = s/√2 at bisector distance s (EDR-C89); '
                       f'{text(mp["note"])}'))
        for key, label, rk in (('residual', 'Residual Stress', 'k_residual'), ('secondary', 'Secondary Stress', 'k_secondary')):
            sr = sol.get(key) or 0.0
            if not sr:
                continue
            rws = [(f'σ<sub>{key[0]}</sub> at the corner (uniform; k<sub>ta</sub> not applied, EDR-C54) =', f'{fs(sr)} {st}')]
            for name, phi in (('bisector', math.pi/4), ('surface', 0.0)):
                f = recorded[name]['factors']
                val = w.check(f['mf']*f['mb']*sr*2*math.sqrt(math.pi*a_k)/math.pi, recorded[name][rk])
                rws.append((f'K<sub>I</sub><sup>{key[0].upper()}</sup> ({"bisector" if name == "bisector" else "surfaces"}) = {fr(f["mf"])}·{fr(f["mb"])}·{fp(sr)}·2(π·{fi(a_k)})<sup>1/2</sup>/π =', f'{fk(val)} {K}'))
            w.add(eqs(f'Stress Intensity Factor for {label}', rws))
        positions = {'base': 'bisector', 'edge': 'surface'}
    else:
        s = o['stress']
        terms = kncc2_terms(s, a, pc)
        for got, want in zip(terms, recorded['bisector']['factors']['terms']):
            w.check(got, want)
        kp = w.check(sum(terms)*math.sqrt(math.pi*a_k), recorded['bisector']['kp'])
        k_rows += [('σ(x) = σ<sub>0</sub> + σ<sub>1</sub>x + σ<sub>2</sub>x<sup>2</sup> + σ<sub>3</sub>x<sup>3</sup>, x along the bisector from the corner', '9B.225'),
                   ('K<sub>I</sub> = [0.706(σ<sub>0</sub> + p<sub>c</sub>) + 0.537(2a/π)σ<sub>1</sub> + 0.448(a<sup>2</sup>/2)σ<sub>2</sub> + 0.393(4a<sup>3</sup>/3π)σ<sub>3</sub>](πa)<sup>1/2</sup>', '9B.224'),
                   (f'Terms = 0.706·({fs(s[0])} + {fi(pc)}), 0.537·(2·{fi(a)}/π)·{fp(s[1])}, 0.448·({fi(a)}<sup>2</sup>/2)·{fp(s[2])}, 0.393·(4·{fi(a)}<sup>3</sup>/3π)·{fp(s[3])} =',
                    ', '.join(fs(v) for v in terms) + f' {st}'),
                   (f'K<sub>I</sub><sup>P</sup> = ({" + ".join(fp(v) for v in terms)})·(π·{fi(a_k)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
        w.add(eqs('Stress Intensity Factor for Primary Stress, KNCC2 (Eq. 9B.224)', k_rows, sub=f'{method} Nozzle Corner Crack, Cubic Stress at the Corner (φ = π/4)'))
        w.add(step(9))
        if not any((sol.get(k) if not isinstance(sol.get(k), list) else any(sol.get(k))) for k in ('residual', 'secondary')):
            w.add(ksr_zero_block(u))
        if sol.get('residual_mapping'):
            mp = sol['residual_mapping']
            w.add(note(f'Residual stress: the Annex 9D.10 through-thickness distribution is mapped onto the corner-crack bisector with the depth into the '
                       f'{text(mp["member"].replace("_", " "))} (t = {fv(mp["member_thickness"])} {L}) taken as x = s/√2 at bisector distance s (EDR-C89); '
                       f'{text(mp["note"])}'))
        for key, label, rk in (('residual', 'Residual Stress', 'k_residual'), ('secondary', 'Secondary Stress', 'k_secondary')):
            prof = sol.get(key) or [0.0]*4
            if not any(prof):
                continue
            tr = kncc2_terms(prof, a)
            val = w.check(sum(tr)*math.sqrt(math.pi*a_k), recorded['bisector'][rk])
            w.add(eqs(f'Stress Intensity Factor for {label}', [
                (f'σ<sub>i</sub> = P<sub>i</sub>/t<sup>i</sup> along the bisector (EDR-C57) =', ', '.join(fs(v) for v in prof) + f' ({st}/{L}<sup>i</sup>)'),
                (f'K<sub>I</sub><sup>{key[0].upper()}</sup> = ({" + ".join(fp(v) for v in tr)})·(π·{fi(a_k)})<sup>1/2</sup> =', f'{fk(val)} {K}')]))
        positions = {'base': 'bisector'}
    for p in result['points']:
        w.check(recorded[positions[p['position']]]['kp'], p['kp']*u['k_scale'])
    w.add(note('Reported points: ' + ('the bisector as the base and the wall surfaces as the edge.' if membrane else 'the bisector (φ = π/4) as the base.')
               + ' The corner stress comes from the user\'s stress analysis of the uncracked nozzle (9B.8.3).'))
    return ({'base': ('a', a), 'edge': ('a', a)} if membrane else {'base': ('a', a)}), lr, sy


def derive_embedded(request, result, u, w):
    """KPECL, KPECE1, KPECE2 and the cylinder/sphere identifiers that use them (Eq. 9C.35)."""
    from .ffs.embedded import crack_centre_terms, reverse, kpece1_factors
    i, o = request['inputs'], request['embedded']
    sol = result['embedded_solution']
    rec = sol['reference_stress']
    t, a, sy = i['thickness'], i['depth'], i['yield_strength']
    d1 = o['d1']
    st, K = u['stress'], u['k']
    ell = o['shape'] == 'elliptical'
    pc = o.get('crack_face_pressure', 0.0)
    method, rmethod = sol['method'], sol['reference_method']
    fp = lambda v: f'({fs(v)})' if v < 0 else fs(v)   # a stress inside an expression
    if o['loading'] == 'membrane_bending':
        sm, sb = o.get('membrane_stress', 0.0), o.get('bending_stress', 0.0)
        primary = [sm - sb, 2*sb, 0.0, 0.0, 0.0]
    else:
        primary = list(o['stress'])
    pm, pb0 = poly_pm_pb(primary)
    near = min(d1, t - d1)
    pb = pb0 if d1 <= t/2 else -pb0
    w.check(pm, rec['pm']); w.check(pb, rec['pb'])
    d = w.check(near - a, rec['d'])
    if not ell:
        alpha, eq_a, a_row = 2*a/t, '9C.37', (f'α = 2a/t = 2·{fi(a)}/{fi(t)} =', None)
    else:
        c = i['half_length']
        W = o.get('half_width')
        if W is None or W >= c + t:
            alpha, eq_a, a_row = (2*a/t)/(1 + t/c), '9C.39', (f'α = (2a/t)/(1 + t/c) = (2·{fi(a)}/{fi(t)})/(1 + {fi(t)}/{fi(c)}) =', None)
        else:
            alpha, eq_a, a_row = (2*a/t)*(c/W), '9C.40', (f'α = (2a/t)(c/W) = (2·{fi(a)}/{fi(t)})({fi(c)}/{fi(W)}) =', None)
    w.check(alpha, rec['alpha'])
    x = pb + 3*pm*alpha
    den = (1 - alpha)**2 + 4*d*alpha/t
    ref = (x + math.sqrt(x**2 + 9*pm**2*den))/(3*den)
    rows = [*([('P<sub>m</sub> = σ<sub>m</sub>; P<sub>b</sub> = σ<sub>b</sub> at x = t (Figure 9B.6), equivalent to σ<sub>0</sub> = σ<sub>m</sub> − σ<sub>b</sub>, σ<sub>1</sub> = 2σ<sub>b</sub>', '9C.2.2.3')]
              if o['loading'] == 'membrane_bending' else poly_rows(primary, pm, pb0, st)),
            (f'Bending stress in tension at the nearer surface ({"x = 0" if d1 <= t/2 else "x = t"}): P<sub>b</sub> =', f'{fs(pb)} {st}'),
            ('d = min(d<sub>1</sub>, t − d<sub>1</sub>) − a (ligament to the nearer surface, EDR-C50)', '9C.36/9C.38'),
            (f'd = {fi(near)} − {fi(a)} =', f'{fv(round(d, 6))} {u["length"]}'),
            (f'α ({"infinite length" if not ell else "elliptical"})', eq_a), (a_row[0], fr(alpha)),
            ('σ<sub>ref</sub> = {P<sub>b</sub> + 3P<sub>m</sub>α + [(P<sub>b</sub> + 3P<sub>m</sub>α)<sup>2</sup> + 9P<sub>m</sub><sup>2</sup>((1 − α)<sup>2</sup> + 4dα/t)]<sup>0.5</sup>} / {3[(1 − α)<sup>2</sup> + 4dα/t]}', '9C.35'),
            (f'σ<sub>ref</sub> = {{{fs(pb)} + 3·{fs(pm)}·{fr(alpha)} + [({fs(x)})<sup>2</sup> + 9·{fs(pm)}<sup>2</sup>·{den:.5f}]<sup>0.5</sup>}} / (3·{den:.5f}) =', f'{fs(ref)} {st}')]
    w.check(ref, rec['sigma_ref'])
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs('Reference Stress Solution, 9C.3.7–9C.3.9 (Eq. 9C.35)', rows, sub=f'{rmethod} Embedded Crack, ' + ('Infinite Length' if not ell else 'Elliptical Shape')), step(7), lr_block(ref, sy, lr, st), step(8))
    recorded = {pt['position']: pt for pt in sol['points']}
    a_k = a*u['k_length_scale']
    q = sol['q']
    fw = sol['fw'] if ell else 1.0
    root = math.sqrt(math.pi*a_k/(q or 1.0))*fw
    root_expr = f'(π·{fi(a_k)}' + (f'·{fr(fw)}<sup>2</sup>/{fr(q)}' if ell else '') + ')'
    names = ('A', 'B', 'C') if ell else ('A', 'B')
    lookup = (result['coefficient_provenance'].get('table_lookup') or {})
    tbl = lookup.get('table_9b_4') or lookup.get('table_9b_5')
    reversed_field = sol['reversed_field']
    d1_eff = (t - d1)/t if reversed_field else d1/t
    if ell:
        w.check(1 + 1.464*(a/i['half_length'])**1.65, q)
        w.add(eqs('Shape and Finite-Width Factors', [('Q = 1 + 1.464(a/c)<sup>1.65</sup>', '9B.15'), ('Q =', fr(q)),
                                                     ('f<sub>w</sub> (Eq. 9B.19 for a plate; 1 for a cylinder or sphere)', '9B.19'), ('f<sub>w</sub> =', fr(fw))]))
    if tbl:
        if tbl['table'] == '9B.4':
            w.add(grid('Table 9B.4 Interpolation Corners', ['d<sub>1</sub>/t', 'a/d<sub>1</sub>', 'Weight'], [(f'{c_["d1_over_t"]:g}', f'{c_["a_over_d1"]:g}', f'{c_["weight"]:.4f}') for c_ in tbl['corners']]))
        else:
            w.add(grid('Table 9B.5 Interpolation Corners (A0–A6 for G0–G4, β = 2φ/π)', ['a/c', 'd<sub>1</sub>/t', 'a/d<sub>1</sub>', 'PDF', 'Weight'],
                       [(*(f'{v:g}' for v in c_['ratios']), str(c_['pdf_page']), f'{c_["weight"]:.4f}') for c_ in tbl['corners']]))
    prim = reverse(primary) if reversed_field else primary
    tp = crack_centre_terms(prim, d1_eff, a/t)
    tp[0] += pc
    k_rows = []
    if reversed_field:
        k_rows.append(('__note__', f'd<sub>1</sub>/t = {fr(d1/t)} &gt; 0.5: G at d<sub>1</sub>/t = {fr(d1_eff)} with the stress field reversed (9B.3.7.2(d)(2)); points A and B keep their physical sides.'))
    phys = {'A': 'B', 'B': 'A', 'C': 'C'} if reversed_field else {'A': 'A', 'B': 'B', 'C': 'C'}
    if o['loading'] == 'polynomial' or not ell:
        k_rows += [('Stress terms about the crack centre (Eqs. 9B.71/9B.90): T<sub>0</sub> = σ(d<sub>1</sub>) + p<sub>c</sub>, T<sub>1</sub> = tσ′(d<sub>1</sub>)(a/t), …', ''),
                   ('T<sub>0</sub> … T<sub>4</sub> =', ', '.join(fs(v) for v in tp) + f' {st}')]
        for n in names:
            g = [recorded[n]['g'][f'G{k}'] for k in range(5)]
            frame = phys[n]
            gt = [recorded[n]['g'][f'G{k}'] for k in range(5)]
            kp = w.check(sum(gi*tt for gi, tt in zip(gt, tp))*root, recorded[n]['kp'])
            k_rows += [('__sub__', EMB_POINT[n]), (f'G<sub>0</sub> … G<sub>4</sub>' + (f' (reversed-frame point {frame})' if reversed_field and n != 'C' else ''), ', '.join(f'{v:.5f}' for v in g)),
                       (f'K<sub>I</sub><sup>P-{n}</sup> = Σ G<sub>i</sub>T<sub>i</sub>·(πa' + ('·f<sub>w</sub><sup>2</sup>/Q' if ell else '') + f')<sup>1/2</sup> = ({" + ".join(f"{fg(gi)}·{fp(tt)}" for gi, tt in zip(gt, tp))})·{root_expr}<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    else:
        c = i['half_length']
        sme = (sm + pc) + sb*(1 - 2*(t - d1)/t)
        sbe = sb*(2*a/t)
        k_rows += [('σ<sub>me</sub> = (σ<sub>m</sub> + p<sub>c</sub>) + σ<sub>b</sub>(1 − 2d<sub>2</sub>/t)', '9B.73'), (f'σ<sub>me</sub> = ({fs(sm)} + {fi(pc)}) + {fp(sb)}(1 − 2·{fi(t - d1)}/{fi(t)}) =', f'{fs(sme)} {st}'),
                   ('σ<sub>be</sub> = σ<sub>b</sub>(2a/t)', '9B.74'), (f'σ<sub>be</sub> = {fp(sb)}·(2·{fi(a)}/{fi(t)}) =', f'{fs(sbe)} {st}')]
        for n, phi in (('A', -math.pi/2), ('B', math.pi/2), ('C', 0.0)):
            f = kpece1_factors(a, c, t, d1, phi, fw)
            w.check(f['mm'], recorded[n]['g']['Mm']); w.check(f['mb'], recorded[n]['g']['Mb'])
            kp = w.check((f['mm']*sme + f['mb']*sbe)*math.sqrt(math.pi*a_k/q), recorded[n]['kp'])
            k_rows += [('__sub__', EMB_POINT[n]),
                       (f'H<sub>90</sub>, H<sub>0</sub>, H<sub>270</sub> (Eqs. 9B.77–9B.82); H<sub>φ</sub> (9B.76); f<sub>φ</sub> (9B.24)', f'{f["h90"]:.4f}, {f["h0"]:.4f}, {f["h270"]:.4f}; {f["h_phi"]:.4f}; {f["f_phi"]:.4f}'),
                       ('M<sub>m</sub> = H<sub>φ</sub>f<sub>φ</sub>f<sub>w</sub>', '9B.75'), ('M<sub>m</sub> =', fr(f['mm'])),
                       (f'f<sub>90</sub>, f<sub>270</sub>, f<sub>β</sub> (Eqs. 9B.87–9B.89)', f'{f["f90"]:.4f}, {f["f270"]:.4f}, {f["f_beta"]:.4f}'),
                       ('M<sub>b</sub> = [0.5 + 0.2591α<sup>1.5</sup> − 0.09189α<sup>2.5</sup>]f<sub>φ</sub>f<sub>w</sub>f<sub>β</sub> sin φ (sign per EDR-A19)', '9B.86'), ('M<sub>b</sub> =', fg(f['mb'])),
                       (f'K<sub>I</sub><sup>P-{n}</sup> = (M<sub>m</sub>σ<sub>me</sub> + M<sub>b</sub>σ<sub>be</sub>)(πa/Q)<sup>1/2</sup> = ({fr(f["mm"])}·{fp(sme)} + {fg(f["mb"])}·{fp(sbe)})·(π·{fi(a_k)}/{fr(q)})<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    w.add(eqs(f'Stress Intensity Factor for Primary Stress, {sol["plate_solution"]} (Eq. {sol["k_equation"]})', k_rows,
              sub=f'{method} Embedded Crack' + (f' — {sol["component"]}, plate solution with f<sub>w</sub> = 1' if sol['component'] != 'plate' else '')))
    w.add(step(9))
    for key, label, rk in (('residual', 'Residual Stress', 'k_residual'), ('secondary', 'Secondary Stress', 'k_secondary')):
        coefficients = result['stress_profiles'][key]['coefficients']
        if not any(coefficients):
            continue
        prof = reverse(coefficients) if reversed_field else coefficients
        tr = crack_centre_terms(prof, d1_eff, a/t)
        rws = [('T<sub>0</sub> … T<sub>4</sub> =', ', '.join(fs(v) for v in tr) + f' {st}')]
        for n in names:
            gt = [recorded[n]['g'][f'G{k}'] for k in range(5)]
            val = w.check(sum(gi*tt for gi, tt in zip(gt, tr))*root, recorded[n][rk])
            rws.append((f'K<sub>I</sub><sup>{key[0].upper()}-{n}</sup> = ({" + ".join(f"{fg(gi)}·{fp(tt)}" for gi, tt in zip(gt, tr))})·{root_expr}<sup>1/2</sup> =', f'{fk(val)} {K}'))
        w.add(eqs(f'Stress Intensity Factor for {label}', rws))
    base = sol['base_tip']
    engine = {p['crack_front_point']: p for p in result['points']}
    for n, p in engine.items():
        w.check(recorded[n]['kp'], p['kp']*u['k_scale'])
    w.add(note(f'Reported points: the governing tip {base} as the base' + ('; the crack end C as the edge.' if ell else '.') + ' All points are recorded.'))
    return ({'base': ('a', a), 'edge': ('c', i['half_length'])} if ell else {'base': ('a', a)}), lr, sy


PLATE_POINT = {'tip': 'Crack Tip', 'deepest': 'Deepest Point, φ = π/2', 'surface': 'Surface Point, φ = 0'}


def derive_arbitrary(request, result, u, w):
    """The 9B.14 arbitrary-stress solutions (0.99.9): G0/G1 from the family tables, M1–M3 (Eqs. 9B.267–9B.272), K by the closed-form
    integration of Eq. 9B.261 over the entered σ(x), Pm/Pb by Eqs. 9C.1/9C.2 and the paired reference stress, re-evaluated and checked."""
    from types import SimpleNamespace
    i, o = request['inputs'], request['arbitrary']
    sol = result['arbitrary_solution']
    rec = sol['reference_stress']
    fam = o['family']
    t, a, sy = i['thickness'], i['depth'], i['yield_strength']
    st, K = u['stress'], u['k']
    ss = u['trace_stress_scale']
    spec = SimpleNamespace(family=fam, surface=o.get('surface', 'inside'), inside_radius=None if fam.startswith('plate') else i['inside_radius'], thickness=t, depth=a,
                           half_length=i['half_length'] if fam.endswith('semi') else None, half_width=o.get('half_width'),
                           pressure=(i.get('pressure') or 0.0) if fam.startswith('cyl_circ') else 0.0, plate_coefficients=o.get('plate_coefficients', 'table_9b_12'),
                           restraint=o.get('restraint', 'pin_jointed'))
    pts = [(float(x), float(v)) for x, v in o['stress_points']]
    gpts, q, fw, lookups, c = wfm._family_g(spec, None)
    w.check(fw, sol['fw'])
    pm, pb = wfm.equivalent_membrane_bending(pts, t)
    w.check(pm, sol['pm']*ss); w.check(pb, sol['pb']*ss)
    ref_rec = wfm._reference(spec, pm, pb)
    ref = w.check(ref_rec['sigma_ref'], rec['sigma_ref']*ss)
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    rows = [('σ(x) entered as ' + str(len(pts)) + ' points (x/t, σ), piecewise linear, x from the cracked surface', ''),
            ('P<sub>m</sub> = (1/t)∫σdx; P<sub>b</sub> = (6/t<sup>2</sup>)∫σ(t/2 − x)dx (exact per segment)', '9C.1/9C.2'),
            ('P<sub>m</sub>, P<sub>b</sub> =', f'{fs(pm)}, {fs(pb)} {st}'),
            (f"Reference stress {ref_rec['branch']}", ', '.join(ref_rec['equations'])),
            ('σ<sub>ref</sub> =', f'{fs(ref)} {st}')]
    w.add(step(6), eqs(f"Reference Stress Solution, {sol['clauses'][1]}", rows, sub=f"{sol['reference_method']} with the Equivalent P<sub>m</sub>, P<sub>b</sub> of σ(x)"),
          step(7), lr_block(ref, sy, lr, st), step(8))
    closed = lookups.get('closed_form_9b_3_6')
    root = math.sqrt(math.pi*a/q)
    kf = 1/math.sqrt(1000) if u['si'] else 1.0
    recorded = {pt['position']: pt for pt in sol['points']}
    engine_points = {pt['crack_front_point']: pt for pt in result['points']}
    res_pts = profile_points(list(result['stress_profiles']['residual']['coefficients']))
    sec_pts = profile_points(list(result['stress_profiles']['secondary']['coefficients']))
    k_rows, r_rows = [], []
    for name, g01 in gpts.items():
        deepest = name == 'deepest'
        P = 'Base' if deepest else 'Edge'
        if closed is not None:
            m = {k: closed[name][k] for k in ('m1', 'm2', 'm3')}
            g0 = wfm.wf_integrate([(0.0, 1.0), (1.0, 1.0)], a, t, m, deepest)/root
            g1 = wfm.wf_integrate([(0.0, 0.0), (1.0, 1.0)], a, t, m, deepest)/root/(a/t)
        else:
            g0, g1 = g01
            m = wfm.wf_coefficients(g0, g1, q, deepest)
        w.check(g0, recorded[name]['g0']); w.check(g1, recorded[name]['g1'])
        for k in ('m1', 'm2', 'm3'):
            w.check(m[k], recorded[name]['wf'][k])
        kp = w.check(wfm.wf_integrate(pts, a, t, m, deepest)*fw*kf, engine_points[name]['kp']*u['k_scale'])
        k_rows += [('__sub__', PLATE_POINT[name] + f' (reported as {P.lower()})'),
                   (f"G<sub>0</sub> = {fr(g0)}, G<sub>1</sub> = {fr(g1)}; M<sub>1</sub>–M<sub>3</sub> = {fr(m['m1'])}, {fr(m['m2'])}, {fr(m['m3'])}",
                    '9B.267–9B.269' if deepest else '9B.270–9B.272'),
                   ('K<sub>I</sub><sup>P</sup> = f<sub>w</sub>∫<sub>0</sub><sup>a</sup>h(x,a)σ(x)dx, h = ' + ('[2/(2π(a − x))]<sup>1/2</sup>[1 + M<sub>1</sub>(1 − x/a)<sup>1/2</sup> + M<sub>2</sub>(1 − x/a) + M<sub>3</sub>(1 − x/a)<sup>3/2</sup>]' if deepest
                     else '(πx)<sup>−1/2</sup>[1 + N<sub>1</sub>(x/a)<sup>1/2</sup> + N<sub>2</sub>(x/a) + N<sub>3</sub>(x/a)<sup>3/2</sup>]'), '9B.261–9B.263'),
                   (f'K<sub>I</sub><sup>P-{P}</sup> (closed-form segment integrals, f<sub>w</sub> = {fr(fw)}) =', f'{fk(kp)} {K}')]
        for key, pts_k, rec_k in (('R', res_pts, engine_points[name]['k_residual']), ('S', sec_pts, engine_points[name].get('k_secondary', 0))):
            kv = w.check(wfm.wf_integrate(pts_k, a, t, m, deepest)*fw*kf, rec_k*u['k_scale'])
            r_rows.append((f'K<sub>I</sub><sup>{key}-{P}</sup> = f<sub>w</sub>∫h(x,a)σ<sub>{key.lower()}</sub>(x)dx =', f'{fk(kv)} {K}'))
    w.add(eqs(f"Stress Intensity Factor for Primary Stress, {sol['clauses'][0]} (9B.14 weight function)", k_rows, sub=f"{sol['method']} Arbitrary Stress Distribution"))
    w.add(step(9), eqs('Stress Intensity Factors for Residual and Secondary Stress (the same weight function over the profiles)', r_rows))
    return ({'base': ('a', a)} if len(gpts) == 1 else {'base': ('a', a), 'edge': ('c', c)}), lr, sy


def derive_hole(request, result, u, w):
    """KPHTC1/KPHTC2 and KPHSC1/KPHSC2 with RPHTC1/RPHTC2/RPHSC1/RPHSC2 (a crack at a hole in a plate, 0.99.8): the closed-form factors
    re-evaluated from the record and checked against the stored values."""
    i, o = request['inputs'], request['hole']
    sol = result['hole_solution']
    rec = sol['reference_stress']
    t, c, sy = i['thickness'], i['half_length'], i['yield_strength']
    rh, W, B = o['hole_radius'], o.get('half_width'), o.get('biaxiality', 0.0)
    st, K = u['stress'], u['k']
    ss = u['trace_stress_scale']
    kind = o['shape']
    through = kind in ('tc1', 'tc2')
    n = 2 if o.get('cracks', 'two') == 'two' else 1
    sm, sb, pc = o.get('membrane_stress', 0.0), (o.get('bending_stress', 0.0) if kind != 'sc1' else 0.0), o.get('crack_face_pressure', 0.0)
    a = None if through else i['depth']
    ref_rec = hole_reference(kind, a, c, t, sm, sb)
    for key in ('pm', 'pb'):
        w.check(ref_rec[key], rec[key]*ss)
    alpha = w.check(ref_rec['alpha'], rec['alpha'])
    ref = w.check(ref_rec['sigma_ref'], rec['sigma_ref']*ss)
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    rows = [('P<sub>m</sub> = σ<sub>m</sub>, P<sub>b</sub> = σ<sub>b</sub> (entered, 9B.4.x.2 strength-of-materials values)', f'{fs(sm)}, {fs(sb)} {st}')]
    if kind == 'sc1':
        rows += [('d = t − c; α = (2c/t)/(1 + t/a)', '9C.44/9C.45'), (f'd = {fi(ref_rec["d"])}, α =', fr(alpha)),
                 ('σ<sub>ref</sub> = {3P<sub>m</sub>α + [(3P<sub>m</sub>α)<sup>2</sup> + 9P<sub>m</sub><sup>2</sup>((1 − α)<sup>2</sup> + 4dα/t)]<sup>1/2</sup>} / [3((1 − α)<sup>2</sup> + 4dα/t)]', '9C.43')]
    else:
        rows += [({'tc1': 'α = c/(c + t)', 'tc2': 'α = 2c/(2c + t)', 'sc2': 'α = 2ac/[t(2a + t)]'}[kind], ref_rec['equations'][-1]), ('α =', fr(alpha)),
                 ('σ<sub>ref</sub> = [P<sub>b</sub> + (P<sub>b</sub><sup>2</sup> + 9P<sub>m</sub><sup>2</sup>)<sup>0.5</sup>] / [3(1 − α)]', '9C.27')]
    rows.append(('σ<sub>ref</sub> =', f'{fs(ref)} {st}'))
    w.add(step(6), eqs(f"Reference Stress Solution, {sol['clauses'][1]}", rows, sub=f"{sol['reference_method']} Crack at a Hole in a Plate"),
          step(7), lr_block(ref, sy, lr, st), step(8))
    recorded = {pt['position']: pt for pt in sol['points']}
    engine_points = {pt['crack_front_point']: pt for pt in result['points']}
    rm, sec = sol.get('residual_membrane', 0.0)*ss, sol.get('secondary_membrane', 0.0)*ss
    scale = u['k_length_scale']
    k_rows, r_rows = [], []
    if through:
        f = tc_factors(kind, c/rh, B)
        g = recorded['tip']['factors']
        w.check(f['mm'], g['mm']); w.check(f['mb'], g['mb'])
        root_m, root_b = math.sqrt(math.pi*c*scale), math.sqrt(math.pi*(rh + c)*scale)
        kp = w.check(f['mm']*(sm + pc)*root_m + f['mb']*sb*root_b, engine_points['tip']['kp']*u['k_scale'])
        k_rows += [('__sub__', 'Crack Tip (reported as base)'),
                   (f"ζ = c/R<sub>h</sub> = {fr(c/rh)}; F<sub>1</sub> = {fr(f['f1'])}, F<sub>2</sub> = {fr(f['f2'])} (rational fits); M<sub>m</sub> = F<sub>1</sub> + B·F<sub>2</sub>, B = {B:g}; M<sub>b</sub> = {fr(f['mb'])}",
                    '9B.98–9B.102' if kind == 'tc1' else '9B.104–9B.108'),
                   ('K<sub>I</sub><sup>P</sup> = M<sub>m</sub>(σ<sub>m</sub> + p<sub>c</sub>)(πc)<sup>1/2</sup> + M<sub>b</sub>σ<sub>b</sub>(π(R<sub>h</sub> + c))<sup>1/2</sup>', sol['k_equation']),
                   (f"K<sub>I</sub><sup>P</sup> = {fr(f['mm'])}·({fs(sm)} + {fi(pc)})·(π·{fi(c*scale)})<sup>1/2</sup> + {fr(f['mb'])}·{fs(sb)}·(π·{fi((rh + c)*scale)})<sup>1/2</sup> =", f'{fk(kp)} {K}')]
        for key, value, rec_k in (('residual', rm, engine_points['tip']['k_residual']), ('secondary', sec, engine_points['tip'].get('k_secondary', 0))):
            kv = w.check(f['mm']*value*root_m, rec_k*u['k_scale'])
            r_rows.append((f'K<sub>I</sub><sup>{key[0].upper()}</sup> = M<sub>m</sub>·σ<sub>{key[0]}</sub>·(πc)<sup>1/2</sup> = {fr(f["mm"])}·{fs(value)}·(π·{fi(c*scale)})<sup>1/2</sup> =', f'{fk(kv)} {K}'))
        lengths = {'base': ('c', c)}
    else:
        q = w.check(1 + 1.464*(a/c)**1.65 if a <= c else 1 + 1.464*(c/a)**1.65, sol['q'])
        root = math.sqrt(math.pi*a*scale/q)
        factor_one = one_crack_factor(a, c, t, rh) if n == 1 else 1.0
        for name, phi in (('deepest', math.pi/2), ('surface', 0.0)):
            g = recorded[name]['factors']
            P = 'Base' if name == 'deepest' else 'Edge'
            k_rows.append(('__sub__', PLATE_POINT[name] + f' (reported as {P.lower()})'))
            if kind == 'sc1':
                f = sc1_mm(a, c, t, rh, W, phi, n)
                w.check(f['mm'], g['mm'])
                kp = w.check(f['mm']*(sm + pc)*root*factor_one, engine_points[name]['kp']*u['k_scale'])
                k_rows += [(f"M<sub>1</sub>–M<sub>3</sub> = {fr(f['m1'])}, {fr(f['m2'])}, {fr(f['m3'])}; g<sub>1</sub>–g<sub>3</sub> = {fr(f['g1'])}, {fr(f['g2'])}, {fr(f['g3'])}; f<sub>φ</sub> = {fr(f['f_phi'])}; f<sub>w</sub> = {fr(f['fw'])}", '9B.110–9B.119'),
                           ('K<sub>I</sub><sup>P</sup> = M<sub>m</sub>(σ<sub>m</sub> + p<sub>c</sub>)(πa/Q)<sup>1/2</sup>' + (f'·{fr(factor_one)} (Eq. 9B.120, one crack)' if n == 1 else ''), '9B.109'),
                           (f"K<sub>I</sub><sup>P-{P}</sup> = {fr(f['mm'])}·({fs(sm)} + {fi(pc)})·(π·{fi(a*scale)}/{fr(q)})<sup>1/2</sup>" + (f'·{fr(factor_one)}' if n == 1 else '') + ' =', f'{fk(kp)} {K}')]
            else:
                f = sc2_factors(a, c, t, rh, W, phi, n)
                w.check(f['mm'], g['mm']); w.check(f['mb'], g['mb'])
                kp = w.check((f['mm']*(sm + pc) + f['mb']*sb)*root*factor_one, engine_points[name]['kp']*u['k_scale'])
                k_rows += [(f"M<sub>m</sub> (Eq. 9B.122, μ = 0.85) = {fr(f['mm'])}; M<sub>b</sub> = M<sub>m</sub>(μ)·H, H = {fr(f['h'])} (H<sub>1</sub> = {fr(f['h1'])}, H<sub>2</sub> = {fr(f['h2'])}, q = {fr(f['q_exp'])}); f<sub>w</sub> = {fr(f['fw'])}", '9B.122–9B.156'),
                           ('K<sub>I</sub><sup>P</sup> = [M<sub>m</sub>(σ<sub>m</sub> + p<sub>c</sub>) + M<sub>b</sub>σ<sub>b</sub>](πa/Q)<sup>1/2</sup>' + (f'·{fr(factor_one)} (Eq. 9B.120, one crack)' if n == 1 else ''), '9B.121'),
                           (f"K<sub>I</sub><sup>P-{P}</sup> = [{fr(f['mm'])}·({fs(sm)} + {fi(pc)}) + {fr(f['mb'])}·{fs(sb)}]·(π·{fi(a*scale)}/{fr(q)})<sup>1/2</sup>" + (f'·{fr(factor_one)}' if n == 1 else '') + ' =', f'{fk(kp)} {K}')]
            for key, value, rec_k in (('residual', rm, engine_points[name]['k_residual']), ('secondary', sec, engine_points[name].get('k_secondary', 0))):
                kv = w.check(f['mm']*value*root*factor_one, rec_k*u['k_scale'])
                r_rows.append((f'K<sub>I</sub><sup>{key[0].upper()}-{P}</sup> = M<sub>m</sub>·σ<sub>{key[0]}</sub>·(πa/Q)<sup>1/2</sup>' + (f'·{fr(factor_one)}' if n == 1 else '') + f' = {fr(f["mm"])}·{fs(value)}·… =', f'{fk(kv)} {K}'))
        lengths = {'base': ('a', a), 'edge': ('c', c)}
    w.add(eqs(f"Stress Intensity Factor for Primary Stress, {sol['clauses'][0]}", k_rows, sub=f"{sol['method']} Crack at a Hole in a Plate ({'two symmetric cracks' if n == 2 else 'one crack'})"))
    w.add(step(9), eqs('Stress Intensity Factors for Residual and Secondary Stress (membrane equivalents through the membrane factor, EDR-C76)',
                       [('σ<sub>r</sub>, σ<sub>s</sub> = membrane equivalents of the profiles (Eq. 9B.4)', f'{fs(rm)}, {fs(sec)} {st}'), *r_rows]))
    return lengths, lr, sy


def derive_plate(request, result, u, w):
    """KPTC/RPTC, KPSCL1/RPSCL1, KPSCE1/RPSCE1 and KPSCE2/RPSCE2 (flat plate)."""
    i, o = request['inputs'], request['plate']
    sol = result['plate_solution']
    rec = sol['reference_stress']
    t, sy = i['thickness'], i['yield_strength']
    st, K = u['stress'], u['k']
    shape, loading = o['shape'], o['loading']
    tw, inf, semi = shape == 'through_wall', shape == 'infinite', shape == 'semi_elliptical'
    W = o.get('half_width')
    pc = o.get('crack_face_pressure', 0.0)
    method, rmethod = sol['method'], sol['reference_method']
    rows = []
    if loading == 'membrane_bending':
        pm, pb = o.get('membrane_stress', 0.0), o.get('bending_stress', 0.0)
        rows.append(('P<sub>m</sub> = σ<sub>m</sub>, P<sub>b</sub> = σ<sub>b</sub> (entered, 9C.2.2.3)', f'{fs(pm)}, {fs(pb)} {st}'))
    else:
        s = list(o['stress'])
        pm, pb = poly_pm_pb(s)
        rows += poly_rows(s, pm, pb, st)
    shell_rec = sol.get('shell_correction')                     # 0.99.6: 9B.3.4.2(d) — Ms on the membrane term and on Pm (EDR-C111)
    ms = 1.0
    if shell_rec:
        ms = w.check(shell_surface_correction(sol['shell'], i['inside_radius'], t, i['depth'], i['half_length'])['ms'], shell_rec['ms'])
        rows.append((f"Shell modification 9B.3.4.2(d) ({sol['shell'].replace('_', ' ')}, R<sub>i</sub>/t = {fr(i['inside_radius']/t)}): M<sub>s</sub> by 9C.18 with M<sub>t</sub>(λ<sub>a</sub>), λ<sub>a</sub> by 9C.19; P<sub>m</sub>·M<sub>s</sub> enters the reference stress (9C.1.4)", fr(ms)))
        pm = pm*ms
    w.check(pm, rec['pm']); w.check(pb, rec['pb'])
    if tw:
        c = i['half_length']
        alpha = w.check(c/W if W else 0.0, rec['alpha'])
        ref = (pb + math.sqrt(pb**2 + 9*pm**2))/(3*(1 - alpha))
        rows += [('α = c/W' + (' (infinite plate: α = 0)' if not W else ''), '9C.28'), (f'α = {fi(c)}/{fi(W)} =' if W else 'α =', fr(alpha)),
                 ('σ<sub>ref</sub> = [P<sub>b</sub> + (P<sub>b</sub><sup>2</sup> + 9P<sub>m</sub><sup>2</sup>)<sup>0.5</sup>] / [3(1 − α)]', '9C.27'),
                 (f'σ<sub>ref</sub> = [{fs(pb)} + ({fs(pb)}<sup>2</sup> + 9·{fs(pm)}<sup>2</sup>)<sup>0.5</sup>] / [3(1 − {fr(alpha)})] =', f'{fs(ref)} {st}')]
        clause, sub = '9C.3.1', 'RPTC Plate Through-Wall Crack'
    else:
        a = i['depth']
        if inf:
            alpha = a/t
            rows += [('α = a/t', '9C.29'), (f'α = {fi(a)}/{fi(t)} =', fr(alpha))]
            restraint = 'pin_jointed'
        else:
            c = i['half_length']
            narrow = W is not None and W < c + t
            alpha = (a/t)*(c/W) if narrow else (a/t)/(1 + t/c)
            rows += [(('α = (a/t)(c/W), W &lt; c + t' if narrow else 'α = (a/t)/(1 + t/c), W ≥ c + t'), '9C.34' if narrow else '9C.33'),
                     ((f'α = ({fi(a)}/{fi(t)})({fi(c)}/{fi(W)}) =' if narrow else f'α = ({fi(a)}/{fi(t)})/(1 + {fi(t)}/{fi(c)}) ='), fr(alpha))]
            restraint = o.get('restraint', 'pin_jointed')
        w.check(alpha, rec['alpha'])
        if restraint == 'pin_jointed':
            x = pb + 3*pm*alpha
            ref = (x + math.sqrt(x**2 + 9*pm**2*(1 - alpha)**2))/(3*(1 - alpha)**2)
            rows += [('Negligible bending restraint (pin-jointed): σ<sub>ref</sub> = {P<sub>b</sub> + 3P<sub>m</sub>α + [(P<sub>b</sub> + 3P<sub>m</sub>α)<sup>2</sup> + 9P<sub>m</sub><sup>2</sup>(1 − α)<sup>2</sup>]<sup>0.5</sup>} / [3(1 − α)<sup>2</sup>]', '9C.31'),
                     (f'σ<sub>ref</sub> = {{{fs(pb)} + 3·{fs(pm)}·{fr(alpha)} + [({fs(pb)} + 3·{fs(pm)}·{fr(alpha)})<sup>2</sup> + 9·{fs(pm)}<sup>2</sup>(1 − {fr(alpha)})<sup>2</sup>]<sup>0.5</sup>}} / [3(1 − {fr(alpha)})<sup>2</sup>] =', f'{fs(ref)} {st}')]
        else:
            c = i['half_length']
            g = 1.0 if restraint == 'normal_restraint' else 1 - 20*min(a/(2*c), 0.5)**0.75*alpha**3
            w.check(g, rec['g'])
            ref = (g*pb + math.sqrt((g*pb)**2 + 9*pm**2*(1 - alpha)**2))/(3*(1 - alpha)**2)
            rows += [(('g = 1 (normal bending restraint, 9C.3.4.2(c))' if restraint == 'normal_restraint' else 'g = 1 − 20(a/2c)<sup>0.75</sup>α<sup>3</sup> (a/2c ≤ 0.5)'), '9C.32'),
                     ('g =', fr(g)),
                     ('With bending restraint: σ<sub>ref</sub> = {gP<sub>b</sub> + [(gP<sub>b</sub>)<sup>2</sup> + 9P<sub>m</sub><sup>2</sup>(1 − α)<sup>2</sup>]<sup>0.5</sup>} / [3(1 − α)<sup>2</sup>]', '9C.30'),
                     (f'σ<sub>ref</sub> = {{{fr(g)}·{fs(pb)} + [({fr(g)}·{fs(pb)})<sup>2</sup> + 9·{fs(pm)}<sup>2</sup>(1 − {fr(alpha)})<sup>2</sup>]<sup>0.5</sup>}} / [3(1 − {fr(alpha)})<sup>2</sup>] =', f'{fs(ref)} {st}')]
        clause = '9C.3.2' if inf else ('9C.3.4' if loading == 'membrane_bending' else '9C.3.5 (9C.3.4)')
        sub = f'{rmethod} Plate Surface Crack, ' + ('Infinite Length' if inf else 'Semi-Elliptical Shape')
    w.check(ref, rec['sigma_ref'])
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs(f'Reference Stress Solution, {clause}', rows, sub=sub), step(7), lr_block(ref, sy, lr, st), step(8))
    recorded = {pt['position']: pt for pt in sol['points']}
    engine_points = {pt['crack_front_point']: pt for pt in result['points']}
    k_rows = []
    if tw:
        c = i['half_length']
        g = recorded['tip']['g']
        psi = w.check(t/(c*math.sqrt(10)), g['psi'])
        mb = w.check((0.302327 + 70.50193*psi + 110.305*psi**2)/(1 + 110.960*psi + 98.7089*psi**2 + 0.753594*psi**3), g['Mb'])
        fw = w.check(math.sqrt(1/math.cos(math.pi*c/(2*W))) if W else 1.0, g['fw'])
        c_k = c*u['k_length_scale']
        root = math.sqrt(math.pi*c_k)*fw
        kp = w.check(((pm + pc) + mb*pb)*root, engine_points['tip']['kp']*u['k_scale'])
        k_rows = [('ψ = t/(c√10)', '9B.10'), (f'ψ = {fi(t)}/({fi(c)}·√10) =', f'{psi:.5f}'),
                  ('M<sub>b</sub> = (0.302327 + 70.50193ψ + 110.305ψ<sup>2</sup>) / (1 + 110.960ψ + 98.7089ψ<sup>2</sup> + 0.753594ψ<sup>3</sup>)', '9B.9'), ('M<sub>b</sub> =', fr(mb)),
                  ('f<sub>w</sub> = [sec(πc/2W)]<sup>1/2</sup>', '9B.11'), (f'f<sub>w</sub> = [sec(π·{fi(c)}/(2·{fi(W)}))]<sup>1/2</sup> =' if W else 'f<sub>w</sub> (infinite plate) =', fr(fw)),
                  ('K<sub>I</sub><sup>P</sup> = [(σ<sub>m</sub> + p<sub>c</sub>) + M<sub>b</sub>σ<sub>b</sub>]·(πc)<sup>1/2</sup>·f<sub>w</sub>', '9B.8'),
                  (f'K<sub>I</sub><sup>P</sup> = [({fs(pm)} + {fi(pc)}) + {fr(mb)}·{fs(pb)}]·(π·{fi(c_k)})<sup>1/2</sup>·{fr(fw)} =', f'{fk(kp)} {K}')]
        w.add(eqs('Stress Intensity Factor for Primary Stress, 9B.3.1', k_rows, sub='KPTC Plate Through-Wall Crack'))
        w.add(step(9))
        for key, label in (('residual', 'Residual Stress'), ('secondary', 'Secondary Stress')):
            coefficients = result['stress_profiles'][key]['coefficients']
            if key == 'secondary' and not any(coefficients):
                continue
            sm, sb = poly_pm_pb(coefficients)
            recorded_k = (engine_points['tip']['k_residual'] if key == 'residual' else engine_points['tip'].get('k_secondary', 0))*u['k_scale']
            val = w.check((sm + mb*sb)*root, recorded_k)
            w.add(eqs(f'Stress Intensity Factor for {label} (membrane and bending equivalents)', [
                ('σ<sub>m</sub>, σ<sub>b</sub> (Eqs. 9B.4/9B.5)', f'{fs(sm)}, {fs(sb)} {st}'),
                (f'K<sub>I</sub><sup>{key[0].upper()}</sup> = [{fs(sm)} + {fr(mb)}·{fs(sb)}]·(π·{fi(c_k)})<sup>1/2</sup>·{fr(fw)} =', f'{fk(val)} {K}')]))
        return {'base': ('c', c)}, lr, sy
    a = i['depth']
    a_k = a*u['k_length_scale']
    if inf:
        root, root_symbol, root_expr = math.sqrt(math.pi*a_k), '(πa)', f'(π·{fi(a_k)})'
        gi = [recorded['deepest']['g'][f'G{k}'] for k in range(5)]
        at = a/t
        for k, row in enumerate([[1.1202, 6.0061, -1.3891, 7.9260, 31.914], [0.68109, 2.3137, -0.71895, 3.1140, 10.702], [0.52360, 1.3006, -0.56913, 2.1463, 5.0660],
                                 [0.43970, 0.86873, -0.52507, 1.7131, 2.8443], [0.37831, 0.64919, -0.28777, 0.87481, 2.2063]]):
            w.check(sum(cc*at**(2*j) for j, cc in enumerate(row)), gi[k])
        w.add(grid('Influence Coefficients, Eq. 9B.13 with Table 9B.2 (equation form)', ['G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>2</sub>', 'G<sub>3</sub>', 'G<sub>4</sub>'],
                   [tuple(f'{v:.5f}' for v in gi)], sub=f'G<sub>i</sub> = C<sub>0</sub> + C<sub>1</sub>(a/t)<sup>2</sup> + C<sub>2</sub>(a/t)<sup>4</sup> + C<sub>3</sub>(a/t)<sup>6</sup> + C<sub>4</sub>(a/t)<sup>8</sup>, a/t = {fr(at)}'))
        s = list(o['stress'])
        kp = w.check(poly_k(gi, s, a, t, root, pc), engine_points['deepest']['kp']*u['k_scale'])
        w.add(eqs('Stress Intensity Factor for Primary Stress, 9B.3.2', polynomial_k_rows('P', s, gi, a, t, kp, K, pc=pc, root_symbol='(πa)', root_expr=root_expr, equation='9B.12'),
                  sub='KPSCL1 Plate Surface Crack, Infinite Length'))
        residual_secondary_blocks(result, u, w, a=a, t=t, root=root, root_symbol=root_symbol, root_expr=root_expr, equation='9B.12')
        return {'base': ('a', a)}, lr, sy
    c = i['half_length']
    q = w.check(1 + 1.464*(a/c)**1.65 if a <= c else 1 + 1.464*(c/a)**1.65, sol['q'])
    fw = w.check(math.sqrt(1/math.cos(math.pi*c/(2*W)*math.sqrt(a/t))) if W else 1.0, sol['fw'])
    root = math.sqrt(math.pi*a_k/q)*fw
    root_symbol, root_expr = '(πa/Q)', f'(π·{fi(a_k)}/{fr(q)})'
    w.add(eqs('Shape and Finite-Width Factors', [('Q = 1 + 1.464(a/c)<sup>1.65</sup> (a ≤ c) or 1 + 1.464(c/a)<sup>1.65</sup>', '9B.15/9B.16'), ('Q =', fr(q)),
                                                 ('f<sub>w</sub> = [sec((πc/2W)(a/t)<sup>1/2</sup>)]<sup>0.5</sup>' + ('' if W else ' (infinite plate: 1)'), '9B.19'), ('f<sub>w</sub> =', fr(fw))]))
    table_lookup = result['coefficient_provenance']['table_lookup']
    lookup = table_lookup.get('table_9b_12_t_over_ri_0')
    if lookup:
        w.add(grid('Table 9B.12 at t/R<sub>i</sub> = 0 Interpolation Corners (9B.3.5.2(h))', ['t/R<sub>i</sub>', 'a/c', 'a/t', 'PDF', 'Weight'],
                   [(f'{cn["ratios"][0]:g}', f'{cn["ratios"][1]:g}', f'{cn["ratios"][2]:g}', str(cn['pdf_page']), f'{cn["weight"]:.4f}') for cn in lookup['corners']]))
    elif 'table_9b_3' in table_lookup:                           # 0.99.6: the Table 9B.3 fits re-evaluated and checked (EDR-C109)
        g3 = g_table_9b_3(a/t, a/c)
        for n in ('deepest', 'surface'):
            for k in range(5):
                w.check(g3[n][k], recorded[n]['g'][f'G{k}'])
        w.add(grid('Influence Coefficients from the Table 9B.3 Fits (Eq. 9B.44 surface, Eq. 9B.45 deepest; 9B.3.5.2(c))', ['Point', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>2</sub>', 'G<sub>3</sub>', 'G<sub>4</sub>'],
                   [(PLATE_POINT[n], *[f'{v:.5f}' for v in g3[n]]) for n in ('deepest', 'surface')], sub=f'a/t = {fr(a/t)}, a/2c = {fr(a/(2*c))}'))
    elif table_lookup.get('eqs_9b_46_9b_47'):
        for n, phi in (('deepest', math.pi/2), ('surface', 0.0)):
            g0, g1 = g_from_newman_raju(a, c, t, phi, fw)
            w.check(g0, recorded[n]['g']['G0']); w.check(g1, recorded[n]['g']['G1'])
        w.add(eqs('Influence Coefficients G<sub>0</sub>, G<sub>1</sub> from the KPSCE1 Factors (a/c &lt; 0.2; 9B.3.5.2(d))',
                  [('G<sub>0</sub> = M<sub>m</sub>/f<sub>w</sub>; G<sub>1</sub> = (t/a)((M<sub>m</sub> − M<sub>b</sub>)/2)/f<sub>w</sub>; G<sub>2</sub>–G<sub>4</sub> from 9B.14.3', '9B.46/9B.47')]))
    k_rows = []
    use_fwm = sol.get('width_correction') == 'eq_9b_41'
    for n in ('deepest', 'surface'):
        g = recorded[n]['g']
        P = 'Base' if n == 'deepest' else 'Edge'
        rec_k = engine_points[n]['kp']*u['k_scale']
        k_rows.append(('__sub__', PLATE_POINT[n] + f' (reported as {P.lower()})'))
        if loading == 'membrane_bending':
            phi = math.pi/2 if n == 'deepest' else 0.0
            nr = newman_raju(a, c, t, phi, fw)
            sm = pm/ms if shell_rec else pm                                   # the entered membrane stress; Ms enters through Mm (and Pm·Ms above)
            fwm = w.check(width_factor_membrane(c, a, t, W, phi), g['fwm']) if use_fwm else fw
            mm = w.check(nr['mm']/fw*fwm*ms, g['Mm']); w.check(nr['mb'], g['Mb'])
            kp = w.check((mm*(sm + pc) + nr['mb']*pb)*math.sqrt(math.pi*a_k/q), rec_k)
            k_rows += [(f'M<sub>1</sub>, M<sub>2</sub>, M<sub>3</sub> ({"9B.20–9B.22" if a <= c else "9B.25–9B.27"}); g ({"9B.23" if a <= c else "9B.28"}); f<sub>φ</sub> ({"9B.24" if a <= c else "9B.29"})',
                        f'{nr["m1"]:.4f}, {nr["m2"]:.4f}, {nr["m3"]:.4f}; {nr["g"]:.4f}; {nr["f_phi"]:.4f}'),
                       ('M<sub>m</sub> = M<sub>s</sub>[M<sub>1</sub> + M<sub>2</sub>(a/t)<sup>2</sup> + M<sub>3</sub>(a/t)<sup>4</sup>]·g·f<sub>φ</sub>·f<sub>w</sub>'
                        + (f', M<sub>s</sub> = {fr(ms)} (9B.3.4.2(d))' if shell_rec else ', M<sub>s</sub> = 1') + (', f<sub>w</sub> of the membrane term by Eqs. 9B.41/9B.42' if use_fwm else ''),
                        '9B.17/9B.18' + ('; 9B.41/9B.42' if use_fwm else '')),
                       (f'M<sub>m</sub> = {fr(ms)}·[{nr["m1"]:.4f} + {fg(nr["m2"])}·{fr(a/t)}<sup>2</sup> + {fg(nr["m3"])}·{fr(a/t)}<sup>4</sup>]·{nr["g"]:.4f}·{nr["f_phi"]:.4f}·{fr(fwm)} =', fr(mm)),
                       (f'H = H<sub>1</sub> + (H<sub>2</sub> − H<sub>1</sub>)sin<sup>q</sup>φ; H<sub>1</sub> = {nr["h1"]:.4f}, H<sub>2</sub> = {nr["h2"]:.4f}, q = {nr["q_exp"]:.4f}', '9B.31–9B.40'),
                       ('M<sub>b</sub> = M<sub>m</sub>H (M<sub>s</sub> = 1, f<sub>w</sub> by 9B.19) =', f'{fr(nr["mb"])}'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = [M<sub>m</sub>(σ<sub>m</sub> + p<sub>c</sub>) + M<sub>b</sub>σ<sub>b</sub>]·(πa/Q)<sup>1/2</sup>', '9B.14'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = [{fr(mm)}·({fs(sm)} + {fi(pc)}) + {fr(nr["mb"])}·{fs(pb)}]·{root_expr}<sup>1/2</sup> =', f'{fk(kp)} {K}')]
        else:
            gi = [g[f'G{k}'] for k in range(5)]
            s = list(o['stress'])
            if shell_rec:
                kp = w.check((gi[0]*ms*(s[0] + pc) + sum(gi[k]*s[k]*(a/t)**k for k in range(1, 5)))*root, rec_k)
                k_rows += [(f'G<sub>0</sub> … G<sub>4</sub> ({sol.get("g_source", "Table 9B.12 at t/Ri = 0")}); M<sub>s</sub> = {fr(ms)} on the membrane term (9B.3.4.2(d), note (g))', ', '.join(f'{v:.4f}' for v in gi)),
                           (f'K<sub>I</sub><sup>P-{P}</sup> = [M<sub>s</sub>G<sub>0</sub>(σ<sub>0</sub> + p<sub>c</sub>) + Σ G<sub>i</sub>σ<sub>i</sub>(a/t)<sup>i</sup>]·(πa·f<sub>w</sub><sup>2</sup>/Q)<sup>1/2</sup> =', f'{fk(kp)} {K}')]
            else:
                kp = w.check(poly_k(gi, s, a, t, root, pc), rec_k)
                k_rows += [(f'G<sub>0</sub> … G<sub>4</sub> ({sol.get("g_source", "G0, G1 from Table 9B.12 at t/Ri = 0; G2–G4 from 9B.14.3")})', ', '.join(f'{v:.4f}' for v in gi)),
                           *polynomial_k_rows('P', s, gi, a, t, kp, K, pc=pc, label='-'+P, root_symbol='(πa·f<sub>w</sub><sup>2</sup>/Q)', root_expr=f'(π·{fi(a_k)}·{fr(fw)}<sup>2</sup>/{fr(q)})', equation='9B.43')]
    w.add(eqs(f'Stress Intensity Factor for Primary Stress, {sol["clauses"][0]}', k_rows, sub=f'{method} Plate Surface Crack, Semi-Elliptical Shape'))
    residual_secondary_blocks(result, u, w, a=a, t=t, root=root, root_symbol='(πa·f<sub>w</sub><sup>2</sup>/Q)', root_expr=f'(π·{fi(a_k)}·{fr(fw)}<sup>2</sup>/{fr(q)})',
                              equation='9B.43', labels={'base': PLATE_POINT['deepest'], 'edge': PLATE_POINT['surface']})
    return {'base': ('a', a), 'edge': ('c', c)}, lr, sy


CIRC_POINT = {'deepest': 'Deepest Point, φ = π/2', 'tip_0': 'Surface Tip, φ = 0', 'tip_pi': 'Surface Tip, φ = π'}


def derive_circumferential(request, result, u, w):
    """KCSCCE1/2 with RCSCCE1/2 (semi-elliptical) and KCSCCL1/2 with RCSCCL1/2 (360°), circumferential surface crack."""
    i, o = request['inputs'], request['circumferential']
    sol = result['circumferential_solution']
    ref_rec = sol['reference_stress']
    ri, t, a, p, sy = i['inside_radius'], i['thickness'], i['depth'], i['pressure'], i['yield_strength']
    ro = ri + t
    st, K = u['stress'], u['k']
    F, Mu = ('N', 'N·mm') if u['si'] else ('lbf', 'lbf·in')
    inside = o['surface'] == 'inside'
    polynomial = o['loading'] == 'polynomial'
    semi = o['shape'] != '360'
    method, rmethod = sol['method'], sol['reference_method']
    if sol['reference_stress']['branch'].startswith('RCSCCL2 (1'):
        raise ValueError('interpolated 360° branch: recorded values only')
    s = list(o.get('axial_stress') or [0.0]*5)
    force = o.get('axial_force', 0.0)
    area_expr = f'π({fi(ro)}<sup>2</sup> − {fi(ri)}<sup>2</sup>)'
    rows = []
    if semi:
        c = i['half_length']
        if polynomial:
            pm, pb = poly_pm_pb(s)
            rows += poly_rows(s, pm, pb, st)
            w.check(pm, ref_rec['pm'])
            sml = pm + (0.0 if o.get('polynomial_includes_axial', True) else p*ri**2/(ro**2 - ri**2))
            rows += [('σ<sub>ml</sub> = pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>) + F/(π(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>)) + P<sub>m</sub>; '
                      + ('the polynomial already contains the end-cap and axial-force stress, so σ<sub>ml</sub> = P<sub>m</sub> (EDR-C25)' if o.get('polynomial_includes_axial', True)
                         else 'the polynomial excludes the end-cap stress'), '9C.88'),
                     (f'σ<sub>ml</sub> =', f'{fs(sml)} {st}')]
        else:
            pb = 0.0
            sml = p*ri**2/(ro**2 - ri**2) + force/(math.pi*(ro**2 - ri**2))
            rows += [('σ<sub>ml</sub> = pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>) + F/(π(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>))', '9C.88'),
                     (f'σ<sub>ml</sub> = {fi(p)}·{fi(ri)}<sup>2</sup>/({fi(ro)}<sup>2</sup> − {fi(ri)}<sup>2</sup>) + {fi(force)}/{area_expr} =', f'{fs(sml)} {st}'),
                     ('P<sub>b</sub> = 0 for pressure and net-section axial force (EDR-C24)', f'0 {st}')]
        w.check(sml, ref_rec['sigma_ml'])
        smc = w.check(p*ri/t, ref_rec['sigma_mc'])
        pmeq = w.check(math.sqrt(((smc - sml)**2 + smc**2 + sml**2)/2), ref_rec['pm_eq'])
        x, tau = a/t, t/ro
        alpha = w.check(x/(1 + t/c), ref_rec['alpha'])
        rad = ri if inside else ro
        theta = w.check(math.pi*c/(4*rad), ref_rec['theta'])
        A = w.check(x*((1 - tau)*(2 - 2*tau + x*tau) + (1 - tau + x*tau)**2)/(2*(1 + (2 - tau)*(1 - tau))), ref_rec['A'])
        psi = w.check(math.acos(A*math.sin(theta)), ref_rec['psi'])
        z = w.check(1/(2*psi/math.pi - (x*theta/math.pi)*(2 - 2*tau + x*tau)/(2 - tau)), ref_rec['z'])
        uu = ref_rec['u']
        ref = (pb + math.sqrt(pb**2 + 9*(uu*z*pmeq*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)
        R = 'R<sub>i</sub>' if inside else 'R<sub>o</sub>'
        rows += [('σ<sub>mc</sub> = pR<sub>i</sub>/t', '9C.89'), (f'σ<sub>mc</sub> = {fi(p)}·{fi(ri)}/{fi(t)} =', f'{fs(smc)} {st}'),
                 ('P<sub>m,eq</sub> = {[(σ<sub>mc</sub> − σ<sub>ml</sub>)<sup>2</sup> + σ<sub>mc</sub><sup>2</sup> + σ<sub>ml</sub><sup>2</sup>]/2}<sup>1/2</sup>', '9C.90'),
                 (f'P<sub>m,eq</sub> = {{[({fs(smc)} − {fs(sml)})<sup>2</sup> + {fs(smc)}<sup>2</sup> + {fs(sml)}<sup>2</sup>]/2}}<sup>1/2</sup> =', f'{fs(pmeq)} {st}'),
                 ('α = (a/t)/(1 + t/c)', '9C.93'), (f'α = ({fi(a)}/{fi(t)})/(1 + {fi(t)}/{fi(c)}) =', fr(alpha)),
                 (f'θ = πc/(4{R})', '9C.97' if inside else '9C.98'), (f'θ = π·{fi(c)}/(4·{fi(rad)}) =', f'{theta:.5f} rad'),
                 ('A = x[(1 − τ)(2 − 2τ + xτ) + (1 − τ + xτ)<sup>2</sup>] / {2[1 + (2 − τ)(1 − τ)]}, x = a/t, τ = t/R<sub>o</sub>', '9C.94'),
                 (f'x = {fr(x)}, τ = {tau:.5f}: A =', f'{A:.5f}'),
                 ('ψ = arccos(A·sin θ)', '9C.92'), (f'ψ = arccos({A:.5f}·sin {theta:.5f}) =', f'{psi:.5f} rad'),
                 ('Z = [2ψ/π − (xθ/π)(2 − 2τ + xτ)/(2 − τ)]<sup>−1</sup>', '9C.91'), ('Z =', fr(z)),
                 ('U from R<sub>i</sub>/t and a/t (min(R<sub>i</sub>/t, 20); EDR-C27 for 1 ≤ R<sub>i</sub>/t &lt; 2)', '9C.99/9C.100'), (f'R<sub>i</sub>/t = {fr(ri/t)}: U =', fr(uu)),
                 ('σ<sub>ref</sub> = {P<sub>b</sub> + [P<sub>b</sub><sup>2</sup> + 9(U·Z·P<sub>m,eq</sub>(1 − α)<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>} / [3(1 − α)<sup>2</sup>]', '9C.87'),
                 (f'σ<sub>ref</sub> = {{{fs(pb)} + [{fs(pb)}<sup>2</sup> + 9({fr(uu)}·{fr(z)}·{fs(pmeq)}·(1 − {fr(alpha)})<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>}} / [3(1 − {fr(alpha)})<sup>2</sup>] =', f'{fs(ref)} {st}')]
        if rmethod == 'RCSCCE2':
            w.check(ref, ref_rec['sigma_ref_9c513'])
            moment = math.hypot(o.get('moment_x', 0.0), o.get('moment_y', 0.0))
            rm = ri + t/2
            if ref_rec['moment_equation'] != '9C.101':
                raise ValueError('9C.105 branch: recorded values only')
            beta = w.check(math.pi/2*(1 - (theta/math.pi)*x - pmeq/sy), ref_rec['beta'])
            term = w.check(moment/(2*rm**2*t*(2*math.sin(beta) - x*math.sin(theta))), ref_rec['moment_term'])
            rows += [('__sub__', 'Net-Section Bending, 9C.5.14'),
                     ('M = (M<sub>x</sub><sup>2</sup> + M<sub>y</sub><sup>2</sup>)<sup>1/2</sup> (resultant, EDR-C26)', f'{fv(moment)} {Mu}'),
                     ('β = (π/2)[1 − (θ/π)x − P<sub>m,eq</sub>/σ<sub>ys</sub>]', '9C.102'),
                     (f'β = (π/2)[1 − ({theta:.5f}/π)·{fr(x)} − {fs(pmeq)}/{fv(sy)}] =', f'{beta:.5f} rad'),
                     ('σ<sub>ref</sub> = σ<sub>ref</sub>(9C.87) + M / [2R<sub>m</sub><sup>2</sup>t(2 sin β − x sin θ)], R<sub>m</sub> = R<sub>i</sub> + t/2', '9C.101'),
                     (f'σ<sub>ref</sub> = {fs(ref)} + {fv(moment)} / [2·{fi(rm)}<sup>2</sup>·{fi(t)}·(2 sin {beta:.5f} − {fr(x)}·sin {theta:.5f})] =', f'{fs(ref + term)} {st}')]
            ref = ref + term
        clause = '9C.5.14' if rmethod == 'RCSCCE2' else '9C.5.13'
        sub = f'{rmethod} Cylinder Surface Crack, Circumferential Direction, Semi-Elliptical Shape'
    else:
        if polynomial:
            pm, pb = poly_pm_pb(s)
            rows += poly_rows(s, pm, pb, st)
            w.check(pm, ref_rec['pm']); w.check(pb, ref_rec['pb'])
            smc = w.check(p*ri/t if p else 0.0, ref_rec['sigma_mc'])
            al, tau = a/t, t/ro
            z = w.check(1/(1 - al*((2 - 2*tau + al*tau)/(2 - tau))), ref_rec['z'])
            sm = w.check(math.sqrt(((smc - z*pm)**2 + smc**2 + (z*pm)**2)/2), ref_rec['sigma_m_eq'])
            uu = ref_rec['u']
            ref = (pb + math.sqrt(pb**2 + 9*(uu*sm*(1 - al)**2)**2))/(3*(1 - al)**2)
            rows += [('σ<sub>mc</sub> = pR<sub>i</sub>/t', '9C.82/9C.83'), (f'σ<sub>mc</sub> = {fi(p)}·{fi(ri)}/{fi(t)} =', f'{fs(smc)} {st}'),
                     ('Z = {1 − α[(2 − 2τ + ατ)/(2 − τ)]}<sup>−1</sup>, α = a/t, τ = t/R<sub>o</sub>', '9C.79'), (f'α = {fr(al)}, τ = {tau:.5f}: Z =', fr(z)),
                     ('σ<sub>m</sub> = {[(σ<sub>mc</sub> − ZP<sub>m</sub>)<sup>2</sup> + σ<sub>mc</sub><sup>2</sup> + (ZP<sub>m</sub>)<sup>2</sup>]/2}<sup>1/2</sup>', '9C.78'), ('σ<sub>m</sub> =', f'{fs(sm)} {st}'),
                     ('U from a/t and min(R<sub>i</sub>/t, 20)', '9C.84'), (f'R<sub>i</sub>/t = {fr(ri/t)}: U =', fr(uu)),
                     ('σ<sub>ref</sub> = {P<sub>b</sub> + [P<sub>b</sub><sup>2</sup> + 9(U·σ<sub>m</sub>(1 − α)<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>} / [3(1 − α)<sup>2</sup>]', '9C.77'),
                     (f'σ<sub>ref</sub> = {{{fs(pb)} + [{fs(pb)}<sup>2</sup> + 9({fr(uu)}·{fs(sm)}·(1 − {fr(al)})<sup>2</sup>)<sup>2</sup>]<sup>1/2</sup>}} / [3(1 − {fr(al)})<sup>2</sup>] =', f'{fs(ref)} {st}')]
            clause = '9C.5.8'
        else:
            moment = o.get('moment', 0.0)
            sml = w.check(p*ri**2/(ro**2 - ri**2) + force/(math.pi*(ro**2 - ri**2)), ref_rec['sigma_ml'])
            smc = w.check(p*ri/t, ref_rec['sigma_mc'])
            pbg = w.check(moment*ro/(0.25*math.pi*(ro**4 - ri**4)), ref_rec['pbg'])
            if inside:
                big = sml*(ro**2 - ri**2)/(ro**2 - (ri + a)**2)
                mr = pbg*3*math.pi/16*(ro**4 - ri**4)/(ro**4 - ri*(ri + a)**3)
                e1, e2 = '9C.70', '9C.71'
            else:
                big = sml*(ro**2 - ri**2)/((ro - a)**2 - ri**2)
                mr = pbg*3*math.pi/16*(ro**4 - ri**4)/(ro*(ro - a)**3 - ri**4)
                e1, e2 = '9C.72', '9C.73'
            w.check(big, ref_rec['Sigma_ml']); w.check(mr, ref_rec['mr'])
            uu = ref_rec['u']
            nr = w.check(uu*math.sqrt(((smc - big)**2 + smc**2 + big**2)/2), ref_rec['nr'])
            ref = mr/2 + math.sqrt(nr**2 + mr**2/4)
            rows += [('σ<sub>ml</sub> = pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>) + F/(π(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>))', '9C.74'),
                     (f'σ<sub>ml</sub> = {fi(p)}·{fi(ri)}<sup>2</sup>/({fi(ro)}<sup>2</sup> − {fi(ri)}<sup>2</sup>) + {fi(force)}/{area_expr} =', f'{fs(sml)} {st}'),
                     ('σ<sub>mc</sub> = pR<sub>i</sub>/t', '9C.75'), (f'σ<sub>mc</sub> = {fi(p)}·{fi(ri)}/{fi(t)} =', f'{fs(smc)} {st}'),
                     ('P<sub>bg</sub> = MR<sub>o</sub>/[(π/4)(R<sub>o</sub><sup>4</sup> − R<sub>i</sub><sup>4</sup>)]', '9C.76'),
                     (f'P<sub>bg</sub> = {fi(moment)}·{fi(ro)}/[(π/4)({fi(ro)}<sup>4</sup> − {fi(ri)}<sup>4</sup>)] =', f'{fs(pbg)} {st}'),
                     ('Σ<sub>ml</sub> (net-section axial stress on the remaining ligament)', e1), ('Σ<sub>ml</sub> =', f'{fs(big)} {st}'),
                     ('M<sub>r</sub> (net-section bending term)', e2), ('M<sub>r</sub> =', f'{fs(mr)} {st}'),
                     ('U from a/t and min(R<sub>i</sub>/t, 20)', '9C.69'), (f'R<sub>i</sub>/t = {fr(ri/t)}: U =', fr(uu)),
                     ('N<sub>r</sub> = U{[(σ<sub>mc</sub> − Σ<sub>ml</sub>)<sup>2</sup> + σ<sub>mc</sub><sup>2</sup> + Σ<sub>ml</sub><sup>2</sup>]/2}<sup>1/2</sup>', '9C.68'), ('N<sub>r</sub> =', f'{fs(nr)} {st}'),
                     ('σ<sub>ref</sub> = M<sub>r</sub>/2 + (N<sub>r</sub><sup>2</sup> + M<sub>r</sub><sup>2</sup>/4)<sup>1/2</sup>', '9C.67'),
                     (f'σ<sub>ref</sub> = {fs(mr)}/2 + ({fs(nr)}<sup>2</sup> + {fs(mr)}<sup>2</sup>/4)<sup>1/2</sup> =', f'{fs(ref)} {st}')]
            clause = '9C.5.7'
        sub = f'{rmethod} Cylinder Surface Crack, Circumferential Direction, 360 Degrees'
    w.check(ref, ref_rec['sigma_ref'])
    w.check(ref, trace_value(result, 'σref')*u['trace_stress_scale'])
    lr = w.check(ref/sy, result['lr'])
    w.add(step(6), eqs(f'Reference Stress Solution, {clause}', rows, sub=sub), step(7), lr_block(ref, sy, lr, st), step(8))

    # Influence coefficients and primary K
    lookup = result['coefficient_provenance']['table_lookup']
    recorded = {pt['position']: pt for pt in sol['points']}
    shown = ['deepest'] + ([sol['edge_tip']] if semi else [])
    a_k = a*u['k_length_scale']
    if semi:
        q = w.check(1 + 1.464*(a/c)**1.65, sol['q'])
        root = math.sqrt(math.pi*a_k/q)
        root_symbol, root_expr = '(πa/Q)', f'(π·{fi(a_k)}/{fr(q)})'
        w.add(eqs('Shape Factor', [('Q = 1 + 1.464(a/c)<sup>1.65</sup> for a/c ≤ 1', '9B.15'), (f'Q = 1 + 1.464({fi(a)}/{fi(c)})<sup>1.65</sup> =', fr(q))]))
        w.add(grid(f'Table {lookup["table"]} Interpolation Corners (A0–A6 for G0, G1, G5, G6)', ['t/R<sub>i</sub>', 'a/c', 'a/t', 'PDF', 'Weight'],
                   [(f'{cn["ratios"][0]:g}', f'{cn["ratios"][1]:g}', f'{cn["ratios"][2]:g}', str(cn['pdf_page']), f'{cn["weight"]:.4f}') for cn in lookup['corners']],
                   sub=f'Semi-Elliptical Circumferential Surface Crack – {o["surface"].capitalize()} Surface'))
        w.add(grid('Influence Coefficients at the Crack-Front Points', ['Point', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>2</sub>', 'G<sub>3</sub>', 'G<sub>4</sub>', 'G<sub>5</sub>', 'G<sub>6</sub>'],
                   [(CIRC_POINT[n], *[f'{recorded[n]["g"][f"G{k}"]:.5f}' for k in range(7)]) for n in shown],
                   sub='G0, G1, G5, G6 = Σ A<sub>j</sub>β<sup>j</sup> with β = 2φ/π; G2–G4 from 9B.14.3 (Eqs. 9B.267–9B.280); G5/G6 at φ = π by symmetry (EDR-C28)'))
    else:
        root = math.sqrt(math.pi*a_k)
        root_symbol, root_expr = '(πa)', f'(π·{fi(a_k)})'
        w.add(grid('Influence Coefficients Interpolated from Table 9B.11', ['t/R<sub>i</sub>', 'a/t', 'PDF', 'Weight', 'G<sub>0</sub>', 'G<sub>1</sub>', 'G<sub>2</sub>', 'G<sub>3</sub>', 'G<sub>4</sub>'],
                   [(f'{cn["t_over_ri"]:g}', f'{cn["a_over_t"]:g}', str(cn['pdf_page']), f'{cn["weight"]:.4f}', *[f'{v:.5f}' for v in cn['g']]) for cn in lookup['corners']]
                   + [('Interpolated', '', '', '', *[f'{recorded["deepest"]["g"][f"G{k}"]:.5f}' for k in range(5)])],
                   sub=f'360° Circumferential Surface Crack – {o["surface"].capitalize()} Surface'))
    pc = result['primary_loading']['crack_face_pressure']
    k_rows = []
    sig = sol['stresses']
    if semi and polynomial:
        den = 0.25*math.pi*(ro**4 - ri**4)
        s5 = w.check(o.get('moment_x', 0.0)*ro/den, sig['sigma_5'])
        s6 = w.check(o.get('moment_y', 0.0)*ro/den, sig['sigma_6'])
        k_rows += [('σ<sub>5</sub> = M<sub>x</sub>R<sub>o</sub>/[(π/4)(R<sub>o</sub><sup>4</sup> − R<sub>i</sub><sup>4</sup>)]; σ<sub>6</sub> = M<sub>y</sub>R<sub>o</sub>/[(π/4)(R<sub>o</sub><sup>4</sup> − R<sub>i</sub><sup>4</sup>)]', '9B.201/9B.202'),
                   (f'σ<sub>5</sub> = {fi(o.get("moment_x", 0.0))}·{fi(ro)}/[(π/4)({fi(ro)}<sup>4</sup> − {fi(ri)}<sup>4</sup>)] = {fs(s5)}; σ<sub>6</sub> =', f'{fs(s6)} {st}')]
    elif not semi and not polynomial:
        moment = o.get('moment', 0.0)
        smm = w.check(p*ri**2/(ro**2 - ri**2) + force/(math.pi*(ro**2 - ri**2)) + 2*moment*(ro + ri)/(math.pi*(ro**4 - ri**4)), sig['sigma_m'])
        sbb = w.check(2*moment*(ro - ri)/(math.pi*(ro**4 - ri**4)), sig['sigma_b'])
        s0, s1 = (smm - sbb, 2*sbb) if inside else (smm + sbb, -2*sbb)
        w.check(s0, sig['sigma_0']); w.check(s1, sig['sigma_1'])
        k_rows += [('σ<sub>m</sub> = pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>) + F/(π(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>)) + 2M(R<sub>o</sub> + R<sub>i</sub>)/(π(R<sub>o</sub><sup>4</sup> − R<sub>i</sub><sup>4</sup>))', '9B.184'),
                   ('σ<sub>m</sub> =', f'{fs(smm)} {st}'),
                   ('σ<sub>b</sub> = 2M(R<sub>o</sub> − R<sub>i</sub>)/(π(R<sub>o</sub><sup>4</sup> − R<sub>i</sub><sup>4</sup>))', '9B.185'), ('σ<sub>b</sub> =', f'{fs(sbb)} {st}'),
                   (('σ<sub>0</sub> = σ<sub>m</sub> − σ<sub>b</sub>, σ<sub>1</sub> = 2σ<sub>b</sub>' if inside else 'σ<sub>0</sub> = σ<sub>m</sub> + σ<sub>b</sub>, σ<sub>1</sub> = −2σ<sub>b</sub>'), '9B.180–9B.183'),
                   (f'σ<sub>0</sub> = {fs(s0)}, σ<sub>1</sub> =', f'{fs(s1)} {st}')]
    points = {pt['position']: pt for pt in result['points']}
    for n, position in zip(shown, ('base', 'edge')):
        g = recorded[n]['g']
        gi = [g[f'G{k}'] for k in range(5)]
        rec = points[position]['kp']*u['k_scale']
        w.check(recorded[n]['kp'], rec)
        P = 'Base' if position == 'base' else 'Edge'
        k_rows.append(('__sub__', CIRC_POINT[n] + (' (reported as base)' if position == 'base' and semi else ' (reported as edge)' if semi else '')))
        if semi and polynomial:
            kp = w.check(poly_k(gi, s, a, t, root, pc) + (g['G5']*s5 + g['G6']*s6)*root, rec)
            k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = [G<sub>0</sub>(σ<sub>0</sub> + p<sub>c</sub>) + Σ<sub>k=1..4</sub> G<sub>k</sub>σ<sub>k</sub>(a/t)<sup>k</sup> + G<sub>5</sub>σ<sub>5</sub> + G<sub>6</sub>σ<sub>6</sub>]·(πa/Q)<sup>1/2</sup>', '9B.196'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = [{fr(gi[0])}·({fi(s[0])} + {fi(pc)}) + {" + ".join(f"{fr(gi[k])}·{fi(s[k])}·{fr(a/t)}<sup>{k}</sup>" for k in range(1, 5))} + '
                        f'{fg(g["G5"])}·{fs(s5)} + {fg(g["G6"])}·{fs(s6)}]·{root_expr}<sup>1/2</sup> =', f'{fk(kp)} {K}')]
        elif semi:
            load = (p*ro**2 if inside else p*ri**2)/(ro**2 - ri**2) + force/(math.pi*(ro**2 - ri**2))
            kp = w.check(gi[0]*load*root, rec)
            pr = 'pR<sub>o</sub><sup>2</sup>' if inside else 'pR<sub>i</sub><sup>2</sup>'
            k_rows += [(f'K<sub>I</sub><sup>P-{P}</sup> = G<sub>0</sub>[{pr}/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>) + F/(π(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>))]·(πa/Q)<sup>1/2</sup>', '9B.194' if inside else '9B.195'),
                       (f'K<sub>I</sub><sup>P-{P}</sup> = {fr(gi[0])}·{fs(load)}·{root_expr}<sup>1/2</sup> =', f'{fk(kp)} {K}')]
        elif polynomial:
            kp = w.check(poly_k(gi, s, a, t, root, pc), rec)
            k_rows += polynomial_k_rows('P', s, gi, a, t, kp, K, pc=pc, label='-'+P, root_symbol='(πa)', root_expr=root_expr, equation='9B.186')
        else:
            kp = w.check((gi[0]*(s0 + pc) + gi[1]*s1*(a/t))*root, rec)
            k_rows += [(f'K<sub>I</sub><sup>P</sup> = [G<sub>0</sub>(σ<sub>0</sub> + p<sub>c</sub>) + G<sub>1</sub>σ<sub>1</sub>(a/t)]·(πa)<sup>1/2</sup>', '9B.179'),
                       (f'K<sub>I</sub><sup>P</sup> = [{fr(gi[0])}·({fs(s0)} + {fi(pc)}) + {fr(gi[1])}·{fs(s1)}·({fi(a)}/{fi(t)})]·{root_expr}<sup>1/2</sup> =', f'{fk(kp)} {K}')]
    w.add(eqs(f'Stress Intensity Factor for Primary Stress, {sol["clauses"][0]}', k_rows,
              sub=f'{method} Cylinder Surface Crack, Circumferential Direction, ' + ('Semi-Elliptical Shape' if semi else '360 Degrees')))
    if semi and sol['edge_tip']:
        other = 'tip_pi' if sol['edge_tip'] == 'tip_0' else 'tip_0'
        w.add(note(f'The other surface tip ({CIRC_POINT[other]}) has K<sub>I</sub><sup>P</sup> = {fk(recorded[other]["kp"])} {K}; the tip with the larger K<sub>r</sub> is reported as the edge (both are recorded).'))
    labels = {'base': CIRC_POINT['deepest'], 'edge': CIRC_POINT.get(sol['edge_tip'] or '', '')}
    residual_secondary_blocks(result, u, w, a=a, t=t, root=root, root_symbol=root_symbol, root_expr=root_expr,
                              equation='9B.196' if semi else '9B.186', labels=labels)
    return ({'base': ('a', a), 'edge': ('c', c)} if semi else {'base': ('a', a)}), lr, sy


def derive(request, result, basis=None):
    """Worked STEPs 4–11 for the recorded branch, or None when any substituted value fails to reproduce the record."""
    if not result.get('fad'):
        return None
    u = units(request)
    w = Work()
    try:
        w.add(step(4), *material_blocks(request, result, u, w, basis))
        w.add(*flaw_dimension_blocks(request, result, u, basis))
        if u['si']:
            w.add(note('SI units: lengths inside (πa/Q)<sup>1/2</sup>, (πa)<sup>1/2</sup> and (πc)<sup>1/2</sup> are in metres, so K is in MPa√m; '
                       'the effective dimensions return to millimetres (×10<sup>3</sup>).'))
        if result.get('component_geometry') == 'fillet':
            lengths, lr, sy = derive_fillet(request, result, u, w)
        elif result.get('component_geometry') == 'ring':
            lengths, lr, sy = derive_ring(request, result, u, w)
        elif result.get('component_geometry') == 'bar':
            lengths, lr, sy = derive_bar(request, result, u, w)
        elif result.get('component_geometry') == 'nozzle':
            lengths, lr, sy = derive_nozzle(request, result, u, w)
        elif result.get('component_geometry') == 'embedded':
            lengths, lr, sy = derive_embedded(request, result, u, w)
        elif result.get('component_geometry') == 'arbitrary':
            lengths, lr, sy = derive_arbitrary(request, result, u, w)
        elif result.get('component_geometry') == 'hole':
            lengths, lr, sy = derive_hole(request, result, u, w)
        elif result.get('component_geometry') == 'plate':
            lengths, lr, sy = derive_plate(request, result, u, w)
        elif result.get('component_geometry') == 'sphere':
            lengths, lr, sy = derive_sphere(request, result, u, w)
        elif result.get('crack_orientation') == 'circumferential' and result.get('crack_type') == 'through_wall':
            lengths, lr, sy = derive_circ_through_wall(request, result, u, w)
        elif result.get('crack_orientation') == 'circumferential':
            lengths, lr, sy = derive_circumferential(request, result, u, w)
        elif result.get('crack_type') == 'through_wall':
            lengths, lr, sy = derive_through_wall(request, result, u, w)
        elif result.get('crack_length') == 'infinite':
            lengths, lr, sy = derive_infinite(request, result, u, w)
        elif result.get('method') in ('KCSCLE1', 'KCSCLE2'):
            lengths, lr, sy = derive_surface(request, result, u, w)
        else:
            return None
        w.add(*interaction_blocks(result, u, w, lr, sy, lengths))
    except (KeyError, TypeError, ValueError, ZeroDivisionError, IndexError):
        return None
    return w if w.ok() else None


derive_kcscle2 = derive  # name used by 0.38.0


def recorded_blocks(request, result, u):
    """Fallback for a record whose substitutions do not reproduce: recorded trace and K values only."""
    rows = []
    for row in result.get('trace', []):
        value, unit = row['value'], row['unit']
        if unit == 'ksi':
            value, unit = value*1000, 'psi'
        elif unit == 'ksi√in':
            value, unit = value*1000, 'psi√in'
        shown = fs(value) if unit in ('psi', 'MPa') else fk(value) if '√' in unit else f'{value:.4g}'
        rows.append((f'{text(row["name"])}, {text(row["symbol"])} <span class="fineprint">({text(row["reference"])})</span>',
                     f'{shown} {"" if unit == "ratio" else text(unit)}'))
    blocks = [step('4–7'), band('Recorded Calculation Trace', rows)]
    k_rows = [(text(p['position'].capitalize()), fk(p['kp']*u['k_scale']), fk(p['k_residual']*u['k_scale']), fk(p.get('k_secondary', 0)*u['k_scale']))
              for p in result['points']]
    blocks += [step('8–9'), grid('Stress Intensity Factors (recorded)', ['Point', f'K<sub>I</sub><sup>P</sup> ({u["k"]})',
                                                                        f'K<sub>I</sub><sup>R</sup> ({u["k"]})', f'K<sub>I</sub><sup>S</sup> ({u["k"]})'], k_rows)]
    fad = result.get('fad')
    if fad:
        blocks += [step('10–11'), grid('Plasticity Interaction and Toughness Ratio (recorded)', ['Point', 'Constraint', 'Φ<sub>0</sub>', 'X', 'ξ', 'Φ', 'K<sub>r</sub>'],
                                       [(p['position'].capitalize(), p['constraint'].replace('_', ' '), fr(p['phi0']), '—' if p['x'] is None else fr(p['x']),
                                         '—' if p['xi'] is None else fr(p['xi']), '—' if p['phi'] is None else fr(p['phi']), '—' if p['kr'] is None else fr(p['kr']))
                                        for p in fad['points']])]
    blocks.append(note('The substituted equations are withheld because they did not reproduce every recorded value for this run; the recorded engine values are shown.'))
    return blocks


# ---------------------------------------------------------------- component (Annex 2C) and brittle fracture (Part 3)

def component_blocks(component, u):
    """Annex 2C equations with the recorded inputs substituted (input units), or the recorded values if they do not reproduce."""
    us = component['us']
    k, sk = (25.4, MPA_PER_PSI) if u['si'] else (1.0, 1.0)
    p, r, t, s = us['pressure']*sk, us['radius']*k, us['thickness']*k, us['allowable']*sk
    el, ec, tsl = us['e_longitudinal'], us['e_circumferential'], us['supplemental_thickness']*k
    mine = cylinder(p, r, t, s, el, ec, tsl, component['formula'])
    disp = component['display']
    L, S = u['length'], u['stress']
    if not all(_close(a, b) for a, b in ((mine['tmin'], disp['tmin']), (mine['mawp'], disp['mawp']), (mine['sigma_max'], disp['sigma_max']))):
        return [band('Annex 2C Shell Values (recorded)', [('t<sub>min</sub>', f'{disp["tmin"]:.4f} {L}'), ('MAWP', f'{disp["mawp"]:,.2f} {S}'),
                                                           ('σ<sub>max</sub>', f'{disp["sigma_max"]:,.2f} {S}')])]
    c, lg = mine['circumferential'], mine['longitudinal']
    rows = [('__sub__', 'Circumferential Stress (Longitudinal Joints), 2C.3.3.1' + c['branch'])]
    if c['branch'] == '(a)':
        rows += [(f'P = {fv(p)} ≤ 0.385SE = {fs(0.385*s*el)} and t<sub>min</sub><sup>C</sup> ≤ 0.5R', 'branch (a)'),
                 ('t<sub>min</sub><sup>C</sup> = PR/(SE − 0.6P)', '2C.9'),
                 (f't<sub>min</sub><sup>C</sup> = {fi(p)}·{fi(r)}/({fi(s)}·{fi(el)} − 0.6·{fi(p)}) =', f'{c["tmin"]:.4f} {L}'),
                 ('MAWP<sup>C</sup> = SEt/(R + 0.6t)', '2C.10'),
                 (f'MAWP<sup>C</sup> = {fi(s)}·{fi(el)}·{fi(t)}/({fi(r)} + 0.6·{fi(t)}) =', f'{c["mawp"]:,.2f} {S}'),
                 ('σ<sub>m</sub><sup>C</sup> = (P/E)(R/t + 0.6)', '2C.11'),
                 (f'σ<sub>m</sub><sup>C</sup> = ({fi(p)}/{fi(el)})({fi(r)}/{fi(t)} + 0.6) =', f'{c["sigma_m"]:,.2f} {S}')]
    else:
        rows += [('Exponential form' + (' at every pressure (VIII-2 4.3 alternative, 2C.3.3)' if component['formula'] == 'exponential' else
                                        ': P &gt; 0.385SE or t<sub>min</sub> &gt; 0.5R'), 'branch (b)'),
                 ('t<sub>min</sub><sup>C</sup> = R(exp[P/(SE)] − 1)', '2C.12'),
                 (f't<sub>min</sub><sup>C</sup> = {fi(r)}·(exp[{fi(p)}/({fi(s)}·{fi(el)})] − 1) =', f'{c["tmin"]:.4f} {L}'),
                 ('MAWP<sup>C</sup> = SE·ln[(R + t)/R]', '2C.13'),
                 (f'MAWP<sup>C</sup> = {fi(s)}·{fi(el)}·ln[({fi(r)} + {fi(t)})/{fi(r)}] =', f'{c["mawp"]:,.2f} {S}'),
                 ('σ<sub>m</sub><sup>C</sup> = (P/E)(ln[(R + t)/R])<sup>−1</sup>', '2C.14'),
                 (f'σ<sub>m</sub><sup>C</sup> = ({fi(p)}/{fi(el)})(ln[({fi(r)} + {fi(t)})/{fi(r)}])<sup>−1</sup> =', f'{c["sigma_m"]:,.2f} {S}')]
    tl = t - tsl
    rows.append(('__sub__', 'Longitudinal Stress (Circumferential Joints), 2C.3.3.1' + lg['branch']))
    if lg['branch'] == '(c)':
        rows += [('t<sub>min</sub><sup>L</sup> = PR/(2SE + 0.4P) + t<sub>sl</sub>', '2C.15'),
                 (f't<sub>min</sub><sup>L</sup> = {fi(p)}·{fi(r)}/(2·{fi(s)}·{fi(ec)} + 0.4·{fi(p)}) + {fi(tsl)} =', f'{lg["tmin"]:.4f} {L}'),
                 ('MAWP<sup>L</sup> = 2SE(t − t<sub>sl</sub>)/(R − 0.4(t − t<sub>sl</sub>))', '2C.16'),
                 (f'MAWP<sup>L</sup> = 2·{fi(s)}·{fi(ec)}·{fi(tl)}/({fi(r)} − 0.4·{fi(tl)}) =', f'{lg["mawp"]:,.2f} {S}'),
                 ('σ<sub>m</sub><sup>L</sup> = (P/2E)(R/(t − t<sub>sl</sub>) − 0.4)', '2C.17'),
                 (f'σ<sub>m</sub><sup>L</sup> = ({fi(p)}/(2·{fi(ec)}))({fi(r)}/{fi(tl)} − 0.4) =', f'{lg["sigma_m"]:,.2f} {S}')]
    else:
        rows += [('t<sub>min</sub><sup>L</sup> = R([P/(SE) + 1]<sup>1/2</sup> − 1) + t<sub>sl</sub>', '2C.18'),
                 (f't<sub>min</sub><sup>L</sup> = {fi(r)}·([{fi(p)}/({fi(s)}·{fi(ec)}) + 1]<sup>1/2</sup> − 1) + {fi(tsl)} =', f'{lg["tmin"]:.4f} {L}'),
                 ('MAWP<sup>L</sup> = SE([(R + (t − t<sub>sl</sub>))/R]<sup>2</sup> − 1)', '2C.19'),
                 (f'MAWP<sup>L</sup> = {fi(s)}·{fi(ec)}·([({fi(r)} + {fi(tl)})/{fi(r)}]<sup>2</sup> − 1) =', f'{lg["mawp"]:,.2f} {S}'),
                 ('σ<sub>m</sub><sup>L</sup> = (P/E)([(R + (t − t<sub>sl</sub>))/R]<sup>2</sup> − 1)<sup>−1</sup>', '2C.20'),
                 (f'σ<sub>m</sub><sup>L</sup> = ({fi(p)}/{fi(ec)})([({fi(r)} + {fi(tl)})/{fi(r)}]<sup>2</sup> − 1)<sup>−1</sup> =', f'{lg["sigma_m"]:,.2f} {S}')]
    rows += [('__sub__', 'Final Values, 2C.3.3.1(e)'),
             ('t<sub>min</sub> = max[t<sub>min</sub><sup>C</sup>, t<sub>min</sub><sup>L</sup>] (2C.21)', f'{mine["tmin"]:.4f} {L}'),
             ('MAWP = min[MAWP<sup>C</sup>, MAWP<sup>L</sup>] (2C.22)', f'{mine["mawp"]:,.2f} {S}'),
             ('σ<sub>max</sub> = max[σ<sub>m</sub><sup>C</sup>, σ<sub>m</sub><sup>L</sup>] (2C.23)', f'{mine["sigma_max"]:,.2f} {S}')]
    return [eqs('Cylindrical Shell – Minimum Thickness, MAWP and Membrane Stress, Annex 2C', rows,
                sub=f'P = {fv(p)} {S}; R = {fv(r)} {L} and t = {fv(t)} {L} (corroded); S = {fv(round(s, 6))} {S}')]


def brittle_blocks(component, u):
    bf = component['brittle_fracture']
    us = component['us']
    sc = bf['screening']
    tu = '°F'
    rows = [('σ<sub>max</sub> (Annex 2C, Eq. 2C.23) at the assessment pressure', f'{us["shell"]["sigma_max"]:,.2f} psi'),
            ('σ<sub>max</sub> &gt; 8,000 psi (3.1.5(h), 3.1.6)', 'Yes' if sc['over_8ksi'] else 'No'),
            (f'Wall thickness t<sub>n</sub> = {fv(round(us["thickness_nominal"], 6))} in ≥ 2 in (3.1.5(h)(1))', 'Yes' if sc['thickness_2in'] else 'No'),
            ('__note__', 'A brittle fracture assessment is warranted under 3.1.5(h).' if sc['required'] else
             'The 3.1.5(h) screening does not by itself require a brittle fracture assessment; the Part 3 steps are shown as recorded.')]
    if u['si']:
        rows.append(('__note__', 'Part 3 values are calculated in US units (Table 3.4 Note 2): °F, psi, in.'))
    blocks = [eqs('Brittle Fracture Check', rows, sub='API 579-1 Part 3 screening')]
    l1 = bf['steps']['level_1']
    rows = [('Critical exposure temperature, CET', f'{ft(bf["cet"])} {tu}')]
    if l1['option'] == 'A':
        tg, mat14 = l1['governing_thickness'], l1['mat_step_1_4']
        mine = figure_3_5(l1['curve'], tg) if tg <= 6 else None
        forms = {'A': 'MAT = (−76.911 + 284.85t − 27.560t<sup>2</sup>)/(1.0 + 1.7971t − 0.17887t<sup>2</sup>) (t &gt; 0.394)',
                 'B': 'MAT = −135.79 + 171.56t<sup>0.5</sup> + 103.63t − 172.0t<sup>1.5</sup> + 73.737t<sup>2</sup> − 10.535t<sup>2.5</sup> (t &gt; 0.394)',
                 'C': 'MAT = 101.29 − 255.50/t + 287.86/t<sup>2</sup> − 196.42/t<sup>3</sup> + 69.457/t<sup>4</sup> − 9.8082/t<sup>5</sup> (t &gt; 0.394)',
                 'D': 'MAT = −92.965 + 94.065t − 39.812t<sup>2</sup> + 9.6838t<sup>3</sup> − 1.1698t<sup>4</sup> + 0.054687t<sup>5</sup> (t &gt; 0.5)'}
        rows += [(f'Option A: governing thickness t<sub>g</sub> = {fv(round(tg, 6))} in, Figure 3.5 Curve {l1["curve"]}', 'STEP 1.1–1.3'),
                 (forms[l1['curve']], 'Table 3.4'),
                 (f'MAT (STEP 1.4) at t<sub>g</sub> = {fv(round(tg, 6))} in =', f'{ft(mat14)} {tu}' if mine is not None and _close(mine, mat14) else '—')]
        if l1['step_1_5_applied']:
            rows += [('MAT = max[MAT<sub>STEP 1.4</sub> − 30, −55] (PWHT; P1 Group 1/2; weld ≤ 1.5 in)', '3.1'),
                     (f'MAT = max[{fi(round(mat14, 2))} − 30, −55] =', f'{ft(l1["mat"])} {tu}')]
        if not l1['curves_permitted']:
            rows.append(('__note__', 'The Figure 3.5 curves are not permitted for this component (see the notes).'))
    else:
        rows.append(('Option B: MAT set at the impact test temperature (3.4.2.1(d)(1)(ii))', f'{ft(l1["mat"])} {tu}'))
    rows.append((f'CET ≥ MAT: {ft(bf["cet"])} ≥ {ft(l1["mat"]) if l1["mat"] is not None else "—"}',
                 '<span class="ok">Criterion met</span>' if l1['satisfied'] else '<span class="warn">Criterion not met</span>'))
    blocks.append(eqs('Level 1 Assessment – Pressure Vessels, 3.4.2.1', rows))
    l2 = bf['steps']['level_2_method_a']
    rows = [('Figure 3.7 curve by the design allowable stress at room temperature', text(l2['curve_note'] or 'None: S > 25 ksi'))]
    if not l2['applicable']:
        rows.append(('__note__', text(l2.get('reason', ''))))
    else:
        rows.append(('R<sub>ts</sub> threshold for this curve', f'{l2["threshold"]:.2f}'))
        if l2['basis'] == 'thickness':
            rows += [('R<sub>ts</sub> = t<sub>min</sub>E*/(t<sub>n</sub> − LOSS − FCA), E* = max[E, 0.80]', '3.2'),
                     (f'R<sub>ts</sub> = {l2["tmin"]:.4f}·{fr(l2["e_star"])}/({fv(round(us["thickness_nominal"], 6))} − {fv(round(us["loss"], 6))} − {fv(round(us["fca"], 6))}) =', fr(l2['rts']))]
        elif l2['basis'] == 'stress':
            rows += [('R<sub>ts</sub> = S*E*/(SE), S* at E = 1 in the corroded condition', '3.3'),
                     (f'R<sub>ts</sub> = {l2["applied_stress"]:,.1f}·{fr(l2["e_star"])}/({fs(us["allowable"])}·{fv(us["e_longitudinal"])}) =', fr(l2['rts']))]
        else:
            rows += [('R<sub>ts</sub> = P<sub>a</sub>/P<sub>rating</sub>', '3.4'), (f'R<sub>ts</sub> = {fv(round(us["pressure"], 6))}/{fv(round(l2["rating_pressure"], 6))} =', fr(l2['rts']))]
        if l2['tr'] is None:
            rows.append((f'R<sub>ts</sub> = {fr(l2["rts"])} ≤ {l2["threshold"]:.2f}: MAT = −155 °F (STEP 4(I))', f'{ft(l2["mat_step_4"])} {tu}'))
        else:
            _, form = temperature_reduction(l2['rts'])
            floor = '−55' if l2['equation'] in ('3.5', '3.7') else '−155'
            rows += [(form.replace('Rts^1.5', 'R<sub>ts</sub><sup>1.5</sup>').replace('Rts²', 'R<sub>ts</sub><sup>2</sup>').replace('Rts', 'R<sub>ts</sub>').replace('TR', 'T<sub>R</sub>'), 'Table 3.4'),
                     (f'T<sub>R</sub> at R<sub>ts</sub> = {fr(l2["rts"])} =', f'{ft(l2["tr"])} {tu}'),
                     (f'MAT = max[MAT<sub>STEP 1</sub> − T<sub>R</sub>, {floor}] = max[{fi(round(l2["start"], 2))} − {ft(l2["tr"])}, {floor}] =', f'{ft(l2["mat_step_4"])} {tu} ({l2["equation"]})')]
        if l2['guard_applied']:
            rows.append(('__note__', f'A reduced MAT is not taken warmer than the STEP 1 starting point ({ft(l2["start"])} °F): project reading, register EDR-D08.'))
        if l2['step_5_applied']:
            rows += [('MAT = max[MAT<sub>STEP 4</sub> − 30, −155] (STEP 5)', '3.9'),
                     (f'MAT = max[{fi(round(l2["mat_step_4_used"], 2))} − 30, −155] =', f'{ft(l2["mat"])} {tu}')]
        rows.append((f'CET ≥ MAT: {ft(bf["cet"])} ≥ {ft(l2["mat"])}', '<span class="ok">Criterion met</span>' if l2['satisfied'] else '<span class="warn">Criterion not met</span>'))
    blocks.append(eqs('Level 2 Assessment – Pressure Vessels, Method A, 3.4.3.1', rows))
    if bf['notes']:
        blocks.append(note('<b>Notes.</b> ' + ' '.join(text(n) for n in bf['notes'])))
    return blocks


# ---------------------------------------------------------------- section content

def _nr(value):
    return value or '<span class="na">Not recorded</span>'


def details(record, u, sel):
    request, result = record['request'], record['result']
    i = request['inputs']
    basis = (record.get('context') or {}).get('basis') or {}
    component = result.get('component') or {}
    us = component.get('us') or {}
    surface = (result.get('primary_loading') or {}).get('surface', 'inside')
    L = u['length']
    circ = request.get('circumferential')
    k = 25.4 if u['si'] else 1.0
    rows = [('Assessment level', 'Level 2 (9.4.3) numerical steps'),
            ('Project', _nr(text((record.get('context') or {}).get('project_name', '')))),
            ('Equipment tag', _nr(text(basis.get('equipment_tag', '')))),
            ('Uniform metal loss, LOSS', f'{fv(round(us["loss"]*k, 6))} {L}' if us else _nr('')),
            ('Future corrosion allowance, FCA', f'{fv(round(us["fca"]*k, 6))} {L}' if us else _nr('')),
            ('__sub__', 'Crack-Like Flaw Details'),
            ('Assessment temperature', qty(i["temperature"], u["temperature"])),
            ('Assessment pressure', qty(i["pressure"], u["stress"])),
            ('Flaw depth, a', '—' if sel['shape'] in ('through_wall', 'tc1', 'tc2') else qty(i['depth'], L)),
            ('Flaw length, 2c', ('Infinite' if sel.get('component') == 'plate' else '360° (full circumference)' if sel['orientation'] == 'circumferential' or sel.get('component') == 'sphere' else 'Infinite')
             if sel['shape'] == 'infinite' else qty(None if i['half_length'] is None else 2*i['half_length'], L)),
            ('Primary SIF solution', f'{sel["solution"]} ({sel["solution_clause"]})'),
            ('Reference stress solution', f'{sel["reference_solution"]} ({sel["reference_clause"]})'),
            *([('Tee-junction fillet weld, 9B.12.2 general solution',
                f'{text(gs["clause"])} {text(gs["junction"].replace("_", " "))}: {text(gs["solution_used"])} with σ(x) from the uncracked junction '
                f'(listed solutions {text(", ".join(gs["solutions_listed"]))}). Weld: {text(gs["weld_description"])}. Stress basis: {text(gs["stress_basis"])}.'
                + (f' Stiffness: {text(gs["stiffness_note"])}.' if gs.get('stiffness_note') else ' <span class="warn">Stiffness condition not addressed — engineering review.</span>'))]
              if (gs := result.get('general_solution')) else []),
            ('Crack geometry', {'semi_elliptical': 'Surface Crack, Semi-Elliptical Shape',
                                'infinite': 'Surface Crack, 360°' if sel['orientation'] == 'circumferential' else 'Surface Crack, Infinite Length',
                                'through_wall': 'Through-Wall Crack', 'corner': 'Corner Crack, Quarter-Circular Shape',
                                '360': 'Surface Crack, 360°', 'straight': 'Surface Crack, Straight Front', 'semi_circular': 'Surface Crack, Semi-Circular',
                                'bolt': 'Surface Crack at the Thread Root', 'tc1': 'Through-Wall Single Edge Crack at a Hole', 'tc2': 'Through-Wall Double Edge Cracks at a Hole',
                                'sc1': 'Surface Crack in the Hole Bore', 'sc2': 'Corner Crack at a Hole'}[sel['shape']]),
            ('Crack surface', 'Through wall' if sel['shape'] in ('through_wall', 'tc1', 'tc2') else str(sel.get('surface', surface)).capitalize()),
            ('Crack direction', 'Sphere' + ('' if sel['shape'] == 'through_wall' else ', circumferential') if sel.get('component') == 'sphere' else sel['orientation'].capitalize()),
            ('__sub__', 'Parent Component'),
            ('Component', _nr(text(component.get('name') or basis.get('component', ''))) + (' · spherical shell' if sel.get('component') == 'sphere' else ' · flat plate' if sel.get('component') == 'plate' else '')),
            ('Material', _nr(text(basis.get('material', '')))),
            ('Nominal thickness, t<sub>nom</sub>', f'{fv(round(us["thickness_nominal"]*k, 6))} {L}' if us else _nr('')),
            ('Assessment thickness, t (corroded)', f'{fv(i["thickness"])} {L}'),
            ('Inside diameter (corroded)', qty(None if i['inside_radius'] is None else 2*i['inside_radius'], L)),
            ('Yield strength, σ<sub>ys</sub>', f'{fv(i["yield_strength"])} {u["stress"]}')]
    fwj = request.get('fillet')
    if fwj:
        rows = [r for r in rows if r[0] not in ('Assessment pressure', 'Inside diameter (corroded)')]
        rows = [(('Crack surface', 'Plate surface at the fillet-weld toe') if r[0] == 'Crack surface' else
                 ('Crack geometry', 'Surface Crack at a Tee Joint, Semi-Elliptical Shape') if r[0] == 'Crack geometry' else
                 ('Crack direction', 'Along the weld toe (fillet-welded tee joint)') if r[0] == 'Crack direction' else r)
                for r in rows]
        at = rows.index(('__sub__', 'Parent Component'))
        rows[at:at] = [('Weld-toe radius, r<sub>w</sub> / weld angle, α', f'{fv(fwj["weld_toe_radius"])} {L} / {fv(fwj["weld_angle_degrees"])}°'),
                       ('Attachment footprint length, L', f'{fv(fwj["attachment_length"])} {L}'),
                       ('Plate half-width, W', f'{fv(fwj["half_width"])} {L}' if fwj.get('half_width') else 'Infinite (f<sub>w</sub> = 1)'),
                       ('Bending restraint', text(fwj.get('restraint', 'pin_jointed').replace('_', ' ')))]
    rng = request.get('ring')
    if rng:
        rows = [r for r in rows if r[0] != 'Flaw length, 2c']
        rows = [(('Crack surface', 'Inside surface, at the ring fillet-weld toe' + ('s' if rng['cracks'] == 'both' else '')) if r[0] == 'Crack surface' else
                 ('Crack geometry', 'Surface Crack, 360° at the Fillet-Weld Toe' + ('s (both)' if rng['cracks'] == 'both' else '')) if r[0] == 'Crack geometry' else
                 ('Crack direction', 'Circumferential, ring-stiffened cylinder (internal ring)') if r[0] == 'Crack direction' else r)
                for r in rows]
        at = rows.index(('__sub__', 'Parent Component'))
        rows[at:at] = [('Ring cross-sectional area, A<sub>r</sub>', f'{fv(rng["ring_area"])} {L}²'),
                       ('Axial surface stresses at the ring, σ<sub>s,ID</sub> / σ<sub>s,OD</sub>', f'{fv(rng.get("stress_id", 0))} / {fv(rng.get("stress_od", 0))} {u["stress"]}')]
    bar = request.get('bar')
    if bar:
        rn = 'R<sub>th</sub>' if bar['shape'] == 'bolt' else 'R<sub>o</sub>'
        rows = [r for r in rows if r[0] not in ('Assessment pressure', 'Inside diameter (corroded)', 'Flaw length, 2c', 'Nominal thickness, t<sub>nom</sub>')]
        rows = [(('Assessment thickness, t (corroded)', f'Bar diameter D = 2{rn} = {fv(i["thickness"])} {L}') if r[0] == 'Assessment thickness, t (corroded)' else
                 ('Crack surface', 'Outside surface') if r[0] == 'Crack surface' else
                 ('Crack geometry', {'360': 'Surface Crack, 360°', 'straight': 'Surface Crack, Straight Front', 'semi_circular': 'Surface Crack, Semi-Circular',
                                     'bolt': 'Surface Crack at the Thread Root'}[bar['shape']]) if r[0] == 'Crack geometry' else
                 ('Crack direction', 'Transverse, ' + ('UNF bolt' if bar['shape'] == 'bolt' else 'round bar')) if r[0] == 'Crack direction' else r)
                for r in rows]
        if bar['loading'] == 'force_moment':
            F, Mu = ('N', 'N·mm') if u['si'] else ('lbf', 'lbf·in')
            at = rows.index(('__sub__', 'Parent Component'))
            rows[at:at] = [('Axial force, F / bending moment, M', f'{fv(bar.get("axial_force", 0))} {F} / {fv(bar.get("bending_moment", 0))} {Mu}')]
    noz = request.get('nozzle')
    if noz:
        drop = ('Assessment pressure',) + (('Inside diameter (corroded)',) if noz['shell'] == 'plate' else ())
        rows = [r for r in rows if r[0] not in drop and r[0] != 'Flaw length, 2c']
        rows = [(('Flaw depth, a', f'Corner crack radius a = {fv(i["depth"])} {L}') if r[0] == 'Flaw depth, a' else
                 ('Crack surface', 'Inside corner (nozzle)') if r[0] == 'Crack surface' else
                 ('Crack geometry', 'Corner Crack, Quarter-Circular Shape (crack G)') if r[0] == 'Crack geometry' else
                 ('Crack direction', 'Radial, at a nozzle in a ' + {'cylinder': 'cylindrical shell', 'sphere': 'spherical shell', 'plate': 'plate'}[noz['shell']]) if r[0] == 'Crack direction' else r)
                for r in rows]
        at = rows.index(('__sub__', 'Parent Component'))
        rows[at:at] = [('Nozzle thickness, t<sub>n</sub>', f'{fv(noz["nozzle_thickness"])} {L}'),
                       ('Nozzle diameter between wall mid-planes, d<sub>n</sub>', f'{fv(noz["nozzle_diameter"])} {L}'),
                       *([('Stress concentration factor, k<sub>tn</sub>', fv(noz.get('scf', 1.0)))] if noz['loading'] == 'membrane' else [])]
    emb = request.get('embedded')
    if emb:
        drop = ('Assessment pressure',) + (('Inside diameter (corroded)',) if emb['component'] == 'plate' else ())
        rows = [r for r in rows if r[0] not in drop]
        rows = [(('Flaw depth, a', f'2a = {fv(2*i["depth"])} {L} (half-height a = {fv(i["depth"])} {L})') if r[0] == 'Flaw depth, a' else
                 ('Crack surface', 'Embedded') if r[0] == 'Crack surface' else
                 ('Crack geometry', 'Embedded Crack, ' + ('Infinite Length' if emb['shape'] == 'infinite' else 'Elliptical Shape')) if r[0] == 'Crack geometry' else
                 ('Crack direction', {'plate': 'Flat plate', 'sphere': 'Sphere, circumferential'}.get(emb['component'], 'Cylinder, ' + emb.get('orientation', 'longitudinal'))) if r[0] == 'Crack direction' else r)
                for r in rows]
        at = rows.index(('__sub__', 'Parent Component'))
        rows[at:at] = [('Crack-centre depth from x = 0, d<sub>1</sub>', f'{fv(emb["d1"])} {L}'),
                       *([('Plate half-width, W', f'{fv(emb["half_width"])} {L}' if emb.get('half_width') else 'Infinite (f<sub>w</sub> = 1)')] if emb['component'] == 'plate' and emb['shape'] == 'elliptical' else [])]
    plt = request.get('plate')
    if plt:
        rows = [r for r in rows if r[0] not in ('Assessment pressure', 'Inside diameter (corroded)')]
        rows = [(('Crack direction', 'Flat plate') if r[0] == 'Crack direction' else ('Crack surface', 'Through wall' if plt['shape'] == 'through_wall' else 'Surface') if r[0] == 'Crack surface' else r) for r in rows]
        at = rows.index(('__sub__', 'Parent Component'))
        rows[at:at] = [('Plate half-width, W', f'{fv(plt["half_width"])} {L}' if plt.get('half_width') else 'Infinite (f<sub>w</sub> = 1)'),
                       *([('Bending restraint', text(plt.get('restraint', 'pin_jointed').replace('_', ' ')))] if plt['shape'] == 'semi_elliptical' else [])]
    if circ:
        F, Mu = ('N', 'N·mm') if u['si'] else ('lbf', 'lbf·in')
        at = rows.index(('__sub__', 'Parent Component'))
        rows[at:at] = [('Net-section axial force, F', f'{fv(circ.get("axial_force", 0.0))} {F}'),
                       *([('Net-section moment, M', f'{fv(circ.get("moment", 0.0))} {Mu}')] if circ['shape'] == '360' else
                         [('Net-section moments, M<sub>x</sub> / M<sub>y</sub>', f'{fv(circ.get("moment_x", 0.0))} / {fv(circ.get("moment_y", 0.0))} {Mu}')])]
    return band('API 579-1, 2021 Edition Part 9, Level 2 Crack-Like Flaw Assessment', rows)


def stress_table(record, u):
    request, result = record['request'], record['result']
    i = request['inputs']
    s = i['primary_stress']
    profiles = result.get('stress_profiles') or {}
    method = result.get('method')
    circ = request.get('circumferential')
    sph = request.get('sphere')
    pressure_template = method in ('KCSCLE1', 'KCSCLL1') or (result.get('primary_loading') or {}).get('equation') == '9B.159'
    if sph:
        pressure_template = sph['loading'] == 'pressure'
        if sph['loading'] == 'membrane_bending':
            circ = None
            s = [0.0]*5
            primary_sph = f'Membrane σ<sub>m</sub> = {fv(sph.get("membrane_stress", 0))}, bending σ<sub>b</sub> = {fv(sph.get("bending_stress", 0))} {u["stress"]} · {text(sph.get("stress_source", ""))}'
        else:
            s = sph.get('stress') or [0.0]*5
    if circ:
        s = circ.get('axial_stress') or [0.0]*5
        pressure_template = circ['loading'] == 'pressure'
    noz = request.get('nozzle')
    bar = request.get('bar')
    rng = request.get('ring')
    fwj = request.get('fillet')
    plt = request.get('plate') or request.get('embedded')
    if fwj:
        primary = (f'Membrane σ<sub>m</sub> = {fv(fwj.get("membrane_stress", 0))}, bending σ<sub>b</sub> = {fv(fwj.get("bending_stress", 0))} {u["stress"]} at the tee joint '
                   f'(weld-toe factors from Table 9B.22) · {text(fwj.get("stress_source", ""))}')
    elif rng:
        primary = (f'Internal pressure {fv(i["pressure"])} {u["stress"]} through Table 9B.21 Mp; ring surface stresses σ<sub>s,ID</sub> = {fv(rng.get("stress_id", 0))}, '
                   f'σ<sub>s,OD</sub> = {fv(rng.get("stress_od", 0))} {u["stress"]} for σ<sub>ref</sub> · {text(rng.get("stress_source", ""))}')
    elif bar:
        sol = result.get('bar_solution') or {}
        primary = (f'Membrane σ<sub>m</sub> = {fv(sol.get("membrane_stress", bar.get("membrane_stress", 0)))}, outer-fibre bending σ<sub>b</sub> = {fv(sol.get("bending_stress", bar.get("bending_stress", 0)))} {u["stress"]}'
                   + (' (from F and M)' if bar['loading'] == 'force_moment' else '') + f' · {text(bar.get("stress_source", ""))}')
    elif noz:
        ns = noz.get('stress') or [0.0]*4
        primary = (f'Nominal membrane stress σ<sub>nom</sub> = {fv(noz.get("nominal_stress", 0))} {u["stress"]} with k<sub>tn</sub> = {fv(noz.get("scf", 1.0))} · {text(noz.get("stress_source", ""))}'
                   if noz['loading'] == 'membrane' else
                   f'Cubic along the bisector from the corner (σ<sub>0</sub> = {fv(ns[0])} {u["stress"]}, σ<sub>1</sub> = {fv(ns[1])} {u["stress"]}/{u["length"]}, '
                   f'σ<sub>2</sub> = {fv(ns[2])} {u["stress"]}/{u["length"]}<sup>2</sup>, σ<sub>3</sub> = {fv(ns[3])} {u["stress"]}/{u["length"]}<sup>3</sup>) · {text(noz.get("stress_source", ""))}')
    elif plt:
        ps = plt.get('stress') or [0.0]*5
        primary = (f'Membrane σ<sub>m</sub> = {fv(plt.get("membrane_stress", 0))}, bending σ<sub>b</sub> = {fv(plt.get("bending_stress", 0))} {u["stress"]} · {text(plt.get("stress_source", ""))}'
                   if plt['loading'] == 'membrane_bending' else
                   f'4th Order Polynomial from the cracked surface (σ<sub>0</sub> = {fv(ps[0])}, σ<sub>1</sub> = {fv(ps[1])}, σ<sub>2</sub> = {fv(ps[2])}, '
                   f'σ<sub>3</sub> = {fv(ps[3])}, σ<sub>4</sub> = {fv(ps[4])}) {u["stress"]} · {text(plt.get("stress_source", ""))}')
    elif sph:
        primary = (f'Sphere internal pressure {fv(i["pressure"])} {u["stress"]} (Pm, Pb from Eqs. 9C.109/9C.110)' if pressure_template else
                   primary_sph if sph['loading'] == 'membrane_bending' else
                   f'4th Order Polynomial from the cracked surface (σ<sub>0</sub> = {fv(s[0])}, σ<sub>1</sub> = {fv(s[1])}, σ<sub>2</sub> = {fv(s[2])}, '
                   f'σ<sub>3</sub> = {fv(s[3])}, σ<sub>4</sub> = {fv(s[4])}) {u["stress"]} · {text(sph.get("stress_source", ""))}')
    else:
        primary = (f'Axial stress from pressure and net-section loads (p = {fv(i["pressure"])} {u["stress"]})' if circ and pressure_template else
               f'Axial stress, 4th Order Polynomial from the cracked surface (σ<sub>0</sub> = {fv(s[0])}, σ<sub>1</sub> = {fv(s[1])}, σ<sub>2</sub> = {fv(s[2])}, '
               f'σ<sub>3</sub> = {fv(s[3])}, σ<sub>4</sub> = {fv(s[4])}) {u["stress"]} · {text(circ.get("stress_source", ""))}' if circ else
               f'Internal pressure {fv(i["pressure"])} {u["stress"]}' if pressure_template else
               f'4th Order Polynomial (σ<sub>0</sub> = {fv(s[0])}, σ<sub>1</sub> = {fv(s[1])}, σ<sub>2</sub> = {fv(s[2])}, '
               f'σ<sub>3</sub> = {fv(s[3])}, σ<sub>4</sub> = {fv(s[4])}) {u["stress"]}')
    rows = [('__sub__', 'Primary Stress Profile'), ('Input type', primary),
            ('Crack-face pressure, p<sub>c</sub>', f'{fv((result.get("primary_loading") or {}).get("crack_face_pressure", 0))} {u["stress"]}')]
    for title, key in (('Secondary Stress Profile', 'secondary'), ('Residual Stress Profile', 'residual')):
        p = profiles.get(key) or {}
        rows += [('__sub__', title), *profile_basis_rows(key, p, u, welded=request_is_welded(request))]
    return band('Stress Profiles', rows)


def level3_blocks(result, u):
    """0.90.0: the Level 3 record (9.4.4) and the Method D ductile tearing series (Figure 9.20)."""
    blocks = []
    l3 = result.get('level3')
    if l3:
        un = l3['uncertainty']
        rows = [('Method (9.4.4.1)', text(l3['method_text'])),
                ('Uncertainty treatment (9.4.4.2)', text(un['approach'].replace('_', ' ')) + ' — ' + text(un['reference'])
                 + (f' · saved study {text(un["study_id"])}' if un.get('study_id') else '')),
                ('Documentation (9.4.4.3)', text(l3['documentation']))]
        for m, why in l3['not_available'].items():
            rows.append((f'Method {m}', '<span class="na">Not available: ' + text(why) + '</span>'))
        if l3.get('method_note'):
            rows.append(('Method note', text(l3['method_note'])))
        if l3.get('method_e_procedure'):
            rows.append(('Method E procedure and result (9.4.4.1(e))', text(l3['method_e_procedure'])))
        rows.append(('__note__', text(l3['note'])))
        blocks.append(band('Level 3 Assessment (9.4.4)', rows))
    mc = result.get('method_c')
    if mc:                                   # 0.99.22 (EDR-H61): Method C, Annex 9G.4.2
        op = mc['operating']
        rows = [('Elastic K per unit primary stress (STEP 5)', f'{fv(mc["k_elastic_per_stress"])} from the first {mc["elastic_steps"]} load steps'),
                ('K<sub>r</sub> at L<sub>r</sub> = 1 (Eq. 9G.4)', fr(mc['kr_at_unit_lr'])),
                ('Stress at L<sub>r</sub> = 1; F<sub>ref</sub> (Eqs. 9G.5/9G.6)', f'{fv(mc["stress_at_unit_lr"])}; F<sub>ref</sub> = {fr(mc["f_ref"])}'),
                ('Operating point (STEPs 9–13, Eq. 9G.7)', f'L<sub>r</sub> = {fr(op["lr"])}, K<sub>I</sub><sup>P</sup> = {fv(op["kp"])}, K<sub>I</sub><sup>SR</sup> = {fv(op["ksr"])} {text(mc["k_unit"])}, '
                                                          f'Φ = {fr(op["phi"])} ({text(op["xi_source"])}), K<sub>r</sub> = {fr(op["kr"])}'),
                ('Against the J-based FAD', ('<span class="na">Not evaluated</span> — ' + text(mc.get('data_note', '')) if op['within_envelope'] is None else
                                             ('<span class="ok">Inside</span>' if op['within_envelope'] else '<span class="warn">Outside</span>')
                                             + (f' (K<sub>r</sub> limit {fr(op["kr_limit"])})' if op.get('kr_limit') is not None else ' (beyond the cut-off)'))),
                ('Finite element basis', text(mc['source']) + (' · K<sub>I</sub><sup>SR</sup>: ' + text(mc['k_sr_source']) if mc.get('k_sr_source') else '')),
                ('__note__', text(mc['note']))]
        blocks.append(band('J-Based FAD, Level 3 Method C (Annex 9G.4.2)', rows))
        chart = fad_chart([{'label': 'Operating point', 'marker': 'square', 'color': BASE_COLOR, 'points': [(op['lr'], op['kr'], None)]}],
                          lr_max=mc['lr_max'], title='J-based FAD (Method C)', curve=mc['fad_curve'], curve_label='Annex 9G J-based curve')
        blocks.append(figure_block('J-Based FAD, Figure 9G.7(c)', chart, 'FAD built from the finite element J results; a numerical comparison only.', 540*400/620, cls='fad'))
    t = result.get('ductile_tearing')
    if t:
        jr = t['jr_curve']; L = t['length_unit']; K = t['k_unit']
        head = [('J-R curve', f'{text(jr["source"])}: C<sub>R</sub> = {fv(jr["c_r"])}, n<sub>R</sub> = {fv(jr["n_r"])}'
                 + (f', J<sub>i</sub> = {fv(jr["j_initiation"])} {text(jr["j_unit"])}' if jr.get('j_initiation') else '') + f' · {text(jr["equation"])}'),
                ('Conversion', f'{text(t["conversion"])} with E = {fv(t["modulus"])} {u["stress"]}, ν = {fv(t["poisson"])}'),
                ('FAD', text(t['fad'])),
                *([('Extension applied to', text(t['extension_applied_to']))] if t.get('extension_applied_to') else []),
                ('Outcome', f'<b>{text(t["outcome"].replace("_", " "))}</b> — {text(t["outcome_text"])}'
                 + (f' Stable tearing ≈ {fv(t["stable_extension"])} {L}.' if t.get('stable_extension') else '')),
                ('Basis', text(t['basis']))]
        rows = [(fv(round(p['extension'], 6)), fv(round(p['depth'], 6)), fv(round(p['half_length'], 6)), fv(round(p['j_r'], 4)),
                 fk(p['k_mat'] if K == 'MPa√m' else p['k_mat']/1000),
                 fr(p['lr']) if p.get('lr') is not None else '—', fr(p['kr']) if p.get('kr') is not None else '—',
                 ('inside' if p.get('inside') else 'outside') if 'inside' in p else '<span class="warn">blocked</span>') for p in t['points']]
        blocks.append(band('Ductile Tearing Analysis, Level 3 Method D (9.4.4.1(d))', head))
        blocks.append(grid('Assessment Points (Figure 9.20)', (f'Δa ({L})', f'a ({L})', f'c ({L})', f'J<sub>R</sub> ({text(jr["j_unit"])})',
                                                                 f'K<sub>mat</sub> ({"MPa√m" if K == "MPa√m" else "ksi√in"})', 'L<sub>r</sub>', 'K<sub>r</sub>', 'FAD'), rows))
        # 0.99.14 (EDR-H53): Figure 9.20(a) — the locus of the tearing assessment points on the FAD of the run (numbered by Δa).
        locus = [(p['lr'], p['kr'], str(k + 1)) for k, p in enumerate(t['points']) if p.get('lr') is not None and p.get('kr') is not None]
        fad = result.get('fad') or {}
        if locus and fad:
            material = fad.get('material_curve')
            if material:
                curve, label = material['ordinates'], 'Eqs. 9.19/9.20 material curve (archived)'
            elif fad.get('curve') == 'eq_9_23':
                from .ffs.fad import fad_ordinate_923
                curve, label = [[k/120, fad_ordinate_923(k/120)] for k in range(121)], 'Eq. 9.23 (Figure 9.19 note 4)'
            else:
                curve, label = None, None
            chart = fad_chart([{'label': 'Tearing locus', 'marker': 'square', 'color': BASE_COLOR, 'points': locus}], lr_max=fad['lr_max'],
                              numbered=True, title='Ductile tearing locus (Figure 9.20)', curve=curve, curve_label=label)
            blocks.append(figure_block('Ductile Tearing Locus, Figure 9.20(a)', chart,
                                       'Assessment points 1, 2, … at a + Δa (and c + Δa where the extension is applied to the length) with K<sub>mat</sub> '
                                       'from the J-R curve; the outcome is read as in Figure 9.20(b). A numerical comparison only.', 540*400/620, cls='fad'))
        if jr.get('note'):
            blocks.append(note(text(jr['note'])))
    return blocks


def solution_selection_blocks(result):
    """0.88.0: the declaration, the chosen Annex 9B/9C route, the alternatives and the Annex 9D clause the declaration points to."""
    ss = result.get('solution_selection')
    if not ss:
        return []
    d = ss['declaration']
    decl = ', '.join(f'{k.replace("_", " ")} {str(v).replace("_", " ")}' for k, v in d.items() if v is not None)
    sol = '; '.join(f'{text(s["code"])} ({text(s["clause"] or "—")})' + (f' with {text(s["reference_stress"]["code"])} ({text(s["reference_stress"]["clause"])})'
                                                                          if s.get('reference_stress') else '') for s in ss['chosen']['solutions'])
    rows = [('Declaration', text(decl)), ('Chosen route', f'{text(ss["chosen"]["title"])} — {sol}'),
            ('Solution used by this run', text(ss['solution_used']) + ('' if ss['solution_consistent'] else ' <span class="warn">(differs from the chosen route\'s solution)</span>')),
            ('Reason for the choice', text(ss['reason']))]
    for a in ss['alternatives']:
        rows.append((f'Alternative · {text(a["title"])}', f'{text(", ".join(a["solutions"]) or "—")} · {text(a["status"].replace("_", " "))}' + (f' — {text(a["note"])}' if a.get('note') else '')))
    res = ss['residual']
    rows.append(('Annex 9D residual stress for the declared joint', text(res['text']) + (
        '' if ss.get('residual_matches') is None else ' — the run\'s Annex 9D profile matches' if ss['residual_matches'] else ' — <span class="warn">the run\'s Annex 9D profile does not match</span>')))
    if ss.get('comparison'):
        rows.append(('__note__', text(ss['comparison'])))
    rows.append(('__note__', 'The guide lists the Annex 9B solutions of this product for the declaration; the engineer chooses. Solution titles and clauses '
                             'are taken from the coverage inventory (guide ' + text(ss['guide_version']) + ').'))
    return [band('Solution Selection (Annex 9B/9C, 9D)', rows)]


def load_case_blocks(result, u):
    """0.87.0: the Load Cases table after the STEP 1 operating conditions; the governing case is marked."""
    lc = result.get('load_cases')
    if not lc:
        return []
    gov = (lc.get('governing') or {}).get('index')
    rows = []
    for i, c in enumerate(lc['cases']):
        ov = c.get('overrides') or {}
        what = ', '.join(f'{k.replace("_", " ")} {fv(v) if not isinstance(v, list) else "[" + ", ".join(fv(x) for x in v) + "]"}' for k, v in ov.items()) or 'entered inputs'
        rows.append(((f'<b>{text(c["label"])}</b>' + (' · governing' if i == gov else '')), what,
                     fr(c['lr']) if c.get('lr') is not None else '—', fr(c['kr']) if c.get('kr') is not None else '—',
                     fr(c['utilisation']) if c.get('utilisation') is not None else '—',
                     text(c['status'].replace('_', ' ')) if c.get('status') else '—'))
    blocks = [grid('Load Cases (9.4.3.2 STEP 1)', ('Case', 'Changes from the base case', 'L<sub>r</sub>', 'K<sub>r</sub>', 'FAD utilisation', 'Envelope'), rows,
                   sub=f'Basis: {text(lc["basis"])}')]
    note_text = text(lc['rule']) + ' ' + text(lc['note'])
    if lc.get('blocked'):
        note_text += ' Blocked cases: ' + '; '.join(f'{text(c["label"])} — {text(c["blocked"])}' for c in lc['cases'] if c.get('blocked')) + '.'
    blocks.append(note(note_text))
    return blocks


def strength_rows(request, result, u):
    """STEP 3 (9.3.5.1): yield strength as entered; tensile strength when recorded with the FAD cut-off basis."""
    i = request['inputs']
    fad = result.get('fad') or {}
    rows = [('Yield strength at assessment temperature, σ<sub>ys</sub>', f'{fv(i["yield_strength"])} {u["stress"]}')]
    ref = result.get('material_reference')
    if ref:
        rows.append(('Material (library, 2E.2.1)', f'{text(ref["name"])}' + (f' · {text(ref["specification"])}' if ref.get('specification') else '')
                     + f' · revision {ref["revision"]} · {text(ref["provenance"])}'))
        rows.append(('Library yield strength at T', f'{fv(ref["library_yield_strength"])} {u["stress"]}'
                     + (' — <span class="warn">edited: the entered value above governs</span>' if ref['yield_edited'] else ' — applied as entered')))
        if ref.get('library_tensile_strength'):
            rows.append(('Library tensile strength at T', f'{fv(ref["library_tensile_strength"])} {u["stress"]}'
                         + (' — <span class="warn">edited: the recorded value governs</span>' if ref['tensile_edited'] else ' — applied as recorded')))
    uts = fad.get('tensile_strength') or (request.get('fad') or {}).get('tensile_strength')
    basis = fad.get('lr_max_basis', 'entered')
    if uts:
        rows.append(('Tensile strength at assessment temperature, σ<sub>uts</sub>', f'{fv(uts)} {u["stress"]}'))
        if basis == 'flow_stress':
            rows.append(('Flow stress σ<sub>f</sub> = (σ<sub>ys</sub> + σ<sub>uts</sub>)/2 and L<sub>r,max</sub> = σ<sub>f</sub>/σ<sub>ys</sub> (Figure 9.19 note 2(e))',
                         f'{fv(round((i["yield_strength"] + uts)/2, 4))} {u["stress"]}; {fr((i["yield_strength"] + uts)/(2*i["yield_strength"]))}'))
    elif basis == 'entered':
        rows.append(('Tensile strength', '<span class="warn">Not recorded. STEP 3 asks for yield and tensile strength; the L<sub>r</sub> cut-off '
                     f'of this record is the entered value {fr(fad.get("lr_max", 1.0))} (STEP 12.1) — record the material class or the tensile '
                     'strength to set it by Figure 9.19 note 2.</span>'))
    else:
        rows.append(('Tensile strength', f'Not used: the L<sub>r</sub> cut-off follows the material class ({text(basis.replace("_", " "))}, Figure 9.19 note 2).'))
    return rows


def flaw_dimension_blocks(request, result, u, basis=None):
    """STEP 5 (9.3.6): the flaw dimensions used by the solution, as entered, with the inspection evidence recorded."""
    i = request['inputs']
    basis = basis or {}
    L = u['length']
    sel = run_selection(request, result)
    # 0.99.12 (Codex R-27, EDR-H51): every through-wall representation (the hole solutions name theirs tc1/tc2), so a blank unused depth is
    # never formatted.
    through = sel['shape'] == 'through_wall' or request_through_wall(request)
    rows = []
    if not through:
        rows.append(('Flaw depth, a', f'{fv(i["depth"])} {L}'))
    if sel['shape'] == 'infinite':
        rows.append(('Flaw length', 'Infinite (continuous)'))
    elif sel['shape'] == '360' or (sel.get('component') == 'sphere' and sel['shape'] == '360'):
        rows.append(('Flaw length', '360° (full circumference)'))
    elif i['half_length'] is None:
        rows.append(('Flaw length, 2c', qty(None, L)))
    else:
        rows.append(('Flaw length, 2c', f'{fv(2*i["half_length"])} {L}'))
        if not through:
            rows.append(('Aspect ratio a/c; depth ratio a/t', f'{fr(i["depth"]/i["half_length"])}; {fr(i["depth"]/i["thickness"])}'))
    rows.append(('Assessment thickness, t', f'{fv(i["thickness"])} {L}'))
    ch = result.get('characterization')
    if ch:
        rows.append(('Characterization (9.3.6)', text(ch.get('summary') or ch.get('note') or 'Recorded with the run')))
    evidence = (basis.get('inspection_source') or '').strip()
    rows.append(('Inspection and sizing evidence', text(evidence) if evidence else
                 '<span class="warn">No inspection evidence recorded — STEP 5 takes the flaw dimensions from inspection data (9.3.6); engineering review.</span>'))
    return [step(5), band('Crack-Like Flaw Dimensions', rows)]


WELD_NAMES = {'longitudinal_seam': {'cylinder': 'longitudinal seam', 'sphere': 'meridional (seam) weld', 'storage_tank': 'vertical course weld'},
              'circumferential_girth': {'cylinder': 'circumferential girth weld', 'sphere': 'circumferential weld', 'storage_tank': 'horizontal course weld'},
              'repair': 'repair weld', 'corner_joint': 'nozzle corner joint', 'branch_connection': 'piping branch connection',
              'tee_joint': 'full-penetration or fillet weld at a tee joint'}


def request_through_wall(request):
    """The archived request's crack is through the wall in any representation (dict form of engine.through_wall_selected)."""
    if request.get('crack_type') == 'through_wall':
        return True
    if any((request.get(k) or {}).get('shape') == 'through_wall' for k in ('circumferential', 'sphere', 'plate')):
        return True
    return (request.get('hole') or {}).get('shape') in ('tc1', 'tc2')


def request_is_welded(request):
    """Whether the assessed flaw sits at a welded joint by construction: the bar and bolt solutions are the only unwelded geometries."""
    return request.get('bar') is None


def profile_basis_rows(key, p, u, *, welded=True):
    """STEP 2 rows stating what the residual or secondary profile is and where it comes from (9.3.4.3(c): Annex 9D for welds)."""
    S = u['stress']
    mode = p.get('mode', 'uniform' if key == 'residual' else 'none')
    coeffs = p.get('coefficients') or []
    poly = ('Coefficients σ<sub>0</sub>…σ<sub>4</sub>', ', '.join(fv(round(v, 6)) for v in coeffs) + f' {S}')
    if mode == 'none':
        return [('Input type', 'None'), ('Basis', 'No secondary stress supplied.')]
    if mode == 'uniform':
        rows = [('Input type', 'Uniform'), ('Uniform stress', f'{fv(coeffs[0] if coeffs else 0)} {S}')]
        if key == 'residual':
            if p.get('sourced'):
                rows.append(('Basis', text(p.get('source', ''))))
            elif not welded:
                rows.append(('Basis', 'Supplied value; the bar and bolt solutions have no weld joint, so Annex 9D does not apply. The basis is the assessment record.'))
            elif coeffs and coeffs[0]:
                rows.append(('Basis', '<span class="warn">Supplied value. 9.3.4.3(c) determines residual stress at a weld by Annex 9D; this value is not an Annex 9D distribution — its basis in the assessment record requires engineering review.</span>'))
            else:
                rows.append(('Basis', '<span class="warn">Zero residual stress supplied. 9.3.4.3(c) requires the welding residual stress per Annex 9D unless the flaw is remote from all welds — engineering review.</span>'))
        return rows
    if mode == 'polynomial':
        rows = [('Input type', '4th Order Polynomial'), poly, ('Coordinate', text(p.get('coordinate', ''))),
                ('Basis', text(p['source']) if p.get('source') else '<span class="warn">No source recorded — engineering review.</span>')]
        if p.get('basis'):   # 0.98.13: the 9D.2.7 / 9D.2.8 route of an alternative residual stress distribution
            rows.append((f"Annex 9D route ({p.get('basis_clause', '')})", text(p['basis'].replace('_', ' ')) + ' · ' + text(p.get('basis_note', ''))))
            for g in p.get('simulation_guidance') or []:   # 0.98.14: the 9D.13 conditions of a simulation-based distribution
                rows.append((f"9D.13 condition ({g['clause']})", text(g['statement'])))
        return rows
    if mode == 'weld_9_5':
        return [('Input type', 'Example 9.5 weld branch (as-welded longitudinal seam, parallel flaw)'),
                ('Uniform maximum, 1.230·σ<sub>ys</sub><sup>r</sup> × attenuation', f'{fv(round(p.get("maximum_stress", 0)*p.get("attenuation", 1), 4))} {S}'),
                ('σ<sub>ys</sub><sup>r</sup> = weld yield + 10 ksi (9D.3.3)', f'{fv(round(p.get("residual_yield_strength", 0), 4))} {S}'),
                ('Distance / weld width, attenuation', f'{fr(p.get("distance_over_width", 0))}, {fr(p.get("attenuation", 1))} (9D.24)'),
                ('Basis', text(p.get('source', '')) + (' · ' + text(p['applicability_note']) if p.get('applicability_note') else ''))]
    if mode == 'annex_9d':
        d = p.get('annex_9d') or {}
        weld = d.get('weld', '')
        name = WELD_NAMES.get(weld, weld)
        if isinstance(name, dict):
            name = name.get(d.get('shell') or 'cylinder', name['cylinder'])
        if weld == 'tee_joint':
            name += f' · {text((d.get("tee_member") or "main_plate").replace("_", " "))}'
        if d.get('direction'):
            name += f' · residual stress {text(d["direction"])} to the weld'
        if d.get('corner_direction'):
            name += f' · {text(d["corner_direction"])} to the weld seam, flaw in the {text((d.get("corner_member") or "shell").replace("_", " "))}'
        if d.get('heat_input'):
            name += f' · {text(d["heat_input"])} heat input ({text(d.get("heat_input_note", ""))})'
        condition = ('Uniform PWHT per the original construction code (9D.4.1)' if d.get('condition') == 'pwht_uniform' else 'As-welded')
        rows = [('Input type', 'Annex 9D through-thickness distribution (9.3.4.3(c))'),
                (f'Clause {text(d.get("clause", ""))}', text(name)),
                ('Equations', text(', '.join(d.get('equations', [])))),
                *([('Figures cited by the clause (not reproduced)', text('; '.join(f"Figure {f['id']} - {f['title']} ({f['role']}; PDF {f['pdf_page']})" for f in d['figures'])))]
                  if d.get('figures') else []),   # 0.99.77 (F2-5b)
                ('Residual yield strength, σ<sub>ys</sub><sup>r</sup>', f'{fv(round(d.get("residual_yield_strength", 0), 4))} {S} · {text(d.get("yield_equation", ""))}'),
                ('Weld condition', condition)]
        if 'sigma_i' in d:
            rows.append(('σ<sub>i</sub><sup>r</sup>, σ<sub>m</sub><sup>r</sup>, σ<sub>o</sub><sup>r</sup> (Eqs. 9D.51–9D.57, t* = {:.4g} mm)'.format(d.get('t_star_mm', 0)),
                         f'{fv(round(d["sigma_i"], 4))}, {fv(round(d["sigma_m"], 4))}, {fv(round(d["sigma_o"], 4))} {S}'))
        if 'beta' in d:
            rows.append(('β (Eqs. 9D.61–9D.63, t* = {:.4g} mm)'.format(d.get('t_star_mm', 0)), fr(d['beta'])))
        if 'inside_value' in d:
            rows.append(('σ<sub>i</sub><sup>r</sup>, σ<sub>o</sub><sup>r</sup> (Eqs. 9D.15–9D.19, t* = {:.4g} mm)'.format(d.get('t_star_mm', 0)),
                         f'{fv(round(d["inside_value"], 4))}, {fv(round(d["outside_value"], 4))} {S}'))
        att = d.get('attenuation_note', '')
        if d.get('distance') is not None:
            att = f'y = {fv(d["distance"])} {u["length"]}' + (f', w = {fv(d["weld_width"])} {u["length"]}' if d.get('weld_width') is not None else '') + ' · ' + att
        rows.append(('Attenuation', text(att)))
        if d.get('pressure_test'):
            ptd = d['pressure_test']
            rows.append(('Pressure-test reduction (9D.4.2)', f'factor {fr(ptd["factor"])} on the as-welded distribution · flaw formed {text(ptd["flaw_timing"].replace("_", " "))} · '
                         f'basis: {text(ptd["basis"])} · <span class="warn">quantified by the user; engineering review</span>'))
        rows.append(('Coordinate', text(p.get('coordinate', '')) + (' Datum: ' + text(d['datum_note']) if d.get('datum_note') else '')
                     + (' Reference side: ' + text(d['reference_surface']) + '.' if d.get('reference_surface') else '')))
        rows.append(poly)
        if d.get('fit_note'):
            rows.append(('Polynomial fit', text(d['fit_note'])))
        if 'equivalent_membrane' in d:
            rows.append(('Equivalent membrane, bending (Eqs. 9B.4/9B.5)', f'{fv(round(d["equivalent_membrane"], 4))}, {fv(round(d["equivalent_bending"], 4))} {S}'))
        if d.get('pad_note'):
            rows.append(('Note', text(d['pad_note'])))
        rows.append(('Basis', text(p.get('source', '')) + (' · ' + text(p['applicability_note']) if p.get('applicability_note') else '')))
        rows.append(('Source pages', 'Supplied 2021 Annex 9D, PDF ' + ', '.join(str(n) for n in d.get('source_pdf_pages', []))))
        return rows
    rows = [('Input type', text(mode.replace('_', ' ').capitalize()))]
    if coeffs:
        rows.append(poly)
    return rows


def primary_profile_blocks(record, u):
    """STEP 2: how σ0–σ4 were built (9B.2.2.2/9B.2.2.3), as recorded and re-derived by the engine."""
    pp = record['result'].get('primary_profile')
    if not pp:
        return []
    i = record['request']['inputs']
    st = u['stress']
    rows = []
    if pp['method'] == 'lame':
        ri, t, p = i['inside_radius'], i['thickness'], i['pressure']
        ro = ri + t
        rows += [('σ<sub>θ</sub>(r) = pR<sub>i</sub><sup>2</sup>/(R<sub>o</sub><sup>2</sup> − R<sub>i</sub><sup>2</sup>)·(1 + R<sub>o</sub><sup>2</sup>/r<sup>2</sup>), r = R<sub>i</sub> + x '
                  '(elastic thick-wall hoop stress)', '9B.2.2.2'),
                 (f'σ<sub>θ</sub>(r) = {fi(p)}·{fi(ri)}<sup>2</sup>/({fi(ro)}<sup>2</sup> − {fi(ri)}<sup>2</sup>)·(1 + {fi(ro)}<sup>2</sup>/r<sup>2</sup>), sampled at {pp["points"]} points', '')]
    elif pp['method'] == 'membrane_bending':
        rows += [('σ(x) = σ<sub>m</sub> + σ<sub>b</sub>·(1 − 2x/t), x from the cracked surface, tension at the cracked surface positive: '
                  'σ<sub>0</sub> = σ<sub>m</sub> + σ<sub>b</sub>, σ<sub>1</sub> = −2σ<sub>b</sub>, σ<sub>2</sub> = σ<sub>3</sub> = σ<sub>4</sub> = 0 (owner decision, EDR-H99)', '9B.2.2.3'),
                 (f'σ<sub>m</sub> = {fv(pp["membrane_stress"])} {st}, σ<sub>b</sub> = {fv(pp["bending_stress"])} {st}', '')]
    else:
        lo, hi = pp['coverage']
        rows.append((f'{pp["points"]} through-wall stress points, x/t = {lo:.4g} to {hi:.4g} from the inside surface', '9B.2.2.2'))
    c = pp['coefficients']
    rows += [('Least-squares fit of σ(x) = σ<sub>0</sub> + σ<sub>1</sub>(x/t) + σ<sub>2</sub>(x/t)<sup>2</sup> + σ<sub>3</sub>(x/t)<sup>3</sup> + σ<sub>4</sub>(x/t)<sup>4</sup> over 0 ≤ x/t ≤ 1', '9B.3'),
             (f'σ<sub>0</sub> … σ<sub>4</sub> = {", ".join(fv(round(v, 4)) for v in c)}', st),
             ('Fit error: rms / maximum (share of the peak stress)', f'{fs(pp["rms_error"])} / {fs(pp["max_abs_error"])} {st} ({100*pp["max_rel_error"]:.3g} %)')]
    if pp.get('membrane_check'):
        mc = pp['membrane_check']
        rows.append(('Membrane check: P<sub>m</sub> of the fit vs pR<sub>i</sub>/t (exact Lamé mean)', f'{fs(mc["pm_fit"])} vs {fs(mc["p_ri_over_t"])} {st}'))
    rows.append(('The recorded basis reproduces the σ<sub>0</sub>–σ<sub>4</sub> used in this run',
                 '<span class="ok">Yes</span>' if pp.get('matches_inputs') else '<span class="warn">No — coefficients edited after building</span>'))
    if pp.get('source'):
        rows.append(('__note__', 'Source: ' + text(pp['source'])))
    rows += [('__note__', text(n)) for n in pp.get('notes', [])]
    return [eqs('Primary Stress Profile Fit, 9B.2.2.3', rows, sub='Fourth-order polynomial obtained by curve-fitting the general stress distribution')]


def summary(record, u, studies_link=None):
    result = record['result']
    fad = result.get('fad') or {}
    screening = result.get('applicability') or {}
    bf = (result.get('component') or {}).get('brittle_fracture')
    rows = []
    if bf:
        conv = (lambda f: (f-32)*5/9) if u['si'] else (lambda f: f)
        rows.append(('Minimum allowable temperature (MAT), Part 3', f'{ft(conv(bf["mat"]))} {u["temperature"]}' if bf['mat'] is not None else _nr('')))
        rows.append(('Part 3 brittle fracture assessment', ('<span class="ok">CET ≥ MAT (numerical)</span>' if bf['satisfied'] else
                                                            '<span class="warn">CET below MAT or MAT not determined</span>') + f' · CET {ft(conv(bf["cet"]))} {u["temperature"]}'))
    else:
        rows.append(('Part 3 brittle fracture assessment', '<span class="na">Not recorded for this run</span>'))
    rows.append(('Load ratio, L<sub>r</sub>', fr(result['lr'])))
    for p in fad.get('points', []):
        name = 'deepest point' if len(fad['points']) == 1 else f'crack {p["position"]}'
        rows.append((f'Toughness ratio at {name}', ('—' if p['kr'] is None else fr(p['kr'])) + ' · ' + status_word(p.get('within_envelope'))))
    interior = interior_point(fad)
    if interior:                                                      # 0.99.41 (R-52)
        rows.append((f'Toughness ratio at the crack-front interior maximum (φ = {fr(interior["angle"])}°)', fr(interior['kr']) + ' · ' + status_word(interior['within_envelope'])))
    rl = result.get('remaining_life')
    if rl:
        s6 = rl['steps']['step_6']
        rows.append((f'Remaining life, 9.5.1 ({text(rl["mechanism_name"].lower())}, numerical)',
                     f'{fl(s6["life"])} {rl["life_unit"]} · {text(s6["status"].replace("_", " "))}'))
    rows += [('Applicability screening', text(screening.get('status', 'not recorded').replace('_', ' ').capitalize())),
             ('Fitness-for-service disposition', '<span class="warn">Not evaluated</span> — engineering review required')]
    flags = review_flags(record.get('request') or {}, (record.get('context') or {}).get('basis') or {})
    rows.append(('Review flags', ('<span class="ok">None: every STEP input carries a recorded basis</span>' if not flags else
                                  '<span class="warn">' + str(len(flags)) + ' open</span> — ' + '; '.join(f'STEP {f["step"]}: {text(f["title"])}' for f in flags))))
    if studies_link:
        rows += [('__sub__', 'Parametric Study / Sensitivity Analysis'), studies_link]
    return band('Results Summary', rows)


PROTOTYPE_HTML = ('<div class="prototype"><b>Engineering calculation package — fitness-for-service acceptance NOT EVALUATED.</b> '
                  'Numerical Level 2 steps for the selected solution branch, with Annex 2C and Part 3 checks where recorded. Code applicability, '
                  'inspection basis and engineering review remain the responsibility of the assessing engineer.</div>')
PROTOTYPE_BLOCK = Html(PROTOTYPE_HTML, 72)


def growth_chart(rl):
    """a and c against life, from the recorded history (inline SVG)."""
    h = [r for r in rl['history'] if 'a' in r]
    W, H, L, R, T, B = 620, 300, 64, 64, 22, 44
    xs = [r['cycles'] for r in h] or [0.0]
    xmax = max(xs) or 1.0
    amax = max(r['a'] for r in h)*1.1
    cmax = max(r['c'] for r in h)*1.1
    x = lambda v: L + (W - L - R)*v/xmax
    ya = lambda v: H - B - (H - T - B)*v/amax
    yc = lambda v: H - B - (H - T - B)*v/cmax
    line = lambda f, key: ' '.join(f'{x(r["cycles"]):.1f},{f(r[key]):.1f}' for r in h)
    ticks = ''.join(f'<line x1="{x(xmax*k/4):.1f}" y1="{T}" x2="{x(xmax*k/4):.1f}" y2="{H-B}" stroke="#e1e6ec"/>'
                    f'<text x="{x(xmax*k/4):.1f}" y="{H-B+14}" text-anchor="middle" font-size="10">{fl(xmax*k/4)}</text>' for k in range(5))
    ticks += ''.join(f'<text x="{L-6}" y="{ya(amax*k/4)+3:.1f}" text-anchor="end" font-size="10" fill="#0a66ff">{amax*k/4:.4g}</text>'
                     f'<text x="{W-R+6}" y="{yc(cmax*k/4)+3:.1f}" font-size="10" fill="#c2410c">{cmax*k/4:.4g}</text>' for k in range(5))
    unit, life = rl['length_unit'], rl['life_unit']
    return (f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" font-family="{SANS}">{ticks}'
            f'<rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-B}" fill="none" stroke="#1d2c44"/>'
            f'<polyline points="{line(ya, "a")}" fill="none" stroke="#0a66ff" stroke-width="2"/>'
            f'<polyline points="{line(yc, "c")}" fill="none" stroke="#c2410c" stroke-width="2" stroke-dasharray="6 3"/>'
            f'<text x="{(W)/2}" y="{H-8}" text-anchor="middle" font-size="11">Life ({life})</text>'
            f'<text x="14" y="{H/2}" transform="rotate(-90 14 {H/2})" text-anchor="middle" font-size="11" fill="#0a66ff">Depth a ({unit})</text>'
            f'<text x="{W-12}" y="{H/2}" transform="rotate(90 {W-12} {H/2})" text-anchor="middle" font-size="11" fill="#c2410c">Half-length c ({unit}), dashed</text></svg>')


def remaining_life_blocks(result):
    rl = result.get('remaining_life')
    if not rl:
        return []
    st = rl['steps']
    unit, life_unit = rl['length_unit'], rl['life_unit']
    word = {'numerically_met': 'numerically met', 'not_met': 'not met', 'not_determined': 'not determined'}
    if rl['cyclic']:
        lw = rl['law']
        annex = lw.get('annex_law')
        law_rows = ([('Growth law (9F.5, any printed law; 0.99.11)', text(annex['law'].replace('_', ' ')) + ' (custom constants)'),
                     ('Constants', ', '.join(f'{k} = {v:.4g}' if isinstance(v, float) else f'{k} = {text(str(v))}' for k, v in annex.items() if k != 'law' and v not in (None, 0.0, 1.0, 'sweet')) + f' (rate in {lw["rate_unit"]}, K in {lw["k_unit"]})')]
                    if annex else
                    [('Growth law', text(lw['law'].replace('_', ' ')) + (f' ({text(lw["preset"].replace("_", " "))} data)' if lw['preset'] != 'custom' else ' (custom constants)')),
                     ('C, n', f'{lw["c"]:.4g} {lw["rate_unit"]}, {lw["n"]:g} (K in {lw["k_unit"]})'),
                     ('Threshold ΔK<sub>th</sub>', text(lw['threshold_mode']) + (f' = {lw["threshold"]:g} {lw["k_unit"]}' if lw['threshold_mode'] == 'constant' else ''))]) + [
                    ('Load block (cycles · f<sub>min</sub> → f<sub>max</sub>)', '; '.join(f'{s_["cycles"]:g} · {s_["min_factor"]:g} → {s_["max_factor"]:g}' for s_ in rl['loading']['steps']))]
    else:
        law_rows = []
    tl = rl.get('time_law')
    if tl:
        form = {'9F.171': 'da/dt = D<sub>1</sub>(K)<sup>n<sub>1</sub></sup>', '9F.172': 'da/dt = D<sub>2</sub>(t)<sup>n<sub>2</sub></sup>',
                '9F.173': 'da/dt = D<sub>3</sub>', '9F.174': 'da/dt = D(K)<sup>n</sup>'}[tl['equation']]
        law_rows += [(f'{form}, K<sub>th</sub> ≤ K ≤ K<sub>{"IC-H" if tl["equation"] == "9F.174" else "IC"}</sub> <i>(Eq. {tl["equation"]})</i>',
                      f'D = {tl["d"]:.4g} {tl["rate_unit"]}, n = {tl["n"]:g}'),
                     ('K<sub>th</sub>; K upper limit', f'{tl["k_threshold"]:g}; {tl["k_upper"]:.4g} {tl["k_unit"]} <span class="fineprint">({text(tl["k_upper_basis"] or "")})</span>'),
                     ('Sustained primary-load factor; elapsed time at start', f'{tl["sustained_load_factor"]:g}; {tl["elapsed_hours"]:g} h')]
        if rl.get('cycle_period_hours'):
            law_rows.append(('Duration of one load cycle (stress-corrosion term per cycle)', f'{rl["cycle_period_hours"]:g} h'))
    s6 = st['step_6']
    cmp_ = s6['comparison']
    life_text = f'{fl(s6["life"])} {life_unit}' + (f' ({s6["life_years"]:.3g} years)' if s6.get('life_years') is not None else '')
    rows = [('__sub__', 'STEP 1 – Initial flaw size'), ('Numerical FAD at the initial size', text(st['step_1']['status'].replace('_', ' '))),
            ('__note__', text(st['step_1']['note'])),
            ('__sub__', f'STEP 2 – Crack growth model ({text(st["step_2"]["mechanism"])}, {text(st["step_2"]["clauses"])})'),
            ('Data source and test basis', text(st['step_2']['data_basis'])), ('Service environment', text(st['step_2']['environment'])),
            *law_rows,
            ('__sub__', 'STEP 3 – Future operating conditions'), ('Conditions considered', text(st['step_3']['future_conditions'])),
            ('Loading model', text(st['step_3']['loading'])),
            ('__sub__', 'STEPS 4–5 – Growth increments and FAD at each size'),
            ('Initial size a, c', f'{rl["initial"]["a"]:.5g}, {rl["initial"]["c"]:.5g} {unit}'),
            ('Final size a, c', f'{rl["final"]["a"]:.5g}, {rl["final"]["c"]:.5g} {unit}'),
            ('Growth stopped', text(st['step_5']['basis'])),
            ('__sub__', 'STEP 6 – Remaining life'),
            ('Time or cycles to the limiting size', life_text + f' · {text(s6["status"].replace("_", " "))}')]
    if cmp_:
        rows.append((f'Required {fl(cmp_["required"])} × margin {cmp_["margin"]:g} = {fl(cmp_["required_with_margin"])} {life_unit}',
                     ('<span class="ok">' if cmp_['criterion'] == 'numerically_met' else '<span class="warn">') + word[cmp_['criterion']] + ' (numerical)</span>'))
    conds = s6.get('conditions')   # 0.99.20: declared STEP 6 conditions; earlier records carry conditions_not_evaluated
    rows += [(('Conditions (2)–(5), declared' if conds is not None else 'Conditions (2)–(5), not evaluated'),
              '<br>'.join((text(c_['statement']) + ' — ' + text(c_['status'].replace('_', ' '))) if isinstance(c_, dict) else text(c_)
                          for c_ in (conds if conds is not None else s6.get('conditions_not_evaluated', [])))),
             ('__sub__', 'STEP 7 – Next inspection'), ('__note__', text(st['step_7']['note']))]
    sample = rl['history'][::max(1, len(rl['history'])//10)][:10] + rl['history'][-1:]
    blocks = [Html('<p class="step">Remaining life, 9.5.1..</p>', 28), band('Remaining Life Assessment, 9.5.1.2 (recorded)', rows, sub=text(rl['level'])),
              figure_block('Crack Growth — Depth and Half-Length', growth_chart(rl),
                           f'Recorded growth from a = {rl["initial"]["a"]:.5g} {unit} to {rl["final"]["a"]:.5g} {unit}. Numerical steps only; the '
                           'remaining-life disposition is not evaluated.', 540*300/620, cls='fad'),
              grid('Recorded Growth History (selected rows)', [f'Life ({life_unit})', f'a ({unit})', f'c ({unit})', 'L<sub>r</sub>', 'K<sub>r</sub> base'],
                   [(fl(r_['cycles']), f'{r_["a"]:.5f}', f'{r_["c"]:.5f}', '—' if r_.get('lr') is None else fr(r_['lr']),
                     '—' if r_.get('kr_base') is None else fr(r_['kr_base'])) for r_ in sample]),
              note(' '.join(text(n) for n in rl['notes']) + ' Disposition: not evaluated.')]
    return blocks


def part9_scope_blocks(result):
    """0.99.15 (EDR-H54): the Part 9 scope declarations (9.1.3–9.1.6, 9.2.1, 9.2.3, 9.2.4) as checked with the run, and the basis statements."""
    app = result.get('applicability') or {}
    checks = [c for c in app.get('checks', []) if c['id'].startswith('part9_scope_')]
    if not checks and not app.get('part9_basis'):
        return []
    word = {'satisfied': '<span class="ok">Satisfied</span>', 'not_satisfied': '<span class="warn">Not satisfied</span>',
            'requires_review': '<span class="na">Requires review</span>'}
    rows = [(text(c['title']), word.get(c['status'], text(c['status'])) + ' — ' + text(c['reason'])) for c in checks]
    rows += [('__sub__', 'Basis of the Part 9 procedures')]
    rows += [(text(b['clause']), text(b['statement'])) for b in app.get('part9_basis', [])]
    return [band('Part 9 Scope and Basis (9.1, 9.2)', rows)]


def remediation_documentation_blocks(record):
    """0.99.21 (EDR-H60): remediation and monitoring (9.6, 9.7, 9.8.3, 9.8.4) and the 9.8.2(a)–(k) documentation checklist."""
    from .remediation import documentation_checklist, plans
    request, result = record.get('request') or {}, record['result']
    basis = (record.get('context') or {}).get('basis') or {}
    p = plans(request, result, basis)
    rows = [('Objective (9.6.1)', text(p['objective']))]
    rows += [(f'{text(m["clause"])} method', text(m['title']) + ' — reason: ' + (text(m['reason']) if m['documented'] else '<span class="warn">not recorded</span>')) for m in p['methods']]
    if not p['methods']:
        rows.append(('Remediation methods (9.6.2)', '<span class="na">None recorded</span>'))
    mon = p['monitoring']
    if mon:
        rows.append(('Monitoring (9.7.1)', text(' · '.join(f'{k.replace("_", " ")}: {v}' for k, v in mon.items() if v not in (None, '')))))
    mx = p['maximum_size_for_operation']
    if mx:
        rows.append(('Maximum ' + ('half-length c' if mx.get('dimension') == 'half_length' else 'depth a') + ' for continued operation (9.7.2)',
                     f'{fv(mx.get("value", mx.get("depth")))} · {text(mx["basis"])}'))
    if p['monitoring_documents_required']:
        rows += [(text(d['statement']), '<span class="ok">Recorded</span>' if d['recorded'] else '<span class="warn">Not recorded</span>') for d in p['monitoring_documents']]
    rows += [('Note', '<span class="warn">' + text(n) + '</span>') for n in p['notes']]
    blocks = [band('Remediation and In-Service Monitoring (9.6, 9.7, 9.8.3, 9.8.4)', rows)]
    chk = documentation_checklist(request, result, basis)
    word = {'calculation': '<span class="ok">From the calculation</span>', 'basis': '<span class="ok">Recorded in the basis</span>',
            'missing': '<span class="warn">Not recorded</span>', 'not_used': '<span class="na">Not used in this run</span>'}
    rows = [(f'9.8.2({r["id"]}) {text(r["title"])}', (word[r['state']] if r['applies'] else '<span class="na">Not required at this level</span>') + ' — ' + text(r['detail']))
            for r in chk['rows']]
    rows.append(('Completeness for Level ' + str(chk['level']), '<span class="ok">Complete</span>' if chk['complete'] else
                 '<span class="warn">Missing: ' + ', '.join(f'({m})' for m in chk['missing']) + '</span>'))
    rows.append(('__note__', text(chk['statement'])))
    blocks.append(band('Documentation (9.8.2)', rows))
    return blocks


def level_outcome_blocks(record):
    """0.99.18 (EDR-H57): the level's numerical criterion (STEP 12.2), the 9.4.2.4/9.4.3.6 actions and the engineer's recorded next action, and the
    9.4.3.5 limiting flaw size."""
    result = record['result']
    lo = result.get('level_outcome')
    blocks = []
    if lo:
        rows = [(f'Level {lo["level"]} numerical criterion', ('<span class="ok">Met</span>' if lo['criterion'] == 'met' else
                                                             '<span class="warn">Not met</span>' if lo['criterion'] == 'not_met' else
                                                             '<span class="na">' + text(lo['criterion'].replace('_', ' ')) + '</span>') + ' — ' + text(lo['text']))]
        rows += [(f'Point: {text(p["position"])}', f'L<sub>r</sub> = {fr(p["lr"]) if p.get("lr") is not None else "—"}, K<sub>r</sub> = {fr(p["kr"]) if p.get("kr") is not None else "—"}')
                 for p in lo['points']]
        if lo.get('comparison'):
            rows.append(('Comparison', text(lo['comparison']['note']) + ' Part 9 FAD status: ' + text(lo['comparison']['analytic_fad_status'].replace('_', ' ')) + '.'))
        if lo.get('crack_front'):
            rows.append(('Crack front', text(lo['crack_front'])))
        cf = result.get('crack_front')
        if cf:                                                     # 0.99.36 (EDR-H75): the whole-front evaluation
            g = cf.get('governing')
            rows.append(('Crack-front evaluation', (f'{len(cf["points"])} interior scan points (1° steps on 1°–89° and both endpoint neighbourhoods to 10<sup>−4</sup>°), every local maximum refined to {cf["tolerance_degrees"]}° (EDR-H82); governing: '
                                                    + ('interior point at φ = ' + fr(g['angle']) + '°' if g['location'] == 'interior' else
                                                       'deepest point (φ = 90°)' if g['location'] == 'base' else 'surface point (φ = 0°)')
                                                    + f', K<sub>r</sub> = {fr(g["kr"])}. Interior kernel 9B.14.4 as adopted by owner decision (EDR-H74); '
                                                    'FAD length √(c²cos²φ + a²sin²φ), deepest-point constraint (EDR-H75).') if g else
                         '<span class="warn">Not complete</span> — ' + text(cf.get('note', ''))))
        for a in lo.get('actions', []):
            rows.append((f'Action ({text(lo["actions_clause"])})', text(a)))
        act = ((record.get('context') or {}).get('basis') or {}).get('next_action')
        if act:
            rows.append(('Recorded next action', text(act['action'].replace('_', ' ')) + (' — ' + text(act['note']) if act.get('note') else '')))
        rows.append(('Disposition', '<span class="warn">Not evaluated</span> — a numerical criterion is not an acceptance (engineering review required).'))
        blocks.append(band('Assessment Level Outcome (9.4.2, 9.4.3, Figures 9.10/9.11)', rows))
    a9 = result.get('annex_9i')
    if a9:
        rows = [('Average influence coefficients (Eqs. 9I.7, 9I.8, 9I.10)', f'Ḡ<sub>0</sub> = {fr(a9["g0_average"])}, Ḡ<sub>1</sub> = {fr(a9["g1_average"])}, '
                                                                          f'Ḡ<sub>b</sub> = Ḡ<sub>0</sub> − 2(a/t)Ḡ<sub>1</sub> = {fr(a9["gb_average"])}'),
                ('Primary σ<sub>m</sub>, σ<sub>b</sub> over 0 ≤ x ≤ a (Eqs. 9I.1/9I.2)', f'{fv(a9["primary"]["membrane"])}, {fv(a9["primary"]["bending"])} psi · {text(a9["primary"]["basis"])}'),
                ('Secondary + residual σ<sub>m</sub>, σ<sub>b</sub>', f'{fv(a9["secondary_residual"]["membrane"])}, {fv(a9["secondary_residual"]["bending"])} psi'),
                ('Averaged K (Eqs. 9I.11/9I.12)', f'K̄<sub>I</sub><sup>P</sup> = {fv(a9["kp"])}, K̄<sub>I</sub><sup>SR</sup> = {fv(a9["ksr"])} {text(a9["sif_unit"])}'
                                                  + (' (a negative value set to zero, STEPs 8/9)' if a9.get('negative_set_to_zero') else '')),
                ('K<sub>r</sub> with Annex 9I', (fr(a9['kr']) if a9.get('kr') is not None else '—') + (f' (peak-value K<sub>r</sub> {fr(a9["peak_kr"])})' if a9.get('peak_kr') is not None else '')
                                                 + ' · ' + text(str(a9.get('status', '')).replace('_', ' '))),
                ('Statements (9I.1.2)', text(a9['statements']['material']) + ' · ' + text(a9['statements']['linearity'])),
                ('__note__', text(a9['limits']) + ' The engine\'s FAD above keeps the peak values.')]
        blocks.append(band('Crack-Front Averaged K, Annex 9I (9.4.3.4)', rows))
    blocks += remediation_documentation_blocks(record)
    lf = result.get('limiting_flaw')
    if lf:
        L = lf['length_unit']
        rows = [('Status', text(lf['status'].replace('_', ' ')) + ' — ' + text(lf['text'])), ('Increments', text(lf['proportion']))]
        if lf.get('scale') is not None:
            rows += [('Scale on the inspected size', fr(lf['scale'])), ('Limiting depth, a', f'{fv(lf["depth"])} {L}' if lf.get('depth') is not None else '—'),
                     ('Limiting half-length, c', f'{fv(lf["half_length"])} {L}' if lf.get('half_length') is not None else '—')]
        rows.append(('Evaluations', f'{lf["count"]} Level 2 runs · {text(lf["note"])}'))
        blocks.append(band('Limiting Flaw Size (9.4.3.5)', rows))
    return blocks


def datasheet_blocks(record):
    """0.99.16 (EDR-H55): the Table 9.1 datasheet and the 9.3 data requirements, with the completeness for the assessment level."""
    from .datasheet import calculation_rows, check as datasheet_check
    request = record.get('request') or {}
    chk = datasheet_check(request, (record.get('context') or {}).get('basis') or {})
    if not chk['recorded']:
        return [band('Datasheet (Table 9.1) and Data Requirements (9.3)',
                     [('Datasheet', '<span class="na">Not recorded with this assessment</span> — 9.3.1.3 asks for it before the assessment is started.')])]
    rows = [('__sub__', 'From the calculation')]
    rows += [(text(l), text(str(v)) + f' <i>({text(c)})</i>') for l, v, c in calculation_rows(request, record.get('result'), None)]
    rows += [('__sub__', 'Recorded')]
    rows += [(text(e['label']), text(str(e['value'])) + f' <i>({text(e["clause"])})</i>') for e in chk['entered']]
    rows.append(('Completeness for Level ' + str(chk['level']), '<span class="ok">Complete</span>' if chk['complete'] else
                 '<span class="warn">' + str(len(chk['missing'])) + ' missing</span> — ' + '; '.join(text(m['label']) for m in chk['missing'])))
    for n in chk['notes']:
        rows.append(('Note', '<span class="warn">' + text(n) + '</span>'))
    return [band('Datasheet (Table 9.1) and Data Requirements (9.3)', rows)]


def flaw_blocks(record, *, studies_link=None, prototype=False):
    request, result = record['request'], record['result']
    u = units(request)
    sel = run_selection(request, result)
    figure = figure_payload(sel)
    worked = derive(request, result, (record.get('context') or {}).get('basis') or {})
    blocks = [PROTOTYPE_BLOCK] if prototype else []
    blocks += [Html(f'<h2 class="flaw">Crack-Like Flaw #{text(record["name"])}</h2>', 34), details(record, u, sel),
               figure_block(f'Flaw Geometry — Figure {text(sel["figure_figure"])}', figure['svg'], text(caption(sel)), 520*330/560, cls='flaw'),
               summary(record, u, studies_link)]
    blocks += part9_scope_blocks(result)
    blocks += datasheet_blocks(record)
    component = result.get('component')
    if component:
        blocks += component_blocks(component, u)
        if component.get('brittle_fracture'):
            blocks += brittle_blocks(component, u)
    i = request['inputs']
    # The Level 2 procedure in order (9.4.3.2): STEP 1 loads, STEP 2 stress distributions, STEP 3 strength, then the worked STEPs 4–12.
    blocks += [step(1), band('Operating Conditions', [('Assessment pressure', qty(i["pressure"], u["stress"])),
                                                     ('Assessment temperature', qty(i["temperature"], u["temperature"]))]),
               *load_case_blocks(result, u),
               step(2), stress_table(record, u), *primary_profile_blocks(record, u),
               step(3), band('Material Strength', strength_rows(request, result, u)), *solution_selection_blocks(result)]
    blocks += worked.blocks if worked else [*flaw_dimension_blocks(request, result, u, (record.get('context') or {}).get('basis') or {}),
                                            *recorded_blocks(request, result, u)]
    blocks += fad_blocks(result, u)
    blocks += level_outcome_blocks(record)
    blocks += level3_blocks(result, u)
    blocks += remaining_life_blocks(result)
    blocks.append(note(f'Saved run {text(record["id"])} · {text(record["created_at"])} · engine {text(result["engine_version"])} · '
                       f'fingerprint {text(result["input_hash"][:16])}… · '
                       f'{"worked equations reproduced from the record" if worked else "recorded values shown"}.'))
    return blocks, bool(worked)


def component_section_blocks(record):
    result, request = record['result'], record['request']
    u = units(request)
    component = result['component']
    us = component['us']
    k, sk = (25.4, MPA_PER_PSI) if u['si'] else (1.0, 1.0)
    L, S = u['length'], u['stress']
    i = request['inputs']
    basis = (record.get('context') or {}).get('basis') or {}
    rows = [('Component', text(component.get('name') or 'Not named')), ('Equipment tag', text(basis.get('equipment_tag', '')) or '—'),
            ('Material', text(basis.get('material', '')) or '—'),
            ('__sub__', 'Design and Assessment Data'),
            ('Assessment pressure, P', qty(i["pressure"], S)), ('Assessment temperature', qty(i["temperature"], u["temperature"])),
            ('Allowable stress, S', f'{fv(round(us["allowable"]*sk, 6))} {S}'),
            ('Joint efficiency (longitudinal / circumferential joints)', f'{fv(us["e_longitudinal"])} / {fv(us["e_circumferential"])}'),
            ('__sub__', 'Dimensions'),
            ('Inside diameter (corroded)', qty(None if i['inside_radius'] is None else 2*i['inside_radius'], L)), ('Nominal thickness, t<sub>n</sub>', f'{fv(round(us["thickness_nominal"]*k, 6))} {L}'),
            ('LOSS / FCA', f'{fv(round(us["loss"]*k, 6))} / {fv(round(us["fca"]*k, 6))} {L}'), ('Assessment thickness (corroded)', f'{fv(i["thickness"])} {L}'),
            ('Supplemental-load thickness, t<sub>sl</sub>', f'{fv(round(us["supplemental_thickness"]*k, 6))} {L}'),
            ('Formula set', 'Annex 2C (a)–(d) by the printed limits' if component['formula'] == 'annex_2c' else 'Exponential forms (b)/(d) at every pressure (VIII-2 4.3 alternative)')]
    disp = component['display']
    summary_rows = [('Minimum required thickness, t<sub>min</sub>', f'{disp["tmin"]:.4f} {L}'), ('MAWP (corroded)', f'{disp["mawp"]:,.2f} {S}'),
                    ('Maximum membrane stress, σ<sub>max</sub>', f'{disp["sigma_max"]:,.2f} {S}')]
    blocks = [Html(f'<h2 class="flaw">{text(component.get("name") or "Component")}</h2>', 34),
              band('API 579-1, 2021 Edition Annex 2C – Cylindrical Shell', rows), band('Results Summary', summary_rows)]
    blocks += component_blocks(component, u)
    blocks += [note(text(n)) for n in component.get('notes', [])]
    return blocks


# ---------------------------------------------------------------- parametric studies

LABELS = {'depth': 'Flaw depth, a', 'half_length': 'Flaw half-length, c', 'pressure': 'Pressure', 'temperature': 'Temperature',
          'thickness': 'Thickness, t', 'inside_radius': 'Inside radius, Ri', 'yield_strength': 'Yield strength', 'toughness': 'Toughness',
          'residual_stress': 'Residual stress', 'primary_stress': 'Primary stress coefficients'}


def varied_inputs(cases):
    keys = []
    first = cases[0][0]['calculation']['inputs']
    for key, value in first.items():
        if key == 'unit_system':
            continue
        if any(case['calculation']['inputs'].get(key) != value for case, _ in cases[1:]):
            keys.append(key)
    return keys


def study_blocks(study, *, flaw_anchor=None, flaw_name=None):
    from .study_reports import _paired_cases
    preview = study['preview']
    cases = _paired_cases(preview)
    keys = varied_inputs(cases)
    u = units(cases[0][0]['calculation'])
    base, edge, front, rows, lr_max = [], [], [], [], 1.0
    for n, (case, entry) in enumerate(cases, 1):
        result = entry['result']
        fad = (result or {}).get('fad') or {}
        lr_max = fad.get('lr_max', lr_max)
        kr = {p['position']: p['kr'] for p in fad.get('points', [])}
        lr = result['lr'] if result else None
        base.append((lr, kr.get('base'), str(n)))
        edge.append((lr, kr.get('edge'), str(n)))
        interior = interior_point(fad)                                # 0.99.41 (R-52): the crack front's interior maximum
        front.append((lr, interior['kr'] if interior else None, str(n)))
        values = [', '.join(fv(v) for v in case['calculation']['inputs'][k]) if isinstance(case['calculation']['inputs'][k], list)
                  else fv(case['calculation']['inputs'][k]) for k in keys]
        rows.append((str(n), *values, '—' if lr is None else fr(lr),
                     '—' if kr.get('base') is None else fr(kr['base']), '—' if kr.get('edge') is None else fr(kr['edge']),
                     '—' if interior is None else f"{fr(interior['kr'])} (φ = {fr(interior['angle'])}°)", text(entry['status'])))
    series = [{'label': 'Base', 'marker': 'plus', 'color': BASE_COLOR, 'points': base}]
    if any(p[1] is not None for p in edge):
        series.append({'label': 'Edge', 'marker': 'cross', 'color': '#e5484d', 'points': edge})
    if any(p[1] is not None for p in front):
        series.append({'label': 'Front', 'marker': 'square', 'color': '#e5484d', 'points': front})
    # Envelope: the general Eq. 9.22 curve unless the plotted cases all carry one and the same archived
    # Method B curve; mixed curves draw no envelope rather than a misleading one.
    curves = {}
    for _, entry in cases:
        if entry['result'] is not None:
            block = (entry['result'].get('fad') or {}).get('material_curve')
            curves.setdefault(block['fingerprint'] if block else None, block)
    if list(curves) == [None]:
        curve, curve_label, curve_note = None, None, 'Envelope: Part 9 Eq. 9.22.'
    elif len(curves) == 1:
        block = next(iter(curves.values()))
        curve, curve_label = block['ordinates'], 'Eqs. 9.19/9.20 material curve (archived)'
        curve_note = f'Envelope: Method B material-specific curve, Eqs. 9.19/9.20, from the archived ordinates (fingerprint {text(block["fingerprint"][:16])}…).'
    else:
        curve, curve_label = False, None
        curve_note = 'Envelope not drawn: the cases do not share one FAD curve (general and/or different material curves); each recorded status stands on its own.'
    varied = ', '.join(LABELS.get(k, k) for k in keys) or 'No input differs'
    link = f'<a href="#{flaw_anchor}">{text(flaw_name)}</a>' if flaw_anchor else '<span class="na">No linked flaw run</span>'
    unit_note = {k: (u['length'] if k in ('depth', 'half_length', 'thickness', 'inside_radius') else u['temperature'] if k == 'temperature'
                     else u['k'] if k == 'toughness' else u['stress']) for k in keys}
    head = ['Pt'] + [f'{text(LABELS.get(k, k))} ({unit_note[k]})' for k in keys] + ['L<sub>r</sub>', 'K<sub>r</sub><sup>Base</sup>', 'K<sub>r</sub><sup>Edge</sup>', 'K<sub>r</sub><sup>Front</sup>', 'Status']
    span = ''
    if len(keys) == 1 and not isinstance(cases[0][0]['calculation']['inputs'][keys[0]], list):
        values = [case['calculation']['inputs'][keys[0]] for case, _ in cases]
        span = f'{text(LABELS.get(keys[0], keys[0]))} = ({fv(min(values))} − {fv(max(values))}) {unit_note[keys[0]]} · '
    return [Html(f'<h2 class="flaw">{text(study["name"])}, Parametric Study</h2>', 34),
            band('Supplemental Report for Crack-Like Flaw', [('Flaw identifier', link), ('Study', text(study['name'])),
                                                             ('Varied input', text(varied)), ('Data points', str(len(cases)))]),
            figure_block(f'FAD for Parametric Study on {text(varied)}',
                         fad_chart(series, lr_max=lr_max, numbered=True, title=f'Parametric FAD: {varied}', curve=curve, curve_label=curve_label),
                         span + f'Numbered points follow the table order. {curve_note} Saved study {text(study["id"])} · engine {text(preview["engine_version"])}.',
                         540*400/620, cls='fad'),
            grid(text(varied), head, rows)]


# ---------------------------------------------------------------- pagination

def _is_step(block):
    return isinstance(block, Html) and block.html().startswith('<p class="step">')


def paginate(sections, start_page=1):
    """sections: [(anchor, title, blocks)] → pages [(section title, [html])] and {anchor: first page number}."""
    pages, first = [], {}
    for anchor, title, blocks in sections:
        current, used = [f'<a id="{anchor}"></a>'] if anchor else [], 0.0
        first[anchor] = start_page + len(pages)

        def flush():
            nonlocal current, used
            pages.append((title, current))
            current, used = [], 0.0

        queue = list(blocks)
        while queue:
            block = queue.pop(0)
            if _is_step(block) and queue:
                nxt = queue[0]
                if isinstance(nxt, Table):
                    # Same rule as the table splitter: the table must place all rows or at least three on this sheet.
                    need = block.height() + nxt.head_height() + GAP + sum(nxt._row_height(r) for r in nxt.rows[:3])
                else:
                    need = block.height() + nxt.height()
                if used + need > BUDGET and used > 0:
                    flush()
                current.append(block.html())
                used += block.height()
                continue
            if isinstance(block, Table):
                rows, continued = list(block.rows), False
                while rows:
                    room = BUDGET - used
                    take, height = 0, block.head_height() + GAP
                    for row in rows:
                        h = block._row_height(row)
                        if height + h > room:
                            break
                        take, height = take + 1, height + h
                    if take == len(rows):
                        current.append(block.html(rows, continued))
                        used += height
                        rows = []
                    elif take >= 3 or (take > 0 and used == 0):
                        current.append(block.html(rows[:take], continued))
                        rows, continued = rows[take:], True
                        flush()
                    elif used > 0:
                        flush()
                    else:  # one row taller than a sheet: place it alone
                        current.append(block.html(rows[:1], continued))
                        rows, continued = rows[1:], True
                        flush()
                continue
            h = block.height()
            if used + h > BUDGET and used > 0:
                flush()
            current.append(block.html())
            used += h
        if current:
            flush()
    return pages, first


def _sheet(document_title, section_title, body, n, total, mark=''):
    marked = ' · <b class="review-mark">' + text(mark) + '</b>' if mark else ''
    return (f'<section class="sheet" data-page="{n}"><div class="sheet-head"><span>{text(document_title)}</span><span>{section_title}</span></div>'
            f'<div class="sheet-body">{body}</div><div class="sheet-foot"><span>FFS Workbench · API 579-1/ASME FFS-1:2021 · calculation record, not an equipment acceptance{marked}</span>'
            f'<span class="page-number">{n}/{total}</span></div></section>')


def review_block(review, history=(), saved_by=None, policy=None):
    """Engineering review state of the record (0.82.0): the latest review event and its dispositions; nothing recalculated."""
    review = review or review_unreviewed()
    state = review.get('state', 'unreviewed')
    rows = ([('Saved by', text(saved_by))] if saved_by else []) + [
            ('Review state', ('<span class="ok">Accepted</span>' if state == 'accepted' else f'<span class="warn">{text(review_label(state))}</span>')),
            ('Reviewer', f'{text(review["reviewer_name"])} ({text(review["reviewer_role"])}) · {text(review["created_at"][:19].replace("T", " "))} UTC'
             if review.get('reviewer_name') else '<span class="na">None recorded</span>'),
            ('Review events', str(len(history)) if history else '0')]
    if review.get('reviewer_name'):   # 0.98.0 (E-04): the independence check recorded with the event
        independence = review.get('independence')
        rows.append(('Independence', (('<span class="ok">' if independence['verified'] else '<span class="warn">') + text(independence['statement']) + '</span>')
                     if independence else '<span class="na">Not recorded (review event before 0.98.0)</span>'))
    if review.get('notes'):
        rows.append(('Reviewer notes', text(review['notes'])))
    for d in review.get('dispositions') or []:
        word = {'accepted_as_is': 'accepted as is', 'justified': 'justified', 'needs_change': 'needs change'}[d['disposition']]
        rows.append((f'Flag {text(d["code"])}', f'{word}' + (f' — {text(d["note"])}' if d.get('note') else '')))
    if policy:
        bad = [c for c in policy['checks'] if c['status'] == 'not_satisfied']
        rows.append((f'Workspace policy', f'{text(policy["policy_name"])} (revision {policy["sequence"]}), evaluated when this report was printed: '
                     + (f'{len(policy["checks"])} requirement{"s" if len(policy["checks"]) != 1 else ""} in force, all met' if policy['checks'] and not bad
                        else 'no requirements in force' if not policy['checks']
                        else f'<span class="warn">{len(bad)} not met</span> — ' + '; '.join(text(c['title']) for c in bad))))
    rows.append(('__note__', 'An accepted engineering review is a reviewer\'s statement about this record; the fitness-for-service disposition of the '
                             'application remains "not evaluated" and equipment acceptance remains the responsibility of the assessing engineer.'))
    return band('Engineering Review', rows)


def render_pages(document_title, pages, front=None, mark=''):
    total = len(pages) + (1 if front else 0)
    out = [_sheet(document_title, 'Contents', front, 1, total, mark)] if front else []
    out += [_sheet(document_title, title, ''.join(content), n, total, mark) for n, (title, content) in enumerate(pages, 2 if front else 1)]
    return ''.join(out), total


def _toolbar():
    return ('<div class="toolbar fineprint"><a href="/">Back to workspace</a> · '
            'Use the browser’s Print / Save as PDF command (Letter, default margins) for the paginated package.</div>')


def insert_review(blocks, review, history=(), saved_by=None, policy=None):
    at = next((i for i, b in enumerate(blocks) if getattr(b, 'title', None) == 'Results Summary'), None)
    blocks.insert(at + 1 if at is not None else min(2, len(blocks)), review_block(review, history, saved_by, policy))
    return blocks


def comments_block(comments):
    """Review comments appendix (0.83.0): threads anchored to STEPs or sections, printed after the review band; never recalculated."""
    html = comments_appendix(comments)
    if not html:
        return None
    lines = sum(2 + len(t['replies']) + 1 for t in comment_threads(comments))
    return Html(html, 60 + lines*18)


def insert_comments(blocks, comments):
    block = comments_block(comments or [])
    if block is not None:
        at = next((i for i, b in enumerate(blocks) if getattr(b, 'title', None) == 'Engineering Review'), None)
        blocks.insert(at + 1 if at is not None else len(blocks), block)
    return blocks


def qualification_band(generated=None):
    """Source and method qualification (0.96.1, E-03): the status of the source and methods, in the report itself."""
    return band('Source and Method Qualification',
                [(text(label), text(value)) for label, value in qualification_rows('engineering report', ENGINEERING_REPORT_VERSION, generated=generated)])


def issuance_band(issuance):
    """Issuance of the record (0.99.0, design §6): what the issued package is bound to; nothing recalculated."""
    from .issuance import band_rows
    return band('Issuance', [(text(label), text(value)) for label, value in band_rows(issuance)])


def insert_issuance(blocks, issuance):
    if issuance:
        at = next((i for i, b in enumerate(blocks) if getattr(b, 'title', None) == 'Engineering Review'), None)
        blocks.insert(at + 1 if at is not None else len(blocks), issuance_band(issuance))
    return blocks


def render_engineering_report(record, review=None, history=(), comments=(), saved_by=None, policy=None, issuance=None, rendition=None):
    """`issuance` (0.99.0) prints the Issuance band and the ISSUED mark and fixes the generation time to the issuance; `rendition`
    turns the mark into RENDITION (identical or differing) for a later print of an issued record."""
    from .issuance import mark as issuance_mark
    blocks, _ = flaw_blocks(record, prototype=True)
    insert_review(blocks, review, history, saved_by, policy)
    insert_issuance(blocks, issuance)
    insert_comments(blocks, comments)
    generated = (issuance['created_at'][:16].replace('T', ' ') + ' UTC') if issuance else None
    blocks.append(qualification_band(generated))
    blocks.append(note(f'Engineering report template {ENGINEERING_REPORT_VERSION} · figures {FIGURE_VERSION}. '
                       'Rendered from the immutable saved run; no calculation was rerun.'))
    pages, _ = paginate([('flaw-1', f'Crack-Like Flaw #{text(record["name"])}', blocks)])
    footer = issuance_mark(issuance, rendition=rendition) if issuance else review_mark(review)
    html, _ = render_pages(record['name'], pages, mark=footer)
    return report_document(record['name'] + ' · Engineering report', _toolbar() + html, extra_style=STYLE)


def _study_matches(study, record):
    case = study['preview']['request']['cases'][0]['calculation']
    request = record['request']
    return (case['example_id'] == request['example_id']
            and (case.get('crack_type') or 'surface') == (request.get('crack_type') or 'surface')
            and (case.get('crack_length') or 'finite') == (request.get('crack_length') or 'finite')
            and (case.get('circumferential') or {}).get('shape') == (request.get('circumferential') or {}).get('shape')
            and (case.get('sphere') or {}).get('shape') == (request.get('sphere') or {}).get('shape')
            and (case.get('plate') or {}).get('shape') == (request.get('plate') or {}).get('shape')
            and (case.get('embedded') or {}).get('shape') == (request.get('embedded') or {}).get('shape')
            and (case.get('nozzle') or {}).get('loading') == (request.get('nozzle') or {}).get('loading')
            and (case.get('bar') or {}).get('shape') == (request.get('bar') or {}).get('shape')
            and (case.get('ring') or {}).get('cracks') == (request.get('ring') or {}).get('cracks')
            and (case.get('fillet') or {}).get('restraint') == (request.get('fillet') or {}).get('restraint'))


def access_blocks(access):
    """Project access (0.99.32, firm-access design §3): the visibility, the members and every membership change, as recorded."""
    restricted = access['visibility'] == 'restricted'
    blocks = [band('Project Access', [
        ('Visibility', text('Restricted: members only' if restricted else 'Firm: every account of the workspace')),
        ('Members', text(f"{len(access['members'])} named member(s)")),
        ('Basis', text('Membership is an access control of this workspace; it is not an engineering qualification or an acceptance.'))])]
    if access['members']:
        blocks.append(grid('Project Members', ['Account', 'Project role', 'Account role'],
                           [(text(m['display_name']), text(m['project_role']), text(m.get('account_role') or '')) for m in access['members']]))
    if access['history']:
        def change(h):
            if h['kind'] == 'visibility':
                return f"Visibility set to {h['visibility']}"
            return f"{h['display_name']}: {h['project_role']}" if h['project_role'] else f"{h['display_name']}: membership ended"
        blocks.append(grid('Membership Changes', ['When (UTC)', 'Change', 'By', 'Reason'],
                           [(text(h['at'][:16].replace('T', ' ')), text(change(h)), text(h.get('by') or ''), text(h.get('reason') or '')) for h in access['history']]))
    return blocks


def render_project_report(project, runs, studies, *, versions=None, generated=None, reviews=None, comments=None, issuances=None, access=None):
    """Cover and contents, then one section per component, per draft (its latest run) and per saved study; paginated."""
    generated = generated or datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    latest = {}
    for record in sorted(runs, key=lambda r: r['created_at']):
        latest[(record.get('context') or {}).get('draft_id') or record['id']] = record
    flaws = sorted(latest.values(), key=lambda r: r['created_at'])
    components = {}
    for record in flaws:
        component = record['result'].get('component')
        if component:
            components.setdefault((component.get('name') or '', repr(sorted((k, v) for k, v in component['us'].items() if k != 'shell'))), record)
    sections, entries = [], []
    for n, record in enumerate(components.values(), 1):
        name = text(record['result']['component'].get('name') or f'Component {n}')
        sections.append((f'component-{n}', name, component_section_blocks(record)))
        entries.append((f'component-{n}', name))
    flaw_anchor = {record['id']: f'flaw-{n}' for n, record in enumerate(flaws, 1)}
    study_anchor = {study['id']: f'study-{n}' for n, study in enumerate(studies, 1)}
    reproduced = 0
    for record in flaws:
        related = [s for s in studies if _study_matches(s, record)]
        link = (('Saved studies', ', '.join(f'<a href="#{study_anchor[s["id"]]}">{text(s["name"])}</a>' for s in related)) if related else None)
        blocks, worked = flaw_blocks(record, studies_link=link)
        insert_review(blocks, (reviews or {}).get(record['id']))
        insert_comments(blocks, (comments or {}).get(record['id']))
        reproduced += worked
        title = f'Crack-Like Flaw #{text(record["name"])}'
        sections.append((flaw_anchor[record['id']], title, blocks))
        entries.append((flaw_anchor[record['id']], title))
    for study in studies:
        flaw = next((r for r in flaws if _study_matches(study, r)), None)
        title = f'{text(study["name"])}, Parametric Study'
        sections.append((study_anchor[study['id']], title,
                         study_blocks(study, flaw_anchor=flaw_anchor[flaw['id']] if flaw else None,
                                      flaw_name=f'Crack-Like Flaw #{flaw["name"]}' if flaw else None)))
        entries.append((study_anchor[study['id']], title))
    has_records = bool(entries)
    if access is not None:
        sections.append(('project-access', 'Project Access', access_blocks(access)))
        entries.append(('project-access', 'Project Access'))
    sections.append(('qualification', 'Source and Method Qualification', [qualification_band(generated)]))
    entries.append(('qualification', 'Source and Method Qualification'))
    pages, first = paginate(sections, start_page=2)
    total = len(pages) + 1
    accepted = sum(1 for r in flaws if ((reviews or {}).get(r['id']) or {}).get('state') == 'accepted')
    project_mark = ('ALL FLAW RECORDS ACCEPTED' if flaws and accepted == len(flaws) else f'{len(flaws) - accepted} OF {len(flaws)} FLAW RECORDS UNACCEPTED' if flaws else '')
    authors = sorted({(r.get('context') or {}).get('basis', {}).get('author') for r in flaws} - {None, ''})
    tags = sorted({(r.get('context') or {}).get('basis', {}).get('equipment_tag') for r in flaws} - {None, ''})
    versions = versions or {}
    cover = (f'<div class="cover"><div class="eyebrow">FITNESS-FOR-SERVICE ASSESSMENT · CRACK-LIKE FLAWS</div>'
             f'<h1>{text(project["name"])}</h1><p>{text(project.get("description") or "")}</p><dl>'
             f'<dt>Standard</dt><dd>API 579-1/ASME FFS-1:2021, Part 9 (Level 2), Annexes 9B, 9C, 9F; Part 3 and Annex 2C where recorded</dd>'
             f'<dt>Equipment</dt><dd>{text(", ".join(tags) or "Not recorded")}</dd>'
             f'<dt>Prepared by</dt><dd>{text(", ".join(authors) or "Not recorded")}</dd>'
             f'<dt>Contents</dt><dd>{len(components)} component(s), {len(flaws)} crack-like flaw section(s), {len(studies)} parametric stud{"y" if len(studies) == 1 else "ies"}; '
             f'{reproduced} of {len(flaws)} flaw sections with worked equations; {total} pages</dd>'
             f'<dt>Generated</dt><dd>{text(generated)}</dd>'
             f'<dt>Software</dt><dd>FFS Workbench {text(versions.get("application", ""))} · engine {text(versions.get("engine", ""))} · '
             f'report template {ENGINEERING_REPORT_VERSION}</dd>'
             f'<dt>Issued packages</dt><dd>{sum((issuances or {}).get(r["id"], 0) for r in flaws)} issued package(s) across the flaw records (0.99.0 issuances; superseded packages counted)</dd>'
             f'<dt>Engineering review</dt><dd>{accepted} of {len(flaws)} flaw records accepted'
             + (' — <span class="ok">all accepted</span>' if flaws and accepted == len(flaws) else ' — <span class="warn">unaccepted records print UNREVIEWED</span>' if flaws else '') + '</dd>'
             f'<dt>Status</dt><dd><span class="warn">Calculation record — not an equipment acceptance</span></dd></dl></div>')
    toc = ('<h2 style="font-size:16px;letter-spacing:-.012em;margin:4px 0 8px">Table of Contents</h2><nav class="toc">'
           + ('' if has_records else '<p class="na">This project has no saved runs or studies yet.</p>')
           + ''.join(f'<a href="#{a}">{t}<span>{first[a]}/{total}</span></a>' for a, t in entries) + '</nav>')
    html, _ = render_pages(project['name'], pages, front=cover + PROTOTYPE_HTML + toc, mark=project_mark)
    return report_document(project['name'] + ' · Engineering report', _toolbar() + html, extra_style=STYLE)
