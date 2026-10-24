"""Independent narrow corroboration of peer UI numerical findings; no app/database."""
import json,sys,copy
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'snapshot'))
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.ffs.units import MPA_ROOT_M_PER_PSI_ROOT_IN

peer=json.loads((here.parent/'controls-workflows/numeric.json').read_text())
ui=json.loads((here.parent/'controls-workflows/probe.json').read_text())
def run(payload):return calculate(CalculationRequest.model_validate(payload))
us={'unit_system':'US','inside_radius':50,'thickness':1,'depth':.2,'half_length':1,'pressure':100,'residual_stress':1000,'yield_strength':40000,'temperature':100,'toughness':80000,'primary_stress':[0]*5}
req={'example_id':'new-pressure','inputs':us,'coefficients':{'mode':'table_9b'},'pressure_sif':'equation_9b_187','fad':{'interaction_mode':'table_9_3'}}
out={'baseline':'e374af9154a0f992927b7959a21456dc32836af6','full_engine_units':{}}
for mode in ('test_j','upper_shelf','austenitic'):
 before=run({**req,'material':ui['conversions'][mode]['before']})
 after=run({**req,'inputs':ui['extra_after']['inputs'],'material':ui['conversions'][mode]['after']})
 out['full_engine_units'][mode]={
   'before_toughness_MPa_root_m':before['resolved_inputs_us']['toughness']*MPA_ROOT_M_PER_PSI_ROOT_IN,
   'after_toughness_MPa_root_m':after['resolved_inputs_us']['toughness']*MPA_ROOT_M_PER_PSI_ROOT_IN,
   'before_kr':[p['kr'] for p in before['fad']['points']],
   'after_kr':[p['kr'] for p in after['fad']['points']]}
fad={'interaction_mode':'table_9_3','lr_max_basis':'flow_stress','tensile_strength':70000,'cutoff_source':'crosscheck'}
before=run({**req,'fad':fad})
after=run({**req,'inputs':ui['extra_after']['inputs'],'fad':fad})
out['full_engine_flow_cutoff']={'before':before['fad']['lr_max_assessment'],'after':after['fad']['lr_max_assessment']}
plate=copy.deepcopy(peer['ignored_load_case_controls']['request']);plate['example_id']='new-pressure'
r=run(plate)
out['generic_plate_load_cases']=[{'label':x['label'],'lr':x['lr'],'kr':x['kr'],'status':x['status']} for x in r['load_cases']['cases']]
plate['load_cases']=None;plate['plate']['stress']=[100000,0,0,0,0]
actual=run(plate)
out['same_plate_with_actual_route_stress_5x']={'lr':actual['lr'],'kr':max(p['kr'] for p in actual['fad']['points']),'status':actual['fad']['status']}
component=copy.deepcopy(peer['component_on_plate_with_unused_inputs']['request']);component['example_id']='new-pressure'
r=run(component)
out['generic_flat_plate_component']={'method':r['method'],'geometry':r['component_geometry'],'component_radius_used':r['component']['us']['radius'],
 'component_pressure_used':r['component']['us']['pressure'],'mawp':r['component']['display']['mawp'],'requested_radius':component['inputs']['inside_radius']}
applicability=json.loads((here.parent/'applicability/probe.json').read_text())
ring=next(row['request'] for row in applicability['engine'] if row['case']=='ring_membrane')
r=run(ring)
out['ring_membrane']={'pressure':ring['inputs']['pressure'],'stress_id':ring['ring']['stress_id'],'stress_od':ring['ring']['stress_od'],
 'points':r['ring_solution']['points'],'selection_consistent':r['solution_selection']['solution_consistent'],'fad_status':r['fad']['status']}
(here/'crosscheck.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
