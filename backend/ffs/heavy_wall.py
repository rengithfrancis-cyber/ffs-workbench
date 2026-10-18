"""Heavy-wall cylinder reference stress, Eq. 9C.124 with Table 9C.2 (1 ≤ t/Ri ≤ 3).

Source: supplied 2021 PDF 799–800 (9C.14) and 806–810 (Table 9C.2). σref = F_ref·p;
F_ref already includes inside crack-face pressure. Interpolation is a project
choice pending engineering approval; extrapolation is never performed.
"""
from copy import deepcopy
from functools import lru_cache
from itertools import product
import hashlib
import json
import math
from pathlib import Path

DATASET = ('table_9c_2_2021.json', 'b0b3f22ce93afc2529f187452e18fa1873f5e41e51ef97cd0416376c79ef6434')
AXIS_KEYS = ('t_over_ri', 'a_over_c', 'a_over_t')
LABELS = {'t_over_ri': 't/Ri', 'a_over_c': 'a/c', 'a_over_t': 'a/t'}
HEAVY_WALL_MIN = 1.0


class HeavyWallUnavailable(ValueError):
    pass


@lru_cache(maxsize=1)
def _dataset():
    filename, expected = DATASET
    raw = Path(__file__).with_name('data').joinpath(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Table 9C.2 dataset integrity check failed.')
    data = json.loads(raw)
    nodes = {tuple(node['ratios']): node for node in data['nodes']}
    if len(nodes) != math.prod(map(len, data['axes'])):
        raise ValueError('Table 9C.2 dataset structure is invalid.')
    return data, nodes


def _bracket(key, axis, value):
    # Snap only numerical roundoff at a node; outside the printed axis is refused.
    for node in axis:
        if math.isclose(value, node, rel_tol=1e-12, abs_tol=1e-14):
            return node, [(node, 1.0)]
    if not axis[0] <= value <= axis[-1]:
        raise HeavyWallUnavailable(
            f'{LABELS[key]} = {value:.6g} is outside Table 9C.2 ({axis[0]:g} to {axis[-1]:g}); '
            'extrapolation is not supported.')
    high = next(i for i, node in enumerate(axis) if node > value)
    weight = (value-axis[high-1])/(axis[high]-axis[high-1])
    return value, [(axis[high-1], 1-weight), (axis[high], weight)]


def lookup_f_ref(ratios, surface='inside'):
    if surface not in ('inside', 'outside'):
        raise ValueError('Table 9C.2 requires an inside or outside surface.')
    column = 'internal' if surface == 'inside' else 'external'
    data, nodes = _dataset()
    evaluated, brackets = {}, []
    for key, axis in zip(AXIS_KEYS, data['axes']):
        coordinate, bracket = _bracket(key, axis, ratios[key])
        evaluated[key] = coordinate
        brackets.append(bracket)
    value, corners = 0.0, []
    for combination in product(*brackets):
        node = nodes[tuple(pair[0] for pair in combination)]
        weight = math.prod(pair[1] for pair in combination)
        value += weight*node[column]
        corners.append({'ratios': list(node['ratios']), 'f_ref': node[column], 'pdf_page': node['pdf_page'], 'weight': weight})
    evidence = {'dataset_id': data['id'], 'dataset_version': data['version'], 'dataset_sha256': DATASET[1],
                'table': data['table'], 'column': column, 'source': deepcopy(data['source']),
                'interpolation': data['interpolation'], 'domain': data['domain'], 'axis_order': list(AXIS_KEYS),
                'requested': {k: ratios[k] for k in AXIS_KEYS}, 'evaluated': evaluated,
                'corners': corners, 'verification': data['verification']}
    return value, evidence
