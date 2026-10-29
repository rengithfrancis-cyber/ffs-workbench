import sys,pathlib,copy,json,math,tempfile
root=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(root/'source'),str(root/'source/tests')]
from backend.ffs.models import CalculationRequest
from backend.ffs.journey import samples
from backend.ffs.properties import resolve_properties
from backend.ffs.request_check import request_check
from backend.ffs.units import to_us
from backend.ffs.examples import ROUTES
from backend.ffs.engine import calculate
from backend.app import create_app
from fastapi.testclient import TestClient
modes=[{'mode':'supplied'},{'mode':'indexed_curve','curve':'KIC','reference_temperature':0},{'mode':'indexed_curve','curve':'KIC','tref_method':'charpy_exemption','exemption_curve':'A','specified_yield':36000,'steel_type':'carbon'},{'mode':'master_curve','reference_temperature':0},{'mode':'asme_viii','exemption_curve':'A','specified_yield':36000},{'mode':'upper_shelf_charpy','option':'B','chemistry':'unknown'},{'mode':'test_data','test_input':'j','test_j':100,'modulus':29000000,'poisson':0.3},{'mode':'austenitic_table','condition':'wrought','bound':'lower_bound','modulus':28000000,'poisson':0.3}]
rows=[];baseline=[]
for s in samples():
 r=copy.deepcopy(s['request'])
 try:result=calculate(CalculationRequest.model_validate(r));baseline.append({'id':s['id'],'ok':True,'disposition':result.get('disposition')})
 except Exception as e:baseline.append({'id':s['id'],'ok':False,'error':str(e)})
 for m in modes:
  b=copy.deepcopy(r);si=b['inputs']['unit_system']=='SI';mat=copy.deepcopy(m)
  if mat['mode']!='supplied':mat.update(reference_source='independent probe',applicability_note='software verification only')
  if si:
   if 'specified_yield'in mat:mat['specified_yield']=250
   if 'modulus'in mat:mat['modulus']=200000
  b['material']=mat;b['inputs']['temperature']=20 if si else 68
  try:
   req=CalculationRequest.model_validate(b);actual=resolve_properties(req,to_us(req.inputs),ROUTES[req.example_id]['method'])[0];p=request_check(b)
   rows.append({'id':s['id'],'mode':mat['mode'],'preview':p['material'],'actual':actual['toughness'],'matches':bool(p['material']) and math.isclose(p['material']['toughness'],actual['toughness'],rel_tol=1e-12)})
  except Exception as e:rows.append({'id':s['id'],'mode':mat['mode'],'refused':str(e)})
api=[]
with tempfile.TemporaryDirectory() as tmp:
 with TestClient(create_app(pathlib.Path(tmp)/'probe.sqlite')) as c:
  for y in [36,36000]:
   for endpoint,b in [('/api/toughness-estimation',{'unit_system':'US','temperature':0,'asme_xi':{'curve':'A','specified_yield':y,'steel_type':'carbon','chemistry':'unknown'}}),('/api/charpy-toughness',{'unit_system':'US','exemption':{'curve':'A','specified_yield':y,'steel_type':'carbon'}})]:
    a=c.post(endpoint,json=b);api.append({'endpoint':endpoint,'request':b,'status':a.status_code,'body':a.json()})
out={'baseline':baseline,'material_matrix':rows,'tool_api':api};(root/'evidence/independent-sweep.json').write_text(json.dumps(out,indent=2))
print(json.dumps({'baseline':len(baseline),'baseline_failures':[x for x in baseline if not x['ok']],'material_cases':len(rows),'resolved':sum('actual'in x for x in rows),'preview_mismatches':[x for x in rows if x.get('matches') is False],'api_statuses':[(x['endpoint'],x['request'].get('asme_xi',x['request'].get('exemption'))['specified_yield'],x['status']) for x in api]},indent=2))
