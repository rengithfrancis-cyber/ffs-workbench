"""Frozen UI applicability audit. No app import, database, server or mutations."""
import collections
import itertools
import json
from pathlib import Path
import sys

SNAPSHOT = Path('/Users/Jackie/Documents/ASME software/.work/ui-audit-20261024-u02oevvp/snapshot')
sys.path.insert(0, str(SNAPSHOT))
from backend.ffs.models import SolutionDeclaration, CalculationRequest
from backend.ffs.solution_guide import guide
from backend.ffs.engine import calculate

default = dict(component='cylinder', crack='surface', orientation='longitudinal',
               extent='finite', surface='inside', loading='pressure', joint='none')

def g(**kw):
    d = SolutionDeclaration(**{**default, **kw}).model_dump()
    result = guide(d)
    return {'declaration':d, 'available':result['available'], 'candidates':result['candidates'],
            'residual':result['residual'], 'empty_reason':result['empty_reason']}

dimensions = {
    'component':['cylinder','sphere','plate','nozzle','bar','bolt','ring_stiffened_cylinder','fillet_tee_joint','elbow','plate_with_hole'],
    'crack':['surface','through_wall','embedded','corner'],
    'orientation':['longitudinal','circumferential'], 'extent':['finite','full'],
    'surface':['inside','outside'], 'loading':['pressure','membrane_bending','polynomial','force_moment']}
matrix=[]
for values in itertools.product(*dimensions.values()):
    decl=dict(zip(dimensions,values))
    result=g(**decl)
    matrix.append({'declaration':result['declaration'], 'available':result['available'],
                   'candidates':[{'id':c['id'],'status':c['status'],'codes':[s['code'] for s in c['solutions']]} for c in result['candidates']]})

focused={
    'hole_corner':g(component='plate_with_hole',crack='corner',loading='membrane_bending'),
    'hole_surface':g(component='plate_with_hole',crack='surface',loading='membrane_bending'),
    'ring_wrong_geometry':g(component='ring_stiffened_cylinder',surface='outside',orientation='longitudinal',extent='finite'),
    'ring_membrane':g(component='ring_stiffened_cylinder',orientation='circumferential',extent='full',loading='membrane_bending'),
    'cylinder_circ_force':g(component='cylinder',orientation='circumferential',crack='through_wall',loading='force_moment'),
    'cylinder_circ_pressure':g(component='cylinder',orientation='circumferential',crack='through_wall',loading='pressure'),
    'cylinder_circ_surface_force':g(component='cylinder',orientation='circumferential',crack='surface',loading='force_moment'),
}
nozzle_matrix=[]
for pos,shell,crack,load,orient,extent,surface in itertools.product(
        ['G','A','B','C_E','D_F'],['cylinder','sphere','plate'],dimensions['crack'],dimensions['loading'],
        dimensions['orientation'],dimensions['extent'],dimensions['surface']):
    r=g(component='nozzle',nozzle_position=pos,shell=shell,crack=crack,loading=load,orientation=orient,extent=extent,surface=surface)
    nozzle_matrix.append({'declaration':r['declaration'],'candidates':[{'id':c['id'],'status':c['status'],'route':c.get('route')} for c in r['candidates']]})
tee_matrix=[]
for att,crack,load,orient,extent,surface in itertools.product(
        ['flat_plate','longitudinal_cylinder','circumferential_cylinder','sphere'],dimensions['crack'],dimensions['loading'],
        dimensions['orientation'],dimensions['extent'],dimensions['surface']):
    r=g(component='fillet_tee_joint',attachment=att,crack=crack,loading=load,orientation=orient,extent=extent,surface=surface)
    tee_matrix.append({'declaration':r['declaration'],'candidates':[{'id':c['id'],'status':c['status'],'route':c.get('route')} for c in r['candidates']]})
for pos in ['A','B','C_E','D_F']:
    for crack in ['surface','through_wall','embedded']:
        focused[f'nozzle_{pos}_{crack}']=g(component='nozzle',nozzle_position=pos,crack=crack,loading='polynomial')

ring_inputs=dict(unit_system='US',inside_radius=50,thickness=1,depth=.4,half_length=.4,
                 pressure=0,primary_stress=[0]*5,residual_stress=0,yield_strength=40000,toughness=80000,temperature=70)
ring_option={'cracks':'one','ring_area':4,'stress_id':3000,'stress_od':1500,'stress_source':'audit nonzero membrane/bending input'}
engine=[]
for key in ['ring_wrong_geometry','ring_membrane']:
    req={'example_id':'new-pressure','inputs':ring_inputs,'fad':{'interaction_mode':'table_9_3'},'ring':ring_option,
         'solution_selection':{'declaration':focused[key]['declaration'],'chosen':'ring_one','reason':'Reproduce guide-offered route'}}
    res=calculate(CalculationRequest.model_validate(req))
    engine.append({'case':key,'request':req,'method':res['method'],'selection':res['solution_selection'],
                   'points':res['ring_solution']['points'],'reference':res['ring_solution'].get('reference'),
                   'fad_status':res['fad']['status'],'applicability':res['applicability']})

circ_req={'example_id':'new-pressure','inputs':{**ring_inputs,'inside_radius':60,'depth':.2,'half_length':10,'pressure':0},
          'fad':{'interaction_mode':'table_9_3'},
          'circumferential':{'shape':'through_wall','loading':'pressure','axial_force':100000,'moment':5e6}}
circ=calculate(CalculationRequest.model_validate(circ_req))
engine.append({'case':'circ_force_supported_by_engine','request':circ_req,'method':circ['method'],
               'fad_status':circ['fad']['status'],'points':circ['points']})

noz_req={'example_id':'new-pressure','inputs':{**ring_inputs,'inside_radius':20,'depth':.1,'half_length':.4},
         'fad':{'interaction_mode':'table_9_3'},
         'embedded':{'component':'cylinder','orientation':'circumferential','shape':'infinite','loading':'polynomial',
                     'd1':.4,'stress':[10000,0,0,0,0],'stress_source':'audit input'},
         'solution_selection':{'declaration':focused['nozzle_A_embedded']['declaration'],
                               'chosen':'nozzle_a_kceccl','reason':'Reproduce guide-offered shape'}}
noz=calculate(CalculationRequest.model_validate(noz_req))
engine.append({'case':'nozzle_finite_decl_infinite_route','request':noz_req,'method':noz['method'],
               'selection':noz['solution_selection'],'fad_status':noz['fad']['status'],'points':noz['points']})

summary={'case_count':len(matrix),'nozzle_case_count':len(nozzle_matrix),'tee_case_count':len(tee_matrix),
         'candidate_status_counts':dict(collections.Counter(c['status'] for row in matrix for c in row['candidates'])),
         'available_declaration_count':sum(bool(r['available']) for r in matrix),
         'scope':'Guide declaration Cartesian grid, not independent engineering qualification of every combination.'}
out={'baseline':'e374af9154a0f992927b7959a21456dc32836af6','summary':summary,'focused':focused,'engine':engine,'matrix':matrix,
     'nozzle_matrix':nozzle_matrix,'tee_matrix':tee_matrix}
print(json.dumps(out,indent=2))
