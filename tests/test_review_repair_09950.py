"""0.99.50 (EDR-H93): repair of Codex's independent review of 0.99.49 (docs/CODEX_REVIEW_09949.md): R-72 the Master Curve crack-front length
comes from the route's geometry and never from a half-length the route does not take; R-74 the Annex 9H toughness preview equals the run or is
withheld with the reason; R-75 the specified-yield unit guard covers the standalone toughness tools; and the unrelated-input gap (a blank
pressure or dimension a toughness method cannot read does not withhold Kmat). R-73 and R-76 are frontend behaviour, in
tests/browser/repair-09950.spec.cjs. Codex's fixtures are read unchanged from docs/evidence/codex-review-09949-20261028/."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from backend.ffs import relevance
from backend.ffs.engine import calculate
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.relevance import input_relevance
from backend.ffs.request_check import request_check

EVIDENCE = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09949-20261028'
MASTER = {'mode': 'master_curve', 't0_method': 'supplied', 'reference_temperature': 0.0, 'probability': 0.05,
          'reference_source': 'ASTM E1921 report', 'applicability_note': 'Ferritic material'}
INDEXED = {'mode': 'indexed_curve', 'curve': 'KIC', 'hydrogen': 'no', 'tref_method': 'charpy_exemption', 'exemption_curve': 'A',
           'steel_type': 'carbon', 'specified_yield': 36000, 'reference_source': 'Curve A plate', 'applicability_note': 'Ferritic carbon steel'}


def with_master(request):
    r = copy.deepcopy(request)
    r['material'] = {**MASTER, 'reference_temperature': -18.0 if r['inputs']['unit_system'] == 'SI' else 0.0}
    if r['inputs'].get('temperature') is None:
        r['inputs']['temperature'] = 20.0 if r['inputs']['unit_system'] == 'SI' else 68.0
    return r


def client(tmp):
    from fastapi.testclient import TestClient
    from backend.app import create_app
    return TestClient(create_app(tmp + '/w.sqlite'), raise_server_exceptions=False)


class R72CrackFrontLengthTests(unittest.TestCase):
    def test_codex_23_configurations_preview_and_calculate(self):
        rows = json.loads((EVIDENCE/'master-curve-500-reproduced.json').read_text())
        self.assertEqual(len(rows), 23)
        for row in rows:
            with self.subTest(sample=row['sample']):
                c = request_check(row['request'])                                 # 0.99.49: TypeError (HTTP 500)
                refused = row['request'].get('nozzle') or (row['request'].get('bar') or {}).get('shape') == 'bolt'
                if refused:                                                       # 0.99.51 (R-77): 2c undefined, refused with the reason
                    self.assertIsNone(c['material'])
                    self.assertIn('Eq. 9F.83', c['material_error'])
                    continue
                self.assertEqual(c['material_error'], '')
                self.assertIsNotNone(c['material'])
                self.assertGreater(c['material']['toughness'], 0)
                self.assertIn('crack_front_basis', c['material'])
                run = calculate(CalculationRequest.model_validate(row['request']))
                self.assertAlmostEqual(run['material']['toughness'], c['material']['toughness'], places=6)

    def test_a_half_length_the_route_does_not_take_never_changes_kmat(self):
        """Codex's hidden-half-length probe: on a 360° route c is declared unused; with c blank, 1 in or 1.7 in Kmat is identical."""
        for s in samples():
            r = with_master(s['request'])
            if input_relevance(r)['fields']['half_length']['used']:
                continue
            if s['request'].get('nozzle') or (s['request'].get('bar') or {}).get('shape') == 'bolt':
                continue                                                          # 0.99.51: refused, see R-77
            with self.subTest(sample=s['id'], route=s['route']):
                results, a = [], r['inputs']['depth']
                for c in (None, 2*a, 3.4*a):                                      # the geometry rules keep a/c ≤ 1
                    rr = copy.deepcopy(r)
                    rr['inputs']['half_length'] = c
                    results.append(calculate(CalculationRequest.model_validate(rr))['material']['toughness'])
                self.assertEqual(len(set(results)), 1, results)              # 0.99.49: 79.84 vs 72.18 ksi√in on sample-35

    def test_master_curve_is_invariant_to_the_neutral_stand_ins_on_every_route(self):
        """Codex's neutral-value probe: switching the stand-in set changed Kmat on 19 routes."""
        for s in samples():
            r = with_master(s['request'])
            for f in input_relevance(r)['unused']:
                r['inputs'][f] = None
            if s['request'].get('nozzle') or (s['request'].get('bar') or {}).get('shape') == 'bolt':
                continue                                                          # 0.99.51: refused, see R-77
            with self.subTest(sample=s['id'], route=s['route']):
                out = []
                for variant in (0, 1):
                    with mock.patch.object(relevance, 'NEUTRAL_VARIANT', variant):
                        run = calculate(CalculationRequest.model_validate(r))
                    out.append((run['material']['toughness'], run['material']['crack_front_length'], [p['kr'] for p in run['fad']['points']]))
                self.assertEqual(out[0], out[1])

    def test_the_length_follows_the_geometry(self):
        from backend.ffs.master_curve import crack_front_length
        kinds = {}
        for s in samples():
            r = with_master(s['request'])
            request = CalculationRequest.model_validate(r)
            try:
                length, basis, _ = crack_front_length(request)
            except ValueError as exc:
                self.assertIn('Eq. 9F.83', str(exc))
                kinds[s['route']] = 'refused'
                continue
            self.assertGreater(length, 0, s['id'])
            kinds[s['route']] = basis.split(':')[0]
            if input_relevance(r)['fields']['half_length']['used']:
                label = 'elliptical embedded crack (Figure 9B.5)' if s['request'].get('embedded') else 'semi-elliptical crack'   # 0.99.52 (R-80)
                self.assertEqual((length, kinds[s['route']]), (2*request.inputs.half_length, label), s['id'])
        self.assertEqual(kinds['plt_surface_infinite'], 'infinite-length crack')
        self.assertEqual(kinds['bar_straight'], 'straight-fronted crack in a bar of diameter D (Figure 9B.31)')
        self.assertEqual(kinds['bar_semi_circular'], 'semi-circular crack of radius a in a bar (Figure 9B.31)')
        self.assertEqual(kinds['bar_360'], '360° crack in a bar of diameter D (Figure 9B.30)')
        self.assertEqual(kinds['nozzle_corner'], kinds['bolt'])                     # 0.99.51 (R-77): both refused, 2c undefined
        self.assertEqual(kinds['bolt'], 'refused')
        self.assertTrue(kinds['ring_one'].startswith('360° crack at the ring'))
        circ360 = next(s for s in samples() if (s['request'].get('circumferential') or {}).get('shape') == '360')
        self.assertEqual(crack_front_length(CalculationRequest.model_validate(with_master(circ360['request'])))[1].split(':')[0], '360° crack')
        self.assertFalse(crack_front_length(CalculationRequest.model_validate(with_master(circ360['request'])))[2])   # pending PE confirmation

    def test_a_finite_crack_without_its_half_length_is_refused_with_the_input_named(self):
        s = next(x for x in samples() if x['route'] == 'cyl_long_surface')
        r = with_master(s['request'])
        r['inputs']['half_length'] = None
        c = request_check(r)
        self.assertIsNone(c['material'])
        with self.assertRaises(Exception):
            calculate(CalculationRequest.model_validate(r))


class R74PreviewTests(unittest.TestCase):
    def test_the_annex_9h_preview_equals_the_run(self):
        body = json.loads((EVIDENCE/'constraint-request.json').read_text())
        run = calculate(CalculationRequest.model_validate(body))
        c = request_check(body)
        self.assertAlmostEqual(c['material']['toughness'], run['material']['toughness'], places=6)   # 0.99.49: 79.77 vs 69.22 ksi√in
        for coefficients in ([5000, -2000, 0, 0, 0], [-15000, 3000, 500, 0, 0]):
            b = copy.deepcopy(body)
            b['stress_profiles']['residual']['coefficients'] = coefficients
            with self.subTest(coefficients=coefficients):
                self.assertAlmostEqual(request_check(b)['material']['toughness'],
                                       calculate(CalculationRequest.model_validate(b))['material']['toughness'], places=6)

    def test_the_annex_9h_preview_is_withheld_with_the_reason_until_its_inputs_are_ready(self):
        body = json.loads((EVIDENCE/'constraint-request.json').read_text())
        body['inputs']['pressure'] = None
        c = request_check(body)
        self.assertIsNone(c['material'])
        self.assertEqual(c['material_error'], '')
        self.assertIn('Annex 9H', c['material_note'])

    def test_inputs_a_toughness_method_cannot_read_do_not_withhold_kmat(self):
        """Codex's preview-unrelated-inputs probe."""
        s = next(x for x in samples() if x['route'] == 'cyl_long_surface')
        base = copy.deepcopy(s['request'])
        base['material'] = INDEXED
        base['inputs']['temperature'] = 50.0
        for blank in ('pressure', 'depth', 'inside_radius', 'half_length'):
            r = copy.deepcopy(base)
            r['inputs'][blank] = None
            with self.subTest(blank=blank):
                c = request_check(r)
                self.assertFalse(c['complete'])
                self.assertIsNotNone(c['material'], c['material_error'])
                self.assertAlmostEqual(c['material']['toughness'], request_check(base)['material']['toughness'])
        r = copy.deepcopy(base)
        r['material'] = {**MASTER}
        r['inputs']['half_length'] = None                                        # the Master Curve reads c on this route
        self.assertIsNone(request_check(r)['material'])


class R75ToolGuardTests(unittest.TestCase):
    def test_the_standalone_tools_refuse_the_same_unit_mistake(self):
        rows = json.loads((EVIDENCE/'tool-unit-guard-reproduced.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            c = client(tmp)
            for row in rows:
                value = json.dumps(row['request'])
                with self.subTest(endpoint=row['endpoint'], value='36' if '"specified_yield": 36,' in value or '"specified_yield": 36}' in value else 'other'):
                    r = c.post(row['endpoint'], json=row['request'])
                    text = json.dumps(row['request'])
                    if '"specified_yield": 36,' in text or '"specified_yield": 36}' in text:
                        self.assertEqual(r.status_code, 422, r.text)                 # 0.99.49: 200, Tref −78 °F
                        self.assertIn('below any structural steel', r.json()['detail'])
                    else:
                        self.assertEqual(r.status_code, 200, r.text)


if __name__ == '__main__':
    unittest.main()
