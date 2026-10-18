"""Bounded tensor-grid interpolation utility; no ASME coefficient tables bundled.

This utility is tested with analytic fixtures. Adoption for each code table still
requires verification of that table's interpolation rules and domain.
"""
from bisect import bisect_left
from itertools import product
from math import isfinite


def interpolate_3d(axes, values, point):
    if len(axes) != 3 or len(point) != 3:
        raise ValueError("Exactly three axes and coordinates are required.")
    brackets = []
    for axis, target in zip(axes, point):
        if len(axis) < 2 or any(not isfinite(v) for v in axis):
            raise ValueError("Each axis needs at least two finite nodes.")
        if any(a >= b for a, b in zip(axis, axis[1:])):
            raise ValueError("Axis nodes must be strictly increasing.")
        if not isfinite(target) or not axis[0] <= target <= axis[-1]:
            raise ValueError("Extrapolation is not supported.")
        high = bisect_left(axis, target)
        if high < len(axis) and axis[high] == target:
            brackets.append([(high, 1.0)])
        else:
            low = high - 1
            weight = (target - axis[low]) / (axis[high] - axis[low])
            brackets.append([(low, 1 - weight), (high, weight)])
    result, corners = 0.0, []
    for corner in product(*brackets):
        key = tuple(v[0] for v in corner)
        weight = corner[0][1] * corner[1][1] * corner[2][1]
        if key not in values or not isfinite(values[key]):
            raise ValueError(f"Missing or invalid coefficient at grid node {key}.")
        result += weight * values[key]
        corners.append({"node": key, "weight": weight, "value": values[key]})
    return {"value": result, "corners": corners}

