"""Source-geometry alias probe: python embedded_probe.py SOURCE OUTPUT."""
import copy,json,pathlib,sys,math
source,out=[pathlib.Path(x).resolve() for x in sys.argv[1:3]];sys.path.insert(0,str(source))
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.master_curve import crack_front_length
from backend.ffs.engine import calculate
rows=[]
for sid,scales in [('sample-11',[1,.02]),('sample-42',[1])]:
 sample=next(s for s in samples() if s['id']==sid)
 for scale in scales:
  b=copy.deepcopy(sample['request'])
  for key in ['inside_radius','thickness','depth','half_length']:
   if b['inputs'].get(key) is not None:b['inputs'][key]*=scale
  b['embedded']['d1']*=scale
  b['material']={'mode':'master_curve','reference_temperature':0,'reference_source':'probe','applicability_note':'software verification'};b['inputs']['temperature']=68
  request=CalculationRequest.model_validate(b);run=calculate(request)
  rows.append({'sample':sid,'scale':scale,'request':b,'length_helper':crack_front_length(request),'material':run['material'],'warnings':[w for w in run['limitations'] if 'EDR-H94' in w],
    'outer_circumference':2*math.pi*(b['inputs']['inside_radius']+b['inputs']['thickness'])})
out.mkdir(parents=True,exist_ok=True);(out/'embedded-length.json').write_text(json.dumps(rows,indent=2))
print(json.dumps([{'sample':r['sample'],'scale':r['scale'],'length':r['length_helper'],'warnings':r['warnings'],'outer_circumference':r['outer_circumference']} for r in rows],indent=2))
