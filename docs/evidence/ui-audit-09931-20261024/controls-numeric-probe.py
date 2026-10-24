"""Read-only baseline model/physics probes; imports no application or database."""
import json
from pathlib import Path
from types import SimpleNamespace as NS
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'snapshot'))
from backend.ffs.properties import k_from_j, estimated_toughness, check_annex_9d_target
from backend.ffs.models import UpperShelfCharpyToughness, AusteniticTableToughness
from backend.ffs.fad import assessment_cutoff
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, GrowthSettings
from backend.ffs.units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN

ui=json.loads((here/'probe.json').read_text())
out={'baseline':ui['baseline'],'numeric':{},'unsupported_profile_choices':[]}
j=ui['conversions']['test_j']
us=k_from_j(j['before']['test_j'],j['before']['modulus'],.3,False)*MPA_ROOT_M_PER_PSI_ROOT_IN
bad=k_from_j(j['after']['test_j'],j['after']['modulus'],.3,True)
out['numeric']['test_J']={'before_as_MPa_sqrt_m':us,'after_UI_units_switch_MPa_sqrt_m':bad,'ratio':bad/us,'expected_SI_J':1000*.17512683524647636,'expected_SI_modulus':29000000*MPA_PER_PSI}
for key,model in [('upper_shelf',UpperShelfCharpyToughness),('austenitic',AusteniticTableToughness)]:
 c=ui['conversions'][key]
 us,_=estimated_toughness(model.model_validate(c['before']),{'temperature':100},False)
 bad,_=estimated_toughness(model.model_validate(c['after']),{'temperature':100},True)
 out['numeric'][key]={'before_as_MPa_sqrt_m':us*MPA_ROOT_M_PER_PSI_ROOT_IN,'after_UI_units_switch_MPa_sqrt_m':bad*MPA_ROOT_M_PER_PSI_ROOT_IN,'ratio':bad/us}
f=ui['extra_after']['fad']
bad,basis=assessment_cutoff(NS(**f),ui['extra_after']['inputs']['yield_strength'])
correct,_=assessment_cutoff(NS(lr_max_basis='flow_stress',tensile_strength=70000,cutoff_source='probe'),40000)
out['numeric']['flow_stress_cutoff']={'before':correct,'after_UI_units_switch':bad,'basis':basis}
plate={'example_id':'sample-9-5','inputs':{'unit_system':'US','inside_radius':100,'thickness':1,'depth':.3,'half_length':1.2,'pressure':0,'primary_stress':[0]*5,'residual_stress':0,'yield_strength':40000,'toughness':80000,'temperature':70},'fad':{'interaction_mode':'table_9_3'},'plate':{'shape':'semi_elliptical','loading':'polynomial','stress':[20000,0,0,0,0],'half_width':8,'stress_source':'probe'},'load_cases':{'basis':'UI probe','cases':[{'label':'Primary entered 5x','primary_stress':[100000,0,0,0,0]},{'label':'Pressure entered 1000','pressure':1000}]}}
plate_result=calculate(CalculationRequest.model_validate(plate))
out['ignored_load_case_controls']={'request':plate,'result':plate_result['load_cases']}
annex_plate={**plate,'load_cases':None,'annex_9i':{'material_note':'carbon steel','linearity_note':'linear stress','primary_membrane':20000,'primary_bending':0,'primary_basis':'probe'}}
try:calculate(CalculationRequest.model_validate(annex_plate));annex_error=None
except ValueError as e:annex_error=str(e)
assert annex_error
out['hidden_annex_9i_after_route_change_error']=annex_error
from backend.ffs import relevance
component_plate={**plate,'load_cases':None,'inputs':{**plate['inputs'],'inside_radius':None,'pressure':None},'component':{'allowable_stress':20000,'thickness_nominal':1}}
out['component_on_plate_with_unused_inputs']={'request':component_plate,'variants':[]}
for variant in (0,1):
 relevance.NEUTRAL_VARIANT=variant
 r=calculate(CalculationRequest.model_validate(component_plate))
 out['component_on_plate_with_unused_inputs']['variants'].append({'neutral_variant':variant,'method':r['method'],'component_geometry':r.get('component_geometry'),'component':r['component']})
relevance.NEUTRAL_VARIANT=0
generic={'example_id':'new-pressure','inputs':{**plate['inputs'],'inside_radius':100,'pressure':100,'residual_stress':1000},'coefficients':{'mode':'table_9b'},'pressure_sif':'equation_9b_187','fad':ui['generic_fad_after_reenable']}
out['generic_FAD_reenable']={}
for mode in ('published_example','table_9_3'):
 r=calculate(CalculationRequest.model_validate({**generic,'fad':{**generic['fad'],'interaction_mode':mode}}))
 out['generic_FAD_reenable'][mode]={'status':r['fad']['status'],'complete':r['fad']['complete'],'points':r['fad']['points']}
eq923={**plate,'load_cases':None,'fad':{'interaction_mode':'table_9_3','curve':'eq_9_23','lr_max_basis':'c_mn','cutoff_source':'probe'}}
try:calculate(CalculationRequest.model_validate(eq923));curve_error=None
except ValueError as e:curve_error=str(e)
assert curve_error
out['visible_incompatible_FAD_choice']=curve_error
out['remaining_life_walker_after_serialization']=GrowthSettings.model_validate(ui['walker_remaining_life_payload']['growth']).model_dump()
for label,route,weld,shell,flaw in [
 ('bar_any','bar','longitudinal_seam','cylinder','longitudinal'),
 ('fillet_seam','fillet','longitudinal_seam','cylinder','longitudinal'),
 ('fillet_crack_face_fit','fillet','tee_joint','cylinder',None),
 ('ring_girth','ring','circumferential_girth','cylinder','circumferential'),
 ('nozzle_seam','nozzle','longitudinal_seam','cylinder','longitudinal'),
 ('plate_corner','plate','corner_joint','cylinder',None),
 ('sphere_cylinder_shell','sphere','circumferential_girth','cylinder',None),
 ('cylinder_tee',None,'tee_joint','cylinder',None),
 ('circumferential_repair','circumferential','repair','cylinder',None),
 ('circumferential_wrong_direction','circumferential','longitudinal_seam','cylinder','longitudinal'),
]:
 request=NS(**{key:None for key in ['bar','fillet','ring','nozzle','plate','sphere','embedded','circumferential']})
 if route:setattr(request,route,NS())
 detail={'flaw_orientation':flaw,'fit_range_x_over_t':.5 if label=='fillet_crack_face_fit' else 1}
 try:check_annex_9d_target(request,NS(weld=weld,shell=shell),detail);error=None
 except ValueError as e:error=str(e)
 assert error,label
 out['unsupported_profile_choices'].append({'case':label,'visible_weld_option':weld,'backend_error':error})
print(json.dumps(out,indent=2))
