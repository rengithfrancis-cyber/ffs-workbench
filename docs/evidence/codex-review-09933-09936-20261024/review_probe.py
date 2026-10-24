"""Independent read-only probes of fbc9008. No backend.app or persistent database import."""
from pathlib import Path
import copy,json,math,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'snapshot'))
from backend.ffs.engine import calculate,ray_utilisation
from backend.ffs.models import CalculationRequest
from backend.ffs.examples import EXAMPLES
from backend.ffs import weight_function as wf
from backend.studies import StudyRequest,preview_study

def base():
    return {'example_id':'new-pressure','inputs':copy.deepcopy(EXAMPLES['sample-9-5']['inputs']),
            'coefficients':{'mode':'table_9b'},'pressure_sif':'equation_9b_187',
            'fad':{'interaction_mode':'table_9_3','base_constraint':'plane_strain','edge_constraint':'plane_stress','lr_max':1}}
def run(d):return calculate(CalculationRequest.model_validate(d))
def summary(r):
    f=r['fad'];g=(r.get('crack_front') or {}).get('governing')
    return {'lr':r['lr'],'status':f['status'],'complete':f['complete'],'endpoint_kr':{p['position']:p['kr'] for p in f['points']},
            'endpoint_within':{p['position']:p['within_envelope'] for p in f['points']},'governing':g,
            'correct_utilisation':ray_utilisation(r['lr'],g['kr'],f['lr_max']) if g else None}

d=base();d['inputs'].update(depth=.6,half_length=1.5,pressure=458,residual_stress=0)
r=run(d)
out={'baseline':json.loads((HERE/'baseline.json').read_text())['revision'],'reference_request':d,'interior_case':summary(r)}
dload=copy.deepcopy(d);dload['load_cases']={'basis':'Independent review of full-front propagation',
                                        'cases':[{'label':'same load','pressure':458}]}
rl=run(dload)
out['load_case_summary']=rl['load_cases']
d2=copy.deepcopy(d);d2['inputs']['pressure']=457
st=preview_study(StudyRequest.model_validate({'name':'Independent review of interior maximum','cases':[
    {'id':'interior','label':'458 psi','calculation':d},{'id':'lower','label':'457 psi','calculation':d2}]}))
out['study_summary']=st['summary']
# Actual entered embedded geometry; no app/server import. The source e(1)(iv) permits surface or through-thickness flaws.
ed=base();ed.pop('pressure_sif');ed['inputs'].update(inside_radius=20,thickness=1,depth=.1,half_length=.4,pressure=0,residual_stress=0)
ed['embedded']={'component':'plate','d1':.35,'membrane_stress':10000,'bending_stress':2000,'half_width':4,'stress_source':'Independent review'}
ed['applicability']={'declarations':{'component':'plate','crack_surface':'embedded','crack_shape':'elliptical'}}
er=run(ed)
out['embedded_literal_policy']={'request':ed,'method':er['method'],'component_geometry':er['component_geometry'],
                                'eligibility':er['applicability']['level_2_eligibility'],
                                'checks':[c for c in er['applicability']['checks'] if c['id'].startswith('level2_')],
                                'level_outcome':er['level_outcome']}
# Kernel reference-load identities near endpoints: the production segmented integrator must also remain conditioned.
rows=[]
for deg in [.0001,.001,.01,.5,45,89,89.9,89.99,89.999,89.9999,89.99999]:
    phi=math.radians(deg);g0,g1,q=1.0921,.5202,1.5189
    try:
        m=wf.crack_front_coefficients(g0,g1,q,phi);root=math.sqrt(math.pi/q)
        uni=wf.wf_integrate_at_phi([(0.,1.),(1.,1.)],1.,1.,m,phi)/(g0*root)
        lin=wf.wf_integrate_at_phi([(0.,0.),(1.,1.)],1.,1.,m,phi)/(g1*root)
        rows.append({'angle':deg,'uniform_ratio':uni,'linear_ratio':lin,'g234':wf.g2_g4_at_phi(m,q)})
    except Exception as e:rows.append({'angle':deg,'error':repr(e)})
out['near_endpoint_segmented_kernel']=rows
(HERE/'review-probe.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
print(json.dumps({k:v for k,v in out.items() if k in ['interior_case','load_case_summary','study_summary','near_endpoint_segmented_kernel']},indent=2))
print('Embedded eligibility:',out['embedded_literal_policy']['eligibility']['state'])
