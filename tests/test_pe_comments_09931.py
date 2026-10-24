"""0.99.31: the PE comments of 24 October 2026 (Comments.pptx) that change server output: the solution guide explains why a
longitudinal crack has no solution under net-section force and moment (C-5), and the flaw-figure caption cites the printed page
of the code rather than the page of the supplied PDF file (C-6)."""
import unittest

from backend.ffs.solution_guide import guide
from backend.figures import caption

LONGITUDINAL = dict(component='cylinder', crack='surface', orientation='longitudinal', extent='finite', surface='inside', joint='none')


class PeComments09931Tests(unittest.TestCase):
    def test_force_and_moment_on_a_longitudinal_crack_states_the_reason(self):
        g = guide({**LONGITUDINAL, 'loading': 'force_moment'})
        self.assertFalse(g['available'])
        self.assertIn('parallel to a longitudinal crack', g['loading_reason'])

    def test_no_reason_when_a_solution_is_offered_or_the_crack_is_circumferential(self):
        self.assertIsNone(guide({**LONGITUDINAL, 'loading': 'membrane_bending'})['loading_reason'])
        self.assertTrue(guide({**LONGITUDINAL, 'loading': 'membrane_bending'})['available'])
        self.assertIsNone(guide({**LONGITUDINAL, 'orientation': 'circumferential', 'loading': 'force_moment'})['loading_reason'])

    def test_caption_cites_the_printed_page_only(self):
        sel = {'figure_figure': '9B.15', 'figure_title': 'Cylinder – Surface Crack', 'figure_pdf_page': 759, 'figure_printed_page': '9B-235',
               'solution': 'KCSCLE1', 'solution_clause': '9B.5.10', 'reference_solution': 'RCSCLE1', 'reference_clause': '9C.5.10'}
        text = caption(sel)
        self.assertIn('page 9B-235', text)
        self.assertNotIn('PDF', text)
        self.assertNotIn('759', text)


if __name__ == '__main__':
    unittest.main()
