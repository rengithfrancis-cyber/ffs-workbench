"""Independent R-77 reproduction; run with SOURCE and OUTPUT_DIRECTORY arguments."""
import copy
import json
import pathlib
import sys

source, out = [pathlib.Path(p).resolve() for p in sys.argv[1:3]]
sys.path.insert(0, str(source))
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.engine import calculate
from backend.ffs.request_check import request_check
from backend.ffs.master_curve import crack_front_length

sample = next(s for s in samples() if (s['request'].get('bar') or {}).get('shape') == 'bolt')
rows = []
for ratio in (.1, .4, .49, .5):
    body = copy.deepcopy(sample['request'])
    body['inputs']['depth'] = ratio * body['inputs']['thickness']
    body['inputs']['temperature'] = 68
    body['material'] = {'mode': 'master_curve', 'reference_temperature': 0,
        'reference_source': 'independent probe', 'applicability_note': 'software verification'}
    row = {'ratio': ratio, 'request': body,
        'length': crack_front_length(CalculationRequest.model_validate(body)), 'check': request_check(body)}
    for mode in ('master_curve', 'supplied'):
        trial = copy.deepcopy(body)
        if mode == 'supplied':
            trial['material'] = {'mode': mode}
        try:
            result = calculate(CalculationRequest.model_validate(trial))
            row[mode] = {'material': result['material'], 'outcome': result['level_outcome']}
        except Exception as exc:
            row[mode] = {'error': type(exc).__name__ + ': ' + str(exc)}
    rows.append(row)
out.mkdir(parents=True, exist_ok=True)
(out/'bolt-length.json').write_text(json.dumps(rows, indent=2))
for row in rows:
    print(row['ratio'], row['length'], row['master_curve'].get('material', {}).get('toughness'),
        row['master_curve'].get('error'), row['supplied'].get('error'))
