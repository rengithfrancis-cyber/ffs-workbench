"""Adapters from an assessment request to the embedded-crack calculator (backend/ffs/embedded.py).

The assessment's depth is the crack half-height a and its half-length is c; thickness, yield strength, resolved toughness, the resolved
residual and secondary profiles and (for cylinders and spheres) the inside radius come from the assessment. The template's cylinder
coefficients, hoop polynomial and pressure are not used (register EDR-C52).
"""
from types import SimpleNamespace

from .pressure import FULL_PRESSURE
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_embedded_selection(request, example):
    if request.embedded is None:
        return
    if any(x is not None for x in (request.circumferential, request.sphere, request.plate)):
        raise ValueError('Choose one crack geometry: an embedded crack cannot be combined with the circumferential, sphere or plate options.')
    if request.crack_type == 'through_wall' or request.crack_length == 'infinite':
        raise ValueError('Select the embedded shape in the embedded options; the cylinder through-wall and infinite-length surface options do not apply.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break starts from a surface flaw; clear it for an embedded crack.')
    if request.remaining_life is not None:
        raise ValueError('The remaining-life workflow grows surface cracks; growth of an embedded crack (and its recategorization at a surface) is not implemented.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder surface-crack solution; an embedded crack uses Tables 9B.4/9B.5. Select the '
                         'published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder surface-crack pressure solution; select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder records a cylinder hoop stress basis; enter the embedded-crack stress directly.')
    if request.stress_profiles.residual.mode == 'weld_9_5':
        raise ValueError('The implemented weld residual profiles are surface-crack profiles for cylinder welds; enter the residual stress through '
                         'the wall as a uniform value or a polynomial.')


def spec(request, values):
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.embedded
    i = request.inputs
    fad = request.fad
    return SimpleNamespace(
        unit_system=i.unit_system, component=option.component, orientation=option.orientation, shape=option.shape, loading=option.loading,
        thickness=i.thickness, depth=i.depth, d1=option.d1, half_length=i.half_length if option.shape == 'elliptical' else None,
        half_width=option.half_width, inside_radius=i.inside_radius if option.component != 'plate' else None,
        membrane_stress=option.membrane_stress, bending_stress=option.bending_stress,
        stress=list(option.stress) if option.loading == 'polynomial' else None, crack_face_pressure=option.crack_face_pressure,
        residual_profile=[v*sf for v in values['residual_profile']], secondary_profile=[v*sf for v in values['secondary_profile']],
        yield_strength=values['yield_strength']*sf, toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        deepest_constraint=fad.base_constraint if fad else 'plane_strain', tip_constraint=fad.edge_constraint if fad else 'plane_stress',
        lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)
