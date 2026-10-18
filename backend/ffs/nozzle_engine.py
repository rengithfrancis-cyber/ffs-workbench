"""Adapters from an assessment request to the nozzle corner-crack calculator (backend/ffs/nozzle.py).

The assessment's depth is the corner crack radius a and its thickness the shell thickness t; yield strength, resolved toughness and the
resolved residual and secondary profiles come from the assessment. KNCC1 takes a uniform profile (its first coefficient, applied as the
local corner stress without kta, EDR-C54); KNCC2 takes a profile of at most third order, re-expressed along the bisector in length
units as σi = Pi/t^i (EDR-C57). The template's cylinder coefficients, hoop polynomial and pressure are not used.
"""
from types import SimpleNamespace

import math

from .pressure import FULL_PRESSURE
from .residual_9d import fit_polynomial
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def validate_nozzle_selection(request, example):
    if request.nozzle is None:
        return
    if any(x is not None for x in (request.circumferential, request.sphere, request.plate, request.embedded)):
        raise ValueError('Choose one crack geometry: a nozzle corner crack cannot be combined with the circumferential, sphere, plate or embedded options.')
    if request.crack_type == 'through_wall' or request.crack_length == 'infinite':
        raise ValueError('A nozzle corner crack is quarter-circular; the cylinder through-wall and infinite-length options do not apply.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break is not implemented for a nozzle corner crack; clear it.')
    if request.remaining_life is not None:
        raise ValueError('The remaining-life workflow grows semi-elliptical surface cracks; growth of a nozzle corner crack is not implemented.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the cylinder surface-crack solution; a nozzle corner crack uses Eqs. 9B.216–9B.224. Select the '
                         'published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the cylinder surface-crack pressure solution; select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Neglecting pressure bending belongs to the cylinder example branch; select automatic.')
    if request.primary_profile is not None:
        raise ValueError('The primary-profile builder records a cylinder hoop stress basis; enter the corner stress directly.')
    if request.stress_profiles.residual.mode == 'weld_9_5':
        raise ValueError('The Example 9.5 residual branch is a cylinder longitudinal-seam profile; for a nozzle corner crack select the Annex 9D '
                         'corner-joint or branch-connection distribution (9D.10) or enter the residual stress at the corner as a uniform value or a polynomial.')


def _profile(vector, kind, option, t, sf):
    if option.loading == 'membrane':
        if any(v != 0 for v in vector[1:]):
            raise ValueError(f'KNCC1 is a membrane solution: enter the {kind} stress at the corner as a uniform value, or use KNCC2 for a cubic distribution.')
        return vector[0]*sf
    if vector[4] != 0:
        raise ValueError(f'KNCC2 takes a cubic {kind} distribution (Eq. 9B.225); the fourth-order coefficient must be zero.')
    return [v*sf/t**i for i, v in enumerate(vector[:4])]


def _corner_profile(vector, residual_option, option, t, a, sf):
    """An Annex 9D.10 through-thickness distribution σ(x/tm) mapped onto the corner-crack bisector (EDR-C89): at bisector distance s
    the depth into the member is x = s/√2, with tm the shell thickness t or the nozzle thickness tn. KNCC1 takes the maximum over the
    crack radius (uniform upper bound); KNCC2 takes a least-squares cubic in s/t over 0 ≤ s ≤ a, in the Eq. 9B.225 form."""
    member = residual_option.corner_member or 'shell'
    tm = t if member == 'shell' else option.nozzle_thickness
    stress = lambda s: sum(v*((s/math.sqrt(2))/tm)**k for k, v in enumerate(vector))
    samples = [(k/400*a, stress(k/400*a)) for k in range(401)]
    mapping = {'member': member, 'member_thickness': tm, 'depth_rule': 'x = s/√2 along the bisector of the right-angle corner',
               'crack_radius': a}
    if option.loading == 'membrane':
        peak = max(y for _, y in samples)
        mapping.update(form='uniform_upper_bound', value=peak*sf, note='KNCC1 membrane form: the maximum of the mapped distribution over 0 ≤ s ≤ a.')
        return peak*sf, mapping
    c = fit_polynomial([(s/t, y) for s, y in samples], 3)
    scale = max(abs(y) for _, y in samples) or 1.0
    error = max(abs(sum(cj*(s/t)**j for j, cj in enumerate(c)) - y) for s, y in samples)/scale
    mapping.update(form='cubic_fit', coefficients_x_over_t=[cj*sf for cj in c], fit_max_error=error,
                   note=f'KNCC2 cubic form (Eq. 9B.225): least-squares fit over 0 ≤ s ≤ a; maximum deviation {error:.3%} of the peak.')
    return [cj*sf/t**k for k, cj in enumerate(c)], mapping


def spec(request, values):
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    option = request.nozzle
    i = request.inputs
    fad = request.fad
    t = i.thickness
    residual_option = request.stress_profiles.residual
    if residual_option.mode == 'annex_9d':
        residual, residual_mapping = _corner_profile(values['residual_profile'], residual_option, option, t, i.depth, sf)
    else:
        residual, residual_mapping = _profile(values['residual_profile'], 'residual', option, t, sf), None
    secondary = _profile(values['secondary_profile'], 'secondary', option, t, sf)
    membrane = option.loading == 'membrane'
    return SimpleNamespace(
        residual_mapping=residual_mapping,
        unit_system=i.unit_system, shell=option.shell, loading=option.loading, thickness=t, nozzle_thickness=option.nozzle_thickness,
        nozzle_diameter=option.nozzle_diameter, depth=i.depth, nominal_stress=option.nominal_stress, scf=option.scf,
        stress=list(option.stress) if not membrane else None, crack_face_pressure=option.crack_face_pressure,
        reference_membrane_stress=option.reference_membrane_stress,
        residual_stress=residual if membrane else 0.0, residual_profile=None if membrane else residual,
        secondary_stress=secondary if membrane else 0.0, secondary_profile=None if membrane else secondary,
        yield_strength=values['yield_strength']*sf, toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
        deepest_constraint=fad.base_constraint if fad else 'plane_strain', tip_constraint=fad.edge_constraint if fad else 'plane_stress',
        lr_max=fad.lr_max if fad else 1.0, source=option.stress_source)
