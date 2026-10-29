"""Independent 0.99.51 closure probes: python closure_probe.py SOURCE OUTPUT."""
import copy,json,pathlib,sys,tempfile,hashlib
source,out=[pathlib.Path(p).resolve() for p in sys.argv[1:3]];sys.path.insert(0,str(source))
from backend.ffs.journey import samples
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.ffs.request_check import request_check
from backend.ffs.master_curve import crack_front_length
from backend.ffs import relevance
from backend.app import create_app
from fastapi.testclient import TestClient
out.mkdir(parents=True,exist_ok=True)
rows=[]
with tempfile.TemporaryDirectory() as tmp:
 with TestClient(create_app(pathlib.Path(tmp)/'closure.sqlite'),raise_server_exceptions=False) as client:
  for s in samples():
   b=copy.deepcopy(s['request']);b['material']={'mode':'master_curve','reference_temperature':0,'reference_source':'independent probe','applicability_note':'software verification'}
   b['inputs']['temperature']=20 if b['inputs']['unit_system']=='SI' else 68
   rejected=bool(b.get('nozzle')) or (b.get('bar') or {}).get('shape')=='bolt'
   c=client.post('/api/request-check',json=b);run=client.post('/api/calculate',json=b)
   row={'sample':s['id'],'request':b,'expected_refusal':rejected,'check_status':c.status_code,'check':c.json(),'calculate_status':run.status_code}
   if run.status_code==200:
    result=run.json();row['material']=result['material'];row['warnings']=[w for w in result['limitations'] if 'EDR-H94' in w]
    row['matches']=row['check']['material']['toughness']==result['material']['toughness']
    trial=copy.deepcopy(b)
    for k in relevance.input_relevance(trial)['unused']:trial['inputs'][k]=None
    variants=[]
    try:
     for v in [0,1]:
      relevance.NEUTRAL_VARIANT=v;variants.append(calculate(CalculationRequest.model_validate(trial))['material']['toughness'])
    finally:relevance.NEUTRAL_VARIANT=0
    row['neutral_values']=variants
    if not relevance.input_relevance(b)['fields']['half_length']['used']:
     trial=copy.deepcopy(b);trial['inputs']['half_length']=3.4*trial['inputs']['depth']
     row['hidden_c_value']=calculate(CalculationRequest.model_validate(trial))['material']['toughness']
   else:row['calculate_error']=run.text
   rows.append(row)
  bolt=[]
  for prior in json.loads((source/'docs/evidence/codex-review-09950-20261028/bolt-length.json').read_text()):
   b=prior['request'];r=client.post('/api/calculate',json=b);c=client.post('/api/request-check',json=b)
   supplied=copy.deepcopy(b);supplied['material']={'mode':'supplied'};control=client.post('/api/calculate',json=supplied)
   bolt.append({'ratio':prior['ratio'],'status':r.status_code,'error':r.text,'check':c.json(),'supplied_status':control.status_code})
(out/'master-closure.json').write_text(json.dumps(rows,indent=2));(out/'bolt-refusals.json').write_text(json.dumps(bolt,indent=2))
annex=[];body=json.loads((out/'constraint-request.json').read_text())
for coeffs in [[0,0,0,0,0],[20000,10000,0,0,0],[-20000,0,0,0,0]]:
 b=copy.deepcopy(body);b['stress_profiles']['residual']['coefficients']=coeffs
 annex.append({'coefficients':coeffs,'preview':request_check(b)['material'],'run':calculate(CalculationRequest.model_validate(b))['material']})
(out/'annex9h.json').write_text(json.dumps(annex,indent=2))
manifest=json.loads((source/'docs/evidence/review-repair-09955.json').read_text())['source_hashes'];bad=[n for n,h in manifest.items() if not (source/n).exists() or hashlib.sha256((source/n).read_bytes()).hexdigest()!=h]
(out/'manifest-check.json').write_text(json.dumps({'files':len(manifest),'mismatches':bad},indent=2))
summary={'samples':len(rows),'runs':sum(r['calculate_status']==200 for r in rows),'expected_refusals':sum(r['expected_refusal'] for r in rows),'check_500':sum(r['check_status']>=500 for r in rows),'unexpected_results':[r['sample'] for r in rows if (r['calculate_status']==422)!=r['expected_refusal'] or r.get('matches') is False],
 'neutral_changes':[r['sample'] for r in rows if len(set(r.get('neutral_values',[])))>1],
 'hidden_c_changes':[r['sample'] for r in rows if 'hidden_c_value' in r and r['hidden_c_value']!=r['material']['toughness']],
 'warned_samples':sum(bool(r.get('warnings')) for r in rows),'manifest_mismatches':bad}
(out/'closure-summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
