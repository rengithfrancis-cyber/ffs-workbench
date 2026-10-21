"""Adapters from an assessment request to the 9B.14 weight-function calculator (backend/ffs/weight_function.py), 0.99.9 (EDR-H48).

The calculator runs in the assessment's own units. Thickness, depth, half-length, inside radius and (for the circumferential families'
σmc only) pressure come from the assessment; the family, surface, stress points and the plate options from the request's arbitrary block.
Residual and secondary profiles are integrated through the same weight function as the primary distribution (sampled piecewise linearly,
exact for a uniform profile).
"""
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN

PROFILE_SEGMENTS = 2000           # piecewise-linear sampling of a fourth-order residual/secondary profile (relative error ~1e-8)
PAIRED_FIGURE = {'plate_infinite': dict(method='KPSCL1', component='plate', crack_length='infinite'),
                 'plate_semi': dict(method='KPSCE2', component='plate'),
                 'cyl_long_infinite': dict(method='KCSCLE2', crack_length='infinite'),
                 'cyl_long_semi': dict(method='KCSCLE2'),
                 'cyl_circ_360': dict(method='KCSCCL2', orientation='circumferential', crack_length='infinite'),
                 'cyl_circ_semi': dict(method='KCSCCE2', orientation='circumferential'),
                 'sphere_360': dict(method='KSSCCL2', component='sphere', crack_length='infinite'),
                 'sphere_semi': dict(method='KSSCCE2', component='sphere')}


def validate_arbitrary_selection(request, example):
    if request.arbitrary is None:
        return
    if any(getattr(request, k) is not None for k in ('circumferential', 'sphere', 'plate', 'hole', 'embedded', 'nozzle', 'bar', 'ring', 'fillet')):
        raise ValueError('Choose one route: the arbitrary-stress (weight-function) solution or another component block, not both.')
    if request.crack_type == 'through_wall' or request.crack_length == 'infinite':
        raise ValueError('The weight-function families carry the crack shape (infinite length / 360° or semi-elliptical); clear the cylinder crack-type and crack-length options.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break is implemented for the cylinder template surface-flaw assessments only; clear it for the weight-function route.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder template solution; the weight-function families take their tabulated G0/G1 automatically.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder pressure solution; in the weight-function route include pressure on the crack face in σ(x).')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder fits the cylinder hoop stress; the weight-function route takes the entered stress points.')
    if request.stress_profiles.residual.mode == 'weld_9_5' and not request.arbitrary.family.startswith('cyl_long'):
        raise ValueError('The Example 9.5 residual branch is a longitudinal-seam profile for a longitudinal cylinder flaw; for this family enter the residual '
                         'stress as a uniform value, a polynomial or an Annex 9D profile.')


def profile_points(coefficients):
    """A fourth-order profile Σ ci (x/t)^i as piecewise-linear points over the full wall (x/t from 0 to 1)."""
    n = PROFILE_SEGMENTS
    if all(abs(c) == 0 for c in coefficients[1:]):
        return [[0.0, coefficients[0]], [1.0, coefficients[0]]]
    return [[k/n, sum(c*(k/n)**i for i, c in enumerate(coefficients))] for k in range(n + 1)]


def spec(request, values):
    si = request.inputs.unit_system == 'SI'
    option, i, fad = request.arbitrary, request.inputs, request.fad
    shell = not option.family.startswith('plate')
    semi = option.family.endswith('semi')
    return SimpleNamespace(
        unit_system=i.unit_system, family=option.family, surface=option.surface, inside_radius=i.inside_radius if shell else None,
        thickness=i.thickness, depth=i.depth, half_length=i.half_length if semi else None, half_width=option.half_width,
        pressure=(i.pressure or 0.0) if option.family.startswith('cyl_circ') else 0.0,
        stress_points=[list(p) for p in option.stress_points], plate_coefficients=option.plate_coefficients, crack_front_angle=None,
        residual_stress=0.0, restraint=option.restraint,
        yield_strength=values['yield_strength']*(MPA_PER_PSI if si else 1.0),
        toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        deepest_constraint=fad.base_constraint if fad else 'plane_strain', tip_constraint=fad.edge_constraint if fad else 'plane_stress',
        lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)
