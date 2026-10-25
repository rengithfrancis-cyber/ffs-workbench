"""0.99.39 (UI review U4, EDR-H79): a template's declaration must describe the route its calculation follows (UI-007 server side)."""
import copy
import unittest

from backend import templates
from test_pressure_solution import full_pressure

CYL = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'loading': 'pressure', 'joint': 'none'}


def body(**change):
    return {'name': 'T', 'declaration': copy.deepcopy(CYL), 'calculation': full_pressure(), 'keep_steps': ['geometry'], **change}


class TemplateRouteTests(unittest.TestCase):
    def test_matching_declaration_gives_the_route(self):
        t = templates.build(body())
        self.assertEqual(t['route'], 'cyl_long_surface')

    def test_declaration_of_another_geometry_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'does not describe the route'):
            templates.build(body(declaration={**CYL, 'component': 'plate', 'loading': 'membrane_bending'}))

    def test_a_stated_route_that_differs_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'not the route its calculation follows'):
            templates.build(body(route='cyl_long_surface_arbitrary'))

    def test_an_incomplete_calculation_keeps_its_declaration(self):
        calc = full_pressure(); calc['inputs']['thickness'] = None
        t = templates.build(body(calculation=calc))
        self.assertEqual(t['route'], 'cyl_long_surface')            # 0.99.42 (R-60): matched on its structural route facts


if __name__ == '__main__':
    unittest.main()
