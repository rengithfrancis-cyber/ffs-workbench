"""Adapters from an assessment request to the plate-with-hole calculator (backend/ffs/hole.py), 0.99.8 (EDR-H47).

The calculator runs in the assessment's own units. Thickness, crack size, yield strength, resolved toughness and the membrane equivalents
of the resolved residual and secondary profiles (Eq. 9B.4, EDR-C76) come from the assessment; the solution, number of cracks, hole radius,
half-width, biaxiality, stresses and crack-face pressure from the request's hole block. The assessment's inside radius and pressure, and the
template's cylinder coefficients and hoop polynomial, are not used.
"""
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .through_wall_engine import membrane_bending
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_hole_selection(request, example):
    if request.hole is None:
        return
    if request.circumferential is not None or request.sphere is not None or request.plate is not None:
        raise ValueError('Choose one component: a plate with a hole, a flat plate, a sphere crack or a cylinder circumferential crack.')
    if request.crack_type == 'through_wall':
        raise ValueError('Select the through-wall solution (KPHTC1/KPHTC2) in the hole options; the cylinder through-wall option (KCTCL) does not apply.')
    if request.crack_length == 'infinite':
        raise ValueError('The hole solutions have no infinite-length form; clear the cylinder infinite-length option.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break is implemented for cylinder surface-flaw assessments only; clear it for a crack at a hole.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder solution; a crack at a hole uses its own closed-form factors. Select the published '
                         'example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder pressure solution; a crack at a hole has no pressure form. Select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder fits the cylinder hoop stress, which a crack at a hole does not use.')
    if request.stress_profiles.residual.mode == 'weld_9_5':
        raise ValueError('The Example 9.5 residual branch is a cylinder longitudinal-seam profile; for a plate with a hole enter the residual stress as '
                         'a uniform value or a polynomial (its membrane equivalent is applied, EDR-C76).')


def spec(request, values):
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.hole
    i = request.inputs
    fad = request.fad
    through = option.shape in ('tc1', 'tc2')
    residual_m, _ = membrane_bending([v*sf for v in values['residual_profile']])
    secondary_m, _ = membrane_bending([v*sf for v in values['secondary_profile']])
    return SimpleNamespace(
        unit_system=i.unit_system, kind=option.shape, cracks=option.cracks, thickness=i.thickness, hole_radius=option.hole_radius,
        half_length=i.half_length, depth=None if through else i.depth, half_width=option.half_width, biaxiality=option.biaxiality,
        membrane_stress=option.membrane_stress, bending_stress=option.bending_stress, crack_face_pressure=option.crack_face_pressure,
        residual_stress=residual_m, secondary_stress=secondary_m,
        yield_strength=values['yield_strength']*sf, toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        deepest_constraint=fad.base_constraint if fad else 'plane_strain', tip_constraint=fad.edge_constraint if fad else 'plane_stress',
        lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)
