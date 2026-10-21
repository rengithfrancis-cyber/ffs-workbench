"""9.3.6.5 multiple surface flaws: alignment and combination (supplied 2021 PDF 464–465, Figure 9.8, PDF 495–497).

Each flaw must already be characterized individually (9.3.6.5(b)(1)): parallel to a principal
plane, with its effective length 2c and depth a (surface) or height 2a and ligament d (embedded, 0.99.17):
- STEP 2 alignment: parallel planes spaced ≤ 13 mm (0.5 in) are coplanar; projected flaws that
  overlap are combined into the inscribed rectangle (overall length, greatest depth).
- STEP 3 combination: adjacent coplanar surface flaws combine when the gap
  S ≤ max(0.5·a1, 0.5·a2) (Figure 9.8(b), surface flaw #1).
Each neighbouring pair is tested on its own dimensions; chains of qualifying pairs combine, and as
9.3.6.5(b)(3) permits the enlarged flaw is not re-tested with its combined dimensions.
0.99.17 (EDR-H56): embedded flaws, the Figure 9.8(b) subsurface limits and the Figure 9.8(c) nonaligned limits; an embedded flaw
with d < 0.4·a is recategorized first (Eqs. 9.8/9.9).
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


def recategorize_embedded(start, length, height, ligament):
    """9.3.6.6(b)(1), Figure 9.9(a), Eqs. 9.8/9.9: an embedded flaw of height 2a_b and length 2c_b at ligament d from the surface becomes a
    surface flaw with 2c_s = 2c_b + 2d and a_s = 2a_b + d (the length grows by d at each end). Returns the new (start, length, depth)."""
    return start - ligament, length + 2*ligament, height + ligament


def must_recategorize(height, ligament):
    """9.3.6.6(b)(1)(i): an embedded flaw shall be recategorized as a surface flaw when d < 0.4·a_b (a_b = half the flaw height)."""
    limit = 0.4*(height/2)
    return ligament < limit - 1e-9*max(abs(limit), 1.0)        # d equal to 0.4·a_b (within roundoff) stays embedded


def _box(flaw):
    """The flaw as a rectangle in its plane: x along the length, y from the reference surface (0 for a surface flaw)."""
    y0 = 0.0 if flaw['kind'] == 'surface' else flaw['ligament']
    return {'x0': flaw['start'], 'x1': flaw['start'] + flaw['length'], 'y0': y0, 'y1': y0 + flaw['depth'], 'kind': flaw['kind'], 'depth': flaw['depth']}


def _limit(a, b):
    """Figure 9.8(b)/(c) combination distance for a pair: surface depth a (uses 0.5a), embedded height 2a (uses a)."""
    ra = 0.5*a['depth']            # 0.5·a for a surface flaw of depth a; a for an embedded flaw of height 2a — both are half the extent
    rb = 0.5*b['depth']
    return max(ra, rb)


def _rectangle(members, boxes):
    x0 = min(boxes[i]['x0'] for i in members); x1 = max(boxes[i]['x1'] for i in members)
    y0 = min(boxes[i]['y0'] for i in members); y1 = max(boxes[i]['y1'] for i in members)
    surface = any(boxes[i]['kind'] == 'surface' for i in members) or y0 <= 0
    out = {'members': sorted(members), 'start': x0, 'end': x1, 'length': x1 - x0, 'kind': 'surface' if surface else 'embedded',
           'depth': y1 if surface else y1 - y0}
    if not surface:
        out['ligament'] = y0
    return out


def _gap(lo0, hi0, lo1, hi1):
    return max(lo1 - hi0, lo0 - hi1, 0.0)


def evaluate_flaw_group(flaws, unit_system):
    if not flaws:
        raise ValueError('Enter at least one flaw.')
    spacing = 13.0 if unit_system == 'SI' else 0.5
    unit = 'mm' if unit_system == 'SI' else 'in'
    steps, results, recategorized = [], [], []
    entries = []
    for i, f in enumerate(flaws):
        kind = getattr(f, 'kind', 'surface')
        e = {'start': f.start, 'length': f.length, 'depth': f.depth, 'kind': kind, 'plane_offset': f.plane_offset,
             'ligament': getattr(f, 'ligament', None)}
        if kind == 'embedded':
            if e['ligament'] is None:
                raise ValueError(f'Flaw {i + 1} is embedded: enter its ligament d to the nearer surface (Figure 9.1).')
            if must_recategorize(e['depth'], e['ligament']):
                # STEP 0 (9.3.6.6(b)(1)(i)): recategorize before alignment and combination.
                e['start'], e['length'], e['depth'] = recategorize_embedded(e['start'], e['length'], e['depth'], e['ligament'])
                e['kind'], e['ligament'] = 'surface', None
                recategorized.append({'flaw': i, 'rule': 'd < 0.4·a_b: recategorized as a surface flaw (9.3.6.6(b)(1)(i), Eqs. 9.8/9.9)',
                                      'start': e['start'], 'length': e['length'], 'depth': e['depth']})
        entries.append(e)

    class _P:                       # plane offsets for the coplanar grouping
        def __init__(self, e): self.plane_offset = e['plane_offset']
    for plane in _coplanar_groups([_P(e) for e in entries], spacing):
        boxes = {i: _box(entries[i]) for i in plane}
        # STEP 2: flaws whose projections overlap (touching counts) are combined into the inscribed rectangle.
        parent = {i: i for i in plane}

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]; i = parent[i]
            return i
        rule = {}
        ordered = sorted(plane, key=lambda k: (boxes[k]['x0'], boxes[k]['y0']))
        for n, i in enumerate(ordered):
            for j in ordered[n + 1:]:
                a, b = boxes[i], boxes[j]
                if _within(_gap(a['x0'], a['x1'], b['x0'], b['x1']), 0.0) and _within(_gap(a['y0'], a['y1'], b['y0'], b['y1']), 0.0):
                    parent[find(j)] = find(i); rule[find(i)] = 'overlap after projection (9.3.6.5(b)(2))'
        clusters = {}
        for i in plane:
            clusters.setdefault(find(i), []).append(i)
        rects = []
        for root, members in clusters.items():
            r = _rectangle(members, boxes)
            r['rule'] = rule.get(root, 'single flaw') if len(members) > 1 else 'single flaw'
            rects.append(r)
        rects.sort(key=lambda r: (r['start'], r['members']))
        # STEP 3: test each pair on its own (pre-STEP-3) dimensions (Figure 9.8(b) aligned, 9.8(c) nonaligned: both gaps within the
        # limit). Qualifying pairs chain into one flaw; the enlarged flaw is not re-tested (9.3.6.5(b)(3)).
        rb = [{'x0': r['start'], 'x1': r['end'], 'y0': r.get('ligament', 0.0) if r['kind'] == 'embedded' else 0.0,
               'y1': (r.get('ligament', 0.0) + r['depth']) if r['kind'] == 'embedded' else r['depth'], 'kind': r['kind'], 'depth': r['depth']} for r in rects]
        link = list(range(len(rects)))

        def root(k):
            while link[k] != k:
                link[k] = link[link[k]]; k = link[k]
            return k
        for m in range(len(rects)):
            for n in range(m + 1, len(rects)):
                a, b = rb[m], rb[n]
                sx, sy = _gap(a['x0'], a['x1'], b['x0'], b['x1']), _gap(a['y0'], a['y1'], b['y0'], b['y1'])
                limit = _limit(a, b)
                qualifies = _within(sx, limit) and _within(sy, limit)
                kinds = '–'.join(sorted((a['kind'], b['kind'])))
                steps.append({'flaws': [rects[m]['members'], rects[n]['members']], 'gap': sx, 'gap_depth': sy, 'limit': limit,
                              'pair': kinds, 'combined': qualifies})
                if qualifies:
                    link[root(n)] = root(m)
        merged = {}
        for k in range(len(rects)):
            merged.setdefault(root(k), []).append(k)
        for ks in merged.values():
            members = sorted(i for k in ks for i in rects[k]['members'])
            if len(ks) == 1:
                out = rects[ks[0]]
            else:
                out = _rectangle(members, boxes)
                out['rule'] = ('combination S ≤ max(0.5a1, 0.5a2) (Figure 9.8(b))' if all(r['kind'] == 'surface' for r in (rects[k] for k in ks))
                               else 'combination: separations within the Figure 9.8(b)/(c) limits (half the extent of the larger flaw)')
            results.append({**out, 'coplanar_members': sorted(plane)})
    results.sort(key=lambda r: (min(r['coplanar_members']), r['start']))
    return {'clause': '9.3.6.5', 'unit': unit, 'coplanar_spacing': spacing, 'groups': results, 'combination_checks': steps,
            'recategorized': recategorized,
            'notes': ['Flaws are assumed individually characterized and parallel to a principal plane (9.3.6.5(b)(1)).',
                      'Surface flaws have depth a from the reference surface; embedded flaws have height 2a and ligament d to that surface. '
                      'An embedded flaw with d < 0.4·a is first recategorized as a surface flaw (9.3.6.6(b)(1)(i), Eqs. 9.8/9.9).',
                      'Combination limits (Figure 9.8(b)/(c)): two surface flaws S ≤ max(0.5a1, 0.5a2); embedded flaws S ≤ max(a1, a2) with 2a the heights; '
                      'a surface and an embedded flaw S ≤ max(0.5a_surface, a_embedded); nonaligned flaws need both separations within the limit.',
                      'Clad-interface reference surfaces are treated like the pressure-retaining surface.',
                      'If the resulting flaws do not interact, each is analysed independently and the worst case governs (9.3.6.5(a)).',
                      'Combination is not required for fatigue or SCC crack-growth analysis (9.3.6.5(c)); an SIF and limit-load solution for the interacting '
                      'geometry may be used instead (9.3.6.5(d)).'],
            'source_pdf_pages': [464, 465, 495, 496, 497, 498]}
