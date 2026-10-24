"""Flaw schematics and FAD charts as self-contained SVG.

The schematics are original drawings that follow the dimensioning conventions of the API 579-1/ASME FFS-1:2021
Annex 9B cylinder figures (wall bands about the centre line, Ri to the inside surface, x measured from the
cracked surface). No figure content is copied from the standard. The drawing is labelled with the entered dimensions.
"""
import math
from html import escape

from .ffs.fad import fad_ordinate

FIGURE_VERSION = '2.15.0'   # 2.15.0 (0.99.31): caption cites the printed page only; 2.14.0 (0.98.10): Figures 9B.24/9B.25 for embedded cracks in spheres; 2.13.0 (0.98.9): Figures 9B.17–9B.20 for cylinders

# Selected crack configuration → code figure and solution identifiers (2021 text: Annex 9B figures PDF 756–759,
# clause titles 9B.5.1–9B.5.11 and 9C.5.1–9C.5.11).
FIGURES = {
    ('longitudinal', 'through_wall'): {
        'figure': '9B.11', 'title': 'Cylinder – Through-wall Crack, Longitudinal Direction', 'pdf_page': 756, 'printed_page': '9B-232'},
    ('circumferential', 'through_wall'): {
        'figure': '9B.12', 'title': 'Cylinder – Through-wall Crack, Circumferential Direction', 'pdf_page': 756, 'printed_page': '9B-232'},
    ('longitudinal', 'infinite'): {
        'figure': '9B.13', 'title': 'Cylinder – Surface Crack, Longitudinal Direction, Infinite Length', 'pdf_page': 757, 'printed_page': '9B-233'},
    ('circumferential', 'infinite'): {
        'figure': '9B.14', 'title': 'Cylinder – Surface Crack, Circumferential Direction, 360 Degrees', 'pdf_page': 758, 'printed_page': '9B-234'},
    ('circumferential', 'semi_elliptical'): {
        'figure': '9B.16', 'title': 'Cylinder – Surface Crack, Circumferential Direction, Semi-Elliptical Shape', 'pdf_page': 760, 'printed_page': '9B-236'},
    ('embedded', 'infinite'): {
        'figure': '9B.3(b)', 'title': 'Plate – Embedded Crack (Infinitely Long Embedded Crack)', 'pdf_page': 750, 'printed_page': '9B-226'},
    ('embedded', 'infinite_reversed'): {
        'figure': '9B.4', 'title': 'Plate – Embedded Crack Re-Characterization (d1/t > 0.5: reversed stress field, infinitely long crack)', 'pdf_page': 750, 'printed_page': '9B-226'},
    ('embedded', 'semi_elliptical_reversed'): {
        'figure': '9B.4', 'title': 'Plate – Embedded Crack Re-Characterization (d1/t > 0.5: reversed stress field)', 'pdf_page': 750, 'printed_page': '9B-226'},
    ('embedded', 'semi_elliptical'): {
        'figure': '9B.3(a)', 'title': 'Plate – Embedded Crack, Elliptical Shape (Finite Length Embedded Crack)', 'pdf_page': 750, 'printed_page': '9B-226'},
    ('embedded', 'cylinder_longitudinal_infinite'): {
        'figure': '9B.17', 'title': 'Cylinder – Embedded Crack, Longitudinal Direction, Infinite Length', 'pdf_page': 761, 'printed_page': '9B-237'},
    ('embedded', 'cylinder_circumferential_infinite'): {
        'figure': '9B.18', 'title': 'Cylinder – Embedded Crack, Circumferential Direction – 360 Degrees', 'pdf_page': 761, 'printed_page': '9B-237'},
    ('embedded', 'cylinder_longitudinal_semi_elliptical'): {
        'figure': '9B.19', 'title': 'Cylinder – Embedded Crack, Longitudinal Direction, Elliptical Shape', 'pdf_page': 762, 'printed_page': '9B-238'},
    ('embedded', 'cylinder_circumferential_semi_elliptical'): {
        'figure': '9B.20', 'title': 'Cylinder – Embedded Crack, Circumferential Direction, Elliptical Shape', 'pdf_page': 763, 'printed_page': '9B-239'},
    ('embedded', 'sphere_infinite'): {
        'figure': '9B.24', 'title': 'Sphere – Embedded Crack, Circumferential Direction, 360 Degrees', 'pdf_page': 766, 'printed_page': '9B-242'},
    ('embedded', 'sphere_semi_elliptical'): {
        'figure': '9B.25', 'title': 'Sphere – Embedded Crack, Circumferential Direction, Elliptical Shape', 'pdf_page': 766, 'printed_page': '9B-242'},
    ('hole', 'tc1'): {
        'figure': '9B.7', 'title': 'Plate With Hole – Through-wall Single Edge Crack', 'pdf_page': 753, 'printed_page': '9B-229'},
    ('hole', 'tc2'): {
        'figure': '9B.8', 'title': 'Plate With Hole – Through-wall Double Edge Crack', 'pdf_page': 754, 'printed_page': '9B-230'},
    ('hole', 'sc1'): {
        'figure': '9B.9', 'title': 'Plate With Hole – Surface Crack, Semi-Elliptical Shape', 'pdf_page': 755, 'printed_page': '9B-231'},
    ('hole', 'sc2'): {
        'figure': '9B.10', 'title': 'Plate With Hole – Corner Crack, Semi-Elliptical Shape', 'pdf_page': 755, 'printed_page': '9B-231'},
    ('fillet', 'semi_elliptical'): {
        'figure': '9B.33', 'title': 'Crack At Fillet Weld – Surface Crack, Semi-Elliptical Shape', 'pdf_page': 772, 'printed_page': '9B-248'},
    ('ring', '360'): {
        'figure': '9B.28(a)', 'title': 'Ring Stiffened Cylinders – Edge Cracks At Fillet Welds (Internal Ring, Internal Pressure)', 'pdf_page': 769, 'printed_page': '9B-245'},
    ('ring', '360_external'): {
        'figure': '9B.28(b)', 'title': 'Ring Stiffened Cylinders – Edge Cracks At Fillet Welds (External Ring, Partial or Full Vacuum)', 'pdf_page': 769, 'printed_page': '9B-245'},
    ('bar', '360'): {
        'figure': '9B.30', 'title': 'Round Bar – Surface Crack, 360 Degrees', 'pdf_page': 770, 'printed_page': '9B-246'},
    ('bar', 'surface'): {
        'figure': '9B.31', 'title': 'Round Bar – Surface Crack', 'pdf_page': 771, 'printed_page': '9B-247'},
    ('bar', 'bolt'): {
        'figure': '9B.32', 'title': 'Bolt – Surface Crack', 'pdf_page': 771, 'printed_page': '9B-247'},
    ('nozzle', 'corner'): {
        'figure': '9B.27', 'title': 'Nozzle Corner Cracks (crack G of Figure 9B.26)', 'pdf_page': 768, 'printed_page': '9B-244'},
    ('plate', 'through_wall'): {
        'figure': '9B.1', 'title': 'Plate – Through Wall Crack', 'pdf_page': 749, 'printed_page': '9B-225'},
    ('plate', 'semi_elliptical'): {
        'figure': '9B.2(a)', 'title': 'Plate – Surface Crack, Semi-Elliptical Shape (Finite Length Surface Crack)', 'pdf_page': 749, 'printed_page': '9B-225'},
    ('plate', 'infinite'): {
        'figure': '9B.2(b)', 'title': 'Plate – Surface Crack, Semi-Elliptical Shape (Infinitely Long Surface Crack)', 'pdf_page': 749, 'printed_page': '9B-225'},
    ('sphere', 'through_wall'): {
        'figure': '9B.21', 'title': 'Sphere – Through-wall Crack', 'pdf_page': 763, 'printed_page': '9B-239'},
    ('sphere', 'infinite'): {
        'figure': '9B.22', 'title': 'Sphere – Surface Crack, Circumferential Direction, 360 Degrees', 'pdf_page': 764, 'printed_page': '9B-240'},
    ('sphere', 'semi_elliptical'): {
        'figure': '9B.23', 'title': 'Sphere – Surface Crack, Circumferential Direction, Semi-Elliptical Shape', 'pdf_page': 765, 'printed_page': '9B-241'},
    ('longitudinal', 'semi_elliptical'): {
        'figure': '9B.15', 'title': 'Cylinder – Surface Crack, Longitudinal Direction – Semi-Elliptical Shape', 'pdf_page': 759, 'printed_page': '9B-235'},
}
SOLUTIONS = {
    'KCSCLE1': ('9B.5.10', 'RCSCLE1', '9C.5.10', 'internal pressure'),
    'KCSCLE2': ('9B.5.11', 'RCSCLE2', '9C.5.11', 'through-wall fourth order polynomial stress distribution'),
    'KCSCLL1': ('9B.5.4', 'RCSCLL1', '9C.5.4', 'internal pressure'),
    'KCSCLL2': ('9B.5.5', 'RCSCLL2', '9C.5.5', 'through-wall fourth order polynomial stress distribution'),
    'KCTCL': ('9B.5.1', 'RCTCL', '9C.5.1', 'through-wall membrane and bending stress'),
    'KCSCCL1': ('9B.5.7', 'RCSCCL1', '9C.5.7', 'pressure with net-section axial force and bending moment'),
    'KCSCCL2': ('9B.5.8', 'RCSCCL2', '9C.5.8', 'through-wall fourth order polynomial stress distribution'),
    'KCSCCE1': ('9B.5.13', 'RCSCCE1', '9C.5.13', 'internal pressure and net-section axial force'),
    'KCSCCE2': ('9B.5.14', 'RCSCCE2', '9C.5.14', 'fourth order polynomial stress with net-section bending'),
    'KPECL': ('9B.3.7', 'RPECL', '9C.3.7', 'through-wall fourth order polynomial stress distribution'),
    'KPECE1': ('9B.3.8', 'RPECE1', '9C.3.8', 'through-wall membrane and bending stress'),
    'KPECE2': ('9B.3.9', 'RPECE2', '9C.3.9', 'through-wall fourth order polynomial stress distribution'),
    'KCECLL': ('9B.5.16 (→ 9B.3.7)', 'RCECLL', '9C.5.16 (→ 9C.3.7)', 'through-wall fourth order polynomial stress distribution'),
    'KCECCL': ('9B.5.17 (→ 9B.3.7)', 'RCECCL', '9C.5.17 (→ 9C.3.7)', 'through-wall fourth order polynomial stress distribution'),
    'KCECLE': ('9B.5.18 (→ 9B.3.9)', 'RCECLE', '9C.5.18 (Eq. 9C.35)', 'through-wall fourth order polynomial stress distribution'),
    'KCECCE': ('9B.5.19 (→ 9B.3.9)', 'RCECCE', '9C.5.19 (Eq. 9C.35)', 'through-wall fourth order polynomial stress distribution'),
    'KSECCL': ('9B.6.8 (→ 9B.3.7)', 'RSECCL', '9C.6.8 (→ 9C.3.7)', 'through-wall fourth order polynomial stress distribution'),
    'KSECCE': ('9B.6.9 (→ 9B.3.9)', 'RSECCE', '9C.6.9 (→ 9C.3.8)', 'through-wall fourth order polynomial stress distribution'),
    'KPHTC1': ('9B.4.1', 'RPHTC1', '9C.4.1 (9C.27, α by 9C.41)', 'through-wall membrane and bending stress with biaxiality'),
    'KPHTC2': ('9B.4.2', 'RPHTC2', '9C.4.2 (9C.27, α by 9C.42)', 'through-wall membrane and bending stress with biaxiality'),
    'KPHSC1': ('9B.4.3', 'RPHSC1', '9C.4.3 (Eq. 9C.43)', 'through-wall membrane stress'),
    'KPHSC2': ('9B.4.4', 'RPHSC2', '9C.4.4 (9C.27, α by 9C.46)', 'through-wall membrane and bending stress'),
    'KFWSCE1': ('9B.12.1', 'RFWSCE1', '9C.12.1 (→ 9C.3.4.1)', 'through-wall membrane and bending stress at a tee joint'),
    'KRCSCCL1': ('9B.9.1', 'RRCSCCL1', '9C.9.1 (→ 9C.5.8.1)', 'internal pressure, crack at one fillet-weld toe'),
    'KRCSCCL2': ('9B.9.2', 'RRCSCCL2', '9C.9.2 (→ 9C.5.8.1)', 'internal pressure, cracks at both fillet-weld toes'),
    'KBSCL': ('9B.11.1', 'RBSCL', '9C.11.1', 'membrane and bending stress'),
    'KBSCS': ('9B.11.2', 'RBSCS', '9C.11.2', 'membrane and bending stress'),
    'KBSCC': ('9B.11.3', 'RBSCC', '9C.11.3 (→ 9C.11.2)', 'membrane and bending stress'),
    'KBSC': ('9B.11.4', 'RBSC', '9C.11.4 (→ 9C.11.2 with Rth)', 'membrane and bending stress (UNF bolt)'),
    'KNCC1': ('9B.8.1', 'RNCC1', '9C.8.1', 'membrane stress at the corner with the stress concentration factor'),
    'KNCC2': ('9B.8.2', 'RNCC2', '9C.8.2', 'cubic polynomial stress at the corner'),
    'KPTC': ('9B.3.1', 'RPTC', '9C.3.1', 'through-wall membrane and bending stress'),
    'KPSCL1': ('9B.3.2', 'RPSCL1', '9C.3.2', 'through-wall fourth order polynomial stress distribution'),
    'KPSCE1': ('9B.3.4', 'RPSCE1', '9C.3.4', 'through-wall membrane and bending stress'),
    'KPSCE2': ('9B.3.5', 'RPSCE2', '9C.3.5', 'through-wall fourth order polynomial stress distribution'),
    'KSTC': ('9B.6.1', 'RSTC', '9C.6.1', 'through-wall membrane and bending stress or internal pressure'),
    'KSSCCL1': ('9B.6.2', 'RSSCCL1', '9C.6.2', 'internal pressure'),
    'KSSCCL2': ('9B.6.3', 'RSSCCL2', '9C.6.3', 'through-wall fourth order polynomial stress distribution'),
    'KSSCCE1': ('9B.6.5', 'RSSCCE1', '9C.6.5', 'internal pressure'),
    'KSSCCE2': ('9B.6.6', 'RSSCCE2', '9C.6.6', 'through-wall fourth order polynomial stress distribution'),
    'KCTCC1': ('9B.5.2', 'RCTCC1', '9C.5.2', 'through-wall membrane and bending stress'),
    'KCTCC2': ('9B.5.3', 'RCTCC2', '9C.5.3', 'pressure with net-section axial force and bending moment'),
}

# Report palette (2.11.0): near-black ink, neutral greys, one blue accent, print-safe status colours.
WALL, WALL_EDGE, CRACK, INK, MUTED, ACCENT = '#f2f2f7', '#aeaeb2', '#e5484d', '#1d1d1f', '#6e6e73', '#0a66ff'
BASE_COLOR, EDGE_COLOR, GRID, HATCH = '#0a66ff', '#2fa84f', '#ececf0', '#c9dcfb'
SANS = "BlinkMacSystemFont,-apple-system,'SF Pro Text','Helvetica Neue','Segoe UI',Helvetica,Arial,sans-serif"


def _t(value):
    return escape(str(value), quote=True)


def _fmt(value, digits=5):
    if value is None:
        return '—'
    text = f'{value:.{digits}g}' if abs(value) < 1e5 else f'{value:,.0f}'
    return text


def selection(*, method, crack_type='surface', crack_length='finite', surface='inside', orientation='longitudinal',
              inside_radius=None, thickness=None, depth=None, half_length=None, unit='in', component='cylinder', nozzle_thickness=None,
              reversed_field=False, stress=None):
    """Normalise the user's choices into the figure key, solution and code references."""
    if component == 'hole':
        kind = {'KPHTC1': 'tc1', 'KPHTC2': 'tc2', 'KPHSC1': 'sc1', 'KPHSC2': 'sc2'}.get(method, 'sc2')
        figure = FIGURES[('hole', kind)]
        k_clause, reference, r_clause, loading = SOLUTIONS[method if method in SOLUTIONS else 'KPHSC2']
        return {'component': 'hole', 'orientation': 'radial', 'shape': kind, 'surface': 'outside', 'unit': unit,
                'dimensions': {'inside_radius': inside_radius, 'thickness': thickness, 'depth': depth, 'half_length': half_length},
                'solution': method, 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
                'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}
    if component == 'fillet':
        figure = FIGURES[('fillet', 'semi_elliptical')]
        k_clause, reference, r_clause, loading = SOLUTIONS['KFWSCE1']
        return {'component': 'fillet', 'orientation': 'parallel', 'shape': 'semi_elliptical', 'surface': 'outside', 'unit': unit,
                'dimensions': {'inside_radius': inside_radius, 'thickness': thickness, 'depth': depth, 'half_length': half_length,
                               'nozzle_thickness': nozzle_thickness},
                'solution': 'KFWSCE1', 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
                'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}
    if component == 'ring':
        solution = method if method in ('KRCSCCL1', 'KRCSCCL2') else 'KRCSCCL1'
        external = surface == 'outside'
        figure = FIGURES[('ring', '360_external' if external else '360')]
        k_clause, reference, r_clause, loading = SOLUTIONS[solution]
        if external:
            loading = 'partial or full vacuum, crack(s) at the external-ring fillet-weld toe(s) (9B.9.1.2(f))'
        return {'component': 'ring', 'orientation': 'circumferential', 'shape': '360', 'surface': 'outside' if external else 'inside', 'unit': unit,
                'dimensions': {'inside_radius': inside_radius, 'thickness': thickness, 'depth': depth, 'half_length': None},
                'solution': solution, 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
                'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}
    if component == 'bar':
        solution = method if method in ('KBSCL', 'KBSCS', 'KBSCC', 'KBSC') else 'KBSCS'
        shape = {'KBSCL': '360', 'KBSCS': 'straight', 'KBSCC': 'semi_circular', 'KBSC': 'bolt'}[solution]
        figure = FIGURES[('bar', '360' if shape == '360' else 'bolt' if shape == 'bolt' else 'surface')]
        k_clause, reference, r_clause, loading = SOLUTIONS[solution]
        return {'component': 'bar', 'orientation': 'transverse', 'shape': shape, 'surface': 'outside', 'unit': unit,
                'dimensions': {'inside_radius': inside_radius, 'thickness': None, 'depth': depth, 'half_length': None},
                'solution': solution, 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
                'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}
    if component == 'nozzle':
        solution = method if method in ('KNCC1', 'KNCC2') else 'KNCC1'
        figure = FIGURES[('nozzle', 'corner')]
        k_clause, reference, r_clause, loading = SOLUTIONS[solution]
        return {'component': 'nozzle', 'orientation': 'radial', 'shape': 'corner', 'surface': 'corner', 'unit': unit,
                'dimensions': {'inside_radius': inside_radius, 'thickness': thickness, 'depth': depth, 'half_length': None, 'nozzle_thickness': nozzle_thickness},
                'solution': solution, 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
                'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}
    if component == 'embedded':
        shape = 'infinite' if crack_length == 'infinite' else 'semi_elliptical'
        solution = method if method in SOLUTIONS else ('KPECL' if shape == 'infinite' else 'KPECE1')
        # 0.98.5: Figure 9B.4 when the field is reversed (d1/t > 0.5); the KPECE1 stress definition (Figure 9B.5) and sign (Figure 9B.6) are drawn as an inset.
        # 0.98.9: the cylinder identifiers (KCECLL, KCECCL, KCECLE, KCECCE) carry their own Figures 9B.17–9B.20 (9B.5.16.2–9B.5.19.2 note (a));
        # the reversed field is then stated in the drawing (Figure 9B.4 note) instead of replacing the figure.
        if solution.startswith('KC'):
            figure = FIGURES[('embedded', f'cylinder_{orientation}_{shape}')]
        elif solution.startswith('KS'):
            figure = FIGURES[('embedded', f'sphere_{shape}')]   # 0.98.10: Figures 9B.24/9B.25 (9B.6.8.2/9B.6.9.2 note (a))
        else:
            figure = FIGURES[('embedded', shape + ('_reversed' if reversed_field else ''))]
        k_clause, reference, r_clause, loading = SOLUTIONS[solution]
        return {'component': 'embedded', 'orientation': orientation, 'shape': shape, 'surface': 'embedded', 'unit': unit,
                'reversed_field': bool(reversed_field), 'stress': stress,
                'dimensions': {'inside_radius': inside_radius, 'thickness': thickness, 'depth': depth, 'half_length': half_length},
                'solution': solution, 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
                'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}
    if component == 'plate':
        shape = 'through_wall' if crack_type == 'through_wall' else 'infinite' if crack_length == 'infinite' else 'semi_elliptical'
        solution = 'KPTC' if shape == 'through_wall' else 'KPSCL1' if shape == 'infinite' else ('KPSCE2' if method == 'KPSCE2' else 'KPSCE1')
        figure = FIGURES[('plate', shape)]
        k_clause, reference, r_clause, loading = SOLUTIONS[solution]
        return {'component': 'plate', 'orientation': 'plate', 'shape': shape, 'surface': 'through' if shape == 'through_wall' else 'outside',
                'unit': unit, 'dimensions': {'inside_radius': inside_radius, 'thickness': thickness, 'depth': depth, 'half_length': half_length},
                'solution': solution, 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
                'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}
    if component == 'sphere':
        shape = 'through_wall' if crack_type == 'through_wall' else 'infinite' if crack_length == 'infinite' else 'semi_elliptical'
        pressure = method.endswith('1') or method == 'KSTC'
        solution = 'KSTC' if shape == 'through_wall' else ('KSSCCL1' if pressure else 'KSSCCL2') if shape == 'infinite' else ('KSSCCE1' if pressure else 'KSSCCE2')
        figure = FIGURES[('sphere', shape)]
        k_clause, reference, r_clause, loading = SOLUTIONS[solution]
        return {'component': 'sphere', 'orientation': 'circumferential', 'shape': shape, 'surface': 'through' if shape == 'through_wall' else surface,
                'unit': unit, 'dimensions': {'inside_radius': inside_radius, 'thickness': thickness, 'depth': depth, 'half_length': half_length},
                'solution': solution, 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
                'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}
    if crack_type == 'through_wall':
        shape = 'through_wall'
        if orientation == 'circumferential':
            solution = 'KCTCC2' if method == 'KCTCC2' else 'KCTCC1'
        else:
            solution = 'KCTCL'
        surface = 'through'
    elif orientation == 'circumferential':
        shape = 'infinite' if crack_length == 'infinite' else 'semi_elliptical'
        pressure = method in ('KCSCLE1', 'KCSCCE1', 'KCSCCL1')
        solution = ('KCSCCL1' if pressure else 'KCSCCL2') if shape == 'infinite' else ('KCSCCE1' if pressure else 'KCSCCE2')
    elif crack_length == 'infinite':
        shape, orientation = 'infinite', 'longitudinal'
        solution = 'KCSCLL1' if method in ('KCSCLE1', 'KCSCLL1') else 'KCSCLL2'
    else:
        shape, orientation = 'semi_elliptical', 'longitudinal'
        solution = method if method in ('KCSCLE1', 'KCSCLE2') else 'KCSCLE2'
    figure = FIGURES[(orientation, shape)]
    k_clause, reference, r_clause, loading = SOLUTIONS[solution]
    return {'orientation': orientation, 'shape': shape, 'surface': surface, 'unit': unit,
            'dimensions': {'inside_radius': inside_radius, 'thickness': thickness, 'depth': depth, 'half_length': half_length},
            'solution': solution, 'solution_clause': k_clause, 'reference_solution': reference, 'reference_clause': r_clause,
            'loading': loading, **{f'figure_{k}': v for k, v in figure.items()}}


def describe(sel):
    if sel.get('component') == 'hole':
        return 'Plate with hole · ' + {'tc1': 'through-wall single edge crack', 'tc2': 'through-wall double edge crack',
                                       'sc1': 'surface crack in the hole bore', 'sc2': 'corner crack, semi-elliptical shape'}[sel['shape']]
    if sel.get('component') == 'fillet':
        return 'Fillet-welded tee joint · surface crack at the weld toe, semi-elliptical shape'
    if sel.get('component') == 'ring':
        return ('Ring-stiffened cylinder · 360° crack at the fillet-weld toe' + (' · both toes' if sel['solution'] == 'KRCSCCL2' else ' · one toe')
                + (' · external ring under vacuum' if sel.get('surface') == 'outside' else ''))
    if sel.get('component') == 'bar':
        return {'360': 'Round bar · surface crack, 360°', 'straight': 'Round bar · surface crack, straight front',
                'semi_circular': 'Round bar · surface crack, semi-circular', 'bolt': 'Bolt · surface crack at the thread root'}[sel['shape']]
    if sel.get('component') == 'nozzle':
        return 'Nozzle · corner crack, quarter-circular shape · ' + ('membrane stress with ktn' if sel['solution'] == 'KNCC1' else 'cubic stress at the corner')
    if sel.get('component') == 'embedded':
        return 'Embedded crack · ' + ('infinite length' if sel['shape'] == 'infinite' else 'elliptical shape') + ' · ' + {
            'KP': 'flat plate', 'KC': 'cylinder (plate solution, fw = 1)', 'KS': 'sphere (plate solution, fw = 1)'}[sel['solution'][:2]]
    shape = {'semi_elliptical': 'Surface crack, semi-elliptical shape',
             'infinite': 'Surface crack, 360°' if sel['orientation'] == 'circumferential' else 'Surface crack, infinite length',
             'through_wall': 'Through-wall crack'}[sel['shape']]
    surface = {'inside': 'inside surface', 'outside': 'outside surface', 'through': 'full wall'}[sel['surface']]
    if sel.get('component') == 'sphere':
        return f"Sphere · {shape} · {surface}"
    if sel.get('component') == 'plate':
        return 'Flat plate · ' + {'semi_elliptical': 'surface crack, semi-elliptical shape', 'infinite': 'surface crack, infinite length',
                                   'through_wall': 'through-wall crack'}[sel['shape']]
    return f"{shape} · {sel['orientation']} direction · {surface}"


def caption(sel):
    # 0.99.31 (PE comment C-6): the printed page an engineer finds in their own copy, not the page number of the supplied PDF file.
    return (f"Workbench drawing of the API 579-1/ASME FFS-1:2021 Figure {sel['figure_figure']} convention "
            f"({sel['figure_title']}; page {sel['figure_printed_page']}). "
            f"Stress intensity {sel['solution']} ({sel['solution_clause']}), reference stress {sel['reference_solution']} "
            f"({sel['reference_clause']}). Wall and crack are drawn enlarged for legibility; the labelled dimensions are the entered values.")


def _arrow(x1, y1, x2, y2, color=INK, width=1.2):
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}" '
            f'marker-end="url(#fx-arrow)"/>')


def _dim(x1, y1, x2, y2, label, *, offset=(0, -6), anchor='middle'):
    """Two-headed dimension line with a label."""
    mx, my = (x1+x2)/2+offset[0], (y1+y2)/2+offset[1]
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK}" stroke-width=".9" '
            f'marker-start="url(#fx-arrow-start)" marker-end="url(#fx-arrow)"/>'
            f'<text x="{mx:.1f}" y="{my:.1f}" text-anchor="{anchor}" class="fx-dim">{_t(label)}</text>')


def _label(name, value, unit):
    return f'{name} = {_fmt(value, 7)} {unit}' if value else name


def _figure_9b14(sel, ri, t, a, unit):
    """Figure 9B.14 convention: longitudinal section, the 360° crack as a radial slit in both walls at one station."""
    left, right, top, band = 50, 470, 44, 42
    inner_gap = 130
    inner, outer = top + band, top
    bottom_band = inner + inner_gap
    centre = inner + inner_gap/2
    mid = 230
    a_over_t = min(max(a/t, 0.0), 1.0) if (a and t) else 0.4
    depth = band*max(0.3, min(0.8, a_over_t))
    inside = sel['surface'] == 'inside'
    out = [f'<rect x="{left}" y="{top}" width="{right-left}" height="{band}" fill="{WALL}" stroke="{WALL_EDGE}"/>',
           f'<rect x="{left}" y="{bottom_band}" width="{right-left}" height="{band}" fill="{WALL}" stroke="{WALL_EDGE}"/>',
           f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom_band+band}" stroke="{WALL_EDGE}"/>',
           f'<line x1="{right}" y1="{top}" x2="{right}" y2="{bottom_band+band}" stroke="{WALL_EDGE}"/>',
           f'<line x1="{left-24}" y1="{centre}" x2="{right+24}" y2="{centre}" stroke="{MUTED}" stroke-dasharray="12 4 2 4" stroke-width=".9"/>',
           _arrow(right-150, centre, right-150, bottom_band), f'<text x="{right-142}" y="{centre+38}" class="fx-dim">{_t(_label("Ri", ri, unit))}</text>',
           _arrow(right-150, bottom_band+band+22, right-150, bottom_band+band+1), f'<text x="{right-142}" y="{bottom_band+band+20}" class="fx-dim">{_t(_label("t", t, unit))}</text>']
    for wall_top, wall_inner, flip in ((outer, inner, False), (bottom_band+band, bottom_band, True)):
        # top wall: inner surface at y = inner (bottom of band); bottom wall: inner surface at y = bottom_band (top of band)
        if inside:
            y0 = (wall_inner - depth) if not flip else wall_inner
        else:
            y0 = wall_top if not flip else wall_top - depth
        out.append(f'<rect x="{mid-2.5}" y="{y0:.1f}" width="5" height="{depth:.1f}" fill="{CRACK}"/>')
    ya, yb = ((inner - depth, inner) if inside else (outer, outer + depth))
    out += [_dim(mid+14, ya, mid+14, yb, '', offset=(0, 0)),
            f'<text x="{mid+22}" y="{(ya+yb)/2+4:.1f}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
            f'<text x="{(left+right)/2}" y="{inner+18 if not inside else outer-8}" text-anchor="middle" class="fx-note">crack runs 360° around the circumference</text>',
            f'<text x="{(left+right)/2}" y="{bottom_band+band+40}" text-anchor="middle" class="fx-panel">{"Inside Surface" if inside else "Outside Surface"}</text>']
    return ''.join(out)


def _figure_9b16(sel, ri, t, a, two_c, unit):
    """Figure 9B.16 convention: ring section, the crack an arc of length 2c and radial depth a."""
    cx, cy, ro, rin = 300, 172, 104, 76
    inside = sel['surface'] == 'inside'
    a_over_t = min(max(a/t, 0.0), 1.0) if (a and t) else 0.4
    depth = (ro - rin)*max(0.3, min(0.8, a_over_t))
    half = 26
    r0, r1 = (rin, rin + depth) if inside else (ro - depth, ro)

    def pt(r, deg):
        rad = math.radians(90 - deg)
        return cx + r*math.cos(rad), cy - r*math.sin(rad)
    (p1x, p1y), (p2x, p2y), (p3x, p3y), (p4x, p4y) = pt(r0, -half), pt(r0, half), pt(r1, half), pt(r1, -half)
    (lx, ly), (rx2, ry2) = pt(ro + 18, -half), pt(ro + 18, half)
    out = [f'<circle cx="{cx}" cy="{cy}" r="{ro}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{rin}" fill="#fff" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           f'<path d="M{p1x:.1f} {p1y:.1f} A{r0} {r0} 0 0 1 {p2x:.1f} {p2y:.1f} L{p3x:.1f} {p3y:.1f} A{r1} {r1} 0 0 0 {p4x:.1f} {p4y:.1f} Z" fill="{CRACK}" fill-opacity=".85"/>',
           f'<path d="M{lx:.1f} {ly:.1f} A{ro+18} {ro+18} 0 0 1 {rx2:.1f} {ry2:.1f}" fill="none" stroke="{INK}" stroke-width=".9" '
           f'marker-start="url(#fx-arrow-start)" marker-end="url(#fx-arrow)"/>',
           f'<text x="{cx}" y="{cy-ro-26}" text-anchor="middle" class="fx-dim">{_t(_label("2c", two_c, unit))}</text>',
           f'<line x1="{cx}" y1="{cy}" x2="{cx-rin+1}" y2="{cy}" stroke="{INK}" stroke-width=".9" marker-end="url(#fx-arrow)"/>',
           f'<text x="{cx-rin+6}" y="{cy-7}" class="fx-dim">{_t(_label("Ri", ri, unit))}</text>',
           f'<path d="M{cx-7} {cy} h14 M{cx} {cy-7} v14" stroke="{MUTED}"/>']
    (ax, ay), (bx, by) = pt(r0, half + 9), pt(r1, half + 9)
    out += [f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{INK}" stroke-width=".9" marker-start="url(#fx-arrow-start)" marker-end="url(#fx-arrow)"/>',
            f'<text x="{bx+8:.1f}" y="{by-2:.1f}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
            f'<line x1="{cx+ro*0.72+30:.1f}" y1="{cy+ro*0.72+24:.1f}" x2="{cx+ro*0.72+4:.1f}" y2="{cy+ro*0.72+2:.1f}" stroke="{INK}" stroke-width=".9" marker-end="url(#fx-arrow)"/>',
            f'<text x="{cx+ro*0.72+34:.1f}" y="{cy+ro*0.72+34:.1f}" class="fx-dim">{_t(_label("t", t, unit))}</text>',
            f'<text x="{cx}" y="318" text-anchor="middle" class="fx-panel">{"Inside Surface" if inside else "Outside Surface"}</text>']
    return ''.join(out)


def _figure_sphere(sel, ri, t, a, two_c, unit):
    """Figures 9B.21–9B.23 convention: section through the sphere centre with the axis of symmetry through the crack."""
    cx, cy, ro, rin = 300, 168, 104, 76
    inside = sel['surface'] == 'inside'
    shape = sel['shape']
    a_over_t = min(max(a/t, 0.0), 1.0) if (a and t) else 0.4
    depth = (ro - rin)*max(0.3, min(0.8, a_over_t))

    def pt(r, deg):
        rad = math.radians(90 - deg)
        return cx + r*math.cos(rad), cy - r*math.sin(rad)
    out = [f'<line x1="{cx}" y1="{cy-ro-14}" x2="{cx}" y2="{cy+ro+22}" stroke="{MUTED}" stroke-dasharray="12 4 2 4" stroke-width=".9"/>',
           f'<text x="{cx+8}" y="{cy+ro+20}" class="fx-note">axis of symmetry</text>']
    if shape == 'through_wall':
        half = 22
        (ax, ay), (bx, by), (c2x, c2y), (dx, dy) = pt(ro, -half), pt(ro, half), pt(rin, half), pt(rin, -half)
        (lx, ly), (rx2, ry2) = pt(ro+18, -half), pt(ro+18, half)
        out = [f'<path d="M{bx:.1f} {by:.1f} A{ro} {ro} 0 1 1 {ax:.1f} {ay:.1f} L{dx:.1f} {dy:.1f} A{rin} {rin} 0 1 0 {c2x:.1f} {c2y:.1f} Z" '
               f'fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
               f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{dx:.1f}" y2="{dy:.1f}" stroke="{CRACK}" stroke-width="2.2"/>',
               f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{c2x:.1f}" y2="{c2y:.1f}" stroke="{CRACK}" stroke-width="2.2"/>',
               f'<path d="M{lx:.1f} {ly:.1f} A{ro+18} {ro+18} 0 0 1 {rx2:.1f} {ry2:.1f}" fill="none" stroke="{INK}" stroke-width=".9" '
               f'marker-start="url(#fx-arrow-start)" marker-end="url(#fx-arrow)"/>',
               f'<text x="{cx}" y="{cy-ro-26}" text-anchor="middle" class="fx-dim">{_t(_label("2c", two_c, unit))}</text>',
               _arrow(cx, cy-rin, cx, cy-ro+4), f'<text x="{cx+6}" y="{cy-rin-10}" class="fx-dim">x</text>'] + out
        panel = 'Through-Wall'
    else:
        out = [f'<circle cx="{cx}" cy="{cy}" r="{ro}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
               f'<circle cx="{cx}" cy="{cy}" r="{rin}" fill="#fff" stroke="{WALL_EDGE}" stroke-width="1.3"/>'] + out
        if shape == 'infinite':
            for side in (-1, 1):
                x0 = cx + side*(rin if inside else ro - depth)
                out.append(f'<rect x="{min(x0, x0+side*depth):.1f}" y="{cy-2.5}" width="{depth:.1f}" height="5" fill="{CRACK}"/>')
            xa, xb = (cx + rin, cx + rin + depth) if inside else (cx + ro - depth, cx + ro)
            out += [_dim(xa, cy+16, xb, cy+16, '', offset=(0, 0)),
                    f'<text x="{xb+6:.1f}" y="{cy+20}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
                    f'<text x="{cx+8}" y="{cy-ro-10}" class="fx-note">crack runs 360° around the sphere, normal to the axis</text>']
        else:
            half = 26
            r0, r1 = (rin, rin + depth) if inside else (ro - depth, ro)
            (p1x, p1y), (p2x, p2y), (p3x, p3y), (p4x, p4y) = pt(r0, -half), pt(r0, half), pt(r1, half), pt(r1, -half)
            (lx, ly), (rx2, ry2) = pt(ro + 18, -half), pt(ro + 18, half)
            (ax, ay), (bx, by) = pt(r0, half + 9), pt(r1, half + 9)
            out += [f'<path d="M{p1x:.1f} {p1y:.1f} A{r0} {r0} 0 0 1 {p2x:.1f} {p2y:.1f} L{p3x:.1f} {p3y:.1f} A{r1} {r1} 0 0 0 {p4x:.1f} {p4y:.1f} Z" fill="{CRACK}" fill-opacity=".85"/>',
                    f'<path d="M{lx:.1f} {ly:.1f} A{ro+18} {ro+18} 0 0 1 {rx2:.1f} {ry2:.1f}" fill="none" stroke="{INK}" stroke-width=".9" '
                    f'marker-start="url(#fx-arrow-start)" marker-end="url(#fx-arrow)"/>',
                    f'<text x="{cx}" y="{cy-ro-26}" text-anchor="middle" class="fx-dim">{_t(_label("2c", two_c, unit))}</text>',
                    f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{INK}" stroke-width=".9" marker-start="url(#fx-arrow-start)" marker-end="url(#fx-arrow)"/>',
                    f'<text x="{bx+8:.1f}" y="{by-2:.1f}" class="fx-dim">{_t(_label("a", a, unit))}</text>']
        panel = 'Inside Surface' if inside else 'Outside Surface'
    out += [f'<line x1="{cx}" y1="{cy}" x2="{cx+rin*0.71-1:.1f}" y2="{cy+rin*0.71-1:.1f}" stroke="{INK}" stroke-width=".9" marker-end="url(#fx-arrow)"/>',
            f'<text x="{cx+12}" y="{cy-10}" class="fx-dim">{_t(_label("Ri", ri, unit))}</text>',
            f'<path d="M{cx-7} {cy} h14 M{cx} {cy-7} v14" stroke="{MUTED}"/>',
            f'<line x1="{cx-ro*0.72-30:.1f}" y1="{cy+ro*0.72+24:.1f}" x2="{cx-ro*0.72-4:.1f}" y2="{cy+ro*0.72+2:.1f}" stroke="{INK}" stroke-width=".9" marker-end="url(#fx-arrow)"/>',
            f'<text x="{cx-ro*0.72-34:.1f}" y="{cy+ro*0.72+36:.1f}" text-anchor="end" class="fx-dim">{_t(_label("t", t, unit))}</text>',
            f'<text x="{cx}" y="322" text-anchor="middle" class="fx-panel">{panel}</text>']
    return ''.join(out)


def _figure_plate(sel, w, t, a, two_c, unit):
    """Figures 9B.1/9B.2 convention: plate section with the crack at the centre line, half-width W either side."""
    left, right, top, band = 70, 490, 70, 120
    mid = (left + right)/2
    shape = sel['shape']
    a_over_t = min(max(a/t, 0.0), 1.0) if (a and t) else 0.4
    depth = band*max(0.25, min(0.8, a_over_t))
    out = [f'<rect x="{left}" y="{top}" width="{right-left}" height="{band}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           f'<line x1="{mid}" y1="{top-4}" x2="{mid}" y2="{top+band+8}" stroke="{MUTED}" stroke-dasharray="12 4 2 4" stroke-width=".9"/>',
           _dim(right+18, top, right+18, top+band, '', offset=(0, 0)), f'<text x="{right+26}" y="{top+band/2+4}" class="fx-dim">{_t(_label("t", t, unit))}</text>']
    if shape == 'infinite':
        out[0] = (f'<rect x="{left}" y="{top}" width="{right-left}" height="{band}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>'
                  f'<rect x="{left+1}" y="{top}" width="{right-left-2}" height="{depth:.1f}" fill="#fff"/>'
                  f'<line x1="{left}" y1="{top+depth:.1f}" x2="{right}" y2="{top+depth:.1f}" stroke="{CRACK}" stroke-width="2.2"/>')
        out += [_dim(left+16, top, left+16, top+depth, '', offset=(0, 0)), f'<text x="{left+24}" y="{top+depth/2+4:.1f}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
                _arrow(mid+40, top, mid+40, top+depth+14), f'<text x="{mid+46}" y="{top+depth+12:.1f}" class="fx-dim">x</text>',
                f'<text x="{mid}" y="{top+band+30}" text-anchor="middle" class="fx-note">crack runs the full length of the plate (c ≫ a)</text>']
        panel = 'Infinitely Long Surface Crack'
    elif shape == 'through_wall':
        half = 46
        out += [f'<rect x="{mid-half}" y="{top}" width="{2*half}" height="{band}" fill="#fff" stroke="{CRACK}" stroke-width="1.8"/>',
                _dim(mid-half, top-14, mid+half, top-14, _label('2c', two_c, unit), offset=(0, -6)),
                _arrow(mid, top+band, mid, top+band-34), f'<text x="{mid+6}" y="{top+band-22}" class="fx-dim">x</text>']
        panel = 'Through Wall Crack'
    else:
        half = 70
        out += [f'<path d="M{mid-half} {top} A{half} {depth:.1f} 0 0 0 {mid+half} {top} Z" fill="{CRACK}" fill-opacity=".85" stroke="{CRACK}"/>',
                _dim(mid-half, top-14, mid+half, top-14, _label('2c', two_c, unit), offset=(0, -6)),
                _dim(mid+half+14, top, mid+half+14, top+depth, '', offset=(0, 0)),
                f'<text x="{mid+half+22}" y="{top+depth/2+4:.1f}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
                _arrow(mid, top, mid, top+depth+14), f'<text x="{mid+6}" y="{top+depth+12:.1f}" class="fx-dim">x</text>']
        panel = 'Finite Length Surface Crack'
    if shape != 'infinite':
        wl = _label('W', w, unit) if w else 'W → ∞ (infinite plate)'
        out += [_dim(left, top+band+22, mid, top+band+22, wl, offset=(0, 16)), _dim(mid, top+band+22, right, top+band+22, wl if w else '', offset=(0, 16))]
    out.append(f'<text x="{mid}" y="{top+band+70}" text-anchor="middle" class="fx-panel">{panel}</text>')
    return ''.join(out)


def _figure_embedded(sel, d1, t, a, two_c, unit):
    """Figure 9B.3 convention: wall section with the embedded crack of height 2a, centre at d1 from x = 0 (bottom), points A and B."""
    left, right, top, band = 120, 480, 60, 150
    mid = (left + right)/2
    bottom = top + band
    frac = min(max(d1/t, 0.1), 0.9) if (d1 and t) else 0.4
    yc = bottom - band*frac
    half_h = band*min(max((a/t) if (a and t) else 0.1, 0.04), 0.3)
    out = [f'<rect x="{left}" y="{top}" width="{right-left}" height="{band}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           _dim(right+18, top, right+18, bottom, '', offset=(0, 0)), f'<text x="{right+26}" y="{top+band/2+4}" class="fx-dim">{_t(_label("t", t, unit))}</text>',
           _dim(left-14, yc, left-14, bottom, '', offset=(0, 0)), f'<text x="{left-20}" y="{(yc+bottom)/2+4:.1f}" text-anchor="end" class="fx-dim">{_t(_label("d1", d1, unit))}</text>',
           _dim(left-14, top, left-14, yc, '', offset=(0, 0)), f'<text x="{left-20}" y="{(top+yc)/2+4:.1f}" text-anchor="end" class="fx-dim">d2</text>',
           f'<line x1="{left}" y1="{yc:.1f}" x2="{right}" y2="{yc:.1f}" stroke="{MUTED}" stroke-dasharray="12 4 2 4" stroke-width=".9"/>']
    if sel['shape'] == 'infinite':
        out += [f'<rect x="{left+1}" y="{yc-half_h:.1f}" width="{right-left-2}" height="{2*half_h:.1f}" fill="#fff" stroke="{CRACK}" stroke-width="1.6"/>',
                f'<text x="{mid}" y="{bottom+30}" text-anchor="middle" class="fx-note">crack runs the full length (c ≫ a)</text>']
        x_ab = mid
    else:
        half = 90
        out += [f'<ellipse cx="{mid}" cy="{yc:.1f}" rx="{half}" ry="{half_h:.1f}" fill="{CRACK}" fill-opacity=".85" stroke="{CRACK}"/>',
                _dim(mid-half, top-14, mid+half, top-14, _label('2c', two_c, unit), offset=(0, -6)),
                f'<circle cx="{mid+half}" cy="{yc:.1f}" r="3" fill="{INK}"/><text x="{mid+half+6}" y="{yc-5:.1f}" class="fx-dim">C</text>']
        x_ab = mid
    out += [_dim(x_ab+120 if sel['shape'] != 'infinite' else x_ab+140, yc-half_h, x_ab+120 if sel['shape'] != 'infinite' else x_ab+140, yc+half_h, '', offset=(0, 0)),
            f'<text x="{(x_ab+128 if sel["shape"] != "infinite" else x_ab+148)}" y="{yc-half_h-6:.1f}" class="fx-dim">{_t(_label("2a", 2*a if a else None, unit))}</text>',
            f'<circle cx="{x_ab}" cy="{yc+half_h:.1f}" r="3" fill="{INK}"/><text x="{x_ab-14}" y="{yc+half_h+14:.1f}" class="fx-dim">A</text>',
            f'<circle cx="{x_ab}" cy="{yc-half_h:.1f}" r="3" fill="{INK}"/><text x="{x_ab-14}" y="{yc-half_h-6:.1f}" class="fx-dim">B</text>',
            _arrow(left+30, bottom, left+30, bottom-28), f'<text x="{left+36}" y="{bottom-16}" class="fx-dim">x</text>',
            f'<text x="{mid}" y="{bottom+56}" text-anchor="middle" class="fx-panel">{"Infinitely Long Embedded Crack" if sel["shape"] == "infinite" else "Finite Length Embedded Crack"}</text>']
    if sel.get('reversed_field'):
        # Figure 9B.4(b): the re-characterized flaw with d1 = d2 measured from the far surface and the stress field reversed.
        out += [f'<text x="{right-6}" y="{top-6}" text-anchor="end" class="fx-dim">OD → datum</text>',
                f'<text x="{right-6}" y="{bottom+14}" text-anchor="end" class="fx-dim">ID</text>',
                f'<text x="{mid}" y="{bottom+74}" text-anchor="middle" class="fx-note">Figure 9B.4(b): d1/t &gt; 0.5 — influence coefficients at 1 − d1/t with the stress field reversed; A and B keep their physical sides</text>']
    stress = sel.get('stress') or {}
    if stress.get('membrane') is not None:
        # Figures 9B.5/9B.6: the linear stress across the wall, σm at mid-wall, σb in tension at x = t when positive, and σme/σbe over the crack height.
        sb = float(stress.get('bending') or 0.0)
        x0 = right + 70
        scale = 46.0
        sign = 1 if sb >= 0 else -1
        bottom_x, top_x = x0 - sign*scale*(1 if sb else 0), x0 + sign*scale*(1 if sb else 0)
        out += [f'<line x1="{x0}" y1="{top}" x2="{x0}" y2="{bottom}" stroke="{MUTED}" stroke-width=".9"/>',
                f'<line x1="{bottom_x:.1f}" y1="{bottom}" x2="{top_x:.1f}" y2="{top}" stroke="{INK}" stroke-width="1.4"/>',
                f'<text x="{x0+4}" y="{bottom+14}" class="fx-dim">σm</text>',
                f'<text x="{x0+4}" y="{top-6}" class="fx-dim">{"+σb" if sb > 0 else ("−σb" if sb < 0 else "σb = 0")} at x = t</text>',
                f'<line x1="{x0-54}" y1="{yc-half_h:.1f}" x2="{x0+54}" y2="{yc-half_h:.1f}" stroke="{MUTED}" stroke-dasharray="4 3" stroke-width=".8"/>',
                f'<line x1="{x0-54}" y1="{yc+half_h:.1f}" x2="{x0+54}" y2="{yc+half_h:.1f}" stroke="{MUTED}" stroke-dasharray="4 3" stroke-width=".8"/>',
                f'<text x="{x0+58}" y="{yc+4:.1f}" class="fx-dim">σme, σbe (Eqs. 9B.73/9B.74)</text>',
                f'<text x="{x0}" y="{bottom+56}" text-anchor="middle" class="fx-note">Figures 9B.5/9B.6: {"positive" if sb > 0 else ("negative" if sb < 0 else "no")} σb (sign convention: tension at x = t is positive)</text>']
    return ''.join(out)


def _figure_hole(sel, rh, t, a, c, unit):
    """Figures 9B.7-9B.10 convention: plan view of the plate with the hole and the crack(s) at its edge (sections for SC1/SC2)."""
    cx, cy, r = 250, 170, 70
    rr = max(min(r, r*(rh or 1)/(rh or 1)), 40)
    kind = sel['shape']
    clen = 90
    out = [f'<rect x="60" y="40" width="440" height="260" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="#fff" stroke="{WALL_EDGE}" stroke-width="1.2"/>',
           _dim(cx, cy, cx - rr*0.7071, cy - rr*0.7071, '', offset=(0, 0)),
           f'<text x="{cx - rr*0.7071 - 8:.1f}" y="{cy - rr*0.7071 - 10:.1f}" text-anchor="end" class="fx-dim">{_t(_label("Rh", rh, unit))}</text>']
    label = {'tc1': 'Through-wall single edge crack', 'tc2': 'Through-wall double edge crack',
             'sc1': 'Surface crack in the hole bore (section at the hole)', 'sc2': 'Corner crack at the hole (quarter-elliptical)'}[kind]
    if kind in ('tc1', 'tc2'):
        out.append(f'<line x1="{cx + rr}" y1="{cy}" x2="{cx + rr + clen}" y2="{cy}" stroke="{CRACK}" stroke-width="3.5"/>')
        out.append(_dim(cx + rr, cy - 18, cx + rr + clen, cy - 18, _label('c', c, unit), offset=(0, -6)))
        if kind == 'tc2':
            out.append(f'<line x1="{cx - rr}" y1="{cy}" x2="{cx - rr - clen}" y2="{cy}" stroke="{CRACK}" stroke-width="3.5"/>')
    else:
        out.append(f'<path d="M{cx + rr} {cy - clen/2:.1f} q {min(40, 12 + 60*((a or 0.3)/t if t else 0.3)):.1f} {clen/2:.1f} 0 {clen:.1f} Z" fill="{CRACK}" fill-opacity=".9" stroke="{CRACK}"/>')
        out.append(_dim(cx + rr + 26, cy - clen/2, cx + rr + 26, cy + clen/2, '', offset=(0, 0)))
        out.append(f'<text x="{cx + rr + 34}" y="{cy + 4}" class="fx-dim">{_t(_label("2c" if kind == "sc1" else "c", (2*c if (c and kind == "sc1") else c), unit))}</text>')
        out.append(f'<text x="{cx + rr + 34}" y="{cy - clen/2 - 8}" class="fx-dim">{_t(_label("a", a, unit))} into the plate</text>')
    out += [f'<text x="280" y="64" text-anchor="middle" class="fx-note">remote membrane{" and bending" if kind != "sc1" else ""} stress</text>',
            _dim(500 + 16, 40, 500 + 16, 300, '', offset=(0, 0)), f'<text x="520" y="174" class="fx-dim">{_t(_label("t", t, unit))}</text>',
            f'<text x="280" y="322" text-anchor="middle" class="fx-panel">{_t(label)}</text>']
    return ''.join(out)


def _figure_fillet(sel, w, t, a, two_c, rw, unit):
    """Figure 9B.33 convention: section through the tee joint (attached member, fillet welds, toe crack of depth a) and the plate face."""
    left, right, top = 60, 540, 40
    band = 64
    plate_y = 150
    mid = (left + right)/2
    leg = 46
    depth = band*min(max((a/t) if (a and t) else 0.3, 0.12), 0.8)
    out = [f'<rect x="{left}" y="{plate_y}" width="{right-left}" height="{band}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           f'<rect x="{mid-26}" y="{top}" width="52" height="{plate_y-top}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.2"/>',
           f'<path d="M{mid-26} {plate_y} L{mid-26} {plate_y-leg} L{mid-26-leg} {plate_y} Z" fill="{MUTED}" fill-opacity=".55"/>',
           f'<path d="M{mid+26} {plate_y} L{mid+26} {plate_y-leg} L{mid+26+leg} {plate_y} Z" fill="{MUTED}" fill-opacity=".55"/>',
           f'<path d="M{mid-26-leg} {plate_y} A{depth:.1f} {depth:.1f} 0 0 0 {mid-26-leg-2*depth:.1f} {plate_y} Z" fill="none"/>',
           f'<path d="M{mid-26-leg-14:.1f} {plate_y} q 14 {depth:.1f} 28 0 Z" fill="{CRACK}" fill-opacity=".9" stroke="{CRACK}"/>',
           _dim(mid-26-leg-14, plate_y+band+20, mid-26-leg+14, plate_y+band+20, _label('2c', two_c, unit), offset=(0, 16)),
           _dim(left-14, plate_y, left-14, plate_y+band, '', offset=(0, 0)),
           f'<text x="{left-20}" y="{plate_y+band/2+4}" text-anchor="end" class="fx-dim">{_t(_label("t", t, unit))}</text>',
           f'<line x1="{mid-26-leg:.1f}" y1="{plate_y}" x2="{mid-26-leg:.1f}" y2="{plate_y+depth:.1f}" stroke="{INK}" stroke-width=".9"/>',
           f'<text x="{mid-26-leg+20:.1f}" y="{plate_y+depth+16:.1f}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
           f'<text x="{mid-26-leg-20:.1f}" y="{plate_y-14}" text-anchor="end" class="fx-dim">weld toe, r<tspan baseline-shift="sub" font-size="9">w</tspan>{(" = " + _fmt(rw, 5) + " " + unit) if rw else ""}</text>',
           f'<path d="M{mid-26-leg} {plate_y} L{mid-26} {plate_y-leg}" stroke="none"/>',
           f'<text x="{mid+26+leg+8:.1f}" y="{plate_y-leg/2:.1f}" class="fx-dim">α (weld angle)</text>',
           _dim(mid-26, top+16, mid+26, top+16, _label('L', None, unit) if False else 'L (footprint)', offset=(0, -6)),
           f'<text x="{mid+40}" y="{top+30}" class="fx-note">attached member</text>',
           *( [_dim(left, plate_y+band+48, mid-26-leg, plate_y+band+48, _label('W', w, unit), offset=(0, 16))] if w else []),
           f'<text x="{mid}" y="{plate_y+band+78}" text-anchor="middle" class="fx-panel">Surface crack at the fillet-weld toe (tee joint)</text>']
    return ''.join(out)


def _figure_ring(sel, ri, t, a, unit):
    """Figure 9B.28 convention: shell wall with a ring attached by fillet welds; 360° crack(s) of depth a at the weld toe(s).
    Panel (a): internal ring, internal pressure (ring and crack inside). Panel (b): external ring, partial or full vacuum
    (ring outside, crack at the outside surface)."""
    cl, wall_x, top, bottom = 70, 330, 30, 300
    tw = 34
    ring_y, ring_h, ring_len = 150, 30, 120
    depth = tw*min(max((a/t) if (a and t) else 0.3, 0.15), 0.85)
    both = sel['solution'] == 'KRCSCCL2'
    external = sel.get('surface') == 'outside'
    weld = 16
    # Internal ring: welds and crack on the inside face (wall_x); external ring: on the outside face (wall_x + tw).
    face = wall_x + tw if external else wall_x
    ring_x = face if external else face - ring_len
    crack_x = face - depth if external else face
    out = [f'<line x1="{cl}" y1="{top-6}" x2="{cl}" y2="{bottom+8}" stroke="{MUTED}" stroke-dasharray="12 4 2 4" stroke-width=".9"/>',
           f'<text x="{cl+4}" y="{top+4}" class="fx-note">℄</text>',
           f'<rect x="{wall_x}" y="{top}" width="{tw}" height="{bottom-top}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           f'<rect x="{ring_x}" y="{ring_y}" width="{ring_len}" height="{ring_h}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.2"/>',
           f'<path d="M{face} {ring_y-weld} L{face} {ring_y} L{face + (weld if external else -weld)} {ring_y} Z" fill="{MUTED}" fill-opacity=".55"/>',
           f'<path d="M{face} {ring_y+ring_h+weld} L{face} {ring_y+ring_h} L{face + (weld if external else -weld)} {ring_y+ring_h} Z" fill="{MUTED}" fill-opacity=".55"/>',
           f'<rect x="{crack_x:.1f}" y="{ring_y-weld-2:.1f}" width="{depth:.1f}" height="3" fill="{CRACK}"/>',
           *([f'<rect x="{crack_x:.1f}" y="{ring_y+ring_h+weld-1:.1f}" width="{depth:.1f}" height="3" fill="{CRACK}"/>'] if both else []),
           f'<text x="{(wall_x-10) if external else (wall_x+tw+10)}" y="{ring_y-weld+2:.1f}" text-anchor="{"end" if external else "start"}" class="fx-dim">{"First crack" if both else "Crack"} · {_t(_label("a", a, unit))}</text>',
           *([f'<text x="{(wall_x-10) if external else (wall_x+tw+10)}" y="{ring_y+ring_h+weld+4:.1f}" text-anchor="{"end" if external else "start"}" class="fx-dim">Second crack</text>'] if both else []),
           f'<text x="{ring_x+ring_len/2:.1f}" y="{ring_y+ring_h/2+4}" text-anchor="middle" class="fx-note">ring, area Ar</text>',
           _dim(wall_x, top+20, wall_x+tw, top+20, '', offset=(0, 0)), f'<text x="{wall_x+tw+8}" y="{top+24}" class="fx-dim">{_t(_label("t", t, unit))}</text>',
           _dim(cl, bottom-20, wall_x, bottom-20, _label('Ri', ri, unit), offset=(0, -6)),
           *([_arrow(wall_x-4, y, wall_x-40, y) for y in (60, 80, 100)] if external else [_arrow(wall_x-40, y, wall_x-4, y) for y in (60, 80, 100)]),
           f'<text x="{wall_x-46}" y="{84}" text-anchor="end" class="fx-note">{"partial or full vacuum" if external else "internal pressure p"}</text>',
           f'<text x="{(cl+wall_x)/2+40:.1f}" y="{bottom+24}" text-anchor="middle" class="fx-panel">360° crack at the fillet-weld toe{"s" if both else ""} ({"external ring, vacuum" if external else "internal ring"})</text>']
    return ''.join(out)


def _figure_bar(sel, r, a, unit):
    """Figures 9B.30-9B.32 convention: bar cross-section with the crack of depth a from the surface (radius Ro, or Rth for a bolt)."""
    cx, cy, rad = 280, 160, 120
    frac = min(max((a/r) if (a and r) else 0.3, 0.06), 1.2)
    rname = 'Rth' if sel['shape'] == 'bolt' else 'Ro'
    out = [f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           f'<line x1="{cx-8}" y1="{cy}" x2="{cx+8}" y2="{cy}" stroke="{INK}"/><line x1="{cx}" y1="{cy-8}" x2="{cx}" y2="{cy+8}" stroke="{INK}"/>',
           _dim(cx, cy, cx - rad*0.7071, cy + rad*0.7071, '', offset=(0, 0)),
           f'<text x="{cx - 16}" y="{cy - 12}" text-anchor="end" class="fx-dim">{_t(_label(rname, r, unit))}</text>']
    if sel['shape'] == '360':
        d = min(rad*frac, rad*0.8)
        out += [f'<circle cx="{cx}" cy="{cy}" r="{rad - d/2:.1f}" fill="none" stroke="{CRACK}" stroke-width="{max(d, 2):.1f}" stroke-opacity=".85"/>',
                f'<circle cx="{cx}" cy="{cy}" r="{rad - d:.1f}" fill="none" stroke="{INK}" stroke-dasharray="4 3" stroke-width=".8"/>',
                _dim(cx + rad - d, cy, cx + rad, cy, '', offset=(0, 0)),
                f'<text x="{cx + rad + 10}" y="{cy + 4}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
                f'<text x="{cx}" y="{cy + rad + 30}" text-anchor="middle" class="fx-panel">360° surface crack (remaining ligament radius Ro − a)</text>']
    else:
        d = min(rad*frac, rad*1.3)
        y = cy - rad + d
        half = math.sqrt(max(rad**2 - (y - cy)**2, 0))
        if sel['shape'] == 'semi_circular':
            out.append(f'<path d="M{cx - d:.1f} {cy - math.sqrt(max(rad**2 - d**2, 0)):.1f} A{d:.1f} {d:.1f} 0 0 0 {cx + d:.1f} {cy - math.sqrt(max(rad**2 - d**2, 0)):.1f} '
                       f'A{rad} {rad} 0 0 0 {cx - d:.1f} {cy - math.sqrt(max(rad**2 - d**2, 0)):.1f} Z" fill="{CRACK}" fill-opacity=".85" stroke="{CRACK}"/>')
            label = 'Semi-circular crack (evaluated as an equivalent straight front for σref)'
        else:
            large = 1 if y > cy else 0
            out.append(f'<path d="M{cx - half:.1f} {y:.1f} L{cx + half:.1f} {y:.1f} A{rad} {rad} 0 {large} 0 {cx - half:.1f} {y:.1f} Z" fill="{CRACK}" fill-opacity=".85" stroke="{CRACK}"/>')
            label = 'Straight-front crack' if sel['shape'] == 'straight' else 'Crack at the thread root (semi-circular or straight front)'
        out += [_dim(cx + 18, cy - rad, cx + 18, y, '', offset=(0, 0)),
                f'<text x="{cx + 26}" y="{cy - rad - 8}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
                f'<text x="{cx}" y="{cy + rad + 30}" text-anchor="middle" class="fx-panel">{_t(label)}</text>']
    return ''.join(out)


def _figure_nozzle(sel, dn, t, a, tn, unit):
    """Figure 9B.27 convention: half section with the nozzle centre line, nozzle wall, shell and the quarter-circular corner crack."""
    cl, top, shell_top, right = 70, 30, 170, 470
    tb = 72
    tw = min(max(tb*(tn/t) if (tn and t) else tb, 32), 110)
    nl = 220
    bottom = shell_top + tb
    r = min(max(tb*(a/t) if (a and t) else tb*0.35, 18), 0.85*min(tb, tw))
    out = [f'<line x1="{cl}" y1="{top-6}" x2="{cl}" y2="{bottom+40}" stroke="{MUTED}" stroke-dasharray="12 4 2 4" stroke-width=".9"/>',
           f'<text x="{cl+4}" y="{top+4}" class="fx-note">℄ nozzle</text>',
           f'<path d="M{nl} {top} L{nl+tw:.1f} {top} L{nl+tw:.1f} {shell_top} L{right} {shell_top} L{right} {bottom} L{nl} {bottom} Z" fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
           f'<line x1="{nl+tw/2:.1f}" y1="{top}" x2="{nl+tw/2:.1f}" y2="{shell_top-10}" stroke="{MUTED}" stroke-dasharray="8 4" stroke-width=".8"/>',
           f'<path d="M{nl} {bottom} L{nl} {bottom-r:.1f} A{r:.1f} {r:.1f} 0 0 1 {nl+r:.1f} {bottom} Z" fill="{CRACK}" fill-opacity=".85" stroke="{CRACK}"/>',
           _dim(cl, top+18, nl+tw/2, top+18, _label('dn/2', dn/2 if dn else None, unit), offset=(0, -6)),
           _dim(nl, top+64, nl+tw, top+64, '', offset=(0, 0)), f'<text x="{nl+tw+8:.1f}" y="{top+68}" class="fx-dim">{_t(_label("tn", tn, unit))}</text>',
           _dim(right+16, shell_top, right+16, bottom, '', offset=(0, 0)), f'<text x="{right+24}" y="{(shell_top+bottom)/2+4}" class="fx-dim">{_t(_label("t", t, unit))}</text>',
           f'<line x1="{nl}" y1="{bottom}" x2="{nl+r*0.7071:.1f}" y2="{bottom-r*0.7071:.1f}" stroke="{INK}" stroke-width="1"/>',
           _arrow(nl+r*0.7071, bottom-r*0.7071, nl+r*0.7071+42, bottom-r*0.7071-42), f'<text x="{nl+r*0.7071+46:.1f}" y="{bottom-r*0.7071-44:.1f}" class="fx-dim">x (bisector)</text>',
           f'<text x="{nl+r*0.36-26:.1f}" y="{bottom-r*0.36-6:.1f}" text-anchor="end" class="fx-dim">{_t(_label("a", a, unit))}</text>',
           f'<text x="{nl+4}" y="{bottom+16}" class="fx-dim">φ from the wall surfaces</text>',
           f'<text x="{(nl+right)/2+40:.1f}" y="{shell_top-10}" text-anchor="middle" class="fx-note">shell</text>',
           f'<text x="{nl+tw+10:.1f}" y="{top+24}" class="fx-note">nozzle</text>',
           f'<text x="{(cl+right)/2}" y="{bottom+50}" text-anchor="middle" class="fx-panel">Nozzle Corner Crack (crack G)</text>']
    return ''.join(out)


def _code_figure(sel):
    """The code-figure convention for the selection, labelled with the entered dimensions (not to scale)."""
    d, unit = sel['dimensions'], sel['unit']
    ri, t, a, c = d.get('inside_radius'), d.get('thickness'), d.get('depth'), d.get('half_length')
    two_c = 2*c if c else None
    out = []
    if sel.get('component') == 'sphere':
        return _figure_sphere(sel, ri, t, a, two_c, unit)
    if sel.get('component') == 'plate':
        return _figure_plate(sel, ri, t, a, two_c, unit)
    if sel.get('component') == 'hole':
        return _figure_hole(sel, ri, t, a, c, unit)
    if sel.get('component') == 'fillet':
        return _figure_fillet(sel, ri, t, a, two_c, d.get('nozzle_thickness'), unit)
    if sel.get('component') == 'ring':
        return _figure_ring(sel, ri, t, a, unit)
    if sel.get('component') == 'bar':
        return _figure_bar(sel, ri, a, unit)
    if sel.get('component') == 'nozzle':
        return _figure_nozzle(sel, ri, t, a, d.get('nozzle_thickness'), unit)
    if sel.get('component') == 'embedded':
        return _figure_embedded(sel, ri, t, a, two_c, unit)
    if sel['orientation'] == 'circumferential' and sel['shape'] == 'infinite':
        return _figure_9b14(sel, ri, t, a, unit)
    if sel['orientation'] == 'circumferential' and sel['shape'] == 'semi_elliptical':
        return _figure_9b16(sel, ri, t, a, two_c, unit)
    if sel['orientation'] == 'circumferential':
        cx, cy, ro, rin = 300, 160, 104, 76
        half = 24

        def pt(r, deg):
            rad = math.radians(90-deg)
            return cx + r*math.cos(rad), cy - r*math.sin(rad)
        (ax, ay), (bx, by), (cx2, cy2), (dx, dy) = pt(ro, -half), pt(ro, half), pt(rin, half), pt(rin, -half)
        (lx, ly), (rx2, ry2) = pt(ro+18, -half), pt(ro+18, half)
        out += [f'<path d="M{bx:.1f} {by:.1f} A{ro} {ro} 0 1 1 {ax:.1f} {ay:.1f} L{dx:.1f} {dy:.1f} A{rin} {rin} 0 1 0 {cx2:.1f} {cy2:.1f} Z" '
                f'fill="{WALL}" stroke="{WALL_EDGE}" stroke-width="1.3"/>',
                f'<path d="M{ax:.1f} {ay:.1f} A{ro} {ro} 0 0 1 {bx:.1f} {by:.1f}" fill="none" stroke="{CRACK}" stroke-width="2.2" stroke-dasharray="3 2"/>',
                f'<path d="M{lx:.1f} {ly:.1f} A{ro+18} {ro+18} 0 0 1 {rx2:.1f} {ry2:.1f}" fill="none" stroke="{INK}" stroke-width=".9" '
                f'marker-start="url(#fx-arrow-start)" marker-end="url(#fx-arrow)"/>',
                f'<text x="{cx}" y="{cy-ro-26}" text-anchor="middle" class="fx-dim">{_t(_label("2c", two_c, unit))}</text>',
                f'<line x1="{cx}" y1="{cy}" x2="{cx-rin+1}" y2="{cy}" stroke="{INK}" stroke-width=".9" marker-end="url(#fx-arrow)"/>',
                f'<text x="{cx-rin+6}" y="{cy-7}" class="fx-dim">{_t(_label("Ri", ri, unit))}</text>',
                f'<path d="M{cx-7} {cy} h14 M{cx} {cy-7} v14" stroke="{MUTED}"/>',
                _arrow(cx, cy-rin+2, cx, cy-rin-16), f'<text x="{cx+6}" y="{cy-rin-8}" class="fx-dim">x</text>',
                f'<line x1="{cx+ro*0.72+30:.1f}" y1="{cy+ro*0.72+24:.1f}" x2="{cx+ro*0.72+4:.1f}" y2="{cy+ro*0.72+2:.1f}" stroke="{INK}" stroke-width=".9" marker-end="url(#fx-arrow)"/>',
                f'<text x="{cx+ro*0.72+34:.1f}" y="{cy+ro*0.72+34:.1f}" class="fx-dim">{_t(_label("t", t, unit))}</text>']
        return ''.join(out)
    left, right, top, band = 50, 470, 44, 42
    inner_gap = 130
    inner, outer = top + band, top
    bottom_band = inner + inner_gap
    centre = inner + inner_gap/2
    out += [f'<rect x="{left}" y="{top}" width="{right-left}" height="{band}" fill="{WALL}" stroke="{WALL_EDGE}"/>',
            f'<rect x="{left}" y="{bottom_band}" width="{right-left}" height="{band}" fill="{WALL}" stroke="{WALL_EDGE}"/>',
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom_band+band}" stroke="{WALL_EDGE}"/>',
            f'<line x1="{right}" y1="{top}" x2="{right}" y2="{bottom_band+band}" stroke="{WALL_EDGE}"/>',
            f'<line x1="{left-24}" y1="{centre}" x2="{right+24}" y2="{centre}" stroke="{MUTED}" stroke-dasharray="12 4 2 4" stroke-width=".9"/>',
            _arrow(right-150, centre, right-150, bottom_band),
            f'<text x="{right-142}" y="{centre+38}" class="fx-dim">{_t(_label("Ri", ri, unit))}</text>',
            _arrow(right-150, bottom_band+band+22, right-150, bottom_band+band+1),
            f'<text x="{right-142}" y="{bottom_band+band+20}" class="fx-dim">{_t(_label("t", t, unit))}</text>']
    mid, half = 230, 70
    a_over_t = min(max(a/t, 0.0), 1.0) if (a and t) else 0.4
    depth = band*max(0.3, min(0.8, a_over_t))
    if sel['shape'] == 'through_wall':
        out += [f'<rect x="{mid-half}" y="{outer}" width="{2*half}" height="{band}" fill="#fff" stroke="{CRACK}" stroke-width="1.8"/>',
                _dim(mid-half, inner+16, mid+half, inner+16, _label('2c', two_c, unit), offset=(0, 16)),
                _arrow(mid, inner-2, mid, outer+6), f'<text x="{mid+6}" y="{outer+14}" class="fx-dim">x</text>']
    elif sel['shape'] == 'infinite':
        y0 = inner-depth if sel['surface'] == 'inside' else outer
        out += [f'<rect x="{left+1}" y="{y0:.1f}" width="{right-left-2}" height="{depth:.1f}" fill="{CRACK}" fill-opacity=".85"/>',
                f'<text x="{right-10}" y="{inner+18}" text-anchor="end" class="fx-note">crack length unbounded (infinite)</text>',
                _dim(left+4, y0, left+4, y0+depth, '', offset=(0, 0)),
                f'<text x="{left+12}" y="{outer-8 if sel["surface"] == "outside" else inner+18:.1f}" class="fx-dim">{_t(_label("a", a, unit))}</text>']
    else:
        if sel['surface'] == 'inside':
            path = f'M{mid-half} {inner} A{half} {depth:.1f} 0 0 1 {mid+half} {inner} Z'
            mouth, tip, xdir = inner, inner-depth, -1
        else:
            path = f'M{mid-half} {outer} A{half} {depth:.1f} 0 0 0 {mid+half} {outer} Z'
            mouth, tip, xdir = outer, outer+depth, 1
        out += [f'<path d="{path}" fill="{CRACK}" fill-opacity=".85" stroke="{CRACK}"/>',
                _dim(mid-half, mouth-xdir*18, mid+half, mouth-xdir*18, _label('2c', two_c, unit), offset=(0, 15 if xdir < 0 else -6)),
                _dim(mid+half+14, mouth, mid+half+14, tip, '', offset=(0, 0)),
                f'<text x="{mid+half+22}" y="{(mouth+tip)/2+4:.1f}" class="fx-dim">{_t(_label("a", a, unit))}</text>',
                _arrow(mid, mouth, mid, mouth+xdir*(depth+12)), f'<text x="{mid+5}" y="{mouth+xdir*(depth+8)+4:.1f}" class="fx-dim">x</text>']
    word = {'inside': 'Inside Surface', 'outside': 'Outside Surface', 'through': 'Through-Wall'}[sel['surface']]
    out.append(f'<text x="{(left+right)/2}" y="{bottom_band+band+40}" text-anchor="middle" class="fx-panel">{word}</text>')
    return ''.join(out)


STYLE = (f'.fx-panel{{font:600 12px {SANS};fill:{INK}}}.fx-dim{{font:italic 12px {SANS};fill:{INK}}}'
         f'.fx-note{{font:10px {SANS};fill:{MUTED}}}.fx-stress{{font:11px {SANS};fill:{ACCENT}}}')
DEFS = (f'<defs><marker id="fx-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
        f'<path d="M0 0 L8 4 L0 8 z" fill="{INK}"/></marker>'
        f'<marker id="fx-arrow-start" viewBox="0 0 8 8" refX="1" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
        f'<path d="M8 0 L0 4 L8 8 z" fill="{INK}"/></marker></defs>')


def flaw_schematic(sel):
    """The code-figure convention for the selected configuration, labelled with the entered dimensions."""
    label = _t(f"{describe(sel)}; API 579-1 Figure {sel['figure_figure']}; {sel['solution']} / {sel['reference_solution']}")
    return (f'<svg class="flaw-figure" viewBox="0 0 560 330" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg">'
            f'<style>{STYLE}</style>{DEFS}<rect width="560" height="330" fill="#fff"/>{_code_figure(sel)}</svg>')


def figure_payload(sel):
    return {'figure_version': FIGURE_VERSION, 'svg': flaw_schematic(sel), 'caption': caption(sel), 'description': describe(sel),
            **{k: v for k, v in sel.items() if k != 'dimensions'}}


MARKERS = {'square': lambda x, y, c: f'<rect x="{x-4.5:.1f}" y="{y-4.5:.1f}" width="9" height="9" fill="{c}" stroke="#08408f" stroke-width=".8"/>',
           'triangle': lambda x, y, c: f'<path d="M{x:.1f} {y-6:.1f} L{x+5.5:.1f} {y+4:.1f} L{x-5.5:.1f} {y+4:.1f} Z" fill="{c}" stroke="#1d6b35" stroke-width=".8"/>',
           'plus': lambda x, y, c: f'<path d="M{x-5:.1f} {y:.1f} h10 M{x:.1f} {y-5:.1f} v10" stroke="{c}" stroke-width="2"/>',
           'cross': lambda x, y, c: f'<path d="M{x-4:.1f} {y-4:.1f} l8 8 M{x+4:.1f} {y-4:.1f} l-8 8" stroke="{c}" stroke-width="2"/>'}


def envelope_ordinates(curve, lr_max):
    """Archived (Lr, Kr) ordinates clipped to the effective cut-off; the last segment is interpolated
    to Lr,max when the cut-off falls between two archived abscissae. Nothing is recalculated."""
    pts = [(float(lr), float(kr)) for lr, kr in curve]
    kept = [p for p in pts if p[0] <= lr_max + 1e-12]
    if not kept:
        return [(0.0, 1.0)]
    if kept[-1][0] < lr_max - 1e-9:
        later = [p for p in pts if p[0] > lr_max + 1e-12]
        if later:
            (x0, y0), (x1, y1) = kept[-1], later[0]
            kept.append((lr_max, y0 + (y1 - y0)*(lr_max - x0)/(x1 - x0)))
    return kept


def fad_chart(series, *, lr_max=1.0, title='Failure assessment diagram', numbered=False, curve=None, curve_label=None):
    """FAD (Eq. 9.22 curve, cut-off at Lr,max) with assessment points.

    series: [{'label': 'Base', 'marker': 'square', 'color': BASE_COLOR, 'points': [(lr, kr, tag), ...]}]
    curve: None draws the general Eq. 9.22 envelope (unchanged output); a list of archived [Lr, Kr]
    ordinates (Level 3 Method B, Eqs. 9.19/9.20) is plotted as recorded, clipped to lr_max; False draws
    no envelope at all (used when plotted cases do not share one curve). curve_label annotates a
    non-general envelope.
    """
    w, h, ml, mr, mt, mb = 620, 400, 54, 18, 34, 46
    pts = [p for s in series for p in s['points'] if p[0] is not None and p[1] is not None]
    x_max = math.ceil(max([lr_max*1.05] + [p[0]*1.08 for p in pts]) * 10) / 10
    y_max = math.ceil(max([1.2] + [p[1]*1.08 for p in pts]) * 10) / 10
    sx = lambda v: ml + v/x_max*(w-ml-mr)
    sy = lambda v: h-mb - v/y_max*(h-mt-mb)
    out = [f'<svg class="fad-figure" viewBox="0 0 {w} {h}" role="img" aria-label="{_t(title)}" xmlns="http://www.w3.org/2000/svg" font-family="{SANS}">',
           f'<defs><pattern id="fad-hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           f'<line x1="0" y1="0" x2="0" y2="7" stroke="{HATCH}" stroke-width="1.2"/></pattern></defs>',
           f'<rect width="{w}" height="{h}" fill="#fff"/>']
    step_x = 0.1 if x_max <= 1.5 else 0.2
    step_y = 0.1 if y_max <= 1.5 else 0.2
    v = 0.0
    while v <= x_max + 1e-9:
        out.append(f'<line x1="{sx(v):.1f}" y1="{sy(0):.1f}" x2="{sx(v):.1f}" y2="{sy(y_max):.1f}" stroke="{GRID}" stroke-dasharray="3 3"/>'
                   f'<text x="{sx(v):.1f}" y="{sy(0)+15:.1f}" text-anchor="middle" font-size="10" fill="{MUTED}">{v:.1f}</text>')
        v += step_x
    v = 0.0
    while v <= y_max + 1e-9:
        out.append(f'<line x1="{sx(0):.1f}" y1="{sy(v):.1f}" x2="{sx(x_max):.1f}" y2="{sy(v):.1f}" stroke="{GRID}" stroke-dasharray="3 3"/>'
                   f'<text x="{sx(0)-6:.1f}" y="{sy(v)+3:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{v:.1f}</text>')
        v += step_y
    if curve is None:
        envelope = [(i*lr_max/120, fad_ordinate(i*lr_max/120)) for i in range(121)]
    elif curve is False:
        envelope = None
    else:
        envelope = envelope_ordinates(curve, lr_max)
    if envelope:
        area = 'M' + ' L'.join(f'{sx(x):.1f} {sy(y):.1f}' for x, y in envelope) + f' L{sx(lr_max):.1f} {sy(0):.1f} L{sx(0):.1f} {sy(0):.1f} Z'
        line = 'M' + ' L'.join(f'{sx(x):.1f} {sy(y):.1f}' for x, y in envelope) + f' L{sx(lr_max):.1f} {sy(0):.1f}'
        out += [f'<path d="{area}" fill="url(#fad-hatch)" fill-opacity=".9"/>', f'<path d="{line}" fill="none" stroke="{INK}" stroke-width="1.6"/>']
        if curve_label:
            out.append(f'<text x="{sx(x_max)-6:.1f}" y="{sy(y_max)+14:.1f}" text-anchor="end" font-size="10" font-style="italic" fill="{MUTED}">{_t(curve_label)}</text>')
    else:
        out.append(f'<text x="{sx(x_max)-6:.1f}" y="{sy(y_max)+14:.1f}" text-anchor="end" font-size="10" font-style="italic" fill="#c2410c">'
                   f'{_t(curve_label or "No common FAD envelope: plotted cases use different curves")}</text>')
    out += [f'<line x1="{sx(0)}" y1="{sy(0)}" x2="{sx(x_max)}" y2="{sy(0)}" stroke="{INK}"/>',
            f'<line x1="{sx(0)}" y1="{sy(0)}" x2="{sx(0)}" y2="{sy(y_max)}" stroke="{INK}"/>',
            f'<text x="{(ml+w-mr)/2}" y="{h-10}" text-anchor="middle" font-size="12" fill="{INK}">Load ratio, Lr</text>',
            f'<text x="16" y="{(mt+h-mb)/2}" transform="rotate(-90 16 {(mt+h-mb)/2})" text-anchor="middle" font-size="12" fill="{INK}">Toughness ratio, Kr</text>',
            f'<text x="{sx(lr_max)+4:.1f}" y="{sy(0.04):.1f}" font-size="9" fill="{MUTED}">Lr,max = {lr_max:g}</text>']
    legend_x = ml + 10
    for index, s in enumerate(series):
        lx = legend_x + index*90
        out.append(MARKERS[s['marker']](lx+6, mt-14, s['color']) + f'<text x="{lx+16}" y="{mt-10}" font-size="11" fill="{INK}">{_t(s["label"])}</text>')
        for lr, kr, tag in s['points']:
            if lr is None or kr is None:
                continue
            out.append(MARKERS[s['marker']](sx(lr), sy(kr), s['color']))
            if numbered and tag is not None:
                dx, anchor = (-9, 'end') if index % 2 == 0 else (9, 'start')
                out.append(f'<text x="{sx(lr)+dx:.1f}" y="{sy(kr)+3:.1f}" text-anchor="{anchor}" font-size="9" fill="{INK}">{_t(tag)}</text>')
    out.append('</svg>')
    return ''.join(out)
