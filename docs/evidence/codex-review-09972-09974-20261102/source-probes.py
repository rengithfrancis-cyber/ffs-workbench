import sys,json,re,math
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'tests'))
from backend.ffs.level1 import reference_temperature
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from test_manual_fad import payload
out=Path('../codex-review-09974-evidence');src=Path('../codex-review-09974-source')
counts={'printed_values':0,'midpoints':0,'outside_rejections':0}
for unit,page in [('US',485),('SI',486)]:
 for steel,chunk in zip(['carbon','low_alloy'],(src/f'page-{page}.txt').read_text().split('Low Alloy Steels')):
  rows=[list(map(float,line.split())) for line in chunk.splitlines() if re.fullmatch(r'\d+ (?:-?\d+\.\d+ ){3}-?\d+\.\d+',line)]
  assert len(rows)==(11 if steel=='carbon' else 26),(unit,steel,len(rows))
  for row in rows:
   for col,curve in enumerate('ABCD',1):
    got,_=reference_temperature(unit,steel,curve,row[0]);assert abs(got-row[col])<1e-10;counts['printed_values']+=1
  for a,b in zip(rows,rows[1:]):
   for col,curve in enumerate('ABCD',1):
    got,_=reference_temperature(unit,steel,curve,(a[0]+b[0])/2);assert abs(got-(a[col]+b[col])/2)<1e-10;counts['midpoints']+=1
  for x in [rows[0][0]-.001,rows[-1][0]+.001]:
   for curve in 'ABCD':
    try:reference_temperature(unit,steel,curve,x)
    except ValueError:counts['outside_rejections']+=1
    else:raise AssertionError('extrapolated')
checks=[]
for route in ['new-stress','new-stress-outside']:
 for sm,sb in [(20000,0),(20000,5000),(20000,-5000)]:
  d=payload();d['example_id']=route;d['coefficients']={'mode':'table_9b'};d['fad']['interaction_mode']='table_9_3'
  d['inputs'].update(inside_radius=60,thickness=1,depth=.2,half_length=1.6,pressure=0,residual_stress=0,primary_stress=[sm+sb,-2*sb,0,0,0])
  d['primary_profile']={'method':'membrane_bending','membrane_stress':sm,'bending_stress':sb}
  try:r=calculate(CalculationRequest.model_validate(d))
  except ValueError as e:
   assert route=='new-stress' and sb<0;checks.append({'route':route,'sm':sm,'sb':sb,'refused':str(e)});continue
  a=.2;t=1;c=1.6;ri=60;lam=1.818*c/math.sqrt(ri*a)
  mt=math.sqrt((1.02+.4411*lam**2+.006124*lam**4)/(1+.02642*lam**2+1.533e-6*lam**4))
  ms=1/(1-a/t+(a/t)/mt);alpha=(a/t)/(1+t/c);g=1-20*(a/(2*c))**.75*alpha**3
  ref=(g*sb+math.sqrt((g*sb)**2+9*(ms*sm*(1-alpha)**2)**2))/(3*(1-alpha)**2)
  expected=ref/d['inputs']['yield_strength'];assert abs(r['lr']-expected)<1e-12
  checks.append({'route':route,'sm':sm,'sb':sb,'expected_lr':expected,'actual_lr':r['lr']})
result={'table92':counts,'reference_stress_9c85':checks,'source_pages':[485,486,527,551,775,790,877,882]}
(out/'source-probes.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
