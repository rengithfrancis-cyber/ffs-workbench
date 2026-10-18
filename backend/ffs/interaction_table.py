"""Traceable, opt-in lookup from the supplied 2021 Table 9.3.

Bilinear interpolation is an explicit project choice, not a claim that the table
page specifies it. The source publication status and independent review are open.
"""
from bisect import bisect_left
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

DATASET_SHA256 = '9c7fa236ef33fc82e5d8c132c29df4980dcc8d90d4e2092c91d9414d7233ac54'
SOURCE = 'Supplied API 579-1/ASME FFS-1:2021, Table 9.3, printed p. 9-33 (PDF 487); publication status unverified; bilinear interpolation pending independent review.'


class InteractionUnavailable(ValueError):
    pass


@lru_cache(maxsize=1)
def _dataset():
    raw = Path(__file__).with_name('data').joinpath('table_9_3_2021.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATASET_SHA256:
        raise ValueError('Table 9.3 dataset integrity check failed.')
    return json.loads(raw)


def _bracket(axis, target):
    high = bisect_left(axis, target)
    if axis[high] == target:
        return [(high, 1.0)]
    low = high - 1
    upper_weight = (target - axis[low]) / (axis[high] - axis[low])
    return [(low, 1 - upper_weight), (high, upper_weight)]


def lookup_xi(lr, x):
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in (lr, x)):
        raise InteractionUnavailable('Table 9.3 requires finite, nonnegative Lr and X.')
    data = _dataset()
    # These are the explicitly labelled >=2 row and >=5 column, not extrapolation.
    evaluated_lr, evaluated_x = min(lr, 2.0), min(x, 5.0)
    corners = []
    for i, lw in _bracket(data['axes']['lr'], evaluated_lr):
        for j, xw in _bracket(data['axes']['x'], evaluated_x):
            value = data['values'][i][j]
            if value is None:
                raise InteractionUnavailable('Table 9.3 has a blank Lr=0, X=0 cell in the supplied PDF. This lookup touches that cell; use reviewed manual ξ. No value was inferred.')
            corners.append({'lr': data['axes']['lr'][i], 'x': data['axes']['x'][j],
                            'xi': value, 'weight': lw * xw})
    xi = sum(c['xi'] * c['weight'] for c in corners)
    return {'xi': xi, 'dataset_id': data['id'], 'dataset_version': data['version'],
            'dataset_sha256': DATASET_SHA256, 'source': dict(data['source']),
            'interpolation': data['interpolation'], 'requested': {'lr': lr, 'x': x},
            'evaluated': {'lr': evaluated_lr, 'x': evaluated_x},
            'terminal_bins_used': {'lr': lr >= 2.0, 'x': x >= 5.0}, 'corners': corners,
            'verification': 'source_transcription_checked_independent_review_pending'}
