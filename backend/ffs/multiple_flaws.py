"""9.3.6.5 multiple surface flaws: alignment and combination (supplied 2021 PDF 464–465, Figure 9.8, PDF 495–497).

Each flaw must already be characterized individually (9.3.6.5(b)(1)): parallel to a principal
plane, with its effective length 2c and depth a. Implemented for surface-breaking flaws only:
- STEP 2 alignment: parallel planes spaced ≤ 13 mm (0.5 in) are coplanar; projected flaws that
  overlap are combined into the inscribed rectangle (overall length, greatest depth).
- STEP 3 combination: adjacent coplanar surface flaws combine when the gap
  S ≤ max(0.5·a1, 0.5·a2) (Figure 9.8(b), surface flaw #1).
Each neighbouring pair is tested on its own dimensions; chains of qualifying pairs combine, and as
9.3.6.5(b)(3) permits the enlarged flaw is not re-tested with its combined dimensions.
Subsurface and clad-interface criteria are not implemented.
"""


def _within(value, limit):
    # Inclusive limit with a roundoff allowance, so a measured value equal to the limit qualifies.
    return value <= limit + 1e-9*max(abs(limit), 1.0)


def _coplanar_groups(flaws, spacing):
    # Planes within the spacing are coplanar; chains of such planes are grouped (conservative reading).
    order = sorted(range(len(flaws)), key=lambda i: flaws[i].plane_offset)
    groups, current = [], [order[0]]
    for i in order[1:]:
        if _within(flaws[i].plane_offset - flaws[current[-1]].plane_offset, spacing):
            current.append(i)
        else:
            groups.append(current); current = [i]
    groups.append(current)
    return groups


def _rectangle(members, flaws):
    start = min(flaws[i].start for i in members)
    end = max(flaws[i].start + flaws[i].length for i in members)
    return {'members': sorted(members), 'start': start, 'end': end, 'length': end-start,
            'depth': max(flaws[i].depth for i in members)}


def evaluate_flaw_group(flaws, unit_system):
    if not flaws:
        raise ValueError('Enter at least one flaw.')
    spacing = 13.0 if unit_system == 'SI' else 0.5
    unit = 'mm' if unit_system == 'SI' else 'in'
    steps, results = [], []
    for plane in _coplanar_groups(flaws, spacing):
        # STEP 2: combine flaws whose projections overlap (touching counts as overlap).
        rectangles = []
        for i in sorted(plane, key=lambda k: flaws[k].start):
            if rectangles and _within(flaws[i].start, rectangles[-1]['end']):
                rectangles[-1] = _rectangle(rectangles[-1]['members']+[i], flaws)
                rectangles[-1]['rule'] = 'overlap after projection (9.3.6.5(b)(2))'
            else:
                rectangles.append({**_rectangle([i], flaws), 'rule': 'single flaw'})
        # STEP 3: test each neighbouring pair on its own (pre-STEP-3) dimensions. Qualifying pairs chain into
        # one flaw; the enlarged flaw is not re-tested with its combined dimensions (9.3.6.5(b)(3)).
        combined = [dict(rectangles[0])]
        for previous, rect in zip(rectangles, rectangles[1:]):
            gap = rect['start'] - previous['end']
            limit = max(0.5*previous['depth'], 0.5*rect['depth'])
            qualifies = _within(gap, limit)
            steps.append({'flaws': [previous['members'], rect['members']], 'gap': gap, 'limit': limit, 'combined': qualifies})
            if qualifies:
                merged = _rectangle(combined[-1]['members']+rect['members'], flaws)
                merged['rule'] = 'combination S ≤ max(0.5a1, 0.5a2) (Figure 9.8(b))'
                combined[-1] = merged
            else:
                combined.append(dict(rect))
        results.extend({**r, 'coplanar_members': sorted(plane)} for r in combined)
    return {'clause': '9.3.6.5', 'unit': unit, 'coplanar_spacing': spacing, 'groups': results, 'combination_checks': steps,
            'notes': ['Flaws are assumed individually characterized and parallel to a principal plane (9.3.6.5(b)(1)).',
                      'Only surface-breaking flaws are handled; subsurface and clad-interface criteria of Figure 9.8 are not implemented.',
                      'If the resulting flaws do not interact, each is analysed independently and the worst case governs (9.3.6.5(a)).',
                      'Combination is not required for fatigue or SCC crack-growth analysis (9.3.6.5(c)).'],
            'source_pdf_pages': [464, 465, 495, 496, 497]}
