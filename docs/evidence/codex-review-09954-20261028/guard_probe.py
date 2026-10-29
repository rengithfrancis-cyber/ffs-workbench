"""Run with SOURCE and OUTPUT_DIRECTORY. Exercise every changed public-tool guard in US and SI."""
import json,pathlib,sys,tempfile
source,out=[pathlib.Path(x).resolve() for x in sys.argv[1:3]]
sys.path.insert(0,str(source))
from backend.app import create_app
from fastapi.testclient import TestClient
rows=[]
with tempfile.TemporaryDirectory() as tmp:
 with TestClient(create_app(pathlib.Path(tmp)/'guard.sqlite'),raise_server_exceptions=False) as client:
  for unit,bad,good in [('US',36,36000),('SI',36,250)]:
   for value in (bad,good):
    common={'specified_yield':value}
    paths=[
     ('asme_xi',{'curve':'A',**common}),
     ('master_curve',{'t0_method':'exemption_curve','exemption_curve':'A','sulfur':'low',**common}),
     ('master_curve',{'t0_method':'cvn_single','cv':25,'cv_temperature':30,'sulfur':'low',**common}),
     ('master_curve',{'t0_method':'cvn_t28','t_reference':10,'cv_upper_shelf':60,**common}),
     ('electroslag',{'fatt':150,'cv_upper_shelf':60,**common}),
     ('exemption',{'curve':'A',**common}),
     ('viii',{'curve':'A','temperature':0,**common})]
    for key,block in paths:
     if key=='master_curve':block.update(reference_source='probe',applicability_note='software verification')
     endpoint='/api/charpy-toughness' if key in ('exemption','viii') else '/api/toughness-estimation'
     body={'unit_system':unit,key:block}
     if endpoint.endswith('estimation'):body.update(temperature=40,crack_length=2)
     r=client.post(endpoint,json=body)
     row={'request':body,'endpoint':endpoint,'status':r.status_code,'expected':422 if value==bad else 200}
     if r.status_code!=200:row['detail']=r.text
     rows.append(row)
out.mkdir(parents=True,exist_ok=True);(out/'guard-matrix.json').write_text(json.dumps(rows,indent=2))
print(json.dumps({'cases':len(rows),'mismatches':[r for r in rows if r['status']!=r['expected']]}))
