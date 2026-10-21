"""Adapters from an assessment request to the through-wall (KCTCL/RCTCL) and leak-before-break (9.5.2) calculators.

Inside-surface longitudinal templates only. The pressure template (KCSCLE1) maps to the KCTCL pressure form (Eq. 9B.159);
the polynomial templates (KCSCLE2) map to membrane and bending stress (Eq. 9B.157) with Pm/Pb from the fourth-order
polynomial (Eqs. 9B.4/9B.5 ≡ 9C.4/9C.5) and crack-face pressure p. Residual and secondary profiles are reduced the same way.
All values here are in US units (psi, in, psi√in); callers convert for display.
"""
from types import SimpleNamespace

from .pressure import FULL_PRESSURE


def membrane_bending(coefficients):
    """Statically equivalent membrane and bending of Σ σi (x/t)^i (Eqs. 9B.4/9B.5)."""
    s = coefficients
    return (sum(v/(i+1) for i, v in enumerate(s)), -s[1]/2 - s[2]/2 - 9*s[3]/20 - 6*s[4]/15)


def validate_through_wall_selection(request, example):
    if request.crack_type != 'through_wall':
        return
    if request.crack_length == 'infinite':
        raise ValueError('Choose either an infinite-length surface crack or a through-wall crack, not both.')
    if example['surface'] != 'inside' and not example.get('generic'):      # KCTCL has no crack surface; the outside families (0.99.5) may use it
        raise ValueError('Through-wall mode is available for inside-surface templates only; the outside report templates keep '
                         'their original geometry and unverified stress coordinates.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the surface-crack solution. Through-wall mode uses Tables 9B.6/9B.7; '
                         'select the published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the surface-crack pressure solution. Through-wall mode uses Eq. 9B.159 (KCTCL); '
                         'select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Through-wall mode uses Pb = p/2 (9C.49) in Eq. 9C.47; select automatic or include pressure bending.')
    if request.lbb is not None:
        raise ValueError('Leak-before-break is evaluated from a surface-flaw assessment (the existing flaw); clear it for a through-wall run.')


def through_wall_spec(example, values, half_length, residual_coefficients, unit_system='US', toughness=None, lr_max=1.0, constraint='plane_strain'):
    """A KCTCL spec from engine values (US units). residual_coefficients is the combined secondary/residual polynomial."""
    pressure_template = example['method'] == 'KCSCLE1'
    rm, rb = membrane_bending(residual_coefficients)
    if pressure_template:
        loading = dict(loading='pressure', pressure=values['pressure'], membrane_stress=0.0, bending_stress=0.0, crack_face_pressure=0.0)
    else:
        pm, pb = membrane_bending(values['primary_stress'])
        loading = dict(loading='membrane_bending', pressure=0.0, membrane_stress=pm, bending_stress=pb, crack_face_pressure=values['pressure'])
    return SimpleNamespace(unit_system=unit_system, orientation='longitudinal', axial_force=0.0, moment=0.0,
                           inside_radius=values['inside_radius'], thickness=values['thickness'], half_length=half_length,
                           residual_membrane=rm, residual_bending=rb, yield_strength=values['yield_strength'],
                           toughness=toughness if toughness is not None else values['toughness'], constraint=constraint, lr_max=lr_max,
                           **loading)


def combined_profile(values):
    return [r + s for r, s in zip(values['residual_profile'], values['secondary_profile'])]
