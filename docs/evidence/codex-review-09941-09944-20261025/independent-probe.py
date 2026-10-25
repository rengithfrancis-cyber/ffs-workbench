"""Independent closure probes; immutable cce96d5, disposable SQLite only."""
import copy,json,math,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=Path(os.environ.get('FFS_REVIEW_SOURCE',ROOT/'snapshot'))
OUTPUT=Path(os.environ.get('FFS_REVIEW_OUTPUT',ROOT))
sys.path.insert(0,str(SOURCE))
os.environ.pop('FFS_DATABASE_URL',None)
os.environ['FFS_DB_PATH']=str(OUTPUT/'independent.sqlite')
from fastapi.testclient import TestClient
from backend.app import app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest,WeightFunctionRequest
from backend.ffs.fad_points import governing_point
from backend.ffs.weight_function import weight_function
from backend.ffs.journey import samples
from backend import templates
client=TestClient(app,raise_server_exceptions=False)
P=SOURCE/'docs/evidence/codex-review-09941-09942-partial-20261024'
read=lambda name:json.loads((P/name).read_text())
out={'baseline':'cce96d5'}
tie=read('endpoint-tie-confirm.json')['request'];r=calculate(CalculationRequest.model_validate(tie))
out['tie']={'request':tie,'status':r['fad']['status'],'limit':r['fad']['kr_limit'],'front':r['crack_front']['governing'],'consumer':governing_point(r['fad'])}
assert r['fad']['status']=='outside_envelope'
front=read('front-confirm.json')['integration'];r=weight_function(WeightFunctionRequest.model_validate(front['request']))['crack_front']
out['integration']={'ratio':r['k_weight_function']/front['reference_k'],'identity':r['identity']}
assert abs(out['integration']['ratio']-1)<1e-10
out['hole_pair']=[]
for item in read('hole-fit-regression.json'):
 response=client.post('/api/calculate',json=item['request'])
 out['hole_pair'].append({'status':response.status_code,'body':response.json().get('fad',response.json())})
out['old_empty_circ']=client.post('/api/templates',json=read('empty-circ-template.json')).status_code
out['legacy']=templates.route_check(read('legacy-alternative-template.json'))
out['derived_samples']=[]
for sample in samples():
 calc=templates.to_family(copy.deepcopy(sample['request']))
 decl,route,_=templates.derive_declaration(calc,sample['declaration'])
 assert (route,decl['loading'],decl['orientation'])==(sample['route'],sample['declaration']['loading'],sample['declaration']['orientation'])
 out['derived_samples'].append({'id':sample['id'],'route':route,'loading':decl['loading'],'orientation':decl['orientation']})
base=copy.deepcopy(next(s for s in samples() if s['id']=='sample-21'))
out['malformed_templates']=[]
for name,changes in [('bad_example_list',{'example_id':[]}),('bad_example_dict',{'example_id':{}}),
 ('bad_inputs',{'inputs':5}),('bad_inputs_list',{'inputs':[]}),('bad_coefficients',{'coefficients':5}),
 ('bad_fad',{'fad':5}),('bad_tee',{'tee_junction':'x'}),('bad_plate',{'plate':5}),
 ('multi_route',{'plate':{},'hole':{}})]:
 for declared in [False,True]:
  req={'name':name,'calculation':{**copy.deepcopy(base['request']),**changes},'declaration':base['declaration'] if declared else None,
       'prior_declaration':None if declared else base['declaration']}
  response=client.post('/api/templates',json=req)
  out['malformed_templates'].append({'name':name,'declared':declared,'status':response.status_code,'response':response.text[:800],'request':req})
(OUTPUT/'independent-probe.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({**{k:v for k,v in out.items() if k not in ['derived_samples','hole_pair','malformed_templates']},
 'derived_samples_passed':len(out['derived_samples']),'malformed_statuses':[{k:v for k,v in r.items() if k in ['name','declared','status','response']} for r in out['malformed_templates']]},indent=2))
