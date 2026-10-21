"""Adapters from an assessment request to the flat-plate crack calculator (backend/ffs/plate.py).

The calculator runs in the assessment's own units. Thickness, crack size, yield strength, resolved toughness and the resolved residual
profile come from the assessment; the shape, half-width, stresses, crack-face pressure and restraint come from the request's plate block.
The assessment's inside radius and pressure, and the template's cylinder coefficients and hoop polynomial, are not used (EDR-C46/C47).
"""
import math
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_plate_selection(request, example):
    if request.plate is None:
        return
    if request.circumferential is not None or request.sphere is not None:
        raise ValueError('Choose one component: a cylinder circumferential crack, a sphere crack or a plate crack.')
    if request.crack_type == 'through_wall':
        raise ValueError('Select the through-wall shape in the plate options; the cylinder through-wall option (KCTCL) does not apply.')
    if request.crack_length == 'infinite':
        raise ValueError('Select the infinite-length shape in the plate options; the cylinder infinite-length option (KCSCLL) does not apply.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break is implemented for cylinder surface-flaw assessments only; clear it for a plate crack.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder solution; a plate crack uses its own solutions. Select the published '
                         'example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder pressure solution; a plate crack has no pressure form. Select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder fits the cylinder hoop stress, which a plate crack does not use.')
    if request.stress_profiles.residual.mode == 'weld_9_5':
        raise ValueError('The Example 9.5 residual branch is a cylinder longitudinal-seam profile; for a plate select an Annex 9D profile '
                         '(tee joint 9D.11, butt weld 9D.9 → 9D.6, repair 9D.12) or enter the residual stress as a uniform value or a polynomial.')


def spec(request, values):
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.plate
    i = request.inputs
    tw = option.shape == 'through_wall'
    fad = request.fad
    return SimpleNamespace(
        unit_system=i.unit_system, shape=option.shape, loading=option.loading, thickness=i.thickness,
        depth=None if tw else i.depth, half_length=None if option.shape == 'infinite' else i.half_length, half_width=option.half_width,
        membrane_stress=option.membrane_stress, bending_stress=option.bending_stress,
        stress=list(option.stress) if option.loading == 'polynomial' else None, crack_face_pressure=option.crack_face_pressure,
        residual_profile=[v*sf for v in values['residual_profile']], restraint=option.restraint,
        coefficients=option.coefficients, width_correction=option.width_correction, shell=option.shell,     # 0.99.6 (EDR-H45)
        inside_radius=i.inside_radius if option.shell != 'none' else None,
        yield_strength=values['yield_strength']*sf, toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        deepest_constraint=fad.base_constraint if fad else 'plane_strain', tip_constraint=fad.edge_constraint if fad else 'plane_stress',
        lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)


def secondary_k(point, coefficients, sp, q, fw, si):
    """K for the secondary profile at one point (calculator units), with the same factors as the residual term."""
    kf = 1/math.sqrt(1000) if si else 1.0
    g = point['g']
    if sp.shape == 'through_wall':
        sm = sum(v/(i+1) for i, v in enumerate(coefficients))
        sb = -coefficients[1]/2 - coefficients[2]/2 - 9*coefficients[3]/20 - 6*coefficients[4]/15
        return (sm + g['Mb']*sb)*math.sqrt(math.pi*sp.half_length)*g['fw']*kf
    a, t = sp.depth, sp.thickness
    root = math.sqrt(math.pi*a/(q or 1.0))*(fw if sp.shape == 'semi_elliptical' else 1.0)
    return sum(g[f'G{i}']*coefficients[i]*(a/t)**i for i in range(5))*root*kf
