"""Map every option of the owner's three workbooks to the product route that provides it (0.92.0).

Reads the 'Key' sheet of 'Annex 9B - Stress Intensity FactorV5.0.xlsx' when present (openpyxl) and writes
docs/workbook_option_map.json and docs/WORKBOOK_OPTION_COVERAGE.md. The 9F and Hydro option lists are transcribed from the
'Drop Down List' / 'Input Sheet' and the 'Summary' sheets. Usage: python3 scripts/build_workbook_map.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY_XLSX = ROOT/'Annex 9B - Stress Intensity FactorV5.0.xlsx'

ASSESSMENT = {'KPTC', 'KPSCL1', 'KPSCE1', 'KPSCE2', 'KPECL', 'KPECE1', 'KPECE2', 'KCTCL', 'KCSCLL1', 'KCSCLL2', 'KCSCCL1', 'KCSCCL2', 'KCSCLE1',
              'KCSCLE2', 'KCSCCE1', 'KCSCCE2', 'KCECLL', 'KCECCL', 'KCECLE', 'KCECCE', 'KSTC', 'KSSCCL1', 'KSSCCL2', 'KSSCCE1', 'KSSCCE2', 'KSECCL',
              'KSECCE', 'KNCC1', 'KNCC2', 'KRCSCCL1', 'KRCSCCL2', 'KFWSCE1'}
TOOLS = {'KPHTC1': 'hole', 'KPHTC2': 'hole', 'KPHSC1': 'hole', 'KPHSC2': 'hole', 'KCTCL': 'through_wall', 'KCTCC1': 'through_wall', 'KCTCC2': 'through_wall',
         'KPSCL2': 'weight_function', 'KPSCE3': 'weight_function', 'KCSCLL3': 'weight_function', 'KCSCLE3': 'weight_function', 'KCSCCL3': 'weight_function',
         'KCSCCE3': 'weight_function', 'KSSCCL3': 'weight_function', 'KSSCCE3': 'weight_function', 'KPSCE1': 'plate', 'KPSCE2': 'plate', 'KPTC': 'plate',
         'KPSCL1': 'plate', 'KSTC': 'sphere', 'KSSCCE1': 'sphere', 'KSSCCE2': 'sphere', 'KSSCCL1': 'sphere', 'KSSCCL2': 'sphere', 'KNCC1': 'nozzle',
         'KNCC2': 'nozzle', 'KRCSCCL1': 'ring', 'KRCSCCL2': 'ring', 'KFWSCE1': 'fillet', 'KCSCLL1': 'infinite', 'KCSCLL2': 'infinite',
         'KCSCCL1': 'circumferential', 'KCSCCL2': 'circumferential', 'KCSCCE1': 'circumferential', 'KCSCCE2': 'circumferential',
         'KPECL': 'embedded', 'KPECE1': 'embedded', 'KPECE2': 'embedded', 'KCECLL': 'embedded', 'KCECCL': 'embedded', 'KCECLE': 'embedded', 'KCECCE': 'embedded',
         'KSECCL': 'embedded', 'KSECCE': 'embedded'}
LOADING_NOTES = {
    'Through-Wall 1st Order Polynomial Stress Distribution': 'σ0 + σ1·x/t entry, converted to σm = σ0 + σ1/2, σb = −σ1/2 (0.92.0)',
    'Through-Wall Internal pressure only': 'pressure loading',
    'Internal Pressure only': 'pressure loading (axial force and moment zero)',
    'Internal Pressure Plus Net Section Bending Only': 'pressure with the axial force set to zero',
}
COMPONENT_GUIDE = {'Nozzle Crack A': 'nozzle position A', 'Nozzle Crack B': 'nozzle position B', 'Nozzle Crack D & F': 'nozzle position D_F',
                   'Nozzle Crack E & C': 'nozzle position C_E', 'Nozzle Crack G': 'nozzle position G', 'Tee Flat Plate': 'tee junction flat plate',
                   'Tee Longitudinal Cylinders': 'tee junction longitudinal cylinder', 'Tee Circumferential Cylinders': 'tee junction circumferential cylinder',
                   'Tee Circumferential Spheres': 'tee junction sphere'}

TOUGHNESS = [
    ('Master Curve Toughness · Option A (no CVN data)', 'available', 'Material: Master Curve, T0 basis Option A (9F.54–9F.59)'),
    ('Master Curve Toughness · Option B (1 or 2 CVN values > 10 ft-lb)', 'available', 'Material: Master Curve, T0 basis Option B (9F.60–9F.75)'),
    ('Master Curve Toughness · Option C (T20ft-lb known)', 'available', 'Material: Master Curve, T0 basis Option C (9F.74/9F.75)'),
    ('Master Curve Toughness · Option D (critical J, CTOD or K tests)', 'available', 'Material: Master Curve, T0 basis Option D (9F.76–9F.82)'),
    ('ASME Section XI lower bound · exemption curve, TDMT, Cv, hydrogen → KIC or KIR', 'available (0.92.0)',
     'Material: Indexed ferritic curve, Tref from the exemption curve and Charpy energy (9F.22–9F.29), hydrogen yes/unknown → KIR'),
    ('ASME VIII-1 & 2 lower bound · exemption curve, TDMT, KId?', 'available (0.92.0)', 'Material: ASME VIII Div 1/2 exemption-curve toughness, KIC or KId (9F.40–9F.43)'),
    ('Charpy Energy · upper shelf Option A (Cv-US, E, ν)', 'available', 'Material: Upper shelf, Option A (9F.86–9F.90)'),
    ('Charpy Energy · upper shelf Option B', 'available (0.92.0)', 'Material: Upper shelf, Option B (9F.91/9F.92)'),
    ('Stainless Steel · Types 304, 308, 309, 316, 321, 347', 'available', 'Material: Austenitic stainless, Table 9F.2 (9F.4.12)'),
    ('Specified · specify the fracture toughness', 'available', 'Material: Supplied Kmat (with toughness evidence)'),
    ('Critical J · toughness from critical J', 'available (0.92.0)', 'Material: Test result, critical J (9F.76)'),
    ('CTOD · toughness from crack tip opening displacement', 'available (0.92.0)', 'Material: Test result, CTOD with m (9F.77/9F.78)'),
    ('Charpy subsize · CV-SS, TTss, tss → CV-Std, TTstd', 'available (0.92.0) with an open source question',
     'Material tab: Charpy and temperature helpers (9F.1–9F.4 as printed; the workbook uses the inverse energy ratio and the opposite shift sign — EDR-D13)'),
]
HYDRO = [
    ('Step 1 · tfloor, tshell, D, H, Tlocal, TDMT = Tlocal + 15 °F, W', 'available (0.92.0 helper for TDMT)',
     'Assessment inputs; Material tab helper sets T = Tlocal + 15 °F (API 650); W is the plate half-width / free-edge distance'),
    ('Step 2 · plate location Main Plate / Stay Plate / Shell Plate', 'available', 'Annex 9D: tee joint main plate 9D.11.1, stay plate 9D.11.2, or the seam 9D.6.1 (shell = storage tank)'),
    ('Step 2 · Pm, Pb from FEA, residual Prm/Prb, crack-face pressure', 'available', 'Plate options σm/σb and pc; residual from Annex 9D (membrane/bending reduction for KPSCE1)'),
    ('Step 3 · σys, σut, E', 'available', 'Yield input, tensile strength with the flow-stress cut-off, modulus where a method needs it'),
    ('Step 4 · toughness data available? Yes / No', 'available', 'Yes → Supplied Kmat; No → Indexed curve with Tref from the exemption curve (0.92.0)'),
    ('Step 4 · exemption curve A–D, hydrogen Yes / No / Unknown, Cv = 15 ft-lb', 'available (0.92.0)', 'Indexed curve: Tref by 9F.29 (Cv default 15 ft-lb carbon steel); hydrogen yes/unknown → KIR'),
    ('Step 5 · crack type Through wall / Surface crack, 2c, a', 'available', 'Flat plate through-wall (KPTC) or semi-elliptical (KPSCE1); cylinder templates'),
    ('Step 6 · reference stress RCSCCE1, RPSCE1, RCSCLE1', 'available', 'Annex 9C pairs of the selected solutions'),
    ('Steps 8–9 · KCSCCE1, KPSCE1, KCSCLE1 with KISR; φ 0/90; inside/outside', 'available', 'Selected solutions; surface (φ = 0) and deepest (φ = 90°) points; inside or outside surface'),
    ('Step 10 · plane strain / plane stress', 'available', 'FAD constraint per position'),
]


def classify(row):
    comp, section, code, crack, orient, loading = row
    code = (code or '').strip()
    notes = []
    if comp == 'Elbow and Pipe Bend':
        return 'guide only', 'Solution guide: elbow → 9B.7 general method (cylinder solutions with the bend stress); no elbow-specific solution', notes
    if code in ('NA', '') and comp == 'Nozzle or Piping Tee':
        return 'available (0.92.0 guide)', 'Solution guide: nozzle crack positions A–G (9B.8.3) list the solutions to use', notes
    if code in ('NA', '') and comp == 'Cracks at Fillet Welds':
        return 'available', 'Assessment: 9B.12.2 tee-junction general solution (0.80.0) and the guide side-by-side (0.88.0)', notes
    if loading in LOADING_NOTES:
        notes.append(LOADING_NOTES[loading])
    where = []
    if code in ASSESSMENT:
        where.append('saved assessment')
    if code in TOOLS:
        where.append(f'{TOOLS[code].replace("_", "-")} tool')
    if comp in COMPONENT_GUIDE:
        notes.append(f'Solution guide: {COMPONENT_GUIDE[comp]} (0.92.0)')
    if code == 'KCSCLE1':
        notes.append('Outside surface: the outside templates use KCSCLE2 with the hoop polynomial (EDR-C datum note)')
    if not where:
        return 'not available', 'No route', notes
    status = 'available'
    if loading == 'Through-Wall 1st Order Polynomial Stress Distribution':
        status = 'available (0.92.0)'
    return status, ' and '.join(where), notes


def main():
    rows = []
    if KEY_XLSX.exists():
        import openpyxl
        wb = openpyxl.load_workbook(KEY_XLSX, data_only=True, read_only=True)
        for r in wb['Key'].iter_rows(min_row=2, values_only=True):
            if not r[0]:
                continue
            comp, section, code, position, crack, orient, loading, ident = [(str(x).strip() if x is not None else '') for x in r[:8]]
            status, route, notes = classify((comp, section, code, crack, orient, loading))
            rows.append({'workbook': '9B', 'identifier': ident, 'component': comp, 'section': section, 'solution': code, 'position': position,
                         'crack': crack, 'orientation': orient, 'loading': loading, 'status': status, 'route': route, 'notes': notes})
    else:
        old = json.loads((ROOT/'docs'/'workbook_option_map.json').read_text())
        rows = [r for r in old['options'] if r['workbook'] == '9B']
    rows += [{'workbook': '9F', 'option': o, 'status': s, 'route': r} for o, s, r in TOUGHNESS]
    rows += [{'workbook': 'Hydro', 'option': o, 'status': s, 'route': r} for o, s, r in HYDRO]
    counts = {}
    for r in rows:
        counts.setdefault(r['workbook'], {}).setdefault(r['status'].split(' (')[0], 0)
        counts[r['workbook']][r['status'].split(' (')[0]] += 1
    doc = {'version': '1.0.0', 'workbooks': ['Annex 9B - Stress Intensity FactorV5.0.xlsx (Key sheet)', 'Annex 9F - Materials Kmat.xlsx',
                                             'HydroLongitudinalSeam.xlsx'], 'counts': counts, 'options': rows}
    (ROOT/'docs'/'workbook_option_map.json').write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    md = ['# Workbook option coverage', '',
          'Every selectable option in the owner\'s three workbooks, mapped to the product route that provides it (0.92.0). Generated by '
          '`scripts/build_workbook_map.py`; the JSON is `docs/workbook_option_map.json`.', '']
    md += ['| Workbook | ' + ' | '.join(sorted({k for c in counts.values() for k in c})) + ' |', '|---|' + '---|'*len({k for c in counts.values() for k in c})]
    keys = sorted({k for c in counts.values() for k in c})
    for wbk, c in counts.items():
        md.append(f'| {wbk} | ' + ' | '.join(str(c.get(k, 0)) for k in keys) + ' |')
    md += ['', '## Annex 9B Key sheet', '', '| Id | Component | Solution | Crack · orientation | Loading | Status | Where | Notes |', '|---|---|---|---|---|---|---|---|']
    for r in rows:
        if r['workbook'] == '9B':
            md.append(f"| {r['identifier']} | {r['component']} | {r['solution']} ({r['section']}) | {r['crack']} · {r['orientation'].strip()} | {r['loading']} | "
                      f"{r['status']} | {r['route']} | {'; '.join(r['notes'])} |")
    for wbk, title in (('9F', 'Annex 9F Kmat workbook'), ('Hydro', 'Hydro longitudinal seam workbook')):
        md += ['', f'## {title}', '', '| Option | Status | Where |', '|---|---|---|']
        md += [f"| {r['option']} | {r['status']} | {r['route']} |" for r in rows if r['workbook'] == wbk]
    (ROOT/'docs'/'WORKBOOK_OPTION_COVERAGE.md').write_text('\n'.join(md) + '\n')
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
