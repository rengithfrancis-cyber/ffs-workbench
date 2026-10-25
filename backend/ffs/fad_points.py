"""The assessed FAD points of a result, including the crack front (0.99.41, EDR-H82, review R-52/R36-03).

On the longitudinal cylinder table and manual-coefficient routes the FAD status is decided over the whole crack front (crack_front.py), but
``fad['points']`` holds only the two 9B.14.3 endpoints. Every consumer that ranks, compares or plots Kr — load cases, studies, reruns,
comparisons, the limiting-flaw and tearing series, Annex 9I and the reports — takes its points from here, so an interior maximum is never
dropped."""


def interior_point(fad):
    """The crack front's interior maximum as an assessment point, or None (no front, or the front is incomplete)."""
    cf = (fad or {}).get('crack_front') or {}
    if not cf.get('complete'):
        return None
    interior = cf.get('interior_maximum')
    if interior is None and (cf.get('governing') or {}).get('location') == 'interior':
        interior = cf['governing']                                    # results stored by 0.99.36–0.99.40 carry only the governing point
    if interior is None or interior.get('kr') is None:
        return None
    limit = fad.get('kr_limit')
    return {'position': 'interior', 'angle': interior['angle'], 'kr': interior['kr'],
            'within_envelope': limit is not None and interior['kr'] <= limit}


def assessed_points(fad):
    """fad['points'] (position, kr, within_envelope) followed by the interior crack-front maximum where one was evaluated."""
    points = [{'position': p['position'], 'kr': p.get('kr'), 'within_envelope': p.get('within_envelope')} for p in (fad or {}).get('points', [])]
    interior = interior_point(fad)
    return points + ([interior] if interior else [])


def governing_point(fad):
    """The assessed point with the highest Kr, or None when no point has a Kr."""
    return max((p for p in assessed_points(fad) if p['kr'] is not None), key=lambda p: p['kr'], default=None)


def governing_kr(fad):
    point = governing_point(fad)
    return point['kr'] if point else None
