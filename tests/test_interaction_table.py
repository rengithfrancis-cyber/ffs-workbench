"""Source-table lookups, numerical domain limits and immutable provenance."""
import copy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from backend.app import create_app
from backend.ffs.coefficients import geometry_ratios
from backend.ffs.examples import EXAMPLES
from backend.ffs.fad import PUBLISHED_INTERACTION
from backend.ffs.interaction_table import DATASET_SHA256, InteractionUnavailable, _dataset, lookup_xi
from backend.storage import Store
from test_manual_fad import payload, run, to_si
from test_properties import curve

ROOT = Path(__file__).resolve().parents[1]


def automatic(key='sample-9-5', **options):
    data = payload(key, **options)
    data['fad']['interaction_mode'] = 'table_9_3'
    return data


class TableLookupTests(unittest.TestCase):
    def test_transcribed_data_identity_dimensions_blank_and_printed_anomalies(self):
        raw = (ROOT/'backend/ffs/data/table_9_3_2021.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DATASET_SHA256)
        data = json.loads(raw)
        self.assertEqual((len(data['axes']['lr']), len(data['axes']['x'])), (31, 19))
        self.assertEqual(sum(v is not None for row in data['values'] for v in row), 588)
        self.assertIsNone(data['values'][0][0])
        self.assertEqual(data['source']['publication_status'], 'unverified')
        # Non-monotone printed entries must not be smoothed or "corrected".
        self.assertEqual(lookup_xi(.02, 4.5)['xi'], 1.051)
        self.assertEqual(lookup_xi(.02, 5)['xi'], 1.047)
        self.assertEqual(lookup_xi(2, 4)['xi'], .256)

    def test_every_populated_node_has_one_exact_corner(self):
        data = _dataset()
        for i, lr in enumerate(data['axes']['lr']):
            for j, x in enumerate(data['axes']['x']):
                if data['values'][i][j] is None:
                    continue
                result = lookup_xi(lr, x)
                self.assertEqual(result['xi'], data['values'][i][j])
                self.assertEqual(result['corners'], [{'lr': lr, 'x': x, 'xi': data['values'][i][j], 'weight': 1.0}])

    def test_independent_interior_and_edge_interpolation(self):
        result = lookup_xi(.55, .25)
        self.assertAlmostEqual(result['xi'], (1.096+1.096+1.131+1.129)/4, places=14)
        self.assertEqual(len(result['corners']), 4)
        self.assertAlmostEqual(sum(c['weight'] for c in result['corners']), 1)
        self.assertTrue(all(abs(c['weight']-.25)<1e-14 for c in result['corners']))
        self.assertAlmostEqual(lookup_xi(.55, .2)['xi'], (1.096+1.131)/2, places=14)

    def test_labelled_terminal_bins_are_not_linear_extrapolation(self):
        result = lookup_xi(3, 100)
        self.assertEqual(result['xi'], .266)
        self.assertEqual(result['requested'], {'lr': 3, 'x': 100})
        self.assertEqual(result['evaluated'], {'lr': 2, 'x': 5})
        self.assertEqual(result['terminal_bins_used'], {'lr': True, 'x': True})
        self.assertAlmostEqual(lookup_xi(.55, 6)['xi'], (1.292+1.337)/2)
        self.assertEqual(lookup_xi(1e300, 1e300)['xi'], .266)

    def test_missing_cell_is_not_inferred_but_unrelated_edges_work(self):
        for lr, x in [(0, 0), (.005, .01), (0, .01), (.005, 0)]:
            with self.subTest(lr=lr, x=x), self.assertRaisesRegex(InteractionUnavailable, 'blank'):
                lookup_xi(lr, x)
        self.assertEqual(lookup_xi(0, .02)['xi'], 1)
        self.assertEqual(lookup_xi(.01, 0)['xi'], 1)
        self.assertEqual(lookup_xi(.005, .02)['xi'], 1)

    def test_invalid_coordinates_are_rejected_and_evidence_is_not_shared(self):
        for value in [-1, math.nan, math.inf, '1', None, True]:
            for args in [(value, .2), (.2, value)]:
                with self.assertRaises(InteractionUnavailable):
                    lookup_xi(*args)
        result = lookup_xi(.55, .25)
        result['source']['publication_status'] = 'changed'
        result['corners'][0]['xi'] = -1
        fresh = lookup_xi(.55, .25)
        self.assertEqual(fresh['source']['publication_status'], 'unverified')
        self.assertGreater(fresh['corners'][0]['xi'], 0)

    def test_dataset_integrity_failure_is_not_silently_accepted(self):
        _dataset.cache_clear()
        try:
            with patch.object(Path, 'read_bytes', return_value=b'{}'), self.assertRaisesRegex(ValueError, 'integrity'):
                lookup_xi(.55, .25)
        finally:
            _dataset.cache_clear()


class AutomaticInteractionTests(unittest.TestCase):
    def test_indexed_default_upper_shelf_cap_is_conservative_and_unit_equivalent(self):
        for name in ['KIC', 'KIR']:
            data = curve(automatic(), name=name)
            data['inputs']['temperature'] = 300
            result, si = run(data), run(to_si(data))
            self.assertEqual(result['material']['toughness'], 100000)
            self.assertGreater(result['material']['uncapped_toughness'], 100000)
            self.assertTrue(result['material']['cap_applied'])
            self.assertIn('Unknown-chemistry default', result['material']['cap_basis'])
            for a, b in zip(result['fad']['points'], si['fad']['points']):
                self.assertAlmostEqual(a['kr'], b['kr'], places=12)
            data['material']['upper_shelf_toughness'] = 150000
            override = run(data)
            self.assertEqual(override['material']['toughness'], 150000)
            self.assertIn('User-supplied override', override['material']['cap_basis'])
            self.assertTrue(any('qualifying chemistry' in note for note in override['limitations']))
            self.assertEqual(override['disposition'], 'not_evaluated')

    def test_all_published_lookups_match_their_reported_precision(self):
        for key, reference in PUBLISHED_INTERACTION.items():
            result = run(automatic(key))
            with self.subTest(example=key):
                self.assertTrue(result['fad']['complete'])
                for p in result['fad']['points']:
                    tolerance = .5e-6 if key == 'sample-9-5' else .5e-4
                    self.assertLess(abs(p['xi']-reference[p['position']]), tolerance)
                    self.assertEqual(p['xi_lookup']['requested'], {'lr': result['lr'], 'x': p['x']})
                self.assertEqual(result['disposition'], 'not_evaluated')

    def test_pressure_sweep_completes_without_reusing_published_or_manual_xi(self):
        data = automatic()
        # Inactive manual entries must never take precedence over the selected table.
        data['fad']['base'] = {'xi': 99, 'bound_lr': 0, 'bound_x': 0, 'source': 'Inactive entry'}
        values = []
        for pressure in (250, 280, 350, 800):
            data['inputs']['pressure'] = pressure
            result = run(data)
            self.assertTrue(result['fad']['complete'])
            self.assertEqual(result['fad']['status'], 'outside_envelope' if pressure >= 350 else 'within_envelope')
            p = result['fad']['points'][0]
            self.assertEqual(p['xi'], lookup_xi(result['lr'], p['x'])['xi'])
            values.append(p['xi'])
        self.assertEqual(len(set(values)), 4)

    def test_zero_primary_uses_step_10_3_only_in_explicit_automatic_mode(self):
        data = automatic(); data['inputs']['pressure'] = 0
        result = run(data)
        self.assertTrue(result['fad']['complete'])
        for p, stress in zip(result['fad']['points'], result['points']):
            self.assertIsNone(p['x'])
            self.assertNotIn('xi_lookup', p)
            self.assertEqual(p['xi'], 1)
            self.assertEqual(p['phi'], p['phi0'])
            self.assertAlmostEqual(p['kr'], p['phi0']*stress['k_sr']/(data['inputs']['toughness']*.001))
            self.assertIn('Table 9.3 bypassed', p['xi_source'])
        data['fad']['interaction_mode'] = 'manual'
        self.assertFalse(run(data)['fad']['complete'])

    def test_zero_secondary_bypasses_lookup_and_blank_cell_stays_incomplete(self):
        data = automatic(); data['inputs'].update(pressure=0, residual_stress=0)
        with patch('backend.ffs.fad.lookup_xi', side_effect=AssertionError('No lookup')):
            self.assertTrue(run(data)['fad']['complete'])
        data['inputs'].update(pressure=1, residual_stress=10)
        result = run(data)
        self.assertFalse(result['fad']['complete'])
        self.assertTrue(all('blank' in p['missing'] for p in result['fad']['points']))

    def test_units_and_fingerprints_cover_automatic_provenance(self):
        data = automatic('demethanizer-cd1-1'); us, si = run(data), run(to_si(data))
        for a, b in zip(us['fad']['points'], si['fad']['points']):
            self.assertAlmostEqual(a['xi'], b['xi'], places=12)
            self.assertAlmostEqual(a['kr'], b['kr'], places=12)
        self.assertEqual(run(data)['input_hash'], us['input_hash'])
        self.assertNotEqual(run(payload('demethanizer-cd1-1'))['input_hash'], us['input_hash'])
        base_lookup = lookup_xi(us['lr'], us['fad']['points'][0]['x'])
        base_lookup['dataset_version'] = 'different'
        with patch('backend.ffs.fad.lookup_xi', return_value=base_lookup):
            self.assertNotEqual(run(data)['input_hash'], us['input_hash'])

    def test_manual_geometry_cannot_bypass_verified_solution_bounds(self):
        # 0.99.60 (EDR-H97): a/c < 0.03125 needs the note (e) blend of the table rows, so manual rows are refused there with their own message
        for changes, message in [({'depth': .80001}, '2021 cylinder domain'), ({'half_length': 7}, 'select automatic Table 9B coefficients'),
                                 ({'inside_radius': .3}, '2021 cylinder domain'), ({'half_length': .09}, 'less than or equal to 2|tabulated to a/c = 2.0')]:
            data = automatic(manual=True); data['inputs'].update(changes)
            data['coefficients']['geometry'] = geometry_ratios(data['inputs'])
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, message):
                run(data)
        for depth, c in [(.8, 1.6), (.2, 6.4)]:
            data = automatic(manual=True); data['inputs'].update(depth=depth, half_length=c)
            data['coefficients']['geometry'] = geometry_ratios(data['inputs'])
            self.assertEqual(run(data)['disposition'], 'not_evaluated')
            self.assertAlmostEqual(run(data)['lr'], run(to_si(data))['lr'])

    def test_outside_scope_is_not_widened_and_source_requirement_stays_open(self):
        data = automatic('demethanizer-cd1-2', manual=True)
        result = run(data)
        self.assertEqual(result['primary_loading']['crack_face_pressure'], 0)
        checks = {c['id']: c for c in result['applicability']['checks']}
        self.assertEqual(checks['outside_coordinate_source']['status'], 'requires_review')
        self.assertEqual(checks['governing_source']['source_record']['publication_status'], 'unverified')
        data['inputs']['depth'] += .01
        data['coefficients']['geometry'] = geometry_ratios(data['inputs'])
        with self.assertRaisesRegex(ValueError, 'original geometry'):
            run(data)


class AutomaticArchiveTests(unittest.TestCase):
    def test_study_archive_report_and_catalogue_retain_source_evidence(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'test.sqlite')) as client:
            data = automatic()
            data['fad']['base'] = {'xi': 99, 'bound_lr': 0, 'bound_x': 0, 'source': 'Inactive entry'}
            other = copy.deepcopy(data); other['inputs']['pressure'] = 280
            study = {'name': 'Automatic source evidence', 'cases': [
                {'id': 'base', 'label': 'Base', 'calculation': data}, {'id': 'other', 'label': 'Changed load', 'calculation': other}]}
            preview = client.post('/api/studies/preview', json=study).json()
            self.assertEqual(preview['summary']['counts'], {'calculated': 2, 'incomplete': 0, 'blocked': 0})
            response = client.post('/api/studies', json={'study': study, 'expected_study_hash': preview['study_hash'], 'idempotency_key': str(uuid4())})
            self.assertEqual(response.status_code, 201, response.text)
            record = response.json()
            with patch('backend.ffs.fad.lookup_xi', side_effect=AssertionError('Archived data only')):
                self.assertEqual(client.get('/api/studies/'+record['id']).json(), record)
                html = client.get('/api/studies/'+record['id']+'/report').text
            for expected in ['Recorded Table 9.3 lookup', DATASET_SHA256, 'FOR ASME COMMITTEE USE ONLY', 'Corner Lr', 'publication', 'not evaluated', 'Recorded inactive manual ξ inputs (not used)']:
                self.assertIn(expected, html)
            self.assertEqual(client.get('/api/catalog').json()['governing_source']['pdf_pages'], 1478)

    def test_engine_060_archive_opens_without_recalculation_or_requalification(self):
        original = json.loads((ROOT/'docs/fixtures/engine-060-saved-study-response.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/'test.sqlite'; store = Store(db)
            record, _ = store.save_study(original['preview'], record_version='1.0.0', project_id=None, source_study_id=None,
                                        idempotency_key=str(uuid4()), command_hash='legacy')
            with TestClient(create_app(db)) as client, patch('backend.ffs.fad.lookup_xi', side_effect=AssertionError('No new lookup')):
                self.assertEqual(client.get('/api/studies/'+record['id']).json()['preview'], original['preview'])
                html = client.get('/api/studies/'+record['id']+'/report').text
                self.assertNotIn('Recorded Table 9.3 lookup', html)
                self.assertIn(original['preview']['study_hash'], html)
