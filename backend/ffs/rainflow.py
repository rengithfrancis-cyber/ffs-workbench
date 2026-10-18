"""Uniaxial rainflow cycle counting with reordering (Annex 14C, 14C.3.1; supplied 2021 PDF 1449–1450).

ASTM E1049 three-point method as written in 14C.3.1.2 STEPS 1–12. The source records each cycle's range
(STEP 10); the two points that close the cycle are kept as well so a crack growth calculation can form
R = Kmin/Kmax. The history is treated as periodic (STEP 2), so every counted cycle is a full cycle.
"""
from collections import Counter

RAINFLOW_VERSION = '1.0.0'
SOURCE = 'Supplied API 579-1/ASME FFS-1:2021 Annex 14C, 14C.3.1 Rainflow Cycle Counting – With Reordering (PDF 1449–1450)'


def reorder(values):
    """STEP 2: begin and end with the absolute maximum peak or valley (periodic history)."""
    peak = max(range(len(values)), key=lambda i: abs(values[i]))
    return values[peak:] + values[:peak] + [values[peak]]


def reversals(values):
    """STEP 3: keep only reversal peaks and valleys (repeated values and intermediate points removed)."""
    points = []
    for v in values:
        if points and v == points[-1]:
            continue
        if len(points) >= 2 and (points[-1]-points[-2])*(v-points[-1]) > 0:
            points[-1] = v          # same direction: the previous point was intermediate
        else:
            points.append(v)
    return points


def count(values):
    """STEPS 4–12. Returns the counted cycles in order: {'range', 'low', 'high'}."""
    if len(values) < 2:
        raise ValueError('A loading history needs at least two values.')
    history = reversals(reorder(list(values)))
    cycles = []
    while len(history) >= 3:                      # STEP 5
        q = 2                                     # STEP 6 (zero-based index of the third point)
        while q < len(history):                   # STEP 7
            x = abs(history[q]-history[q-1])      # Eq. 14C.60
            y = abs(history[q-1]-history[q-2])    # Eq. 14C.61
            if x < y:                             # STEP 9(1)
                q += 1
                continue
            pair = history[q-2], history[q-1]     # STEP 10: range Y
            cycles.append({'range': y, 'low': min(pair), 'high': max(pair)})
            del history[q-2:q]                    # STEP 11: remove the cycle's start and end points
            break
        else:
            break                                 # no further cycle closes (STEP 12)
    return cycles


def to_block(cycles, *, digits=12):
    """Group identical counted cycles into load steps (cycles, min, max), largest range first."""
    grouped = Counter((round(c['low'], digits), round(c['high'], digits)) for c in cycles if c['range'] > 0)
    return [{'cycles': n, 'min_factor': low, 'max_factor': high}
            for (low, high), n in sorted(grouped.items(), key=lambda item: (item[0][0]-item[0][1], item[0][0]))]


def rainflow(values):
    cycles = count(values)
    return {'rainflow_version': RAINFLOW_VERSION, 'source': SOURCE, 'cycles': cycles, 'cycle_count': len(cycles),
            'block': to_block(cycles),
            'notes': ['The history is treated as periodic and reordered to start and end at its absolute maximum (14C.3.1.2 STEP 2); '
                      'every counted cycle is a full cycle. If the sequence of events is unknown, the worst-case sequence should be chosen (STEP 1).',
                      'The source records each cycle range; the low and high points that close each cycle are also kept for crack growth.']}
