"""Write docs/PART9_GAP_ANALYSIS.md from the coverage inventory (backend/ffs/data/coverage_2021.json).

The inventory is the source of truth for what is implemented; this report only groups and explains it, so it can be
regenerated after every increment:  python3 scripts/build_gap_analysis.py
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUS = {'implemented_pending_review': 'Implemented, review pending', 'partial': 'Partial', 'mapping_pending': 'Mapping pending',
          'not_implemented': 'Not implemented', 'reference_only': 'Reference only'}
ORDER = ['implemented_pending_review', 'partial', 'mapping_pending', 'not_implemented', 'reference_only']
MODES = ['calculation', 'rule_check', 'guidance', 'data', 'verification', 'figure', 'reference']
AREAS = {'9': 'Part 9 body', '9A': 'Annex 9A – Technical basis and validation', '9B': 'Annex 9B – Stress intensity factor solutions',
         '9C': 'Annex 9C – Reference stress solutions', '9D': 'Annex 9D – Weld residual stress', '9E': 'Annex 9E – Crack opening areas',
         '9F': 'Annex 9F – Material properties and crack growth'}
FAMILIES = {'cylinders': 'Cylinders', 'plates': 'Plates', 'spheres': 'Spheres', 'holes': 'Plates with holes', 'bars bolts': 'Round bars and bolts',
            'nozzles': 'Nozzles and branch connections', 'ring stiffened': 'Ring-stiffened cylinders', 'fillet welds': 'Fillet welds'}


def cell(text):
    text = str(text)
    if text.startswith('Implement the complete source procedure'):
        text = 'No implementation.'
    return text.replace('|', '\\|').replace('\n', ' ')


def main():
    data = json.loads((ROOT/'backend/ffs/data/coverage_2021.json').read_text())
    entries = data['entries']
    out = ['# API 579-1/ASME FFS-1:2021 Part 9 – coverage and gap analysis', '',
           f"Generated from coverage inventory **{data['version']}** (application {data['application_version']}, engine {data['engine_version']}) "
           'by `scripts/build_gap_analysis.py`. Regenerate it after each increment; the inventory, not this page, is the record.', '',
           '**Short answer: the workbench does not cover all of Part 9.** Annex 9E (crack opening areas) is covered completely pending review '
           '(0.98.3); the other annexes follow the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). It implements a source-checked Level 2 path for longitudinal cracks in '
           'cylinders, circumferential surface cracks in cylinders (KCSCCE1/2, KCSCCL1/2, as a tool and in saved assessments), the 9.5.1 remaining-life steps, cracks in spheres (tool and saved assessments), cracks in flat plates (tool and saved assessments), embedded cracks in plates, cylinders and spheres (tool and saved assessments), nozzle corner cracks (tool and saved assessments), round bars and bolts (tool and saved assessments), ring-stiffened cylinders (tool and saved assessments), fillet-weld tee-joint cracks (tool and saved assessments), the eight 9B.14 weight-function arbitrary-stress solutions (tool), cracks at holes in plates (tool), the external ring under vacuum and the sleeve/clad/tee pointer-clause guides, the Level 1 screening procedure, and selected Annex 9D/9E/9F methods. No assessment method is qualified: every implemented item '
           'is pending independent review, and the disposition is always "not evaluated".', '',
           '## Status meanings', '',
           '| Status | Meaning |', '|---|---|',
           '| Implemented, review pending | Code reproduces the source item and its tests; independent review not done. |',
           '| Partial | Part of the item is implemented; the remainder is listed. |',
           '| Mapping pending | Usually an equation inside an implemented method whose individual code/evidence link has not been recorded; not a confirmed gap, not a confirmed implementation. |',
           '| Not implemented | No implementation. |',
           '| Reference only | Nomenclature, references or technical basis; nothing to implement. |', '',
           '## Coverage modes (0.98.3, [ANNEX_COVERAGE_PLAN.md](ANNEX_COVERAGE_PLAN.md))', '',
           'A covered item also carries a **coverage mode** saying how the code reproduces it: `calculation` (computed, with tests), '
           '`rule_check` (a note or limit checked from the inputs), `guidance` (a general or scope clause stated at the point of use with the '
           'engineer\'s declaration recorded), `data` (a transcribed table), `verification` (a limit equation used as a test of data), '
           '`figure` (drawn by the product) or `reference`. The map is `backend/ffs/coverage_map.py`.', '',
           '| Area | ' + ' | '.join(MODES) + ' |', '|---|' + '---|'*len(MODES)]
    for area, title in AREAS.items():
        modes = data['summary'][area].get('coverage_modes', {})
        out.append(f"| {title} | " + ' | '.join(str(modes.get(m, 0)) for m in MODES) + ' |')
    out += ['', '## Summary by area', '',
           '| Area | PDF pages | Items | ' + ' | '.join(STATUS[s] for s in ORDER) + ' |', '|---|---|---|' + '---|'*len(ORDER)]
    for area, title in AREAS.items():
        s = data['summary'][area]
        out.append(f"| {title} | {s['pdf_pages'][0]}–{s['pdf_pages'][1]} | {s['items']} | " + ' | '.join(str(s['statuses'].get(k, 0)) for k in ORDER) + ' |')
    total = Counter(e['implementation_status'] for e in entries)
    out += [f"| **All** | | **{len(entries)}** | " + ' | '.join(f'**{total.get(k, 0)}**' for k in ORDER) + ' |', '']

    def rolled(e):
        # Parents are not rolled up in the inventory: show sub-clause progress where a parent itself is 'not implemented'.
        if e['implementation_status'] != 'not_implemented':
            return STATUS[e['implementation_status']], cell(e['remaining'])
        kids = sorted({x['source_id'] for x in entries if x['area'] == e['area'] and x['kind'] in ('clause', 'table', 'figure', 'solution')
                       and (x.get('parent_clause') or x['source_id']).startswith(e['source_id'] + '.')
                       and x['implementation_status'] in ('partial', 'implemented_pending_review')})
        if kids:
            return 'Partial (in sub-items)', 'Implemented in part: ' + ', '.join(kids[:12]) + (' …' if len(kids) > 12 else '') + '. The rest has no implementation.'
        return STATUS['not_implemented'], 'No implementation.'

    out += ['## Part 9 body: procedures', '', '| Clause | Title | Status | What is implemented / what remains |', '|---|---|---|---|']
    for e in entries:
        if e['area'] == '9' and e['kind'] == 'clause' and e['source_id'].count('.') <= 3 and e['source_id'][:4] in ('9.2.', '9.3.', '9.4.', '9.5.', '9.6.', '9.7.', '9.8.') \
                or (e['area'] == '9' and e['kind'] == 'clause' and e['source_id'].count('.') == 1):
            if e['source_id'].count('.') == 3 and e['implementation_status'] == 'not_implemented':
                continue
            status, remaining = rolled(e)
            out.append(f"| {e['source_id']} | {cell(e['title'])} | {status} | {remaining} |")
    out.append('')

    out += ['## Stress intensity (9B) and reference stress (9C) solutions', '',
            'Each crack geometry needs a K solution (9B) and its paired reference-stress solution (9C).', '']
    solutions = [e for e in entries if e['kind'] == 'solution']
    by_family = defaultdict(list)
    for e in solutions:
        if e['area'] == '9B':
            by_family[e.get('geometry_family', 'other')].append(e)
    paired = {e['source_id']: e for e in solutions if e['area'] == '9C'}
    out += ['| Geometry | Solution (9B) | Title | K status | Paired 9C | 9C status |', '|---|---|---|---|---|---|']
    for family in FAMILIES:
        for e in sorted(by_family.get(family, []), key=lambda x: x['source_id']):
            r = paired.get(e.get('paired_solution') or '', {})
            title = e['title'].split(' (')[0]
            out.append(f"| {FAMILIES[family]} | {e['source_id']} | {cell(title)} | {STATUS[e['implementation_status']]} | "
                       f"{e.get('paired_solution') or '—'} | {STATUS.get(r.get('implementation_status'), '—')} |")
    done = sum(1 for e in solutions if e['area'] == '9B' and e['implementation_status'] != 'not_implemented')
    out += ['', f"{done} of {sum(1 for e in solutions if e['area'] == '9B')} K solutions are implemented in part; all others are not implemented.", '']

    out += ['## Tables and figures', '', '| Area | Item | Title | Status |', '|---|---|---|---|']
    for e in entries:
        if e['kind'] in ('table', 'figure') and e['implementation_status'] != 'reference_only':
            if e['implementation_status'] in ('implemented_pending_review', 'partial') or e['area'] in ('9',):
                out.append(f"| {e['area']} | {e['kind'].capitalize()} {e['source_id']} | {cell(e['title'])} | {STATUS[e['implementation_status']]} |")
    other = Counter((e['area'], e['implementation_status']) for e in entries if e['kind'] in ('table', 'figure') and e['area'] != '9'
                    and e['implementation_status'] not in ('implemented_pending_review', 'partial', 'reference_only'))
    out += ['', 'Annex tables and figures not listed above: ' + ', '.join(f'{a} {STATUS[s].lower()} {n}' for (a, s), n in sorted(other.items())) + '.', '']

    out += ['## Annexes 9D, 9E and 9F by clause', '', '| Clause | Title | Status | Remaining |', '|---|---|---|---|']
    for e in entries:
        if e['area'] in ('9D', '9E', '9F') and e['kind'] == 'clause' and e['source_id'].count('.') == 1:
            status, remaining = rolled(e)
            mode = f" ({e['coverage_mode']})" if e.get('coverage_mode') and e['implementation_status'] != 'not_implemented' else ''
            out.append(f"| {e['source_id']} | {cell(e['title'])} | {status}{mode} | {remaining} |")
    out.append('')

    out += ['## Largest gaps and recommended order', '',
            '**From 0.98.3 the order is the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md)** (owner decision of 19 October 2026): '
            '9E (done), stress analysis and surface correction (9B.1–9B.2, 9C.1–9C.2), plates, holes, cylinders, spheres, the remaining 9B/9C '
            'families, weight functions, Annex 9D, Annex 9F in three parts, then the Annex 9A validation records. The earlier order below is kept as history.', '',
            '1. **Cylinder circumferential surface cracks**: KCSCCE1/2 and KCSCCL1/2 are in the tool (0.42.0) and saved assessments/reports (0.43.0); KCSCCE3/KCSCCL3 are in the 9B.14 tool since 0.59.0; remaining are the 9C.14 heavy-wall reference stress and the girth-weld residual profile for a circumferential flaw.',
            '2. **Remaining-life workflow (9.5.1)**: STEPs 1–7 are in saved assessments since 0.44.0 (fatigue, corrosion fatigue, SCC, HAC); remaining are the Level 3 assessment, 9.5.1.3 (VIII-3 KD-4) and the other 9F.5.2 laws.',
            '3. **Spheres**: KSTC, KSSCCL1/2 and KSSCCE1/2 are in the tool (0.45.0) and saved assessments/reports (0.46.0); KSSCCL3/KSSCCE3 are in the 9B.14 tool since 0.59.0; remaining are the 9D.7/9D.8 residual profiles. **Flat plates**: KPTC, KPSCL1 and KPSCE1/2 are in the tool (0.47.0) and saved assessments/reports (0.48.0); KPSCL2/KPSCE3 are in the 9B.14 tool since 0.59.0; remaining are the Table 9B.3 fits.',
            '4. **Embedded cracks**: KPECL, KPECE1/2 and the cylinder/sphere embedded identifiers are in the tool (0.49.0) and saved assessments/reports (0.50.0); remaining are remaining-life growth with surface recategorization (9.3.6.6) and a source check of the Eq. 9B.86 sign (EDR-A19).',
            '5. **Nozzles**: KNCC1/KNCC2 with RNCC1/RNCC2 (corner crack G) are in the tool (0.51.0) and saved assessments/reports (0.52.0), with a 9B.8.3 guide mapping cracks A–F to the implemented cylinder/plate solutions. **Round bars and bolts**: KBSCL, KBSCS, KBSCC and KBSC with RBSCL/RBSCS/RBSCC/RBSC are in the tool (0.53.0) and saved assessments/reports (0.54.0). **Ring-stiffened cylinders**: KRCSCCL1/2 with Table 9B.21 are in the tool (0.55.0) and saved assessments/reports (0.56.0) (internal ring, internal pressure). **Fillet welds**: KFWSCE1/RFWSCE1 (Table 9B.22) are in the tool (0.57.0) and saved assessments/reports (0.58.0). **Plates with holes**: KPHTC1/2 and KPHSC1/2 with the 9C.4 reference stresses are in the tool (0.60.0). The external ring under vacuum (9B.9.1.2(f)) is a ring-tool configuration and the pointer clauses (sleeves 9B.10/9C.10, clad 9B.13/9C.13, general tees 9B.12.2/9C.12.1.3) are served by guide tables mapping them to the implemented tabs (0.61.0, EDR-C77/C78). The Annex 9D.10 corner-joint and branch-connection residual profiles are Annex 9D options in saved assessments (0.62.0, EDR-C79). The Level 3 scope is assessed and recorded in docs/LEVEL3_SCOPE.md (0.63.0, EDR-C80): Method B (material-specific FAD) is the recommended next Level 3 increment if wanted; C/D/E are out of scope or deferred.',
            '6. **Level 3** (9.4.4): scoped in docs/LEVEL3_SCOPE.md (EDR-C80). Method B material-specific FAD is closed-form and implementable; Method D tearing follows it; C (Annex 9G) and E (external procedures) are out of scope.',
            '7. **Annex 9D** residual stress for the remaining joint types (circumferential and fillet welds in the tee sense of 9D.11, spheres 9D.7/9D.8 profiles in assessments, repairs beyond 9D.12); the 9D.10 corner joints and branch connections are in (0.62.0).',
            '8. **Remediation (9.6), in-service monitoring (9.7)** and the data requirements of 9.3 as guided workflows and report sections.',
            '9. **Leak rate and leak detection** for leak-before-break (needs Annex 9A references not in the source set).', '',
            '## Known inventory reconciliation items', '',
            '- The inventory does not roll parent clauses up (for example 9.5.1 and 9F.5 are "not implemented" while their sub-clauses are partial); '
            'this page shows such parents as "Partial (in sub-items)" and names the implemented sub-items.',
            '- "Mapping pending" equations inside implemented methods (for example 9B.5.11 and 9C.5.11) are implemented by the engine but not individually linked; '
            'they are counted separately from confirmed gaps.',
            '- Part 3 (brittle fracture) and Annex 2C used by the component pages are outside this Part 9 inventory.', '']
    path = ROOT/'docs/PART9_GAP_ANALYSIS.md'
    path.write_text('\n'.join(out) + '\n')
    print(path, len(out), 'lines')


if __name__ == '__main__':
    main()
