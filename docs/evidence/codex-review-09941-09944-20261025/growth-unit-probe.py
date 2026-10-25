"""Pure .42 independent closure probes; no app/DB import."""
import json,sys,copy,math,os
from pathlib import Path
here=Path(__file__).resolve().parent;source=Path(os.environ.get('FFS_REVIEW_SOURCE',here/'snapshot'));sys.path.insert(0,str(source))
from backend.ffs.models import CalculationRequest,CyclicLawSpec
from backend.ffs.engine import calculate,load_case_fields,case_field_dependency
from backend.ffs.growth_laws_9f5 import rate_block
ui=json.loads((here/'growth-ui-input.json').read_text());out={'baseline':'cce96d5'}
# Independently computed base-dimension scale: 1 ksi sqrt(in) = 6.894757293168361 MPa * sqrt(.0254 m).
q=6.894757293168361*math.sqrt(.0254)
def rate(data,dk,r,si):
 try:
  result=rate_block(CyclicLawSpec(**data,delta_k=dk,r=r),si);return {'rate':result['rate'],'stage':result.get('stage'),'equations':result['equations']}
 except Exception as e:return {'error':str(e)}
matrix=[]
for law,pair in ui['converted_laws'].items():
 if law=='pipeline_crude':
  matrix.append({'law':law,'si':rate(pair['si'],10,.2,True),'us_refusal':rate(pair['us'],10/q,.2,False)});continue
 for r in [0,.23,.72]:
  dks=[.5,1.25,1.2501,4.3,7.5,7.5001,17,23.3,23.3001]
  if law in ['modified_forman','nasgro']:dks=[.5,1.25,1.2501,4.3,(1-r)*90*(1-1e-6),(1-r)*90*1.000001]
  if law=='collipriest':dks=[.5,1.25,1.2501,math.sqrt(1.25*(1-r)*90),.999*(1-r)*90]
  for dk in dks:
   a,b=rate(pair['us'],dk,r,False),rate(pair['si'],dk*q,r,True)
   item={'law':law,'r':r,'dk_US':dk,'us':a,'si':b}
   if 'rate' in a and 'rate' in b:item['physical_rate_ratio']=b['rate']/(a['rate']*25.4) if a['rate'] else (1 if b['rate']==0 else None)
   matrix.append(item)
out['rate_matrix']=matrix
old=ui['old_life_request'];si=copy.deepcopy(old);si['inputs']=ui['actual_handler_after']['inputs'];si['remaining_life']['growth']['annex_law']=ui['actual_handler_after']['remainingLife']['annex']
rls={}
for name,req in [('US',old),('SI',si)]:
 r=calculate(CalculationRequest.model_validate(req));rls[name]={'life':r['remaining_life']['steps']['step_6']['life'],'stop':r['remaining_life']['stop'],'final':r['remaining_life']['final']}
out['old_life_reproduction']={'request_US':old,'request_SI':si,'results':rls,'life_ratio':rls['SI']['life']/rls['US']['life']}
previous=json.loads((source/'docs/evidence/codex-review-09933-09940-20261024/controls/numeric.json').read_text())
cap=previous['temperature_saturation']['request'];req=CalculationRequest.model_validate(cap)
out['capped_temperature']={'fields':load_case_fields(req,calculate),'result':calculate(req)['load_cases']}
bad=copy.deepcopy(previous['invalid_load_case_silently_dropped']['request']);bad['load_cases']=ui['invalid_case']['payload']
try:CalculationRequest.model_validate(bad);out['invalid_case']='UNEXPECTED ACCEPTANCE'
except ValueError as e:out['invalid_case']={'error':str(e)}
# Route/provider matrix: explicit ignored inputs remain refused, including cases where temperature is available.
base=copy.deepcopy(previous['original_plate_load_cases']['request']);base['load_cases']={'basis':'review','cases':[{'label':'P','pressure':500},{'label':'T','temperature':500},{'label':'S','primary_stress':[100000,0,0,0,0]},{'label':'R','residual_stress':5000},{'label':'secondary','secondary_coefficients':[3000,0,0,0,0]}]}
matrix2=[]
for name,change in [('supplied',{}),('polynomial_residual',{'stress_profiles':{'residual':{'mode':'polynomial','coefficients':[10000,0,0,0,0],'source':'review'}}}),('indexed_capped',{'material':cap['material']})]:
 d={**copy.deepcopy(base),**change};r=calculate(CalculationRequest.model_validate(d));matrix2.append({'case':name,'fields':load_case_fields(CalculationRequest.model_validate(d),calculate),'result':r['load_cases']})
out['load_case_matrix']=matrix2
print(json.dumps(out,indent=2))
