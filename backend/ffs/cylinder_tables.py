"""Opt-in cylinder coefficient tables; source and interpolation qualification stay open."""
from bisect import bisect_left
from copy import deepcopy
from functools import lru_cache
from itertools import product
import hashlib
import json
import math
from pathlib import Path

DATASETS = {
    'inside': ('table_9b_12_2021.json', '0bf08caaa113854f49d8349e6fbebfee029383d4114e8ddc2aa9397a5b1a4b4c'),
    'outside': ('table_9b_13_2021.json', '7c2fca347e119f7918f3d0483ba759a7a325cc8ff0f0b0a3e5152de217f59088'),
}
AXIS_KEYS = ('t_over_ri', 'a_over_c', 'a_over_t')


@lru_cache(maxsize=2)
def _dataset(surface):
    if surface not in DATASETS:
        raise ValueError('Cylinder coefficient table requires an inside or outside surface.')
    filename, expected_hash = DATASETS[surface]
    raw = Path(__file__).with_name('data').joinpath(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError('Cylinder coefficient dataset integrity check failed.')
    data = json.loads(raw)
    nodes = {tuple(node['ratios']): node for node in data['nodes']}
    if data['surface'] != surface or len(nodes) != math.prod(map(len, data['axes'])):
        raise ValueError('Cylinder coefficient dataset structure is invalid.')
    return data, nodes


def _bracket(axis, value):
    # Only numerical roundoff at a tabulated node is snapped, never extrapolation.
    # Requested/evaluated coordinates and every snap remain in the saved evidence.
    for node in axis:
        if math.isclose(value, node, rel_tol=1e-12, abs_tol=1e-14):
            return node, [(node, 1.0)]
    if not axis[0] <= value <= axis[-1]:
        raise ValueError('Geometry is outside the cylinder coefficient table; extrapolation is not supported.')
    high = bisect_left(axis, value)
    low = high - 1
    weight = (value-axis[low])/(axis[high]-axis[low])
    return value, [(axis[low], 1-weight), (axis[high], weight)]


def lookup_coefficients(surface, ratios):
    if set(ratios) != set(AXIS_KEYS):
        raise ValueError('Cylinder lookup requires t_over_ri, a_over_c and a_over_t.')
    requested = {key: ratios[key] for key in AXIS_KEYS}
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0
           for v in requested.values()):
        raise ValueError('Cylinder lookup ratios must be finite, nonnegative numbers.')
    data, nodes = _dataset(surface)
    evaluated, brackets = {}, []
    for key, axis in zip(AXIS_KEYS, data['axes']):
        coordinate, bracket = _bracket(axis, requested[key])
        evaluated[key] = coordinate
        brackets.append(bracket)
    a0, a1, corners = [0.0]*7, [0.0]*7, []
    for combination in product(*brackets):
        coordinate = tuple(pair[0] for pair in combination)
        weight = math.prod(pair[1] for pair in combination)
        node = nodes[coordinate]
        for result, name in [(a0, 'a0'), (a1, 'a1')]:
            for j, value in enumerate(node[name]):
                result[j] += weight*value
        corners.append({**deepcopy(node), 'weight': weight})
    evidence = {'dataset_id': data['id'], 'dataset_version': data['version'],
                'dataset_sha256': DATASETS[surface][1], 'table': data['table'], 'surface': surface,
                'source': deepcopy(data['source']), 'axis_order': list(AXIS_KEYS),
                'axis_convention': data['axis_convention'], 'interpolation': data['interpolation'],
                'requested': requested, 'evaluated': evaluated,
                'snapped_axes': [k for k in AXIS_KEYS if requested[k] != evaluated[k]],
                'snap_tolerance': {'relative': 1e-12, 'absolute': 1e-14},
                'corners': corners, 'source_header_notes': list(data['source_header_notes']),
                'verification': data['verification']}
    return a0, a1, evidence
