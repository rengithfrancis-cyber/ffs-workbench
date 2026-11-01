"""Coefficient providers for examples, manual entries and supplied cylinder tables."""
import math
from dataclasses import dataclass

from .models import CalculationRequest
from .cylinder_tables import lookup_coefficients  # noqa: F401  (manual-row callers and tests import it from here)
from .longitudinal import LONG_CRACK_LIMIT, table_9b_12_13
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
    # 9B.5.10.2(d), inherited by KCSCLE2 in 9B.5.11.2(a). 0.99.60 (EDR-H97, plan P3): the printed domain, as the longitudinal calculator
    # takes it since 0.98.9: a/c to 2.0 (Tables 9B.12/9B.13 are tabulated to 2.0; Q by Eq. 9B.16 above 1) and, below 0.03125, the note (e)
    # long-crack blend of the table rows with the Table 9B.10 long-flaw values (longitudinal.table_9b_12_13, EDR-C116).
    limits = {'a_over_t': (0.0, .8), 'a_over_c': (0.0, 2.0), 't_over_ri': (0.0, 3.0)}
    for key, (low, high) in limits.items():
        value = ratios[key]
        if ((value < low and not math.isclose(value, low, rel_tol=1e-12, abs_tol=1e-14))
                or (value > high and not math.isclose(value, high, rel_tol=1e-12, abs_tol=1e-14))):
            raise UnsupportedGeometry(f'{key} is outside the implemented 2021 cylinder domain [{low}, {high}]. '
                                      'See 9B.5.10.2(d)-(e): a/t ≤ 0.8, a/c ≤ 2.0 (the long-crack blend below 0.03125) and t/Ri ≤ 3.')
    long_crack = ratios['a_over_c'] < LONG_CRACK_LIMIT - 1e-12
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
        rows, evidence = table_9b_12_13(example['surface'], ratios['t_over_ri'], ratios['a_over_c'], ratios['a_over_t'])
        a0, a1, lookup = rows['a0'], rows['a1'], evidence['lookup']
        provenance = {'mode': 'table_9b', 'method': example['method'], 'geometry': ratios,
                      'source': f"Supplied API 579-1/ASME FFS-1:2021, Table {lookup['table']}; "
                                'publication status unverified; trilinear interpolation and fraction axes pending independent review.'
                                + (' Long-crack blend of 9B.5.10.2(e) with Table 9B.10 applied (a/c < 0.03125; EDR-C116, EDR-H97).' if long_crack else ''),
                      'verification': lookup['verification'], 'lookup': lookup, **({'long_crack': evidence['long_crack']} if long_crack else {})}
    else:
        if long_crack:
            raise UnsupportedGeometry('a/c < 0.03125: the Table 9B.12/9B.13 rows must be blended with the Table 9B.10 long-flaw values (9B.5.10.2(e)); '
                                      'select automatic Table 9B coefficients for a long crack.')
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
