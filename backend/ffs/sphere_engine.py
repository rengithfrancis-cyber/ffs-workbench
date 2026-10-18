"""Adapters from an assessment request to the sphere crack calculator (backend/ffs/sphere.py).

The calculator runs in the assessment's own units. Geometry, pressure, yield strength, resolved toughness and the resolved
residual profile come from the assessment; the crack shape, cracked surface and stress form come from the request's sphere
block. The template's cylinder coefficients, hoop polynomial and cylinder pressure options are not used (register EDR-C40/C41).
"""
import math
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_sphere_selection(request, example):
    if request.sphere is None:
        return
    if request.circumferential is not None:
        raise ValueError('Choose either a cylinder circumferential crack or a sphere crack, not both.')
    if request.crack_type == 'through_wall':
        raise ValueError('Select the through-wall shape in the sphere options; the cylinder through-wall option (KCTCL) does not apply.')
    if request.crack_length == 'infinite':
        raise ValueError('An unbounded crack in a sphere is the 360° shape; select it in the sphere options.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break is implemented for cylinder surface-flaw assessments only; clear it for a sphere crack.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder solution. A sphere crack uses Tables 9B.16–9B.20; '
                         'select the published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder pressure solution; a sphere crack uses Eqs. 9B.205/9B.208/9B.211. Select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder fits the cylinder hoop stress, which a sphere crack does not use. '
                         'Remove the recorded basis or enter the sphere stress polynomial directly.')
    if request.stress_profiles.residual.mode == 'weld_9_5':
        raise ValueError('The Example 9.5 residual branch is a cylinder longitudinal-seam profile; for a sphere select the Annex 9D sphere '
                         'clauses (9D.7 circumferential weld, 9D.8 meridional weld) or enter the residual stress as a uniform value or a polynomial.')


def spec(request, values):
    """Calculator spec in the assessment's units; values are the engine's resolved US values."""
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.sphere
    i = request.inputs
    tw = option.shape == 'through_wall'
    stress_form = option.loading != 'pressure'
    fad = request.fad
    return SimpleNamespace(
        unit_system=i.unit_system, shape=option.shape, surface=option.surface, loading=option.loading,
        inside_radius=i.inside_radius, thickness=i.thickness, depth=None if tw else i.depth,
        half_length=None if option.shape == '360' else i.half_length, pressure=0.0 if stress_form else i.pressure,
        stress=list(option.stress) if option.loading == 'polynomial' else None,
        membrane_stress=option.membrane_stress, bending_stress=option.bending_stress,
        crack_face_pressure=i.pressure if stress_form and (tw or option.surface == 'inside') else 0.0,
        residual_profile=[v*sf for v in values['residual_profile']],
        yield_strength=values['yield_strength']*sf,
        toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        deepest_constraint=fad.base_constraint if fad else 'plane_strain',
        tip_constraint=fad.edge_constraint if fad else 'plane_stress',
        lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)


def secondary_k(point, coefficients, a, t, c, q, si, through_wall):
    """K for the secondary profile at one point (calculator units): G0–G4 for a surface crack, membrane/bending equivalents for KSTC."""
    kf = 1/math.sqrt(1000) if si else 1.0
    g = point['g']
    if through_wall:
        sm = sum(v/(i+1) for i, v in enumerate(coefficients))
        sb = -coefficients[1]/2 - coefficients[2]/2 - 9*coefficients[3]/20 - 6*coefficients[4]/15
        return (sm*g['G0'] + sb*(g['G0'] - 2*g['G1']))*math.sqrt(math.pi*c)*kf
    root = math.sqrt(math.pi*a/(q or 1.0))
    return sum(g[f'G{i}']*coefficients[i]*(a/t)**i for i in range(5))*root*kf
