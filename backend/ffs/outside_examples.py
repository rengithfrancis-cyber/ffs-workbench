"""Outside-surface report reproductions; not a general outside stress solution.

Physical PDF pages are used below. The report substitutes its printed primary
vectors unchanged; their physical coordinate origin remains an engineering question.
"""

OUTSIDE_EXAMPLES = {
    'demethanizer-cd1-2': {
        'id': 'demethanizer-cd1-2', 'name': 'CD1-2', 'project': 'Demethanizer',
        'component': 'Cylinder #1', 'material': 'SA-203 Grade E · user-defined',
        'source': 'Demethanizer report, printed pp. 26–34 (PDF 27–35)',
        'coefficient_source': 'Demethanizer report, printed p. 29 (PDF 30); supplied Table 9B.13 outside-surface A0/A1 rows',
        'inputs': {'unit_system': 'US', 'inside_radius': 120.0625, 'thickness': 2.6175,
                   'depth': .075, 'half_length': .3981, 'pressure': 500,
                   'primary_stress': [32712, -14551, 31285, -65013, 42991],
                   'residual_stress': 10000, 'yield_strength': 40000,
                   'toughness': 27632.62, 'temperature': -200},
        'a0': [.5140787, .24287776, 5.03120264, -14.03063625, 18.11582338, -11.90988173, 3.15148338],
        'a1': [.05406211, .21447145, 2.02084517, -2.4113457, 1.29537462, -.72867753, .24142847],
        'expected': {'kp_base': 16805.54, 'kp_edge': 7796.86, 'kr_base': .8336, 'kr_edge': .3844, 'lr': .7374},
    },
    'demethanizer-cd2-2': {
        'id': 'demethanizer-cd2-2', 'name': 'CD2-2', 'project': 'Demethanizer',
        'component': 'Cylinder #1', 'material': 'SA-203 Grade E · user-defined',
        'source': 'Demethanizer report, printed pp. 48–56 (PDF 49–57)',
        'coefficient_source': 'Demethanizer report, printed p. 51 (PDF 52); supplied Table 9B.13 outside-surface A0/A1 rows',
        'inputs': {'unit_system': 'US', 'inside_radius': 120.0625, 'thickness': 2.6175,
                   'depth': .065, 'half_length': .3981, 'pressure': 500,
                   'primary_stress': [35341, -18737, 22045, -42543, 26841],
                   'residual_stress': 10000, 'yield_strength': 40000,
                   'toughness': 27632.62, 'temperature': -200},
        'a0': [.47173808, .47050357, 4.4776218, -13.14187869, 17.12250788, -11.23556825, 2.95279721],
        'a1': [.04592665, .19519596, 2.18414322, -2.78061413, 1.71354927, -.96736193, .29458374],
        'expected': {'kp_base': 17091.45, 'kp_edge': 7261.69, 'kr_base': .8323, 'kr_edge': .3515, 'lr': .7607},
    },
    'demethanizer-ab1-2': {
        'id': 'demethanizer-ab1-2', 'name': 'AB1-2', 'project': 'Demethanizer',
        'component': 'Nozzle N9 barrel', 'material': 'SA-350 LF3 · user-defined',
        'source': 'Demethanizer report, printed pp. 72–79 (PDF 73–80)',
        'coefficient_source': 'Demethanizer report, printed p. 75 (PDF 76); supplied Table 9B.13 outside-surface A0/A1 rows',
        'inputs': {'unit_system': 'US', 'inside_radius': 4.0625, 'thickness': 2.2188,
                   'depth': .045, 'half_length': .3981, 'pressure': 500,
                   'primary_stress': [42929, -62877, 64011, -50901, 20563],
                   'residual_stress': 9500, 'yield_strength': 37500,
                   'toughness': 28498.91, 'temperature': -150},
        'a0': [.37859426, 1.0699609, 2.76001603, -10.27705278, 14.32966065, -9.7403229, 2.60764709],
        'a1': [.0287409, .18553697, 2.31177639, -2.90108878, 1.61365883, -.75158803, .19960657],
        'expected': {'kp_base': 17542.68, 'kp_edge': 5978.44, 'kr_base': .7854, 'kr_edge': .2657, 'lr': .7883},
    },
    'demethanizer-ab2-2': {
        'id': 'demethanizer-ab2-2', 'name': 'AB2-2', 'project': 'Demethanizer',
        'component': 'Nozzle N9 barrel', 'material': 'SA-350 LF3 · user-defined',
        'source': 'Demethanizer report, printed pp. 91–98 (PDF 92–99)',
        'coefficient_source': 'Demethanizer report, printed p. 94 (PDF 95); supplied Table 9B.13 outside-surface A0/A1 rows',
        'inputs': {'unit_system': 'US', 'inside_radius': 4.0625, 'thickness': 2.2188,
                   'depth': .045, 'half_length': .3981, 'pressure': 500,
                   'primary_stress': [42821, -64049, 53568, -26982, 4285],
                   'residual_stress': 9500, 'yield_strength': 37500,
                   'toughness': 27626.95, 'temperature': -200},
        'a0': [.37859426, 1.0699609, 2.76001603, -10.27705278, 14.32966065, -9.7403229, 2.60764709],
        'a1': [.0287409, .18553697, 2.31177639, -2.90108878, 1.61365883, -.75158803, .19960657],
        'expected': {'kp_base': 17490.93, 'kp_edge': 5963.11, 'kr_base': .8073, 'kr_edge': .2732, 'lr': .7670},
    },
}

for example in OUTSIDE_EXAMPLES.values():
    example.update(method='KCSCLE2', surface='outside', coefficient_table='9B.13',
                   flaw='Longitudinal outside surface crack', stress_coordinate='source_report_polynomial',
                   notes='Bounded report reproduction: original geometry and primary polynomial only. '
                         'The printed polynomial is substituted unchanged, with zero crack-face pressure. '
                         'Its physical coordinate origin and general outside-surface applicability remain unverified. '
                         'Only uniform residual stress and no secondary stress are supported. '
                         'Assessment pressure is context only and does not rescale the imported loads. '
                         'Chart cut-off is limited to Lr ≤ 1.0; equipment acceptance is not evaluated.')
