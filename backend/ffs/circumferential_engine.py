"""Adapters from an assessment request to the circumferential surface-crack calculator (backend/ffs/circumferential.py).

The calculator runs in the assessment's own units (US in, psi, lbf, lbf·in; SI mm, MPa, N, N·mm). Geometry, pressure, yield
strength, resolved toughness and the resolved residual profile come from the assessment; the crack shape, surface, axial loads and
the axial stress polynomial come from the request's circumferential block. The template's hoop stress polynomial, its A0/A1
coefficients and its pressure-method options belong to the longitudinal solution and are not used (register EDR-C29 to EDR-C31).
"""
import math
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_circumferential_selection(request, example):
    if request.circumferential is None:
        return
    if request.crack_type == 'through_wall':
        raise ValueError('Choose either a circumferential surface crack or a through-wall crack, not both.')
    if request.crack_length == 'infinite':
        raise ValueError('A circumferential crack of unbounded length is the 360° shape; select it in the circumferential options.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break is implemented for longitudinal surface-flaw assessments only; clear it for a circumferential crack.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the longitudinal surface-crack solution. A circumferential crack uses Tables 9B.11, '
                         '9B.14 and 9B.15; select the published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the longitudinal pressure solution. A circumferential crack uses Eqs. 9B.179/9B.194–9B.196; '
                         'select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the longitudinal example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder fits the hoop stress polynomial, which a circumferential crack does not use. '
                         'Remove the recorded basis or enter the axial stress polynomial directly.')
    residual = request.stress_profiles.residual
    if residual.mode == 'weld_9_5':
        raise ValueError('The Example 9.5 residual branch is for a longitudinal flaw (hoop stress). For a circumferential flaw select the Annex 9D '
                         'girth weld with stress perpendicular to the weld (9D.5.1) or the seam with stress parallel (9D.6.2), or enter the axial '
                         'residual stress as a uniform value or a polynomial.')


def spec(request, values):
    """Calculator spec in the assessment's units; values are the engine's resolved US values."""
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.circumferential
    i = request.inputs
    polynomial = option.loading == 'polynomial'
    fad = request.fad
    return SimpleNamespace(
        unit_system=i.unit_system, shape=option.shape, surface=option.surface, loading=option.loading,
        inside_radius=i.inside_radius, thickness=i.thickness, depth=i.depth,
        half_length=i.half_length if option.shape != '360' else None, pressure=i.pressure,
        axial_force=option.axial_force, moment=option.moment, moment_x=option.moment_x, moment_y=option.moment_y,
        stress=list(option.axial_stress) if polynomial else None,
        crack_face_pressure=i.pressure if polynomial and option.surface == 'inside' else 0.0,
        polynomial_includes_axial=option.polynomial_includes_axial,
        residual_profile=[v*sf for v in values['residual_profile']],
        yield_strength=values['yield_strength']*sf,
        toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        deepest_constraint=fad.base_constraint if fad else 'plane_strain',
        tip_constraint=fad.edge_constraint if fad else 'plane_stress',
        lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)


def secondary_k(point, coefficients, a, t, q, si):
    """K for the secondary profile with the point's G0–G4 (Eqs. 9B.186/9B.196 without crack-face pressure), calculator units."""
    root = math.sqrt(math.pi*a/(q or 1.0))
    g = point['g']
    return sum(g[f'G{i}']*coefficients[i]*(a/t)**i for i in range(5))*root*(1/math.sqrt(1000) if si else 1.0)
