"""The general-solution and scope clauses of Annex 9B.7–9B.13 and 9C.7–9C.13 (0.98.11): elbows and pipe bends, cracks at nozzles other than
the corner crack, sleeve-reinforced cylinders, tee-junction fillet welds and clad or weld-overlayed components.

These clauses compute nothing: each says which listed solutions apply once the stress at the crack location has been determined for the
uncracked component (sources: PDF 557–559, 560, 563–565, 795–797, 799). They are stated with the solution guide and with the nozzle and
fillet-weld tool results, with every listed identifier checked against Table 9B.1 and against the solutions this product implements
(register EDR-C122). Nothing here establishes applicability.
"""
GENERAL = [
    {'clause': '9B.7', 'pair': '9C.7', 'title': 'Elbows and pipe bends',
     'statement': 'The cylinder solutions can be used for elbows and pipe bends if the stress at the crack location is determined for the bend geometry '
                  'and applied loads (net-section forces, moments and internal pressure); the reference stress likewise uses the equivalent membrane and '
                  'bending stress at the crack (9C.7). Alternate elbow solutions are in the cited references [48] (K) and [23] (σref); none is built in.',
     'lists': []},
    {'clause': '9B.8.3', 'pair': '9C.8.3', 'title': 'Surface cracks at nozzles – general solution',
     'statement': 'For cracks A–F of Figure 9B.26 the listed solutions apply if σ(x) normal to the crack plane is computed for the uncracked nozzle '
                  'including the structural configuration and fillet-weld geometry (Figure 9B.33(b)) and the net-section loads and pressure; the result is '
                  'conservative while the crack does not significantly reduce the connection stiffness. Crack G uses KNCC1/KNCC2 (9C.8 for σref).',
     'lists': [{'label': 'Crack A – nozzle neck or branch, circumferential', 'k': ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE'],
                'r': ['RCTCC1', 'RCTCC2', 'RCSCCL3', 'RCSCCE3', 'RCECCL', 'RCECCE']},
               {'label': 'Crack B – nozzle neck or branch, longitudinal', 'k': ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE'],
                'r': ['RCTCL', 'RCSCLL3', 'RCSCLE3', 'RCECLL', 'RCECLE']},
               {'label': 'Cracks D and F – shell or run pipe', 'k': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2'], 'r': ['RPTC', 'RPSCE3', 'RPECL', 'RPECE2']},
               {'label': 'Cracks E and C – shell or run pipe', 'k': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2'], 'r': ['RPTC', 'RPSCE3', 'RPECL', 'RPECE2']},
               {'label': 'Crack G – inside corner', 'k': ['KNCC1', 'KNCC2'], 'r': ['RNCC1', 'RNCC2']}]},
    {'clause': '9B.10', 'pair': '9C.10', 'title': 'Sleeve-reinforced cylinders',
     'statement': 'For surface cracks at sleeve-reinforced cylinders (Figure 9B.29) the listed solutions apply if σ(x) normal to the crack plane is computed '
                  'for the uncracked component including the structural configuration and fillet-weld geometry (Figure 9B.33(b)) and the net-section loads '
                  'and pressure; conservative while the crack does not significantly reduce the connection stiffness, otherwise a cracked-body analysis is required.',
     'lists': [{'label': 'Crack A', 'k': ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE'], 'r': ['RCTCC1', 'RCTCC2', 'RCSCCL3', 'RCSCCE3', 'RCECCL', 'RCECCE']},
               {'label': 'Crack B', 'k': ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE'], 'r': ['RCTCL', 'RCSCLL3', 'RCSCLE3', 'RCECLL', 'RCECLE']}]},
    {'clause': '9B.12.2', 'pair': '9C.12.1.3', 'title': 'Cracks at fillet welds of tee junctions – general solution',
     'statement': 'For surface cracks at tee-junction fillet welds in pressurized components (Figure 9B.33) the listed solutions apply if σ(x) normal to the '
                  'crack plane is computed for the uncracked junction including the fillet-weld geometry (Figure 9B.33(b)); conservative while the crack does '
                  'not significantly reduce the junction stiffness, otherwise a cracked-body analysis is required.',
     'lists': [{'label': 'Flat plate tee junctions', 'k': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2'], 'r': ['RPTC', 'RPSCE3', 'RPECL', 'RPECE2']},
               {'label': 'Longitudinal tee junctions in cylinders', 'k': ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE'], 'r': ['RCTCL', 'RCSCLL3', 'RCSCLE3', 'RCECLL', 'RCECLE']},
               {'label': 'Circumferential tee junctions in cylinders', 'k': ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE'],
                'r': ['RCTCC1', 'RCTCC2', 'RCSCCL3', 'RCSCCE3', 'RCECCL', 'RCECCE']},
               {'label': 'Circumferential tee junctions in spheres', 'k': ['KSTC', 'KSSCCL3', 'KSECCL', 'KSECCE'], 'r': ['RSTC', 'RSSCCL3', 'RSECCL', 'RSECCE']}]},
    {'clause': '9B.13', 'pair': '9C.13', 'title': 'Cracks in clad plates and shells',
     'statement': 'The Annex solutions can be used for clad or weld-overlayed components if the elastic modulus of the clad or overlay is within 25 % of '
                  'the base material; otherwise K must be computed numerically with the actual properties. With different thermal expansion coefficients under '
                  'a thermal load the steep stress gradient at the interface calls for the weight-function method (9B.14) with the listed solutions. The '
                  'reference-stress solutions of 9C apply (9C.13).',
     'lists': [{'label': 'Flat plates', 'k': ['KPSCE3'], 'r': ['RPSCE3']}, {'label': 'Cylinders', 'k': ['KCSCLL3', 'KCSCLE3'], 'r': ['RCSCLL3', 'RCSCLE3']},
               {'label': 'Spheres', 'k': ['KSSCCL3', 'KSSCCE3'], 'r': ['RSSCCL3', 'RSSCCE3']}]},
]

# Identifiers this product implements (tools and assessment routes), used to mark each listed solution as available or not.
IMPLEMENTED = {'KPTC', 'KPSCL1', 'KPSCL2', 'KPSCE1', 'KPSCE2', 'KPSCE3', 'KPECL', 'KPECE1', 'KPECE2',
               'KCTCL', 'KCTCC1', 'KCTCC2', 'KCSCLL1', 'KCSCLL2', 'KCSCLL3', 'KCSCCL1', 'KCSCCL2', 'KCSCCL3', 'KCSCLE1', 'KCSCLE2', 'KCSCLE3',
               'KCSCCE1', 'KCSCCE2', 'KCSCCE3', 'KCECLL', 'KCECCL', 'KCECLE', 'KCECCE',
               'KSTC', 'KSSCCL1', 'KSSCCL2', 'KSSCCL3', 'KSSCCE1', 'KSSCCE2', 'KSSCCE3', 'KSECCL', 'KSECCE',
               'KNCC1', 'KNCC2', 'KRCSCCL1', 'KRCSCCL2', 'KBSCL', 'KBSCS', 'KBSCC', 'KBSC', 'KFWSCE1',
               'KPHTC1', 'KPHTC2', 'KPHSC1', 'KPHSC2'}


def general_clauses():
    """The clauses with every listed identifier marked implemented or not (the R identifier follows its K pair)."""
    out = []
    for clause in GENERAL:
        lists = [{'label': item['label'], 'k': item['k'], 'r': item['r'],
                  'implemented': [k for k in item['k'] if k in IMPLEMENTED], 'not_implemented': [k for k in item['k'] if k not in IMPLEMENTED]}
                 for item in clause['lists']]
        out.append({**clause, 'lists': lists})
    return out
