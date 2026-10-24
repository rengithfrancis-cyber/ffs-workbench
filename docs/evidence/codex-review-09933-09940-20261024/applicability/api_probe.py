"""Isolated HTTP contract checks; only disposable audit databases are opened."""
import json
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
os.environ['FFS_DB_PATH']=str(ROOT/'applicability'/'api-disposable.sqlite')
os.environ.pop('FFS_DATABASE_URL',None)
os.environ['FFS_ACCESS']='local'
sys.path.insert(0,str(ROOT/'snapshot'))
from fastapi.testclient import TestClient
from backend.app import create_app

p=json.loads((ROOT/'applicability'/'probe.json').read_text())
out=[]
with TestClient(create_app(str(ROOT/'applicability'/'api-disposable.sqlite'),access='local'),base_url='http://localhost',client=('127.0.0.1',50000)) as c:
    names=['tee residual sample-16 perpendicular','full extent tee flat_plate','arbitrary circumferential residual sample-53 perpendicular','arbitrary circumferential residual sample-53 parallel','arbitrary circumferential correct Eq9D25 comparison sample-53']
    for name in names:
        req=next(r['request'] for r in p['probes'] if r['name']==name)
        relevance=c.post('/api/input-relevance',json=req)
        calc=c.post('/api/calculate',json=req)
        out.append({'name':name,'request':req,'relevance_status':relevance.status_code,'choices':relevance.json().get('annex_9d_choices'),
                    'calculate_status':calc.status_code,'calculate':calc.json()})
(ROOT/'applicability'/'api-probe.json').write_text(json.dumps(out,indent=2))
print(json.dumps([{'name':r['name'],'relevance_status':r['relevance_status'],'calculate_status':r['calculate_status'],'method':r['calculate'].get('method'),'fad_status':(r['calculate'].get('fad') or {}).get('status'),'choices':r['choices']} for r in out],indent=2))
