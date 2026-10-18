"""Reconstruct the two tables from PDFKit word bounds, with a column cross-check."""
import json, re, math, argparse, hashlib
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('work', type=Path, help='Directory containing table-words.json; writes reconstruction evidence here.')
WORK = parser.parse_args().work
assert hashlib.sha256((ROOT/'API 579-ASME-FFS-1_2021.pdf').read_bytes()).hexdigest() == '1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66'
pages = json.loads((WORK/'table-words.json').read_text())
number = re.compile(r'^-?\d+(?:\.\d+)?$')
tables = {'9B.12': [], '9B.13': []}
checks = []
for page in pages:
    n, words = page['pdf_page'], page['words']
    table = '9B.12' if n <= 615 else '9B.13'
    grows = sorted([w for w in words if w['text'] in ('G0','G1') and 157<w['x']<185], key=lambda w:-w['y'])
    assert len(grows) in (40,50), (n,len(grows))
    rows = []
    for row in grows:
        values = sorted([w for w in words if w['x']>184 and abs(w['y']-row['y'])<1.2 and number.fullmatch(w['text'])],key=lambda w:w['x'])
        assert len(values)==7, (n,row,values)
        assert all(abs((w['x']+w['width']/2)-(210+51.55*j))<3 for j,w in enumerate(values)), (n,values)
        rows.append([float(w['text']) for w in values])
    # Separate column reconstruction: sort each full numeric column vertically.
    # This does not use G-row baselines or row matching.
    for j in range(7):
        column = sorted([w for w in words if abs((w['x']+w['width']/2)-(210+51.55*j))<3
                         and grows[-1]['y']-2<w['y']<grows[0]['y']+2 and number.fullmatch(w['text'])],key=lambda w:-w['y'])
        assert len(column)==len(rows),(n,j,len(column))
        assert [float(w['text']) for w in column]==[r[j] for r in rows],(n,j)
    for k in range(0,len(rows),10):
        block=grows[k:k+10]; upper,lower=block[0]['y']+3,block[-1]['y']-3
        left=[w for w in words if lower<w['y']<upper and w['x']<157]
        tlabels=[w['text'] for w in left if w['x']<92]
        aclabels=[w['text'] for w in left if 92<w['x']<130 and number.fullmatch(w['text'])]
        assert len(aclabels)==1 and len(tlabels) in (1,2),(n,k,tlabels,aclabels)
        fraction=next((t.strip('()') for t in tlabels if t.startswith('(') and '/' in t),None)
        decimal=next((t for t in tlabels if number.fullmatch(t)),None)
        tr=float(Fraction(fraction.split('/')[0])/Fraction(fraction.split('/')[1])) if fraction else float(decimal)
        if decimal is None:
            assert n==615 and tlabels==['3.03.0','(3/1)'],(n,tlabels)
        else:
            rounding_half_unit=.5*10**(-len(decimal.split('.')[1])) if '.' in decimal else .5
            assert abs(tr-float(decimal))<=rounding_half_unit,(n,tlabels)
        for q,at in enumerate([0,.2,.4,.6,.8]):
            ri=k+2*q
            assert [grows[ri]['text'],grows[ri+1]['text']]==['G0','G1'],(n,ri)
            labels=[w['text'] for w in left if 130<w['x']<157 and abs(w['y']-grows[ri]['y'])<4 and number.fullmatch(w['text'])]
            assert labels==[str(at)] or (at==0 and labels==['0']), (n,ri,labels,at)
            tables[table].append({'ratios':[tr,float(aclabels[0]),at],'a0':rows[ri], 'a1':rows[ri+1],
                                  'pdf_page':n,'t_over_ri_decimal':decimal,'t_over_ri_fraction':fraction,'t_over_ri_labels':tlabels})
    checks.append({'pdf_page':n,'table':table,'coefficient_rows':len(rows),'numeric_cells':len(rows)*7,'row_column_match':True})
for table,nodes in tables.items():
    axes=[sorted({node['ratios'][i] for node in nodes}) for i in range(3)]
    assert len(nodes)==math.prod(map(len,axes)),(table,len(nodes),axes)
    assert len({tuple(node['ratios']) for node in nodes})==len(nodes)
    print(table, len(nodes),'nodes',len(nodes)*14,'values', axes)
    (WORK/(table+'-parsed.json')).write_text(json.dumps({'axes':axes,'nodes':nodes},indent=2)+'\n')
(WORK/'transcription-check.json').write_text(json.dumps({'method':'Row reconstruction from Gi baselines agrees with independent full-column vertical ordering; all merged geometry headers checked.','pages':checks,'numeric_cells':sum(p['numeric_cells'] for p in checks)},indent=2)+'\n')

for table, nodes in tables.items():
    registered=json.loads((ROOT/'backend/ffs/data'/('table_'+table.lower().replace('.','_')+'_2021.json')).read_text())
    assert registered['nodes']==nodes, table+' registered values differ from source reconstruction'
    assert registered['axes']==[sorted({node['ratios'][i] for node in nodes}) for i in range(3)]
print('All 11,760 registered coefficient values and 840 node bindings match source reconstruction.')
