"""Adapters from an assessment request to the ring-stiffened cylinder calculator (backend/ffs/ring.py).

The assessment's inside radius, thickness, crack depth and internal pressure feed Eq. 9B.226/9B.227 directly; yield strength, resolved
toughness and the resolved residual and secondary profiles (applied through G0–G4 of the 360° circumferential crack, Table 9B.11, per EDR-C64/C88) come from the
assessment. The template's cylinder coefficients, hoop polynomial and half-length are not used (register EDR-C66).
"""
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_ring_selection(request, example):
    if request.ring is None:
        return
    if any(x is not None for x in (request.circumferential, request.sphere, request.plate, request.embedded, request.nozzle, request.bar)):
        raise ValueError('Choose one crack geometry: a ring-stiffened cylinder crack cannot be combined with the other component options.')
    if request.crack_type == 'through_wall' or request.crack_length == 'infinite':
        raise ValueError('The ring-stiffened crack is a 360° surface crack at the fillet-weld toe; the cylinder through-wall and infinite-length options do not apply.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break starts from a through-wall flaw assessment; clear it for a ring-stiffened crack.')
    if request.remaining_life is not None:
        raise ValueError('The remaining-life workflow grows semi-elliptical surface cracks; growth of the 360° ring-toe crack is not implemented.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder surface-crack solution; the ring-stiffened crack uses Table 9B.21. Select the '
                         'published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder surface-crack pressure solution; Table 9B.21 already contains the pressure solution at the ring toe.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder records a cylinder hoop stress basis; the ring solution takes the pressure and the ring surface stresses directly.')
    if request.stress_profiles.residual.mode == 'weld_9_5':
        raise ValueError('The Example 9.5 residual branch is a cylinder longitudinal-seam profile; for a crack at a ring fillet-weld toe select the '
                         'Annex 9D tee-joint distribution (9D.11) or enter a uniform value with its basis.')


def spec(request, values):
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.ring
    i = request.inputs
    fad = request.fad
    return SimpleNamespace(
        unit_system=i.unit_system, cracks=option.cracks, inside_radius=i.inside_radius, thickness=i.thickness, depth=i.depth,
        ring_area=option.ring_area, pressure=i.pressure, stress_id=option.stress_id, stress_od=option.stress_od,
        residual_stress=values['residual_profile'][0]*sf, residual_profile=[v*sf for v in values['residual_profile']],
        secondary_stress=values['secondary_profile'][0]*sf, secondary_profile=[v*sf for v in values['secondary_profile']],
        yield_strength=values['yield_strength']*sf, toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        constraint=fad.base_constraint if fad else 'plane_strain', lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)
