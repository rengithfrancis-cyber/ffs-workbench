"""Adapters from an assessment request to the round bar and bolt calculator (backend/ffs/bar.py).

The assessment's thickness is the bar diameter (2Ro, or 2Rth for a bolt) and its depth the crack depth a; yield strength, resolved
toughness and the resolved residual and secondary stresses (uniform only, applied through Mm) come from the assessment. The
template's inside radius, half-length, hoop polynomial, coefficients and pressure are not used (register EDR-C61).
"""
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_bar_selection(request, example):
    if request.bar is None:
        return
    if any(x is not None for x in (request.circumferential, request.sphere, request.plate, request.embedded, request.nozzle)):
        raise ValueError('Choose one crack geometry: a bar or bolt crack cannot be combined with the circumferential, sphere, plate, embedded or nozzle options.')
    if request.crack_type == 'through_wall' or request.crack_length == 'infinite':
        raise ValueError('Select the bar crack shape in the bar options; the cylinder through-wall and infinite-length options do not apply.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break applies to pressure boundaries; clear it for a bar or bolt.')
    if request.remaining_life is not None:
        raise ValueError('The remaining-life workflow grows semi-elliptical surface cracks in shells and plates; growth in a bar or bolt is not implemented.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder surface-crack solution; bar and bolt solutions are closed form. Select the '
                         'published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder surface-crack pressure solution; select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder records a cylinder hoop stress basis; enter the bar stresses directly.')
    if request.stress_profiles.residual.mode in ('weld_9_5', 'annex_9d'):
        raise ValueError('Annex 9D gives residual stresses at welded joints; the bar and bolt solutions have no weld joint here. Enter the '
                         'residual stress as a uniform value with its basis.')


def _uniform(vector, kind, sf):
    if any(v != 0 for v in vector[1:]):
        raise ValueError(f'The bar and bolt solutions take a uniform {kind} stress (through Mm, EDR-C61); enter a uniform value.')
    return vector[0]*sf


def spec(request, values):
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.bar
    i = request.inputs
    fad = request.fad
    return SimpleNamespace(
        unit_system=i.unit_system, shape=option.shape, loading=option.loading, radius=i.thickness/2, depth=i.depth,
        membrane_stress=option.membrane_stress, bending_stress=option.bending_stress, axial_force=option.axial_force, bending_moment=option.bending_moment,
        residual_stress=_uniform(values['residual_profile'], 'residual', sf), secondary_stress=_uniform(values['secondary_profile'], 'secondary', sf),
        yield_strength=values['yield_strength']*sf, toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        constraint=fad.base_constraint if fad else 'plane_strain', lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)
