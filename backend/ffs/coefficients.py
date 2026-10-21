"""Coefficient providers for examples, manual entries and supplied cylinder tables."""
import math
from dataclasses import dataclass

from .models import CalculationRequest
from .cylinder_tables import lookup_coefficients
from .pressure import FULL_PRESSURE, validate_pressure_selection


class UnsupportedGeometry(ValueError):
    pass


def geometry_ratios(values):
    return {'t_over_ri': values['thickness']/values['inside_radius'],
            'a_over_c': values['depth']/values['half_length'],
            'a_over_t': values['depth']/values['thickness']}


@dataclass(frozen=True)
class CoefficientSet:
    a0: tuple[float, ...]
    a1: tuple[float, ...] | None
    provenance: dict


def resolve_coefficients(request: CalculationRequest, example, values):
    validate_pressure_selection(request, example, values)
    selection = request.coefficients
    ratios = geometry_ratios(values)
    # 9B.5.10.2(d), inherited by KCSCLE2 in 9B.5.11.2(a).
    # The long-flaw extension and a/c > 1 branch are not implemented here.
    limits = {'a_over_t': (0.0, .8), 'a_over_c': (.03125, 1.0), 't_over_ri': (0.0, 3.0)}
    for key, (low, high) in limits.items():
        value = ratios[key]
        if ((value < low and not math.isclose(value, low, rel_tol=1e-12, abs_tol=1e-14))
                or (value > high and not math.isclose(value, high, rel_tol=1e-12, abs_tol=1e-14))):
            raise UnsupportedGeometry(f'{key} is outside the implemented 2021 cylinder domain [{low}, {high}]. '
                                      'See 9B.5.10.2(d)-(e); long-flaw extensions and a/c > 1 are not implemented.')
    if example['surface'] == 'outside' and not example.get('generic'):      # the report reproductions; the outside families (0.99.5) are general
        for key in ('inside_radius', 'thickness', 'depth', 'half_length'):
            if not math.isclose(values[key], example['inputs'][key], rel_tol=1e-9, abs_tol=1e-10):
                raise UnsupportedGeometry('Outside-surface report reproduction requires the original geometry, including with manual coefficients. General outside-surface coordinates and domains remain unverified.')
    if selection.mode == 'example' and example.get('generic'):
        raise ValueError('A new assessment has no source coefficients: choose automatic Table 9B coefficients or enter manual coefficients.')
    if selection.mode == 'example':
        for key in ('inside_radius', 'thickness', 'depth', 'half_length'):
            if not math.isclose(values[key], example['inputs'][key], rel_tol=1e-9, abs_tol=1e-10):
                raise UnsupportedGeometry('Geometry differs from the source example. Select automatic cylinder tables or manual coefficients for this geometry.')
        a0, a1 = example['a0'], example['a1']
        provenance = {'mode': 'example', 'method': example['method'], 'geometry': ratios,
                      'source': example['coefficient_source'], 'verification': 'published_example_only'}
    elif selection.mode == 'table_9b':
        a0, a1, lookup = lookup_coefficients(example['surface'], ratios)
        provenance = {'mode': 'table_9b', 'method': example['method'], 'geometry': ratios,
                      'source': f"Supplied API 579-1/ASME FFS-1:2021, Table {lookup['table']}; "
                                'publication status unverified; trilinear interpolation and fraction axes pending independent review.',
                      'verification': lookup['verification'], 'lookup': lookup}
    else:
        if selection.method != example['method']:
            raise ValueError('Manual coefficient method does not match the selected solution.')
        if selection.surface != example['surface']:
            raise ValueError('Manual coefficient surface does not match the selected solution. Inside Table 9B.12 and outside Table 9B.13 rows are not interchangeable.')
        for key, expected in selection.geometry.model_dump().items():
            if not math.isclose(ratios[key], expected, rel_tol=1e-8, abs_tol=1e-12):
                raise UnsupportedGeometry('Manual coefficients are bound to different geometry ratios. Review the coefficients for the new geometry and bind them again.')
        a0, a1 = selection.a0, selection.a1
        provenance = {'mode': 'manual', 'method': selection.method, 'geometry': ratios,
                      'source': selection.source, 'entered_by': selection.entered_by,
                      'verification': 'user_supplied_not_independently_verified'}
    if request.pressure_sif == FULL_PRESSURE and a1 is None:
        raise ValueError('Eq. 9B.187 requires all seven A1 coefficients as well as A0. '
                         'Select automatic Table 9B.12 or enter both manual rows; the original example supplies A0 only.')
    # Individual A terms may be negative. Endpoint influence factors must be positive.
    for vector in (a0, a1):
        if vector is not None and (vector[0] <= 0 or sum(vector) <= 0 or not math.isfinite(sum(vector))):
            raise ValueError('Coefficient vectors must produce finite, positive G0/G1 at the base and edge.')
    return CoefficientSet(tuple(a0), tuple(a1) if a1 is not None else None,
                          {**provenance, 'surface': example['surface'], 'table': example['coefficient_table'],
                           'a0': list(a0), 'a1': list(a1) if a1 is not None else None})
