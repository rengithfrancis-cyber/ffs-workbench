"""Compare saved runs in explicit canonical units, never formatted UI numbers."""
import math

from .ffs.fad_points import governing_kr
from .ffs.models import Inputs
from .ffs.units import MPA_ROOT_M_PER_PSI_ROOT_IN, to_us


def compare_runs(records):
    identities = {(r['request']['example_id'], r['result']['standard'], r['result']['edition']) for r in records}
    if len(identities) != 1:
        raise ValueError('Select runs from the same example coefficient set and standard edition.')
    canonical = [to_us(Inputs.model_validate(r['request']['inputs'])) for r in records]
    resolved = [r['result'].get('resolved_inputs_us', {
        'toughness': v['toughness'], 'residual_profile': [v['residual_stress'], 0, 0, 0, 0],
        'secondary_profile': [0, 0, 0, 0, 0]}) for r, v in zip(records, canonical)]
    geometry = ('inside_radius', 'thickness', 'depth', 'half_length')
    geometry_differs = any(not math.isclose(v[k], canonical[0][k], rel_tol=1e-9, abs_tol=1e-10) for v in canonical[1:] for k in geometry)

    def row(label, unit, values):
        baseline = values[0]
        delta = [v-baseline for v in values]
        if not all(math.isfinite(value) for value in [*values, *delta]):
            raise ValueError('Selected inputs exceed the supported comparison numerical range.')
        return {'label': label, 'unit': unit, 'values': values,
                'delta': delta}

    rows = []
    # An infinite-length run records only the deepest (base) point; compare the points every run has.
    positions = [p for p in ('base', 'edge') if all(any(q['position'] == p for q in r['result']['points']) for r in records)]
    for position in positions:
        for key, label in (('kp', 'Primary K'), ('k_residual', 'Residual K'), ('k_secondary', 'Secondary K'), ('k_sr', 'Combined KSR')):
            values = []
            for record in records:
                result = record['result']
                factor = {'ksi√in': 1.0, 'MPa√m': .001 / MPA_ROOT_M_PER_PSI_ROOT_IN}.get(result['sif_unit'])
                if factor is None:
                    raise ValueError('A saved run uses an unsupported stress intensity unit.')
                point = next(p for p in result['points'] if p['position'] == position)
                values.append(point.get(key, point['k_residual'] if key == 'k_sr' else 0) * factor)
            rows.append(row(f'{label} · {position}', 'ksi√in', values))
    rows.append(row('Load ratio Lr', 'ratio', [r['result']['lr'] for r in records]))
    rows.append(row('Resolved fracture toughness Kmat', 'psi√in', [r['toughness'] for r in resolved]))
    complete_fad = all(r['result'].get('fad', {}).get('complete', False) for r in records)
    if complete_fad:
        for position in positions:
            for key, label in (('kr', 'Toughness ratio Kr'), ('xi', 'Interaction ξ'), ('phi', 'Interaction Φ')):
                rows.append(row(f'{label} · {position}', 'ratio', [next(p[key] for p in r['result']['fad']['points'] if p['position'] == position) for r in records]))
        # 0.99.41 (R-52): the governing Kr over the whole crack front (the endpoints and the interior maximum where it was evaluated)
        rows.append(row('Toughness ratio Kr · governing point', 'ratio', [governing_kr(r['result']['fad']) for r in records]))
        rows.append(row('FAD Lr cut-off', 'ratio', [r['result']['fad']['lr_max'] for r in records]))
    input_rows = []
    for key in ('pressure', 'residual_stress', 'yield_strength', 'toughness', 'temperature', *geometry):
        unit = 'in' if key in geometry else 'psi'
        if key == 'toughness':
            unit = 'psi√in'
        elif key == 'temperature':
            unit = '°F'
        label = key.replace('_', ' ').capitalize()
        if key in ('toughness', 'residual_stress'):
            label += ' (stored scalar; active method may override)'
        input_rows.append(row(label, unit, [v[key] for v in canonical]))
    input_rows.extend(row(f'Primary stress σ{i}', 'psi', [v['primary_stress'][i] for v in canonical]) for i in range(5))
    for kind in ('residual', 'secondary'):
        input_rows.extend(row(f'Resolved {kind} stress σ{i}', 'psi', [v[kind+'_profile'][i] for v in resolved]) for i in range(5))
    if all(r['result'].get('coefficient_provenance') for r in records):
        for vector in ('a0', 'a1'):
            if all(r['result']['coefficient_provenance'].get(vector) is not None for r in records):
                input_rows.extend(row(f'{vector.upper()}[{i}]', 'dimensionless', [r['result']['coefficient_provenance'][vector][i] for r in records]) for i in range(7))
    return {
        'baseline_id': records[0]['id'], 'disposition': 'not_evaluated',
        'runs': [{k: r[k] for k in ('id', 'name', 'created_at')} | {
            'engine_version': r['result']['engine_version'], 'input_unit_system': r['request']['inputs']['unit_system'],
            'applicability_status': r['result'].get('applicability', {}).get('status', 'not_recorded'),
            'applicability_register': r['result'].get('applicability', {}).get('register_version'),
            'draft_revision': r.get('context', {}).get('draft_revision'), 'input_hash': r['result']['input_hash'],
            'coefficient_mode': r['result'].get('coefficient_provenance', {}).get('mode', 'example'),
            'coefficient_source': r['result']['coefficient_source'],
            'pressure_reference': r['request'].get('pressure_reference', 'automatic'),
            'pressure_sif': r['request'].get('pressure_sif', 'example_g0'),
            'crack_length': r['request'].get('crack_length', 'finite'),
            'crack_type': r['request'].get('crack_type', 'surface'),
            'crack_orientation': 'fillet weld' if r['request'].get('fillet') else 'ring-stiffened' if r['request'].get('ring') else 'bar or bolt' if r['request'].get('bar') else 'nozzle corner' if r['request'].get('nozzle') else 'embedded' if r['request'].get('embedded') else 'plate' if r['request'].get('plate') else 'sphere' if r['request'].get('sphere') else 'circumferential' if r['request'].get('circumferential') else 'longitudinal',
            'material_mode': r['result'].get('material', {}).get('curve', r['result'].get('material', {}).get('mode', 'supplied')),
            'residual_mode': r['result'].get('stress_profiles', {}).get('residual', {}).get('mode', 'uniform'),
            'secondary_mode': r['result'].get('stress_profiles', {}).get('secondary', {}).get('mode', 'none'),
            'material_source': r['result'].get('material', {}).get('source', 'Supplied toughness'),
            'profile_sources': {key: value['source'] for key, value in r['result'].get('stress_profiles', {}).items()},
            'fad_status': r['result'].get('fad', {}).get('status', 'not_requested'),
            'constraints': {p['position']: p['constraint'] for p in r['result'].get('fad', {}).get('points', [])},
        } for r in records],
        'results': rows, 'inputs': input_rows,
        'notes': ['All differences are relative to the first selected saved run; units are normalized to US customary.',
                  'Partial intermediate calculations only. No fitness-for-service acceptance is evaluated.',
                  'Resolved Kmat and resolved profiles are the values used. Stored inactive scalar inputs may differ; inspect each run’s method evidence in its report.',
                  'Kr comparisons require complete FAD points in every selected run.'] + (
                      ['Engine versions differ between the selected runs.'] if len({r['result']['engine_version'] for r in records}) > 1 else []) + (
                      ['Geometry differs between these runs; compare coefficient bindings and method applicability.'] if geometry_differs else []) + (
                      ['Crack length (finite semi-elliptical versus infinite-length) differs; only the deepest (base) point is compared.']
                      if len({r['request'].get('crack_length', 'finite') for r in records}) > 1 else []) + (
                      ['Crack orientation (longitudinal versus circumferential) differs; the solutions and the stress opening the crack are different.']
                      if len({bool(r['request'].get('circumferential')) for r in records}) > 1 else []) + (
                      ['Component geometry (cylinder versus sphere) differs; the solutions are different.']
                      if len({bool(r['request'].get('sphere')) for r in records}) > 1 else []) + (
                      ['Component geometry (plate versus shell) differs; the solutions are different.']
                      if len({bool(r['request'].get('plate')) for r in records}) > 1 else []),
    }
