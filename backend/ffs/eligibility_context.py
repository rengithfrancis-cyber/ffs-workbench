"""Source-recorded eligibility facts for the example templates.

These are the values the source documents state for their own equipment. They
are offered as guidance and copied only on explicit request; they never
establish conditions for other equipment.
"""
from copy import deepcopy

_PTB = 'PTB-14:2023 Example 9.5, printed pp. 9-13–9-14 (PDF 369–370)'
_DEM = 'Demethanizer report, "Distance to Major Structural Discontinuity, Lmsd"'

ELIGIBILITY_CONTEXT = {
    'sample-9-5': {
        'discontinuity_distance': 30.0, 'unit': 'in', 'source': _PTB,
        'declarations': {'design_basis': 'part_2_2_2_3', 'creep_range': 'below_creep_range',
                         'dynamic_loading': 'not_significant', 'crack_growth': 'no_growth_expected'},
        'note': 'PTB-14 records all four 9.2.2 conditions as true (design 700 °F equals the Part 4 Table 4.1 value) '
                'and checks Lmsd = 30 in against 1.8√(Dt) = 19.718 in as a Level 1 condition.'},
}
for _id, _value, _printed in [('cd1-1', 0.0, 15), ('cd1-2', 0.0, 26), ('cd2-1', 0.0, 37), ('cd2-2', 0.0, 48),
                              ('ab1-1', 4.6019, 62), ('ab1-2', 4.6019, 72), ('ab2-1', 4.65, 82), ('ab2-2', 4.6019, 91)]:
    ELIGIBILITY_CONTEXT['demethanizer-'+_id] = {
        'discontinuity_distance': _value, 'unit': 'in',
        'source': f'{_DEM}, printed p. {_printed} (PDF {_printed+1})', 'declarations': {},
        'note': 'The report records Lmsd but does not state the 9.2.2(a)–(d) conditions; they remain undeclared.'}


def eligibility_context(example_id):
    return deepcopy(ELIGIBILITY_CONTEXT.get(example_id))
