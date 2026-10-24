"""Independent pure-engine/template closure probes; never imports backend.app or storage."""
import copy
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAP = HERE.parent / 'snapshot'
os.environ['FFS_DB_PATH'] = str(HERE / 'unused-isolated.sqlite')
sys.path.insert(0, str(SNAP))
from backend import templates
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.ffs.examples import ROUTES

samples = json.loads((SNAP / 'backend/ffs/data/samples.json').read_text())['samples']
s = next(x for x in samples if x['id'] == 'sample-01')
body = {'name': 'Incomplete mismatched template', 'declaration': copy.deepcopy(s['declaration']),
        'calculation': copy.deepcopy(s['request']), 'keep_steps': ['geometry', 'loads', 'material', 'residual']}
body['calculation']['plate'] = {'shape': 'semi_elliptical', 'loading': 'membrane_bending',
                              'membrane_stress': 20000, 'bending_stress': 0, 'stress_source': 'independent review probe'}
body['calculation']['inputs']['thickness'] = None
out = {'baseline': 'd65bd9e', 'scope': 'Pure engine and template build; no server/database'}
t = templates.build(body)
out['incomplete_template'] = {'accepted': True, 'route': t['route'], 'declaration': t['declaration'],
                              'calculation_plate': t['calculation']['plate'], 'template': t}
(HERE / 'incomplete-template-request.json').write_text(json.dumps(body, indent=2) + '\n')
complete = copy.deepcopy(body)
complete['calculation']['inputs']['thickness'] = 1
try:
    templates.build(complete)
    out['complete_mismatch'] = {'accepted': True}
except ValueError as exc:
    out['complete_mismatch'] = {'accepted': False, 'error': str(exc)}

example = ROUTES['sample-9-5']
out['reference_fad'] = {}
for mode in ['published_example', 'table_9_3']:
    req = {'example_id': 'sample-9-5', 'inputs': copy.deepcopy(example['inputs']),
           'coefficients': {'mode': 'example'},
           'fad': {'base_constraint': 'plane_strain', 'edge_constraint': 'plane_stress', 'lr_max': 1,
                   'interaction_mode': mode, 'base': None, 'edge': None}}
    r = calculate(CalculationRequest.model_validate(req))
    out['reference_fad'][mode] = {'method': r['method'], 'lr': r['lr'], 'status': r['fad']['status'],
                                 'points': [{k: p.get(k) for k in ['position', 'kr', 'xi']} for p in r['fad']['points']]}
(HERE / 'probe-python.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps({k:v for k,v in out.items() if k != 'incomplete_template'}, indent=2))
print('Incomplete contradictory template accepted with route: ' + repr(t['route']))
