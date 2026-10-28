"""Independent 0.99.49 probes. Run: python probe_backend.py SOURCE OUTPUT.

Writes observations; it deliberately does not assert the broken behavior is correct.
Uses disposable API databases and does not change application files.
"""
import copy
import json
import pathlib
import sys
import tempfile

source, output = map(lambda p: pathlib.Path(p).resolve(), sys.argv[1:3])
sys.path.insert(0, str(source))
from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs import relevance
from backend.ffs.request_check import request_check
from backend.finder import search
from fastapi.testclient import TestClient

output.mkdir(parents=True, exist_ok=True)
def save(name, body):
    (output / name).write_text(json.dumps(body, indent=2))

neutral, api_errors = [], []
with tempfile.TemporaryDirectory() as tmp:
    with TestClient(create_app(pathlib.Path(tmp)/'probe.sqlite'), raise_server_exceptions=False) as client:
        for sample in samples():
            body = copy.deepcopy(sample['request'])
            if body['inputs'].get('half_length') is not None:
                continue
            body['material'] = {'mode': 'master_curve', 'reference_temperature': 0,
                'reference_source': 'independent probe', 'applicability_note': 'software verification only'}
            body['inputs']['temperature'] = 20 if body['inputs']['unit_system'] == 'SI' else 68
            response = client.post('/api/request-check', json=body)
            api_errors.append({'sample':sample['id'], 'request':body, 'status':response.status_code, 'response':response.text})
            row = {'id':sample['id'], 'request':body, 'relevance':relevance.input_relevance(body)['fields']['half_length'], 'variants':[]}
            try:
                for variant in (0,1):
                    relevance.NEUTRAL_VARIANT = variant
                    result = calculate(CalculationRequest.model_validate(body))
                    row['variants'].append({'variant':variant, 'material':result['material'], 'outcome':result['level_outcome']})
            finally:
                relevance.NEUTRAL_VARIANT = 0
            neutral.append(row)
        tools = []
        for value in (36,36000):
            for endpoint,body in (
                ('/api/toughness-estimation', {'unit_system':'US', 'temperature':0,
                    'asme_xi':{'curve':'A', 'specified_yield':value,'steel_type':'carbon','chemistry':'unknown'}}),
                ('/api/charpy-toughness', {'unit_system':'US',
                    'exemption':{'curve':'A','specified_yield':value,'steel_type':'carbon'}})):
                response = client.post(endpoint,json=body)
                tools.append({'endpoint':endpoint,'request':body,'status':response.status_code,'response':response.json()})
        save('tool-unit-guard-reproduced.json',tools)
save('master-neutral-reproduced.json',neutral)
save('master-curve-500-reproduced.json',api_errors)

body = next(copy.deepcopy(r['request']) for r in neutral if r['id']=='sample-35')
hidden = []
for value in (None,1,1.7):
    body['inputs']['half_length'] = value
    result = calculate(CalculationRequest.model_validate(body))
    hidden.append({'half_length':value,'relevance':relevance.input_relevance(body)['fields']['half_length'],
        'material':result['material'], 'outcome':result['level_outcome']})
save('hidden-half-length.json',hidden)

request_file = output/'constraint-request.json'
if request_file.exists():
    body = json.loads(request_file.read_text())
    rows = []
    for coefficients in ([0,0,0,0,0],[20000,10000,0,0,0],[-20000,0,0,0,0]):
        body['stress_profiles']['residual']['coefficients'] = coefficients
        rows.append({'coefficients':coefficients,'preview':request_check(body)['material'],
            'run':calculate(CalculationRequest.model_validate(body))['material']})
    save('constraint-preview-reproduced.json',rows)

finder=[]
for facts in ({},{'component':'cylinder'},{'component':'sphere'},{'crack':'embedded'},{'component':'plate','crack':'surface'}):
    result=search('crack',facts)
    finder.append({'facts':facts,'total':result['total'],'ids':[r['id'] for r in result['results']],
        'matches_empty_query_with_facts':None if not facts else result['results']==search('',facts)['results'],
        'broad':result['broad']})
save('finder-independent.json',finder)
print(json.dumps({'master_cases':len(neutral),'request_check_500':sum(r['status']==500 for r in api_errors),
    'neutral_changes':sum(r['variants'][0]['material']['toughness']!=r['variants'][1]['material']['toughness'] for r in neutral),
    'finder_totals':[r['total'] for r in finder]}))
