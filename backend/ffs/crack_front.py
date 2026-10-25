"""Full crack-front evaluation of a semi-elliptical surface crack (0.99.36, EDR-H75): plan packages P3/P4.

9.4.3.2 STEP 12.2 asks for the critical location along the crack front. The engine's two endpoint points (φ = π/2 deepest, φ = 0 surface)
keep the dedicated 9B.14.3 forms; this module evaluates the interior 0 < φ < π/2 with the adopted 9B.14.4 kernel (EDR-H74) and takes the
governing complete FAD result over the endpoints and the interior. K-primary, K-secondary and K-residual are calculated at the same angle,
STEPs 8/9 and the interaction are applied point by point, and the governing point is the one with the highest Kr (the reference stress,
hence Lr, is a property of the section and is the same for every point). Project choices, recorded in EDR-H75:

- FAD length at φ: l = √(c² cos² φ + a² sin² φ), equal to c at φ = 0 and a at φ = π/2 (PTB-14:2023 Example 9.7, printed 9-42, PDF 398);
- constraint at interior points: the deepest-point constraint selected for the assessment (Example 9.7 uses plane strain at the deepest
  point and at 45°);
- interaction: Table 9.3 at each point's own Lr/X; manual or published ξ is bound to an endpoint and cannot serve an interior point, so the
  front is incomplete where a secondary/residual K needs it;
- search (0.99.41, EDR-H82, review R-50/R36-01): a scan of 1° steps on 1°–89° plus logarithmically spaced angles in each endpoint
  neighbourhood (10⁻⁴°–0.5° from 0° and from 90°), because the interior kernel can rise steeply toward either endpoint and its limit there
  differs from the 9B.14.3 endpoint value; every local maximum of the scan (including one at either end of it) is refined by golden-section
  search to 1e-4° over its neighbouring scan intervals. Both endpoints are always candidates. The refined Kr, the change from the scan and
  the remaining trend at each scan end are reported. (0.99.36 used a 5° grid on 5°–85° and refined only its highest point.)
"""
import math

EDGE_DEGREES = [1e-4, 1e-3, 1e-2, 0.05, 0.1, 0.25, 0.5]
GRID_DEGREES = sorted(EDGE_DEGREES + [1.0*i for i in range(1, 90)] + [90.0 - d for d in EDGE_DEGREES])
TOLERANCE_DEGREES = 1e-4
MAX_ITERATIONS = 60
EPSILON_DEGREES = EDGE_DEGREES[0]   # the interior search stays strictly inside (0°, 90°); the endpoints are their own candidates
# An interior maximum in an endpoint neighbourhood (within 0.5°) whose Kr is within this relative amount of that endpoint's Kr is the
# endpoint itself in the limit (the front is continuous there): the endpoint governs (EDR-H82).
TIE_RELATIVE = 1e-6


def fad_length(a, c, phi):
    return math.sqrt((c*math.cos(phi))**2 + (a*math.sin(phi))**2)


def evaluate_front(k_at, kr_at, endpoints):
    """k_at(φ) → point dict (kp, k_sr, ... in the result unit) at the interior angle φ (radians); kr_at(point) → FAD dict for that point
    (kr None when incomplete). endpoints: the engine's evaluated FAD points. Returns the crack-front block."""
    def evaluated(deg):
        point = k_at(math.radians(deg))
        fad = kr_at(point)
        return {'angle': deg, 'kp': point['kp'], 'k_residual': point['k_residual'], 'k_secondary': point['k_secondary'], 'k_sr': point['k_sr'],
                'gi': point['gi'], 'fad_length': point['fad_length'], 'kr': fad['kr'], 'phi': fad['phi'], 'x': fad['x'], 'xi': fad['xi'],
                'missing': fad['missing'], **({'step_8_9': fad['step_8_9']} if fad.get('step_8_9') else {})}

    grid = [evaluated(deg) for deg in GRID_DEGREES]
    incomplete = [p['angle'] for p in grid if p['kr'] is None]
    block = {'method': 'API 579-1:2021 9B.14.4 interior kernel as adopted (EDR-H74); endpoints by 9B.14.3', 'policy': 'EDR-H75',
             'grid_degrees': GRID_DEGREES, 'tolerance_degrees': TOLERANCE_DEGREES, 'points': grid,
             'fad_length_rule': 'l = sqrt(c^2 cos^2 phi + a^2 sin^2 phi) (PTB-14:2023 Example 9.7, PDF 398)'}
    if incomplete:
        block.update(complete=False, incomplete_angles=incomplete, governing=None,
                     note='The interior front needs Table 9.3 ξ at each point; manual or published ξ belongs to an endpoint. The front is not '
                          'assessed and the FAD is incomplete.')
        return block
    krs = [p['kr'] for p in grid]
    last = len(grid) - 1
    maxima = [i for i in range(len(grid)) if (i == 0 or krs[i] >= krs[i - 1]) and (i == last or krs[i] >= krs[i + 1])
              and not (i > 0 and krs[i] == krs[i - 1])]                                    # a plateau counts once
    cache = {}

    def kr_of(deg):
        if deg not in cache:
            cache[deg] = evaluated(deg)
        return cache[deg]['kr']

    ratio = (math.sqrt(5) - 1)/2
    refinements = []
    for i in maxima:
        lo = GRID_DEGREES[i - 1] if i > 0 else EPSILON_DEGREES
        hi = GRID_DEGREES[i + 1] if i < last else 90.0 - EPSILON_DEGREES
        x1, x2 = hi - ratio*(hi - lo), lo + ratio*(hi - lo)
        iterations = 0
        while hi - lo > TOLERANCE_DEGREES and iterations < MAX_ITERATIONS:
            iterations += 1
            if kr_of(x1) >= kr_of(x2):
                hi, x2 = x2, x1
                x1 = hi - ratio*(hi - lo)
            else:
                lo, x1 = x1, x2
                x2 = lo + ratio*(hi - lo)
        refinements.append({'scan_angle': GRID_DEGREES[i], 'scan_kr': krs[i], 'iterations': iterations, 'bracket_degrees': [lo, hi],
                            'converged': hi - lo <= TOLERANCE_DEGREES})
    best = max(range(len(grid)), key=lambda i: krs[i])
    pool = list(cache.values()) + grid
    refined = max(pool, key=lambda p: p['kr'])
    converged = all(r['converged'] for r in refinements)
    candidates = [{'location': 'interior', 'angle': refined['angle'], 'kr': refined['kr']}]
    for p in endpoints:
        if p.get('kr') is not None:
            candidates.append({'location': p['position'], 'angle': 90.0 if p['position'] == 'base' else 0.0, 'kr': p['kr']})
    governing = max(candidates, key=lambda c: c['kr'])
    if governing['location'] == 'interior':
        near = 'base' if refined['angle'] >= 89.5 else 'edge' if refined['angle'] <= 0.5 else None
        end = next((c for c in candidates if c['location'] == near), None)
        if end and governing['kr'] - end['kr'] <= TIE_RELATIVE*abs(governing['kr']):
            governing = end
    # how much the interior Kr is still changing at the ends of the scan (the kernel's limit toward each endpoint)
    trend = {'surface': krs[0] - krs[1], 'deepest': krs[last] - krs[last - 1]}
    block.update(complete=converged, governing=governing, interior_maximum=refined, local_maxima=refinements, edge_trend=trend,
                 refinement={'iterations': sum(r['iterations'] for r in refinements), 'maxima_refined': len(refinements), 'converged': converged,
                             'bracket_degrees': next(r['bracket_degrees'] for r in refinements
                                                     if r['scan_angle'] == GRID_DEGREES[best]) if refinements else None,
                             'kr_change_from_grid': refined['kr'] - grid[best]['kr']},
                 **({} if converged else {'note': 'A refinement did not reach its tolerance within the iteration cap; the front is incomplete.'}))
    return block
