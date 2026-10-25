import copy,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=Path(os.environ.get('FFS_REVIEW_SOURCE',ROOT/'snapshot'))
OUTPUT=Path(os.environ.get('FFS_REVIEW_OUTPUT',ROOT))
sys.path.insert(0,str(SOURCE))
os.environ.pop('FFS_DATABASE_URL',None)
os.environ['FFS_DB_PATH']=str(OUTPUT/'probe.sqlite')
from fastapi.testclient import TestClient
from backend.app import app
from backend.ffs.partial import structure_error
from backend import templates
base=json.loads((SOURCE/'docs/evidence/codex-review-09941-09944-20261025/correct-empty-circ-template.json').read_text())
c=TestClient(app,raise_server_exceptions=False)
cases=[('null_load_case',{'load_cases':{'basis':'Independent review','cases':[None]}}),
 ('missing_cases',{'load_cases':{'basis':'Independent review'}}),
 ('null_cases',{'load_cases':{'basis':'Independent review','cases':None}}),
 ('empty_inputs',{'inputs':{}}),
 ('null_profile',{'stress_profiles':{'residual':None,'secondary':{'mode':'none'}}}),
 ('null_declarations',{'applicability':{'declarations':None,'reviews':{}}}),
 ('blank_depth',{}),('empty_route',{})]
out=[]
for name,changes in cases:
 req=copy.deepcopy(base);req['name']=name;req['calculation'].update(changes)
 if name=='blank_depth':req['calculation']['inputs']['depth']=None
 r=c.post('/api/templates',json=req)
 row={'name':name,'request':req,'structure_error':structure_error(req['calculation']),'http':r.status_code,'body':r.json() if r.status_code!=500 else r.text}
 if r.status_code==201:row['reconciled']=c.get('/api/templates/'+r.json()['id']).json()['route_check']
 out.append(row)
(OUTPUT/'partial-probe.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps([{'name':r['name'],'http':r['http'],'structure_error':r['structure_error'],'consistent':r.get('reconciled',{}).get('consistent')} for r in out],indent=2))
