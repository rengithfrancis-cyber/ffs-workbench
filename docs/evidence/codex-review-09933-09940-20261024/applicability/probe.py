"""Read-only U3 closure probes, frozen d65bd9e. No backend.app or DB import."""
import copy
import itertools
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'snapshot'))
from backend.ffs.engine import calculate
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.properties import annex_9d_choices
from backend.ffs.solution_guide import guide, route_of, LOADINGS
from backend.finder import search

S = {s['id']: s for s in samples()}
BASE = dict(component='cylinder', crack='surface', orientation='longitudinal', extent='finite', surface='inside', loading='pressure', joint='none')
OUT = {'revision': 'd65bd9e', 'probes': [], 'matrix': {}}
def run(name, req, decl=None, chosen=None):
    req = copy.deepcopy(req)
    if decl:
        req['solution_selection'] = dict(declaration=decl, chosen=chosen, reason='Independent read-only closure reproduction')
    record = dict(name=name, request=req)
    try:
        r = calculate(CalculationRequest.model_validate(req))
        record.update(status='calculated', method=r['method'], selection=r.get('solution_selection'),
                      general_solution=r.get('general_solution'), profiles=r.get('stress_profiles'),
                      remaining_life=bool(r.get('remaining_life')), fad_status=r.get('fad',{}).get('status'), points=r.get('points'), fad=r.get('fad'))
    except Exception as exc:
        record.update(status='refused', error=str(exc))
    OUT['probes'].append(record)
    return record

# Every original ring declaration mismatch, plus both methods' valid baseline.
for sid in ('sample-16','sample-17'):
    s = S[sid]
    for key, values in {'orientation':['longitudinal','circumferential'], 'extent':['finite','full'], 'surface':['inside','outside'], 'loading':list(LOADINGS)}.items():
        for value in values:
            d = {**s['declaration'],key:value}
            run(f'ring {sid} {key}={value}',s['request'],d,s['route'])

# All nozzle/tee context combinations, check actual sample-backed newly listed routes.
declarations = []
for comp, crack, orient, extent, surface, loading in itertools.product(('nozzle','fillet_tee_joint'),('surface','corner','embedded','through_wall'),('longitudinal','circumferential'),('finite','full'),('inside','outside'),LOADINGS):
    extras = [{'nozzle_position':p,'shell':sh} for p in ('A','B','C_E','D_F','G') for sh in ('cylinder','sphere','flat_plate')] if comp=='nozzle' else [{'attachment':a} for a in ('flat_plate','longitudinal_cylinder','circumferential_cylinder','sphere')]
    for ex in extras:
        declarations.append({**BASE,'component':comp,'crack':crack,'orientation':orient,'extent':extent,'surface':surface,'loading':loading,**ex})
counts = {}; unique = {}
for d in declarations:
    for c in guide(d)['candidates']:
        counts[c['status']] = counts.get(c['status'],0)+1
        if c['status']=='available':
            key = json.dumps([c['id'],c['geometry'],c['route']],sort_keys=True)
            unique.setdefault(key,(d,c))
OUT['matrix'].update(declarations=len(declarations),candidate_status_counts=counts,unique_available_routes=len(unique))
matched=[];unmatched=[]
for d,c in unique.values():
    if c['geometry']=='arbitrary' or c['id'].endswith('_kctcc'):
        match=None
        for s in samples():
            r=route_of(CalculationRequest.model_validate(s['request']))
            if c['geometry']==r['geometry'] and all(r.get(k)==v for k,v in c['route'].items() if k not in ('tee_junction','surface','loading')):
                match=s;break
        if match:
            req=copy.deepcopy(match['request'])
            block = req.get('arbitrary') or req.get('circumferential')
            for k in ('surface','loading'):
                if k in c['route']:
                    block[k]=c['route'][k]
            if c['route'].get('tee_junction'):
                req['tee_junction']={'junction':c['route']['tee_junction'],'weld_description':'Independent probe weld geometry','stress_basis':'Independent probe uncracked junction stresses','stiffness_note':'Independent probe stiffness unchanged'}
            rec=run('new listed '+c['id']+' '+json.dumps(c['route'],sort_keys=True),req,d,c['id'])
            matched.append(rec['name'])
            if 'remaining_life' in c['objectives']:
                req['remaining_life']=copy.deepcopy(next(s['request']['remaining_life'] for s in samples() if s['request'].get('remaining_life')))
                req['inputs']['temperature']=70
                run('new listed remaining life '+c['id']+' '+json.dumps(c['route'],sort_keys=True),req,d,c['id'])
        else: unmatched.append({'declaration':d,'candidate':c})
OUT['matrix'].update(new_listed_exercised=len(matched),new_listed_unmatched=unmatched)

# Positive hole and force/moment replacements.
nozzle_finite={**BASE,'component':'nozzle','nozzle_position':'A','crack':'embedded','loading':'polynomial','orientation':'circumferential'}
run('original nozzle mismatch rejects longitudinal finite infinite route',S['sample-11']['request'],{**nozzle_finite,'orientation':'longitudinal'},'nozzle_a_kceccl')
run('finite nozzle rejects infinite choice',S['sample-11']['request'],nozzle_finite,'nozzle_a_kceccl')
run('finite nozzle elliptical positive',S['sample-40']['request'],nozzle_finite,'nozzle_a_kcecce')
for sid in ('sample-32','sample-33'):
    s=S[sid];run('hole '+sid,s['request'],s['declaration'],s['route'])
s=S['sample-29'];req=copy.deepcopy(s['request']);req['inputs']['pressure']=0
req['circumferential']['axial_force']=100000;req['circumferential']['moment']=5000000
run('circ through force moment pressure zero',req,{**s['declaration'],'loading':'force_moment'},s['route'])

# Counterexample: every full-extent surface tee general maps to a finite method.
for att,sid in [('flat_plate','sample-34'),('longitudinal_cylinder','sample-23'),('circumferential_cylinder','sample-05'),('sphere','sample-43')]:
    req=copy.deepcopy(S[sid]['request'])
    req['tee_junction']={'junction':att,'weld_description':'Independent probe fillet weld','stress_basis':'Independent probe uncracked junction stress','stiffness_note':'Independent probe no significant stiffness reduction'}
    d={**BASE,'component':'fillet_tee_joint','loading':'polynomial','attachment':att,'extent':'full','orientation':'circumferential' if att=='circumferential_cylinder' else 'longitudinal'}
    rec=run('full extent tee '+att,req,d,'fillet_general')
    rec['guide']=guide(d)

# Runtime residual choices vs real accepted requests.
for sid in ('sample-16','sample-18','sample-34'):
    req=copy.deepcopy(S[sid]['request']);model=CalculationRequest.model_validate(req)
    choices=annex_9d_choices(model)
    for direction in ('perpendicular','parallel'):
        req['stress_profiles']['residual']={'mode':'annex_9d','weld':'tee_joint','direction':direction,'yield_strength':38000,'source':'Independent closure WPS','applicability_note':'Independent as-welded basis'}
        rec=run('tee residual '+sid+' '+direction,req)
        rec['choices']=choices

# Circumferential weight-function routes inherit the longitudinal residual choices.
for sid in ('sample-52','sample-53'):
    req=copy.deepcopy(S[sid]['request']);choices=annex_9d_choices(CalculationRequest.model_validate(req))
    for direction in ('perpendicular','parallel'):
        req['stress_profiles']['residual']={'mode':'annex_9d','weld':'longitudinal_seam','direction':direction,'yield_strength':38000,'source':'Independent closure WPS','applicability_note':'Independent as-welded basis'}
        rec=run('arbitrary circumferential residual '+sid+' '+direction,req)
        rec['choices']=choices
    req['stress_profiles']['residual']={'mode':'polynomial','coefficients':[48000,0,0,0,0],'source':'Eq 9D.25 comparison: uniform residual yield strength, no attenuation'}
    run('arbitrary circumferential correct Eq9D25 comparison '+sid,req)

# Exact identifier/ordinary word/objective boundary.
OUT['search']=[dict(query=q,facts=f,response=search(q,f)) for q,f in [('ring',{}),('tool:ring',{}),('ring',{'component':'ring_stiffened_cylinder','objective':'remaining_life'}),('KRCSCCL1',{'objective':'remaining_life'}),('bolt',{}),('tool:bolt',{})]]
(ROOT/'applicability'/'probe.json').write_text(json.dumps(OUT,indent=2))
print(json.dumps({'matrix':OUT['matrix'],'probes':[{k:r.get(k) for k in ('name','status','method','error')} for r in OUT['probes']]},indent=2))
