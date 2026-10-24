"""Frozen .40 pure engine review; no backend.app import or DB."""
import copy,json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'snapshot'))
from backend.ffs.engine import calculate,load_case_fields
from backend.ffs.models import CalculationRequest,GrowthSettings
from backend.ffs.crack_growth import growth_rate
from backend.ffs.relevance import input_relevance
from backend.ffs.properties import k_from_j
from backend.ffs.units import MPA_ROOT_M_PER_PSI_ROOT_IN

ui=json.loads((here/'probe.json').read_text())
out={'baseline':'d65bd9e'}
US=dict(unit_system='US',inside_radius=100,thickness=1,depth=.3,half_length=1.2,pressure=0,primary_stress=[0]*5,residual_stress=0,yield_strength=40000,toughness=80000,temperature=70)
plate={'example_id':'sample-9-5','inputs':US,'fad':{'interaction_mode':'table_9_3'},'plate':{'shape':'semi_elliptical','loading':'polynomial','stress':[20000,0,0,0,0],'half_width':8,'stress_source':'probe'}}
def calc(d):return calculate(CalculationRequest.model_validate(d))
def compact(r):return {k:r.get(k) for k in ['method','component_geometry','lr','kr','fad','component','material']}
def attempt(d):
 try:return compact(calc(d))
 except Exception as e:return {'error':type(e).__name__+': '+str(e)}

p=copy.deepcopy(plate);p['load_cases']={'basis':'probe','cases':[{'label':'5x primary','primary_stress':[100000,0,0,0,0]},{'label':'ignored pressure','pressure':1000}]}
direct=copy.deepcopy(plate);direct['plate']['stress'][0]=100000
out['original_plate_load_cases']={'request':p,'cases':calc(p)['load_cases'],'direct_100ksi':compact(calc(direct))}
badcase={**plate,'load_cases':ui['invalid_load_case']['payload']}
out['invalid_load_case_silently_dropped']={'request':badcase,'entered':ui['invalid_load_case']['entered'],'result':calc(badcase)['load_cases']}
component={'allowable_stress':20000,'thickness_nominal':2}
cp=copy.deepcopy(plate);cp['inputs']['inside_radius']=None;cp['component']=component
out['plate_component_rejected']=attempt(cp)
sphere={'example_id':'sample-9-5','inputs':{**US,'thickness':2,'depth':.5,'half_length':2,'pressure':300,'toughness':100000},'fad':{'interaction_mode':'table_9_3'},'sphere':{'shape':'semi_elliptical','surface':'inside','loading':'pressure'},'component':component}
out['sphere_component']={'request':sphere,'relevance':input_relevance(sphere),'result':attempt(sphere)}

# Locally saturated temperature-dependent toughness: a real field can have zero local sensitivity.
cap=copy.deepcopy(plate);cap['inputs']['temperature']=300;cap['material']={'mode':'indexed_curve','curve':'KIC','reference_temperature':0,'upper_shelf_toughness':100000,'reference_source':'probe','applicability_note':'probe'}
cap['load_cases']={'basis':'probe','cases':[{'label':'hot 350F','temperature':350},{'label':'cold -100F','temperature':-100}]}
out['temperature_saturation']={'request':cap,'available_fields':load_case_fields(CalculationRequest.model_validate(cap),calculate),'cases':calc(cap)['load_cases']}

# Unit-converted J baseline now retains the physical toughness.
j=ui['test_j'];out['J_invariance']={'before_MPa_sqrt_m':k_from_j(j['before']['test_j'],j['before']['modulus'],.3,False)*MPA_ROOT_M_PER_PSI_ROOT_IN,'after_MPa_sqrt_m':k_from_j(j['after']['test_j'],j['after']['modulus'],.3,True)}
g=ui['annex_growth'];annex=g['before']['annex'];cfg={'preset':'custom','target_cycles':10000,'annex_law':{'law':'paris_temperature',**annex}}
us=GrowthSettings.model_validate(cfg);si=GrowthSettings.model_validate({**cfg,'annex_law':{'law':'paris_temperature',**g['after']['annex']}})
kf=MPA_ROOT_M_PER_PSI_ROOT_IN*1000
ur=growth_rate(us,'US',10,0);sr=growth_rate(si,'SI',10*kf,0)
out['annex_growth_units']={'request_US':cfg,'request_after_SI':si.model_dump(),'before_in_cycle':ur,'expected_after_mm_cycle':ur*25.4,'actual_after_mm_cycle':sr,'actual_over_expected':sr/(ur*25.4),'expected_SI_C':annex['c']*25.4/kf**annex['n'],'expected_SI_threshold':annex['threshold']*kf}
converted_sphere={'example_id':'sample-9-5','inputs':ui['extras_after']['inputs'],'fad':{'interaction_mode':'table_9_3'},'sphere':ui['sphere_after']}
out['sphere_linear_units']={'request':converted_sphere,'result':attempt(converted_sphere)}
print(json.dumps(out,indent=2))
