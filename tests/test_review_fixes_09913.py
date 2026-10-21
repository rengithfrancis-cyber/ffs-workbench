"""0.99.13 (EDR-H52): fix for Codex review finding R-28 (docs/CODEX_REVIEW_09912.md). A template without material values clears the Level 3
material data: the Method B stress–strain curve (numbers and source; its choices stay) and the Method D J-R curve data, and asks for them."""
import copy
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend import templates
from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.journey import step_of
from backend.ffs.models import CalculationRequest
from backend.ffs.request_check import request_check
import test_material_fad
from test_pressure_solution import full_pressure

DECL = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'loading': 'pressure', 'joint': 'none'}
NO_MATERIAL = ['geometry', 'loads', 'residual']
ALL = ['geometry', 'loads', 'material', 'residual']
TEAR = {'jr_source': 'supplied', 'table_material': None, 'jr_c': 1500, 'jr_n': 0.3, 'jr_initiation': 300, 'modulus': 27.0e6, 'poisson': 0.3,
        'max_extension': 0.1, 'steps': 4, 'apply_to_length': True, 'basis': 'Supplier J-R test report 12 (test)'}
L3 = {'method': 'D', 'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 'test', 'documentation': 'test'}


def method_b():
    return test_material_fad.EngineIntegrationTests().material_payload()     # module reference: not collected twice


class MaterialStepTests(unittest.TestCase):
    def test_level3_material_data_belong_to_the_material_step(self):
        for leaf in ('modulus', 'tensile_strength', 'points', 'source', 'metal'):
            self.assertEqual(step_of(['fad_curve', leaf]), 'material', leaf)
        for leaf in ('jr_c', 'jr_n', 'jr_initiation', 'modulus', 'poisson', 'basis'):
            self.assertEqual(step_of(['ductile_tearing', leaf]), 'material', leaf)
        for leaf in ('max_extension', 'steps', 'increments', 'apply_to_length', 'jr_source', 'table_material'):
            self.assertEqual(step_of(['ductile_tearing', leaf]), 'solution', leaf)

    def test_r28_method_b_template_without_material_asks_for_a_new_curve(self):
        d = method_b()
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'t.sqlite'))
            r = client.post('/api/templates', json={'name': 'Enter new material data', 'declaration': DECL, 'calculation': d, 'keep_steps': NO_MATERIAL})
            self.assertEqual(r.status_code, 201, r.text)
            stored = client.get('/api/templates').json()[0]['calculation']
            client.close()
        fc = stored['fad_curve']
        self.assertEqual(fc['metal'], 'base')                                          # the choice of Method B stays
        self.assertEqual((fc['modulus'], fc['yield_strength'], fc['tensile_strength'], fc['source']), (None, None, None, ''))
        self.assertEqual(fc['points'], [[None, None]]*len(d['fad_curve']['points']))
        # Refilling only the scalar material inputs is not enough: the curve is listed until it is replaced.
        calc = copy.deepcopy(stored)
        for k in ('yield_strength', 'toughness', 'temperature'):
            calc['inputs'][k] = d['inputs'][k]
        check = request_check(calc)
        self.assertFalse(check['complete'])
        listed = [i for i in check['items'] if i['loc'][:1] == ['fad_curve']]
        self.assertTrue(listed); self.assertTrue(all(i['step'] == 'material' for i in listed))
        new = copy.deepcopy(d['fad_curve']); new['source'] = 'Replacement test report (test)'
        calc['fad_curve'] = new
        self.assertTrue(request_check(calc)['complete'])
        self.assertEqual(calculate(CalculationRequest.model_validate(calc))['fad']['material_curve']['source'], 'Replacement test report (test)')

    def test_kept_material_round_trips_and_method_a_is_unchanged(self):
        d = method_b()
        kept = templates.build({'name': 'k', 'declaration': DECL, 'calculation': d, 'keep_steps': ALL})['calculation']
        self.assertEqual(kept['fad_curve'], d['fad_curve'])
        plain = full_pressure()
        a = templates.build({'name': 'a', 'declaration': DECL, 'calculation': plain, 'keep_steps': NO_MATERIAL})['calculation']
        self.assertIsNone(a.get('fad_curve'))
        self.assertEqual((a['inputs']['yield_strength'], a['inputs']['toughness']), (None, None))
        self.assertEqual(a['inputs']['thickness'], plain['inputs']['thickness'])

    def test_method_d_jr_data_cleared_extension_settings_kept(self):
        d = {**full_pressure(), 'ductile_tearing': TEAR, 'level3': L3}
        t = templates.build({'name': 'd', 'declaration': DECL, 'calculation': d, 'keep_steps': NO_MATERIAL})['calculation']['ductile_tearing']
        self.assertEqual({k: t[k] for k in ('jr_c', 'jr_n', 'jr_initiation', 'modulus', 'poisson', 'basis')},
                         {'jr_c': None, 'jr_n': None, 'jr_initiation': None, 'modulus': None, 'poisson': None, 'basis': ''})
        self.assertEqual((t['max_extension'], t['steps'], t['apply_to_length'], t['jr_source']), (0.1, 4, True, 'supplied'))
        kept = templates.build({'name': 'd', 'declaration': DECL, 'calculation': d, 'keep_steps': ALL})['calculation']['ductile_tearing']
        self.assertEqual(kept, TEAR)


if __name__ == '__main__':
    unittest.main()
