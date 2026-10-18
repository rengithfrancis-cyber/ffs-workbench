"""Adapters from an assessment request to the fillet-weld crack calculator (backend/ffs/fillet.py).

The assessment's thickness, crack depth a and half-length c feed KFWSCE1 directly; yield strength, resolved toughness and the
resolved residual and secondary profiles (reduced to equivalent membrane and bending, Eqs. 9B.4/9B.5, applied through Mkm·Mm and Mkb·Mb per EDR-C67/C87) come from the assessment. The template's
inside radius, pressure, hoop polynomial and cylinder coefficients are not used (register EDR-C70).
"""
import math
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .residual_9d import membrane_bending
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_fillet_selection(request, example):
    if request.fillet is None:
        return
    if any(x is not None for x in (request.circumferential, request.sphere, request.plate, request.embedded, request.nozzle, request.bar, request.ring)):
        raise ValueError('Choose one crack geometry: a fillet-weld crack cannot be combined with the other component options.')
    if request.crack_type == 'through_wall' or request.crack_length == 'infinite':
        raise ValueError('KFWSCE1 is a semi-elliptical surface crack at the weld toe; the cylinder through-wall and infinite-length options do not apply.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break applies to pressure-boundary through-wall assessments; clear it for a fillet-weld crack.')
    if request.remaining_life is not None:
        raise ValueError('The remaining-life workflow grows the template surface cracks; growth of the weld-toe crack with its Mk field is not implemented.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder surface-crack solution; KFWSCE1 is closed form. Select the '
                         'published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder surface-crack pressure solution; select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder records a cylinder hoop stress basis; enter the tee-joint membrane and bending stresses directly.')
    if request.stress_profiles.residual.mode == 'weld_9_5':
        raise ValueError('The Example 9.5 residual branch is a cylinder longitudinal-seam profile; for a fillet-weld toe crack select the '
                         'Annex 9D tee-joint distribution (9D.11) or enter a uniform value with its basis.')


def _membrane_bending(vector, sf):
    """Equivalent membrane and bending of a through-thickness profile, x = 0 at the weld toe (Eqs. 9B.4/9B.5; EDR-C67/C87)."""
    rm, rb = membrane_bending(vector)
    return rm*sf, rb*sf


def spec(request, values):
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.fillet
    i = request.inputs
    fad = request.fad
    rm, rb = _membrane_bending(values['residual_profile'], sf)
    sm, sb = _membrane_bending(values['secondary_profile'], sf)
    return SimpleNamespace(
        unit_system=i.unit_system, thickness=i.thickness, depth=i.depth, half_length=i.half_length, half_width=option.half_width,
        weld_toe_radius=option.weld_toe_radius, weld_angle=math.radians(option.weld_angle_degrees), attachment_length=option.attachment_length,
        membrane_stress=option.membrane_stress, bending_stress=option.bending_stress, crack_face_pressure=option.crack_face_pressure,
        restraint=option.restraint,
        residual_stress=rm, residual_bending=rb, secondary_stress=sm, secondary_bending=sb,
        yield_strength=values['yield_strength']*sf, toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        deepest_constraint=fad.base_constraint if fad else 'plane_strain', tip_constraint=fad.edge_constraint if fad else 'plane_stress',
        lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)
