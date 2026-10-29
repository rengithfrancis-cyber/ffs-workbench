"""Check the two-datum bound independently of the full calculation: SOURCE OUTPUT."""
import copy,json,math,pathlib,sys
source,out=[pathlib.Path(p).resolve() for p in sys.argv[1:3]];sys.path.insert(0,str(source))
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.master_curve import crack_front_length,master_curve_kjc
rows=[]
for sid,small in [('sample-11',.02),('sample-42',.002)]:
 for scale in (small,1):
  for unit in ('US','SI'):
   for ratio in (.1,.25,.4,.5,.6,.75,.9):
    b=copy.deepcopy(next(s['request'] for s in samples() if s['id']==sid));i=b['inputs'];e=b['embedded'];factor=25.4 if unit=='SI' else 1
    for key in ('inside_radius','thickness','depth','half_length'):
     if i.get(key) is not None:i[key]*=scale*factor
    e['d1']=ratio*i['thickness'];i['depth']=.5*min(e['d1'],i['thickness']-e['d1'])
    i['unit_system']=unit;i['temperature']=20 if unit=='SI' else 68
    b['material']={'mode':'master_curve','reference_temperature':0,'reference_source':'probe','applicability_note':'software verification'}
    request=CalculationRequest.model_validate(b);length,basis,literal=crack_front_length(request)
    radii=[i['inside_radius']+e['d1'],i['inside_radius']+i['thickness']-e['d1']]
    possible=[2*math.pi*r for r in radii]
    tough=[master_curve_kjc(i['temperature'],0,.05,L,unit=='SI')[0] for L in possible]
    bounded=master_curve_kjc(i['temperature'],0,.05,length,unit=='SI')[0]
    rows.append({'sample':sid,'unit':unit,'scale':scale,'d1_over_t':ratio,'radii':radii,'possible_lengths':possible,'selected_length':length,
     'literal':literal,'basis':basis,'possible_uncapped_toughness':tough,'selected_uncapped_toughness':bounded,
     'inside_wall':i['inside_radius']<=length/(2*math.pi)<=i['inside_radius']+i['thickness']+1e-10,
     'lower_or_equal_toughness':bounded<=min(tough)+1e-10,'selects_longer_length':math.isclose(length,max(possible),rel_tol=1e-12)})
out.mkdir(parents=True,exist_ok=True);(out/'bound-check.json').write_text(json.dumps(rows,indent=2))
bad=[r for r in rows if r['literal'] or not all(r[k] for k in ('inside_wall','lower_or_equal_toughness','selects_longer_length'))]
print(json.dumps({'cases':len(rows),'failures':bad}))
