import sys,json,copy,tempfile
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from fastapi.testclient import TestClient
from backend.app import create_app
from pydantic import ValidationError
from backend.ffs.models import CalculationRequest
base=json.loads(Path('../evidence/empty-vector-template.json').read_text());rows=[]
with tempfile.TemporaryDirectory() as d:
 c=TestClient(create_app(d+'/vector.sqlite'))
 for name,values in [('empty',[]),('short',[1,2,3,4]),('long',[1,2,3,4,5,6]),('blank-five',[None]*5)]:
  body=copy.deepcopy(base);body['name']=name;body['calculation']['inputs']['primary_stress']=values
  r=c.post('/api/templates',json=body);row={'name':name,'request':body,'status':r.status_code}
  if r.status_code==201:
   t=c.get('/api/templates/'+r.json()['id']).json();row['consistent']=t['route_check']['consistent'];row['stored_vector']=t['calculation']['inputs']['primary_stress'];row['request_check']=c.post('/api/request-check',json=t['route_check']['calculation']).json()
   try:CalculationRequest.model_validate(t['calculation'])
   except ValidationError as e:row['model_errors']=[{k:x[k] for k in ('type','loc','msg')} for x in e.errors()]
  rows.append(row)
Path('../evidence/vector-api.json').write_text(json.dumps(rows,indent=2))
print([(r['name'],r['status'],r.get('consistent')) for r in rows])
