"""Review fixtures only: isolated API, saved records, report and rerun. Never opens the normal workspace database."""
from pathlib import Path
import json,os,sys,tempfile,copy
HERE=Path(__file__).resolve().parent
scratch=Path(tempfile.mkdtemp(prefix='api-fixture-',dir=HERE))
os.environ['FFS_DB_PATH']=str(scratch/'bootstrap.sqlite')
sys.path.insert(0,str(HERE/'snapshot'))
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.rerun import assessment_key_rows
from backend.ffs.weight_function import weight_function
from backend.ffs.models import WeightFunctionRequest

manual=json.loads((HERE/'manual-coefficients-confirm.json').read_text())
search=json.loads((HERE/'search-confirm.json').read_text())
rank=json.loads((HERE/'load-case-ranking-confirm.json').read_text())
near=json.loads((HERE/'near-endpoint-geometry-sweep.json').read_text())[0]
out={'fixture_root':str(scratch),'cases':{}}
with TestClient(create_app(scratch/'api.sqlite')) as client:
 for name,request in [('auto_coefficients',manual['automatic_request']),('manual_same_coefficients',manual['manual_request']),
                       ('missed_search_region',search['request']),('wrong_load_case_ranking',rank['request'])]:
  response=client.post('/api/calculate',json=request)
  response.raise_for_status();r=response.json()
  out['cases'][name]={'http_status':response.status_code,'fad_status':r['fad']['status'],'complete':r['fad']['complete'],
                      'front':r.get('crack_front',{}).get('governing'),'level_criterion':r['level_outcome']['criterion'],
                      'load_case_governing':r.get('load_cases',{}).get('governing')}
 response=client.post('/api/weight-function',json=near['request']);response.raise_for_status();c=response.json()['crack_front']
 out['near_endpoint_tool']={'http_status':response.status_code,'status':c['status'],'identity':c['identity'],'k':c['k_weight_function']}
 saved=client.post('/api/assessments',json={**manual['automatic_request'],'name':'Independent review - interior controls'});saved.raise_for_status();record=saved.json()
 out['saved_record']={'status':saved.status_code,'fad_status':record['result']['fad']['status'],'governing':record['result']['crack_front']['governing']}
 for suffix in ['report','engineering-report']:
  response=client.get('/api/assessments/'+record['id']+'/'+suffix);response.raise_for_status()
  (HERE/('saved-'+suffix+'.html')).write_text(response.text)
  out[suffix]={'http_status':response.status_code,'has_crack_front_evaluation_row':'Crack-front evaluation' in response.text,'has_interior_word':'interior' in response.text}
 rerun=client.get('/api/rerun/assessment/'+record['id']);rerun.raise_for_status();(HERE/'rerun-response.json').write_text(json.dumps(rerun.json(),indent=2)+'\n')
 out['rerun_largest_kr_summary']=next(r for r in assessment_key_rows(record['result'],record['result']) if r['quantity']=='Kr (largest point)')
 assert out['cases']['auto_coefficients']['fad_status']=='outside_envelope'
 assert out['cases']['manual_same_coefficients']['fad_status']=='within_envelope'
 assert out['cases']['missed_search_region']['fad_status']=='within_envelope'
 assert out['near_endpoint_tool']['status']=='evaluated'
(HERE/'api-probe.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
