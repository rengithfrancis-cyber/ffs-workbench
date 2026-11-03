"""Build the Part 9/A-F source inventory from the local page-labelled text extract.

This indexes source requirements; it does not translate prose into executable
engineering rules or establish that an indexed procedure has been validated.
Run from the project root. The source PDF itself is never copied into web assets.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.ffs.coverage_map import COVERAGE, default_mode  # noqa: E402  (0.98.3: coverage modes, docs/ANNEX_COVERAGE_PLAN.md)
TEXT = ROOT/'.work/references/API 579-ASME-FFS-1_2021.txt'
PDF = ROOT/'API 579-ASME-FFS-1_2021.pdf'
SOURCE_HASH = '1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66'
AREAS = {'9': (455,520), '9A': (521,524), '9B': (525,772), '9C': (773,818),
         '9D': (819,858), '9E': (859,870), '9F': (871,936)}
PACKAGES = {
    'P9-ELIGIBILITY': 'Part 9 scope, eligibility, assessment levels and rule reconciliation',
    'P9-CHARACTERIZATION': 'Inspection, flaw sizing, interaction and recharacterization',
    'P9-LEVEL1': 'Level 1 screening curves, reference temperature and limits',
    'P9-FAD': 'Full FAD branches, criteria and assessment conclusion',
    'P9-GROWTH': 'Crack growth, remaining life and leak-before-break workflow',
    'P9-RECORDS': 'Remediation, monitoring, engineering evidence and documentation',
    '9A-VALIDATION': 'Technical basis and per-method independent validation records',
    '9B-GENERAL': 'Stress definitions, SIF conventions and common numerical methods',
    '9C-GENERAL': 'Reference-stress conventions, collapse branches and stress analysis',
    '9D-PROFILES': 'All weld families, modification factors, repair and simulation profiles',
    '9E-COA': 'Cylinder/sphere crack opening and plasticity corrections',
    '9F-MATERIALS': 'Charpy, toughness estimation, master curve, upper shelf, tearing and degradation',
    '9F-GROWTH-DATA': 'Fatigue, SCC and HAC growth laws and material data',
    'SOURCE-QUALIFICATION': 'Issued text, applicable corrections and source interpretation',
}
FAMILIES = {3:'PLATES',4:'HOLES',5:'CYLINDERS',6:'SPHERES',7:'ELBOWS',8:'NOZZLES',
            9:'RING-STIFFENED',10:'SLEEVE-REINFORCED',11:'BARS-BOLTS',12:'FILLET-WELDS',13:'CLAD'}
for family in FAMILIES.values():
    PACKAGES['9BC-'+family] = 'Paired SIF/reference-stress methods: '+family.lower().replace('-',' ')
PACKAGES['9B-WEIGHT-FUNCTIONS']='General weight functions, crack-front positions and numerical integration'
PACKAGES['9C-HEAVY-WALL']='Heavy-wall cylinder reference-stress solutions and dimensional domain'

def package(area, identifier):
    nums=[int(n) for n in re.findall(r'\d+',identifier.split('.',1)[1])] if '.' in identifier else []
    first=nums[0] if nums else 0
    if area=='9':
        return 'P9-CHARACTERIZATION' if first==3 else 'P9-FAD' if first==4 else 'P9-GROWTH' if first==5 else 'P9-RECORDS' if first in (6,7,8) else 'P9-ELIGIBILITY'
    if area=='9A':return '9A-VALIDATION'
    if area in ('9B','9C'):
        if first in FAMILIES:return '9BC-'+FAMILIES[first]
        if first==14:return '9B-WEIGHT-FUNCTIONS' if area=='9B' else '9C-HEAVY-WALL'
        return area+'-GENERAL'
    if area=='9D':return '9D-PROFILES'
    if area=='9E':return '9E-COA'
    return '9F-GROWTH-DATA' if first==5 else '9F-MATERIALS'

PARTIAL = {
    '9.2.2': ('backend/ffs/applicability.py','9.2.2(a)-(d) are blocking user declarations for Level 2; (e)(1)(ii)-(v) geometry limits are checked literally through 9.4.3.1. The Level 1 tool (backend/ffs/level1.py) checks (e)(1)-(3) numerically where the inputs allow (R/t, t, 2c, Lmsd, S, SMYS, SMTS) and records the rest as declarations; evidence verification remains.'),
    '9C.14': ('backend/ffs/heavy_wall.py','Semi-elliptical axial inside crack (Table 9C.2) paired with full Eq. 9B.187 at base/edge; Table 9C.1 is used by the infinite-length calculator; Tables 9C.3, 9C.4, outside semi-elliptical cracks and other loadings remain.'),
    '9C.14.1': ('backend/ffs/heavy_wall.py','Eq. 9C.124 with interpolated Table 9C.2 internal-crack F_ref for 1 <= t/Ri <= 3, 0.2 <= a/t <= 0.8; interpolation approval and engineering qualification remain.'),
    '9.3.6': ('backend/ffs/characterization.py','Single surface flaw: length (9.3.6.2), depth (9.3.6.3) and deep-flaw recategorization guidance (9.3.6.6). Multiple-flaw interaction, branched networks and embedded flaws remain.'),
    '9.3.6.2': ('backend/ffs/characterization.py','Option 1 and Option 2 (Eqs. 9.1-9.4) for a single flaw; branched-network rectangle remains a user step.'),
    '9.3.6.3': ('backend/ffs/characterization.py','Measured, oblique (Eqs. 9.6/9.7) and default surface depth (Eq. 9.5); through-wall default is identified but its solutions are not implemented.'),
    '9.3.6.5': ('backend/ffs/multiple_flaws.py','Surface flaws: coplanar alignment within 13 mm (0.5 in), overlap combination and the Figure 9.8(b) surface-flaw criterion; subsurface/clad criteria and SIF-based alternatives remain.'),
    '9.3.6.6': ('backend/ffs/characterization.py','Identifies through-wall depth and a/t > 0.8 recategorization with Eq. 9.10 length; embedded-flaw rules, interpolation option and through-wall solutions remain.'),
    '9B.5.7': ('backend/ffs/circumferential.py; backend/ffs/circumferential_engine.py','KCSCCL1 (Eqs. 9B.179-9B.185) with Table 9B.11, inside and outside, as a tool and in saved assessments (engine 0.23.0).'),
    '9B.5.8': ('backend/ffs/circumferential.py; backend/ffs/circumferential_engine.py','KCSCCL2 (Eq. 9B.186) with Table 9B.11.'),
    '9B.5.13': ('backend/ffs/circumferential.py; backend/ffs/circumferential_engine.py','KCSCCE1 (Eqs. 9B.194/9B.195) with G0 from Tables 9B.14/9B.15.'),
    '9B.5.14': ('backend/ffs/circumferential.py; backend/ffs/circumferential_engine.py','KCSCCE2 (Eq. 9B.196, G0/G1/G5/G6 from Tables 9B.14/9B.15, G2-G4 from 9B.14.3, sigma5/sigma6 from Eqs. 9B.201/9B.202); long-crack interpolation (e) not implemented.'),
    '9B.3.1': ('backend/ffs/plate.py; backend/ffs/plate_engine.py','KPTC (Eqs. 9B.8-9B.11), infinite or finite half-width W, as a tool and in saved assessments (engine 0.26.0).'),
    '9B.3.2': ('backend/ffs/plate.py','KPSCL1 (Eqs. 9B.12/9B.13, Table 9B.2 equation form).'),
    '9B.3.4': ('backend/ffs/plate.py','KPSCE1 (Eqs. 9B.14-9B.40, Newman-Raju) at the deepest and surface points; the 9B.41/9B.42 width forms and the 9B.3.4.2(d) shell modification in the plate tool since 0.98.5 (EDR-C110/C111) and in saved assessments since 0.99.6 (EDR-H45).'),
    '9B.3.5': ('backend/ffs/plate.py','KPSCE2 (Eq. 9B.43) with the Table 9B.3 fits (Eqs. 9B.44/9B.45) or Table 9B.12 at t/Ri = 0 per note (h), in the plate tool since 0.98.5 (EDR-C109) and in saved assessments since 0.99.6 (EDR-H45).'),
    '9C.3.1': ('backend/ffs/plate.py','RPTC (Eqs. 9C.27/9C.28).'),
    '9C.3.2': ('backend/ffs/plate.py','RPSCL1 (Eq. 9C.31 with alpha = a/t, Eq. 9C.29).'),
    '9C.3.4': ('backend/ffs/plate.py','RPSCE1 (Eqs. 9C.30-9C.34) with pin-jointed, bending-restraint and normal-restraint options.'),
    '9C.3.5': ('backend/ffs/plate.py','RPSCE2 via 9C.3.4.'),
    '9B.14': ('backend/ffs/weight_function.py','Weight-function method: Eqs. 9B.261-9B.272 with closed-form piecewise-linear integration (EDR-C71); 9B.14.3 G2-G4 relations shared with the tabulated solutions.'),
    '9B.14.1': ('backend/ffs/weight_function.py','Eqs. 9B.261-9B.263.'), '9B.14.2': ('backend/ffs/weight_function.py','Eqs. 9B.264-9B.272.'),
    '9B.14.3': ('backend/ffs/weight_function.py; backend/ffs/circumferential.py','Eqs. 9B.273-9B.280 (the g2_g4 helper and the polynomial solutions).'),
    '9B.14.5': ('backend/ffs/weight_function.py','The recommended use for arbitrary distributions: the eight ...3 solutions below, as a tool and, since 0.99.9, as assessment routes (EDR-H48).'),
    '9B.3.3': ('backend/ffs/weight_function.py','KPSCL2 via 9B.14 with Table 9B.2 G0/G1, as a tool and in saved assessments (0.99.9).'),
    '9B.3.6': ('backend/ffs/weight_function.py','KPSCE3 via 9B.14 with Table 9B.12 at t/Ri = 0 and fw per Eq. 9B.48.'),
    '9B.5.6': ('backend/ffs/weight_function.py','KCSCLL3 via 9B.14 with Table 9B.10 (inside surface).'),
    '9B.5.9': ('backend/ffs/weight_function.py','KCSCCL3 via 9B.14 with Table 9B.11.'),
    '9B.5.12': ('backend/ffs/weight_function.py','KCSCLE3 via 9B.14 with Table 9B.12 (inside surface).'),
    '9B.5.15': ('backend/ffs/weight_function.py','KCSCCE3 via 9B.14 with Tables 9B.14/9B.15.'),
    '9B.6.4': ('backend/ffs/weight_function.py','KSSCCL3 via 9B.14 with Table 9B.18.'),
    '9B.6.7': ('backend/ffs/weight_function.py','KSSCCE3 via 9B.14 with Tables 9B.19/9B.20.'),
    '9C.3.3': ('backend/ffs/weight_function.py','RPSCL2 via 9C.3.2 with Pm/Pb from Eqs. 9C.1/9C.2.'),
    '9C.3.6': ('backend/ffs/weight_function.py','RPSCE3 via 9C.3.4.'), '9C.5.6': ('backend/ffs/weight_function.py','RCSCLL3 via 9C.5.4.1 (Eq. 9C.64).'),
    '9C.5.9': ('backend/ffs/weight_function.py','RCSCCL3 via 9C.5.8 (Ri/t >= 2, EDR-C72).'), '9C.5.12': ('backend/ffs/weight_function.py','RCSCLE3 via 9C.5.10.1 (Eq. 9C.85).'),
    '9C.5.15': ('backend/ffs/weight_function.py','RCSCCE3 via 9C.5.13.1.'), '9C.6.4': ('backend/ffs/weight_function.py','RSSCCL3 via 9C.5.4.1.'),
    '9C.6.7': ('backend/ffs/weight_function.py','RSSCCE3 via 9C.5.10.1.'),
    '9B.10': ('web/app.js','Guide table only (Arbitrary stress tab): cracks A/B mapped to the listed through-wall, weight-function and embedded solutions; the stress analysis is the user\'s (EDR-C78).'),
    '9C.10': ('web/app.js','Guide table only (see 9B.10).'),
    '9B.12.2': ('web/app.js','Guide table only (Fillet weld tab): the four tee-junction families mapped to the listed plate/cylinder/sphere solutions (EDR-C78).'),
    '9C.12.1.3': ('web/app.js','Guide table only (see 9B.12.2).'),
    '9B.13': ('web/app.js','Guide table only (Arbitrary stress tab): clad plates/cylinders/spheres mapped to the ...3 weight-function solutions per the clause (EDR-C78).'),
    '9C.13': ('web/app.js','Guide table only (see 9B.13).'),
    '9B.4.1': ('backend/ffs/hole.py','KPHTC1 (Eqs. 9B.97-9B.102) with the entered biaxiality ratio B, as a stateless tool and, since 0.99.8, in saved assessments through the hole block (EDR-H47).'),
    '9B.4.2': ('backend/ffs/hole.py','KPHTC2 (Eqs. 9B.103-9B.108) with the entered biaxiality ratio B; tool and saved assessments (0.99.8).'),
    '9B.4.3': ('backend/ffs/hole.py','KPHSC1 (Eqs. 9B.109-9B.120, membrane only); one crack via Eq. 9B.120 (the printed 9B.116/9B.119 pointers read as 9B.117/9B.120, EDR-C75); tool and saved assessments (0.99.8).'),
    '9B.4.4': ('backend/ffs/hole.py','KPHSC2 (Eqs. 9B.121-9B.156, membrane and bending with Mb = Mm(mu)·H); one crack via Eq. 9B.120; tool and saved assessments (0.99.8).'),
    '9C.4.1': ('backend/ffs/hole.py','RPHTC1 (Eq. 9C.27 with alpha by 9C.41).'),
    '9C.4.2': ('backend/ffs/hole.py','RPHTC2 (Eq. 9C.27 with alpha by 9C.42).'),
    '9C.4.3': ('backend/ffs/hole.py','RPHSC1 (Eqs. 9C.43-9C.45, membrane only, c < t).'),
    '9C.4.4': ('backend/ffs/hole.py','RPHSC2 (Eq. 9C.27 with alpha by 9C.46).'),
    '9B.12.1': ('backend/ffs/fillet.py; backend/ffs/fillet_engine.py','KFWSCE1 (Eqs. 9B.250-9B.260, Table 9B.22) at the deepest and surface points, as a tool and in saved assessments (engine 0.31.0).'),
    '9C.12.1': ('backend/ffs/fillet.py; backend/ffs/fillet_engine.py','RFWSCE1 via 9C.3.4.1 with the entered membrane and bending stress (EDR-C68).'),
    '9B.9.1': ('backend/ffs/ring.py; backend/ffs/ring_engine.py','KRCSCCL1 (Eq. 9B.226, Table 9B.21), internal ring under internal pressure, as a tool and in saved assessments (engine 0.30.0); the 9B.9.1.2(f) external ring under vacuum as a tool configuration (EDR-C77).'),
    '9B.9.2': ('backend/ffs/ring.py; backend/ffs/ring_engine.py','KRCSCCL2 (Eq. 9B.227, Table 9B.21).'),
    '9C.9.1': ('backend/ffs/ring.py; backend/ffs/ring_engine.py','RRCSCCL1 via 9C.5.8.1 with Eqs. 9C.114/9C.115 (EDR-C64).'),
    '9C.9.2': ('backend/ffs/ring.py; backend/ffs/ring_engine.py','RRCSCCL2 via 9C.5.8.1.'),
    '9B.11.1': ('backend/ffs/bar.py; backend/ffs/bar_engine.py','KBSCL (Eqs. 9B.228-9B.233), round bar 360-degree crack, as a tool and in saved assessments (engine 0.29.0).'),
    '9B.11.2': ('backend/ffs/bar.py; backend/ffs/bar_engine.py','KBSCS (Eqs. 9B.234-9B.239), straight-front crack.'),
    '9B.11.3': ('backend/ffs/bar.py; backend/ffs/bar_engine.py','KBSCC (Eqs. 9B.240-9B.245), semi-circular crack.'),
    '9B.11.4': ('backend/ffs/bar.py; backend/ffs/bar_engine.py','KBSC (Eqs. 9B.246-9B.249), UNF bolt at the thread root with Rth (EDR-C58).'),
    '9C.11.1': ('backend/ffs/bar.py; backend/ffs/bar_engine.py','RBSCL (Eqs. 9C.116-9C.120).'),
    '9C.11.2': ('backend/ffs/bar.py; backend/ffs/bar_engine.py','RBSCS (Eqs. 9C.121-9C.123).'),
    '9C.11.3': ('backend/ffs/bar.py; backend/ffs/bar_engine.py','RBSCC via 9C.11.2 (equivalent straight front).'),
    '9C.11.4': ('backend/ffs/bar.py; backend/ffs/bar_engine.py','RBSC via 9C.11.2 with Rth.'),
    '9B.8.1': ('backend/ffs/nozzle.py; backend/ffs/nozzle_engine.py','KNCC1 (Eqs. 9B.216-9B.222) at the bisector and the wall surfaces, with ktn and the shell-type exponent B, as a tool and in saved assessments (engine 0.28.0).'),
    '9B.8.2': ('backend/ffs/nozzle.py; backend/ffs/nozzle_engine.py','KNCC2 (Eqs. 9B.224/9B.225) at the bisector, cubic stress in x along the bisector, a/t and a/tn <= 0.5.'),
    '9B.8.3': ('backend/ffs/nozzle.py','Guide table only: cracks A-F mapped to the listed cylinder/plate solutions and to the workbench tabs that implement them; no stress analysis.'),
    '9C.8.1': ('backend/ffs/nozzle.py; backend/ffs/nozzle_engine.py','RNCC1 (Eqs. 9C.111-9C.113) with Pm = sigma_nom or an entered Pm (EDR-C55).'),
    '9C.8.2': ('backend/ffs/nozzle.py; backend/ffs/nozzle_engine.py','RNCC2 via 9C.8.1 with Pm from Eq. 9C.4 over t or entered (EDR-C55).'),
    '9C.8.3': ('backend/ffs/nozzle.py','Guide table only (see 9B.8.3).'),
    '9B.3.7': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KPECL (Eq. 9B.71, Table 9B.4) at points A and B with the reversed field for d1/t > 0.5, as a tool and in saved assessments (engine 0.27.0).'),
    '9B.3.8': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KPECE1 (Eqs. 9B.72-9B.89) at points A, B and C; the Eq. 9B.86 sign follows EDR-A19.'),
    '9B.3.9': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KPECE2 (Eqs. 9B.90-9B.96, Table 9B.5) at points A, B and C.'),
    '9C.3.7': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RPECL (Eqs. 9C.35-9C.37) with the nearer-surface ligament (EDR-C50).'),
    '9C.3.8': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RPECE1 (Eqs. 9C.35, 9C.38-9C.40).'),
    '9C.3.9': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RPECE2 via 9C.3.8.'),
    '9B.5.16': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KCECLL via 9B.3.7 with fw = 1 for Ri/t >= 5.'), '9B.5.17': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KCECCL via 9B.3.7.'),
    '9B.5.18': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KCECLE via 9B.3.9.'), '9B.5.19': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KCECCE via 9B.3.9.'),
    '9C.5.16': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RCECLL via 9C.3.7.1.'), '9C.5.17': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RCECCL via 9C.3.7.1.'),
    '9C.5.18': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RCECLE, Eq. 9C.35 with Eqs. 9C.107/9C.108.'), '9C.5.19': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RCECCE, Eq. 9C.35.'),
    '9B.6.8': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KSECCL via 9B.3.7.'), '9B.6.9': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','KSECCE via 9B.3.9.'),
    '9C.6.8': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RSECCL via 9C.3.7.1.'), '9C.6.9': ('backend/ffs/embedded.py; backend/ffs/embedded_engine.py','RSECCE via 9C.3.8.1.'),
    '9B.6.1': ('backend/ffs/sphere.py; backend/ffs/sphere_engine.py','KSTC (Eqs. 9B.203-9B.207) with Tables 9B.16/9B.17 at both surfaces, as a tool and in saved assessments (engine 0.25.0).'),
    '9B.6.2': ('backend/ffs/sphere.py','KSSCCL1 (Eqs. 9B.208/9B.209) with Table 9B.18.'),
    '9B.6.3': ('backend/ffs/sphere.py','KSSCCL2 (Eq. 9B.210) with Table 9B.18.'),
    '9B.6.5': ('backend/ffs/sphere.py','KSSCCE1 (Eqs. 9B.211-9B.214) with Tables 9B.19/9B.20 and G2-G4 from 9B.14.3; long-crack interpolation (e) not implemented.'),
    '9B.6.6': ('backend/ffs/sphere.py','KSSCCE2 (Eq. 9B.215).'),
    '9C.6.1': ('backend/ffs/sphere.py','RSTC via 9C.5.1.1 with Eqs. 9C.109/9C.110 and Mt from Eq. 9C.15.'),
    '9C.6.2': ('backend/ffs/sphere.py','RSSCCL1 via 9C.5.4.1 (Ms = 1/(1 - a/t), EDR-C37).'),
    '9C.6.3': ('backend/ffs/sphere.py','RSSCCL2 via 9C.5.4.1.'),
    '9C.6.5': ('backend/ffs/sphere.py','RSSCCE1 via 9C.5.10.1 with Ms from Eqs. 9C.18/9C.15 (EDR-C38).'),
    '9C.6.6': ('backend/ffs/sphere.py','RSSCCE2 via 9C.5.10.1.'),
    '9C.5.7': ('backend/ffs/circumferential.py; backend/ffs/circumferential_engine.py','RCSCCL1 (Eqs. 9C.67-9C.76) for 2 <= Ri/t; the 1 < Ri/t < 2 heavy-wall interpolation (9C.14) is refused.'),
    '9C.5.8': ('backend/ffs/circumferential.py; backend/ffs/circumferential_engine.py','RCSCCL2 (Eqs. 9C.77-9C.84) including the Ri/t = 1 (9C.5.13 with 2c = 2*pi*R) and 1 < Ri/t < 2 interpolation notes.'),
    '9C.5.13': ('backend/ffs/circumferential.py; backend/ffs/circumferential_engine.py','RCSCCE1 (Eqs. 9C.87-9C.100) for Ri/t >= 1 with U interpolation 1 < Ri/t < 2.'),
    '9C.5.14': ('backend/ffs/circumferential.py; backend/ffs/circumferential_engine.py','RCSCCE2 (Eqs. 9C.101-9C.106) with the resultant net-section moment.'),
    '9.4.2': ('backend/ffs/level1.py','Level 1 screening (STEPs 3-7) as a stateless tool: figure, 1/4-t or 1-t curve and A/B/C material curve selection, Table 9.2 reference temperature and the permissible length from Figures 9.12-9.18; STEPs 1-2 (load cases, CET, characterization) are user inputs; 9.4.2.3 (Level 2 as Level 1) and 9.4.2.4 actions are guidance.'),
    '9.4.2.1': ('backend/ffs/level1.py','The 9.2.2(e)(1) limits are checked or declared and reported; failures are shown with the screening result.'),
    '9.4.2.2': ('backend/ffs/level1.py','STEPs 3-7 implemented numerically; validated against PTB-14 Examples 9.1 and 9.2.'),
    '9.4.3': ('backend/ffs/fad.py','Selected Level 2 positive-driving-force chain; full eligibility, assessment criteria and engineering conclusion remain.'),
    '9.4.3.2': ('backend/ffs/fad.py','Selected positive-driving-force calculation steps only; complete assessment procedure and acceptance remain.'),
    '9.8': ('backend/reports.py','Immutable runs and reports exist; full clause/evidence and authenticated engineering workflow remain.'),
    '9.8.2': ('backend/reports.py','Records selected inputs, methods, results and provenance; complete assessment documentation remains.'),
    '9B.2.2': ('backend/ffs/engine.py','Selected polynomial stress input and classification; general coordinate and sign branches remain.'),
    '9B.2.2.3': ('backend/ffs/engine.py','Evaluates supplied fourth-order stress terms; fitting from raw stress analysis and full coordinate/sign treatment remain.'),
    '9B.2.2.5': ('backend/ffs/engine.py','Selected uniform and linear loading components only; general stress derivation and loading families remain.'),
    '9B.5.10': ('backend/ffs/engine.py','Inside Eq. 9B.187 and outside Eq. 9B.188 at base/edge (the outside families since 0.99.5, checked against the longitudinal calculator) and the legacy G0 mode; wider domains and full applicability remain.'),
    '9B.5.10.1': ('backend/ffs/engine.py','Full printed Eq. 9B.187 (inside) and Eq. 9B.188 (outside families, 0.99.5) at base/edge with A0/A1; other front positions remain.'),
    '9B.5.10.2': ('backend/ffs/coefficients.py','Selected source table and dimensional checks; long-flaw extension, wider domains and all notes remain.'),
    '9B.5.11': ('backend/ffs/engine.py','Polynomial branch on the inside surface and, since 0.99.5, the outside surface (x from the cracked surface, no crack-face pressure) plus the fixed outside report reproductions; general domains/front positions remain.'),
    '9B.5.11.1': ('backend/ffs/engine.py','Polynomial SIF at base/edge only; general domains, loading signs and front positions remain.'),
    '9B.5.11.2': ('backend/ffs/coefficients.py','Selected inherited table/domain checks on both surfaces (Table 9B.13 for the outside families); full notes remain.'),
    '9B.14': ('backend/ffs/engine.py','G2-G4 derived at the two endpoints only; general integration and crack-front procedures remain.'),
    '9B.14.2': ('backend/ffs/engine.py','Derives endpoint M/N coefficients from G0/G1; complete weight-function procedure remains.'),
    '9B.14.3': ('backend/ffs/engine.py','Evaluates polynomial loading using endpoint influence factors; full supported solution/domain coverage remains.'),
    '9C.5.10': ('backend/ffs/engine.py','Paired pressure 9C.85 with pRi/t and p/2, rectangular net-section Ms; heavy-wall/alternative branches and engineering eligibility remain.'),
    '9C.5.10.1': ('backend/ffs/engine.py','Positive pressure-bending 9C.85 paired with explicit 9B.187; complete eligibility and alternative collapse choices remain.'),
    '9C.5.10.2': ('backend/ffs/engine.py','Mapped pressure stresses, Mt and rectangular net-section Ms for the selected shell branch; heavy-wall 9C.14 and alternative corrections remain.'),
    '9C.5.11': ('backend/ffs/engine.py','Selected imported-polynomial reference stress; full branch/domain review remains.'),
    '9C.5.11.1': ('backend/ffs/engine.py','Reuses the selected 9C.5.10 positive-bending branch; remaining reference-stress branches remain.'),
    '9C.5.11.2': ('backend/ffs/engine.py','Selected inherited 9C.5.10 notes only; complete applicability remains.'),
    '9F.4.3': ('backend/ffs/master_curve.py','Master Curve toughness at a chosen cumulative probability with Option A or supplied T0 and an upper-shelf cap; Options B-D T0 derivation, Cr-Mo and degradation shifts remain.'),
    '9F.4.3.2': ('backend/ffs/master_curve.py','Options A-D implemented (exemption curve; one CVN result; known T28J/T20ft-lb; lowest of three toughness tests). Charpy curve fitting (9F.2.3), subsize correction (9F.2.2(c)) and ASTM E1921 analysis remain outside the app.'),
    '9F.4.3.3': ('backend/ffs/master_curve.py','Steps 1-4: T0, Pf, L (Eq. 9F.83) and KJc (Eqs. 9F.84/9F.85).'),
    '9F.4.4.2': ('backend/ffs/properties.py','Option B upper bound from 9F.4.2.1(e) used as the Master Curve cap; Option A (Wallin J1mm correlation) remains.'),
    '9F.5.2.2': ('backend/ffs/crack_growth.py','Paris equation with and without threshold (9F.134-9F.136); the temperature-adjusted form (9F.137-9F.139) remains.'),
    '9F.5.2.3': ('backend/ffs/crack_growth.py','Modified Paris equation for welded joints (9F.140/9F.141); the temperature-adjusted form (9F.142/9F.143) remains.'),
    '9F.5.2.4': ('backend/ffs/crack_growth.py','Walker equation (9F.144-9F.146) with a constant threshold option.'),
    '9F.5.3.5': ('backend/ffs/crack_growth.py','Table 9F.4/9F.4M Barsom upper-bound constants available as presets.'),
    '9F.5.3.6': ('backend/ffs/crack_growth.py','Table 9F.5/9F.5M welded-joint constants available as presets.'),
    '9B.5.1': ('backend/ffs/through_wall.py','Longitudinal through-wall crack: K at inside and outside surfaces by Eqs. 9B.157/9B.159 with Tables 9B.6/9B.7 (linear in t/Ri, project limit lambda <= 9); stateless calculator and engine crack_type = through_wall for inside templates (saved runs, reports, studies).'),
    '9B.5.1.1': ('backend/ffs/through_wall.py','Membrane/bending with crack-face pressure (9B.157) and internal pressure (9B.159); 9B.158 polynomial form not offered.'),
    '9B.5.1.2': ('backend/ffs/through_wall.py','Eqs. 9B.160/9B.161 with seven constants A0-A6 as printed (the note names A1-A6).'),
    '9C.5.1': ('backend/ffs/through_wall.py','Reference stress Eq. 9C.47 with Mt from Eq. 9C.8; pressure Pm = pRi/t, Pb = p/2 (9C.48/9C.49).'),
    '9C.5.1.1': ('backend/ffs/through_wall.py','Eq. 9C.47 evaluated with Mt (9C.8).'),
    '9C.5.1.2': ('backend/ffs/through_wall.py','Pm/Pb per 9C.48/9C.49 for pressure; supplied membrane/bending otherwise; Mt per 9C.2.3.2(a)(1).'),
    '9B.5.2': ('backend/ffs/through_wall.py','Circumferential through-wall crack: K at both surfaces by Eqs. 9B.162/9B.164 (pressure with end-cap and axial-force membrane, 9B.167) with Tables 9B.8/9B.9 and per-row lambda project limits; stateless calculator and, since 0.99.7, saved assessments through the circumferential through-wall shape (EDR-H46).'),
    '9B.5.2.1': ('backend/ffs/through_wall.py','Eqs. 9B.162 and 9B.164; 9B.163 polynomial form not offered.'),
    '9B.5.2.2': ('backend/ffs/through_wall.py','Eqs. 9B.165-9B.168 with seven constants A0-A6 as printed.'),
    '9B.5.3': ('backend/ffs/through_wall.py','KCTCC2: net-section bending sigma_gb*G5 (Eqs. 9B.169/9B.170, 9B.175) with pressure and axial force (9B.173); tool and saved assessments (0.99.7).'),
    '9B.5.3.1': ('backend/ffs/through_wall.py','Eqs. 9B.169/9B.170.'),
    '9B.5.3.2': ('backend/ffs/through_wall.py','Eqs. 9B.171-9B.175.'),
    '9C.5.2': ('backend/ffs/through_wall.py','RCTCC1: Eq. 9C.51 with Z (9C.52-9C.56); pressure uses Pm = U*Pm,eq (9C.57-9C.60) with U from 9C.99/9C.100 evaluated at a/t = 1 (project reading); tool and saved assessments (0.99.7).'),
    '9C.5.2.1': ('backend/ffs/through_wall.py','Eqs. 9C.51-9C.56.'),
    '9C.5.2.2': ('backend/ffs/through_wall.py','Pm/Pb from 9C.57-9C.60 for pressure; supplied membrane/bending otherwise.'),
    '9C.5.3': ('backend/ffs/through_wall.py','RCTCC2: Eq. 9C.61 moment term added to the 9C.5.2 reference stress, with beta (9C.62) and theta (9C.63).'),
    '9C.5.3.1': ('backend/ffs/through_wall.py','Eqs. 9C.61-9C.63; zero moment uses 9C.5.2 as 9C.5.3.2(b) requires.'),
    '9B.5.4': ('backend/ffs/infinite_crack.py','Infinite-length longitudinal surface crack under internal pressure: deepest-point K by Eqs. 9B.176/9B.177 with interpolated Table 9B.10; stateless calculator and engine (inside templates and, since 0.99.5, the outside families, crack_length=infinite); full applicability remains.'),
    '9B.5.4.1': ('backend/ffs/infinite_crack.py','Pressure K at inside and outside surfaces (9B.176/9B.177); residual stress (uniform or polynomial) uses the 9B.5.5 form.'),
    '9B.5.5': ('backend/ffs/infinite_crack.py','KCSCLL2: Eq. 9B.178 for a supplied fourth-order primary stress with crack-face pressure and a residual polynomial; the curve fit of a general distribution (9B.2.2.3) is a user step. Also selectable in the engine for the polynomial templates and families on either surface (no crack-face pressure outside).'),
    '9B.5.5.1': ('backend/ffs/infinite_crack.py','Eq. 9B.178 at the deepest point with Table 9B.10 G0-G4 (inside/outside columns).'),
    '9B.5.5.2': ('backend/ffs/infinite_crack.py','9B.5.4.2 domain applied; polynomial coefficients per 9B.2.2.3 are supplied, not fitted.'),
    '9C.5.5': ('backend/ffs/infinite_crack.py','RCSCLL2: 9C.5.4 reference stress with Pm/Pb from Eqs. 9C.4/9C.5 at every t/Ri (heavy-wall tables are pressure-only); applicability for t/Ri >= 1 is not established.'),
    '9C.5.5.1': ('backend/ffs/infinite_crack.py','Eq. 9C.64 used as the 9C.5.4 reference stress.'),
    '9C.5.5.2': ('backend/ffs/infinite_crack.py','9C.5.4.2 notes applied; tensile Pm only.'),
    '9B.5.4.2': ('backend/ffs/infinite_crack.py','Domain checks 0 < a/t <= 0.8 and Table 9B.10 t/Ri range without extrapolation; bilinear interpolation is a project choice.'),
    '9C.5.4': ('backend/ffs/infinite_crack.py','Infinite-length longitudinal crack reference stress: Eq. 9C.64 with pressure Pm/Pb for t/Ri < 1; heavy-wall Table 9C.1 for 1 <= t/Ri <= 3. General membrane/bending inputs remain.'),
    '9C.5.4.1': ('backend/ffs/infinite_crack.py','Eqs. 9C.64-9C.66 with Pm = pRi/t and Pb = +/-p/2 (9C.48-9C.50).'),
    '9C.5.4.2': ('backend/ffs/infinite_crack.py','Shell/heavy-wall split at t/Ri = 1 (as in the semi-elliptical mode); the discontinuity at the switch is recorded, not resolved.'),
    '9E.2.3': ('backend/ffs/coa.py','Through-wall meridional crack in a sphere: Eqs. 9E.22 and 9E.26 with the Table 9E.5/9E.6 polynomials, limited to lambda <= 8 (project limit; no range printed).'),
    '9E.2.3.1': ('backend/ffs/coa.py','Internal-pressure COA (Eq. 9E.22); limits 9E.23/9E.24 used as a table check.'),
    '9E.2.3.2': ('backend/ffs/coa.py','Membrane and through-wall bending COA (Eq. 9E.26).'),
    '9E.2.2': ('backend/ffs/coa.py','Through-wall circumferential cylinder crack: Eqs. 9E.10, 9E.14 and 9E.19 with Tables 9E.3/9E.4 (row groups identified as H0, H1, H5 by their limits); leak rate and LBB remain.'),
    '9E.2.2.1': ('backend/ffs/coa.py','Internal-pressure COA (Eq. 9E.10).'),
    '9E.2.2.2': ('backend/ffs/coa.py','Membrane and through-wall bending COA (Eq. 9E.14).'),
    '9E.2.2.3': ('backend/ffs/coa.py','Global bending moment COA (Eq. 9E.19); moment orientation and partial closure (9E.1.2.5) are not modelled.'),
    '9.5.2': ('backend/ffs/lbb.py','Leak-before-break numerical steps for longitudinal and circumferential cylinder cracks (stateless) and in the engine for inside surface-flaw assessments (STEP 1 = the assessment FAD): Eq. 9.21 flaw, STEP 2 critical length, STEP 3 leak area; leak rate, detectability and 9.5.2.2 limitations are not evaluated.'),
    '9.5.2.1': ('backend/ffs/lbb.py','Recategorize as through-wall and evaluate with the KCTCL/RCTCL FAD (9.4.3 numerical check only).'),
    '9.5.2.2': ('backend/ffs/lbb.py','Limitations (a)-(d) listed with each result as conditions not evaluated.'),
    '9.5.2.3': ('backend/ffs/lbb.py','STEPS 2-3 calculated for the entered load case; STEP 1 via the main assessment; STEP 4 only an optional comparison with a user-supplied detectable leak area.'),
    '9.5.2.4': ('backend/ffs/lbb.py','Eq. 9.21: 2c_LBB = 2c + 2t.'),
    '9.5.2.5': ('backend/ffs/lbb.py','Leak area from the Annex 9E.2.1 COA (smaller surface value) with the 9E.2.4 plasticity correction at the through-wall Lr.'),
    '9.5.2.7': ('backend/ffs/lbb.py','Critical length of the through-wall crack on the FAD (scan and bisection, lambda <= 9); acceptance against monitoring and detection is not evaluated.'),
    '9.5.1.1': ('backend/ffs/crack_growth.py','(e) numerical growth for a repeated block of representative service loading, with blocks from Annex 14C.3.1 rainflow counting (backend/ffs/rainflow.py); linear summation without retardation. (a)-(d), (f)-(h) are engineering guidance not evaluated by the software.'),
    '9.5.1.2': ('backend/ffs/remaining_life.py; backend/ffs/crack_growth.py','STEPS 1-7 as a saved-assessment workflow (engine 0.24.0): STEP 1 uses the Level 2 numerical FAD at the initial size, STEP 2/3/6(2)/7 inputs are recorded, STEPS 4-6 grow longitudinal and circumferential surface cracks for fatigue, corrosion fatigue, SCC and HAC with the FAD at every size and the life comparison with margin. The Level 3 assessment (9.4.4) and the STEP 6(2)-(5) conditions are not evaluated.'),
    '9F.5.1.2': ('backend/ffs/remaining_life.py','SCC growth with K = sustained primary + residual/secondary, between Kth and KIC (Eqs. 9F.171-9F.173).'),
    '9F.5.1.3': ('backend/ffs/remaining_life.py','HAC growth with Eq. 9F.174 between Kth and KIC-H.'),
    '9F.5.1.4': ('backend/ffs/remaining_life.py','Corrosion fatigue with environment constants and an optional superimposed stress-corrosion term per cycle (combination TCF + SCF, project model EDR-C33).'),
    '9F.5.5': ('backend/ffs/remaining_life.py','Eqs. 9F.171-9F.174 in the remaining-life workflow; data selection (9F.5.6) is the engineer\'s.'),
    '9E.2.1': ('backend/ffs/coa.py','Through-wall longitudinal cylinder crack: Eqs. 9E.1 and 9E.5 with Tables 9E.1/9E.2 at inside and outside surfaces; leak rate and LBB remain.'),
    '9E.2.1.1': ('backend/ffs/coa.py','Internal-pressure COA (Eq. 9E.1); c -> 0 limits 9E.2/9E.3 used as a table check.'),
    '9E.2.1.2': ('backend/ffs/coa.py','Membrane and through-wall bending COA (Eq. 9E.5); Annex 9B linearization of a general profile remains a user step.'),
    '9E.2.4': ('backend/ffs/coa.py','Plasticity factor Eq. 9E.32 applied with a user-supplied through-wall Lr (0-1.2); through-wall reference stress is not computed.'),
    '9D.2.6': ('backend/ffs/residual_9d.py','Profile reference side recorded (inside/outside) and re-expressed from the inside surface; branch-connection and tee references remain.'),
    '9B.12.2': ('backend/ffs/engine.py','General solution for tee-junction fillet welds: the user declares the junction, the fillet weld and the uncracked-junction basis of sigma(x); the listed plate, cylinder, circumferential and sphere solutions run in their fourth-order polynomial forms (weight-function forms through the 9B.14 tool only); stiffness condition is a user statement (EDR-C94).'),
    '9F.4.4': ('backend/ffs/properties.py','Upper-shelf toughness: Option A (Wallin J1mm correlation from the upper-shelf Charpy energy, Eqs. 9F.86-9F.90) as a toughness method; Option B (9F.91/9F.92) as the indexed-curve cap.'),
    '9F.4.4.2': ('backend/ffs/properties.py','Option A median and 5 % lower-bound correlations in SI and US units with Jcrit = 0.7 J1mm and Eq. 9F.36; subsize correction and degradation adjustments are the user\'s (EDR-C95).'),
    '9F.4.12': ('backend/ffs/properties.py','Table 9F.2/9F.2M Jc by condition and bound with the temperature bands and note-3 interpolation, converted by Eq. 9F.36 (EDR-C96); dJ/da columns and the JR-curve assessment are not used.'),
    '9D.3.3': ('backend/ffs/residual_9d.py','Eqs. 9D.1/9D.2 effective yield or actual yield for every Annex 9D profile (cylinder, sphere, tank, corner, repair and tee joint); Example 9.5 branch retained.'),
    '9D.4.1': ('backend/ffs/residual_9d.py','Uniform PWHT values 9D.3/9D.4 by stress direction for the butt-weld, corner-joint and tee-joint profiles; local or uncontrolled PWHT is not modelled.'),
    '9D.5.2': ('backend/ffs/residual_9d.py','Girth weld, stress parallel to the weld (longitudinal flaw): Eqs. 9D.14-9D.19 with attenuation 9D.20/9D.21; read as 9D.7.2 for spheres.'),
    '9D.5': ('backend/ffs/residual_9d.py','Girth-weld distributions perpendicular (9D.5.1, by heat input class) and parallel (9D.5.2) to the weld with their attenuations; heat input is a user class, not computed from Eqs. 9D.5/9D.6.'),
    '9D.5.1': ('backend/ffs/residual_9d.py','Stress perpendicular to a girth weld (circumferential flaw): Eqs. 9D.7/9D.8/9D.9 by heat input class, entered or computed from q = I*V/u (Eq. 9D.5, J/mm) or 0.06*I*V/u (Eq. 9D.6, kJ/in) against q/t = 50 and 120 J/mm2 (32.3 and 77.4 kJ/in2), austenitic medium -> low; attenuation 9D.10-9D.13 with 2 sqrt(rt) from the entered mean radius, including the thin-section reversal. Table 9D.1 averages are not looked up by process.'),
    '9D.6': ('backend/ffs/residual_9d.py','Seam distributions perpendicular (9D.6.1) and parallel (9D.6.2) to the weld with their attenuations.'),
    '9D.6.2': ('backend/ffs/residual_9d.py','Stress parallel to a longitudinal seam (circumferential flaw): uniform effective yield (Eq. 9D.25) with attenuation 9D.26/9D.27; read as 9D.8.2 for spheres and 9D.9 for tank courses.'),
    '9D.7': ('backend/ffs/residual_9d.py','Spheres and heads, circumferential weld: 9D.7.1 uses the 9D.5.1 equations (attenuation with rc as the entered mean radius), 9D.7.2 the 9D.5.2 equations; selected by shell = sphere. Position of the weld within the head (rc) is a user statement.'),
    '9D.7.1': ('backend/ffs/residual_9d.py','9D.5.1(b) distribution by heat input with the 9D.5.1(c) attenuation using rc (circumferential flaw in a sphere).'),
    '9D.7.2': ('backend/ffs/residual_9d.py','9D.5.2 distribution and attenuation (meridional flaw in a sphere).'),
    '9D.8': ('backend/ffs/residual_9d.py','Spheres and heads, meridional seam: 9D.8.1 uses the 9D.6.1 equations and 9D.8.2 the 9D.6.2 equations; selected by shell = sphere.'),
    '9D.8.1': ('backend/ffs/residual_9d.py','Eq. 9D.22 with attenuation 9D.23/9D.24 (meridional flaw in a sphere).'),
    '9D.8.2': ('backend/ffs/residual_9d.py','Eq. 9D.25 with attenuation 9D.26/9D.27 (circumferential flaw in a sphere).'),
    '9D.9': ('backend/ffs/residual_9d.py','Storage tanks: the 9D.6 seam distributions for vertical and horizontal course welds (shell = storage tank); the tank must be modelled as a cylinder or plate crack.'),
    '9D.11': ('backend/ffs/residual_9d.py','Tee joints: main plate (9D.11.1) and stay plate (9D.11.2) distributions with the 9D.58/9D.59 attenuation; applied to fillet-weld toe cracks (through equivalent membrane and bending, EDR-C87), ring-stiffener toe cracks (G0-G4, EDR-C88), plate and plate-embedded cracks.'),
    '9D.11.1': ('backend/ffs/residual_9d.py','Main plate: Eqs. 9D.49/9D.50 with sigma_i, sigma_m, sigma_o by thickness band (9D.51-9D.57, t* by 9D.19); the two-piece line is represented by a fourth-order fit over the whole thickness (preserving membrane and bending) or over the crack face, with the recorded deviation.'),
    '9D.11.1.1': ('backend/ffs/residual_9d.py','Perpendicular to the weld: Eqs. 9D.49-9D.57, attenuation 9D.58/9D.59 by distance from the plate face.'),
    '9D.11.1.2': ('backend/ffs/residual_9d.py','Parallel to the weld: the 9D.11.1.1 distribution and attenuation, as the clause states.'),
    '9D.11.2': ('backend/ffs/residual_9d.py','Stay plate: Eq. 9D.60 with beta by thickness (9D.61-9D.63); attenuation per 9D.11.1.1(b).'),
    '9D.11.2.1': ('backend/ffs/residual_9d.py','Perpendicular to the weld: Eqs. 9D.60-9D.63.'),
    '9D.11.2.2': ('backend/ffs/residual_9d.py','Parallel to the weld: the 9D.11.2.1 distribution, as the clause states.'),
    '9D.12': ('backend/ffs/residual_9d.py','Repair welds for a longitudinal inside-surface cylinder flaw: Eqs. 9D.64/9D.65 when the repair dominates, or the original seam/girth profile modified by yield over the repair depth (shallow repair or flaw opposite, project reading max(original, yield)); attenuation by the original joint; other components remain.'),
    '9D.12.1': ('backend/ffs/residual_9d.py','Through-thickness profile from the last repair pass (Eqs. 9D.64/9D.65), fourth-order fit over the crack face or uniform upper bound (project choices); flaws opposite the repair use the original distribution modified by yield; attenuation per the original seam/girth guidance.'),
    '9D.12.2': ('backend/ffs/residual_9d.py','Same distribution as 9D.12.1(a) for stress parallel to the repair; selected by the user statement of flaw orientation relative to the repair.'),
    '9D.6.1': ('backend/ffs/residual_9d.py','Longitudinal seam, stress perpendicular to the weld: Eq. 9D.22 with attenuation 9D.23/9D.24; Example 9.5 uniform-maximum branch retained; read as 9D.8.1 for spheres and 9D.9 for tank courses.'),
    '9.4.4.1': ('backend/ffs/material_fad.py; backend/ffs/tearing.py','Methods A and B (material-specific FAD, Eqs. 9.19/9.20) and Method D (ductile tearing with a J-R curve, Figure 9.20 outcomes) are recorded per calculation; Method C (Annex 9G FE FAD) and Method E (other procedures) are out of scope (EDR-C101).'),
    '9D.10': ('backend/ffs/residual_9d.py','Corner joints at nozzles: Eq. 9D.28 (perpendicular) / 9D.36 (parallel) with the set-in, set-on and reinforcing-pad attenuations (EDR-C79).'),
    '9D.10.1': ('backend/ffs/residual_9d.py','Set-in nozzle: Eq. 9D.28; shell attenuation 9D.29-9D.33 (Ls from rs/ts), nozzle neck 9D.34/9D.35.'),
    '9D.10.1.1': ('backend/ffs/residual_9d.py','Eq. 9D.28 with attenuation 9D.29-9D.33 (shell) / 9D.34-9D.35 (nozzle neck).'),
    '9D.10.1.2': ('backend/ffs/residual_9d.py','Eq. 9D.36 (uniform at the effective yield) with attenuation 9D.37-9D.40.'),
    '9D.10.2': ('backend/ffs/residual_9d.py','Set-on nozzle: same through-wall distributions; nozzle-neck attenuation 9D.41/9D.42.'),
    '9D.10.2.1': ('backend/ffs/residual_9d.py','Eq. 9D.28; shell attenuation per 9D.10.1.1(b), nozzle neck 9D.41/9D.42.'),
    '9D.10.2.2': ('backend/ffs/residual_9d.py','Eq. 9D.36 with the 9D.10.1.2(b) attenuation.'),
    '9D.10.3': ('backend/ffs/residual_9d.py','Reinforcing-pad shell fillet weld: Eqs. 9D.28/9D.36 with attenuation 9D.43/9D.44; the sum-of-contributions note is recorded, the 9D.11 thick-shell alternative is not applied.'),
    '9D.10.3.1': ('backend/ffs/residual_9d.py','Eq. 9D.28 with attenuation 9D.43/9D.44 (1.0w to 2.0w).'),
    '9D.10.3.2': ('backend/ffs/residual_9d.py','Eq. 9D.36 with the 9D.10.1.2(b) attenuation.'),
    '9D.10.4': ('backend/ffs/residual_9d.py','Piping branch connections: Eqs. 9D.45-9D.48 (ferritic quartics from the outside surface, austenitic uniform) with the corner-joint attenuations.'),
    '9D.10.4.1': ('backend/ffs/residual_9d.py','Eqs. 9D.45/9D.46, re-expressed from the inside surface.'),
    '9D.10.4.2': ('backend/ffs/residual_9d.py','Eqs. 9D.47/9D.48.'),
    '9F.4.2': ('backend/ffs/properties.py','Supplied Tref, KIC/KIR curves and default cap; Tref derivation, eligibility and higher-cap qualification remain.'),
    '9F.4.2.1': ('backend/ffs/properties.py','Supplied Tref and default toughness cap only; reference-temperature derivation and qualifying material evidence remain.'),
    '9F.4.2.2': ('backend/ffs/properties.py','Selected KIC/KIR lower-bound curves; full curve/material applicability remains.'),
    '9F.4.5': ('backend/ffs/t0_shifts.py','Dynamic and crack-arrest toughness as Master Curve T0 shifts (0.89.0); the Master Curve itself is the only route for them.'),
    '9F.4.5.2': ('backend/ffs/t0_shifts.py','Eqs. 9F.93-9F.97: Zener-Hollomon parameter, loading-rate shift from the user\'s K-rate, T0D (EDR-D12).'),
    '9F.4.5.3': ('backend/ffs/t0_shifts.py','Eqs. 9F.98-9F.102 with and without the nickel effect, T0A (EDR-D12).'),
    '9F.4.6.2': ('backend/ffs/t0_shifts.py','Hydrogen above 1 ppm: 2.25Cr-1Mo shift 9F.103/9F.104 or a data-based alternative, 2.25Cr-1Mo-V none, other ferritic steels the arrest toughness; subcritical hydrogen-assisted growth is not assessed.'),
    '9F.4.7': ('backend/ffs/t0_shifts.py','Temper-embrittled Cr-Mo T0 from FATT; the higher of the embrittled and unembrittled T0 governs (9F.4.7.1).'),
    '9F.4.7.2': ('backend/ffs/t0_shifts.py','1.25Cr-0.5Mo: X-bar from tramp elements or the conservative 35, Eqs. 9F.107-9F.111.'),
    '9F.4.7.3': ('backend/ffs/t0_shifts.py','2.25Cr-1Mo base metal (J, vintage defaults, 9F.112-9F.116) and weld metal (X-bar, 9F.117-9F.121); severe carbide embrittlement is the user\'s statement.'),
    '9D.4.2': ('backend/ffs/properties.py','User-quantified pressure-test factor on the as-welded Annex 9D distribution, not combined with PWHT and only for a flaw formed after the test (EDR-E05).'),
    '9C.2.5.2': ('backend/ffs/fad.py','Figure 9.19 note 3: the Lr cut-off extended for a redundant structure to the global-collapse value with the recorded analysis and constraint statement (EDR-C100).'),
    '9.4.4': ('backend/ffs/tearing.py','Level 3 record: method A, B or D, uncertainty treatment and documentation; C and E out of scope.'),
    '9.4.4.2': ('backend/ffs/tearing.py','The uncertainty treatment (sensitivity analysis, partial safety factors or probabilistic) is recorded with its reference and an optional saved study of the workspace; the product does not perform the probabilistic analysis (EDR-F05).'),
    '9.4.4.3': ('backend/ffs/tearing.py','The documentation reference is recorded; the Engineer remains responsible for the limitations of the selected method.'),
    '9F.2.2': ('backend/ffs/toughness_9f.py','Sub-size Charpy correction 9F.1-9F.4 as printed (plates); the printed shift sign conflicts with 9F.2.2(a)(2) and the owner workbook (EDR-D13); 9F.5-9F.10 pipeline procedure remains.'),
    '9F.2.4': ('backend/ffs/toughness_9f.py','Charpy transition consistent with the ASME VIII exemption curves (9F.22-9F.28) and T_ref by 9F.29 for the indexed curves, or from Part 9 Table 9.2 (9F.30-9F.33, interpolated in SMYS; 0.99.73, EDR-H98); the Table 9.2 values are tabulated in Level 1.'),
    '9F.2.4.2': ('backend/ffs/toughness_9f.py','C_V-US 9F.22/9F.23, C_V-LS 9F.24/9F.25 with K_Id-LS 9F.26, D 9F.27, C 9F.28.'),
    '9F.2.4.3': ('backend/ffs/toughness_9f.py','T_ref by 9F.29 with C_V defaulting to 20 J / 15 ft-lb (carbon) or 27 J / 20 ft-lb (low alloy).'),
    '9F.3.5': ('backend/ffs/toughness_9f.py','K_Id and K_IC consistent with the ASME VIII Div 1/2 exemption curves, Eqs. 9F.40-9F.43, as a toughness method.'),
    '9B.7': ('backend/ffs/solution_guide.py','The solution guide states the 9B.7 method (cylinder solutions with the bend stress); no elbow-specific solution exists in the source.'),
}

def clause_heading(area, line, next_line=''):
    """Recognize source headings, excluding line-wrapped prose references.

    This copy's headings start with an uppercase title and do not terminate the
    clause identifier with a sentence period. A reference such as "9.10. The"
    is prose even though the following sentence starts with a capital letter.
    """
    if re.fullmatch(area+r'(?:\.\d+)+',line):
        line += ' '+next_line.strip()
    return re.match(r'('+area+r'(?:\.\d+)+)\s+([A-Z].*)',line)

CURVED_FRONT = re.compile(r'semi-elliptical|elliptical|quarter-circular|semi-circular', re.I)   # crack shapes with a curved front


def main():
    assert hashlib.sha256(PDF.read_bytes()).hexdigest()==SOURCE_HASH
    raw=TEXT.read_text();parts=re.split(r'=== PDF PAGE (\d+) ===\n',raw)
    pages={int(parts[i]):parts[i+1] for i in range(1,len(parts),2)}
    assert len(pages)==1478
    items={}; toc={}; dependencies={}; contexts={}
    def add(kind, area, identifier, page, title, parent=None, found='body'):
        key=kind+':'+identifier
        row=items.setdefault(key,{'id':key,'kind':kind,'area':area,'source_id':identifier,
                                 'title':title.strip(),'pdf_pages':[],'parent_clause':parent,'located_by':found})
        if page not in row['pdf_pages']:row['pdf_pages'].append(page)
        return row
    for area,(start,end) in AREAS.items():
        clause=None
        for page in range(start,end+1):
            lines=pages[page].splitlines()
            for line_no,line in enumerate(lines):
                line=line.strip()
                # Contents provides a second, independent heading inventory.
                tm=re.match(r'('+area+r'(?:\.\d+)+)\s+(.+?)\s*\.{3,}\s*'+area+r'-(\d+)\s*$',line)
                if tm:
                    toc[tm[1]]={'title':tm[2].strip(),'pdf_page':start+int(tm[3])-1,'area':area}
                    continue
                if re.search(r'\.{4}',line):continue
                hm=clause_heading(area,line,lines[line_no+1] if line_no+1<len(lines) else '')
                if hm:
                    clause=hm[1];title=hm[2]
                    # Preserve multi-line solution names up to their method code.
                    if ' – ' in title or title.endswith(','):
                        for extra in lines[line_no+1:line_no+3]:
                            if re.match(r'9[A-Z]?\.\d',extra) or not extra.strip():break
                            if re.search(r'\([KR][A-Z]{3,}\d*\)',extra):title+=' '+extra.strip();break
                    row=add('clause',area,clause,page,title)
                    contexts.setdefault(clause,[])
                if clause:contexts[clause].append(line)
                for eq in re.findall(r'\(('+area+r'\.\d+[A-Za-z]*)\)',line):
                    # Distinguish all source occurrences from the defining formula location.
                    # A sole parenthetical label is the usual equation definition.
                    row=add('equation',area,eq,page,'Equation '+eq,clause)
                    if re.fullmatch(r'\('+re.escape(eq)+r'\)',line):
                        row['definition_pdf_page']=page;row['parent_clause']=clause
                for kind in ['Table','Figure']:
                    cm=re.match(kind+r'\s+('+area+r'\.\d+[A-Za-z]*)\s*(?:[–—-]\s*)?(.*)',line)
                    if cm:add(kind.lower(),area,cm[1],page,cm[2] or kind+' '+cm[1],clause)
                for code in re.findall(r'\(([KR][A-Z]{3,}\d*)\)',line):
                    if area in ('9B','9C') and code[0]==('K' if area=='9B' else 'R'):
                        row=add('solution',area,code,page,items.get('clause:'+str(clause),{}).get('title',code),clause)
                for ref in re.findall(r'\b(?:Annex\s+\d+[A-Z]|Part\s+\d+|(?:paragraph|Paragraph)\s+\d+[A-Z]?(?:\.\d+)+)\b',line):
                    number=re.search(r'\d+[A-Z]?',ref)[0]
                    if number in AREAS:continue
                    entry=dependencies.setdefault(ref,{'reference':ref,'occurrences':[],'status':'dependency_review_required'})
                    location={'pdf_page':page,'clause':clause,'area':area}
                    if location not in entry['occurrences']:entry['occurrences'].append(location)
                for ref in re.findall(r'\bASTM\s+[A-Z]\s?\d+[A-Za-z]?(?:/\s?[A-Z]?\d+[A-Za-z]?)?',line):
                    entry=dependencies.setdefault(ref,{'reference':ref,'occurrences':[],'status':'dependency_review_required'})
                    location={'pdf_page':page,'clause':clause,'area':area}
                    if location not in entry['occurrences']:entry['occurrences'].append(location)
    missing_toc=[]
    for identifier,entry in toc.items():
        if 'clause:'+identifier not in items:
            missing_toc.append(identifier)
            add('clause',entry['area'],identifier,entry['pdf_page'],entry['title'],found='contents_page_map')
    # PDFKit separates these headings from their labels; validate their known page text.
    for identifier,area,page,title in [('9E.1','9E',859,'Introduction'),('9.10','9',483,'References')]:
        if 'clause:'+identifier not in items:add('clause',area,identifier,page,title,found='manual_heading_reconciliation')
    # Reconcile standards whose names span lines or occur without a numeric
    # paragraph identifier. A citation is not automatically a mandatory dependency.
    for reference,locations in {
        'ASME BPVC VIII-2': [(456,'9.1.2','9'),(773,'9C.1.2','9C')],
        'ASME BPVC VIII-1 and VIII-2 toughness rules': [(876,'9F.2.4','9F'),(880,'9F.3.5','9F')],
        'ASME BPVC VIII-3': [(477,'9.5','9'),(903,'9F.5.2.9','9F'),(904,'9F.5.3.2','9F'),(906,'9F.5.4.2','9F')],
        'ASME BPVC XI': [(881,'9F.4.2','9F'),(904,'9F.5.3.3','9F')],
        'BS 7910': [(474,'9.4.4','9'),(826,'9D.7','9D'),(905,'9F.5.3.7','9F'),(905,'9F.5.3.8','9F')],
        'R6 procedure': [(521,'9A.1','9A'),(825,'9D.6','9D')],
        'API RP 1176': [(906,'9F.5.4.1','9F')],
    }.items():
        dependencies[reference]={'reference':reference,'status':'dependency_review_required',
            'occurrences':[{'pdf_page':p,'clause':c,'area':a} for p,c,a in locations],
            'interpretation':'Identify invoked requirements and editions; cited alternatives and technical basis are not automatically mandatory.'}
    # The body calls this solution KNCC, but Table 9B.1 and the adjacent notes
    # call it KNCC2. Preserve both identifiers and record the naming discrepancy.
    assert 'KNCC2' in pages[580] and 'KNCC2' in pages[559]
    add('solution','9B','KNCC2',580,items['clause:9B.8.2']['title'],'9B.8.2',found='solution_table_reconciliation')
    for row in items.values():
        identifier=row['source_id'];area=row['area'];kind=row['kind'];parent=row['parent_clause']
        row['pdf_pages'].sort()
        anchor=identifier if kind=='clause' else parent or area+'.1'
        row['work_package']=package(area,anchor)
        row['implementation_status']='not_implemented'
        row['qualification_status']='not_qualified'
        row['remaining']='Implement the complete source procedure/domain and record independent numerical, boundary, units and end-to-end validation.'
        row['implementation_files']=[]
        row['validation_required']=['source/domain interpretation','independent numerical benchmark','boundary and invalid-input checks','US/SI equivalence','saved results and report trace','engineering qualification']
        # A formula heading that cites "References [n]" is still a procedure.
        reference_only=(kind=='clause' and (identifier.startswith('9A.') or row['title'].lower() in
                        {'nomenclature','references','technical basis','simulation references'}))
        if reference_only:
            row['implementation_status']='reference_only';row['remaining']='Link technical basis, symbols and references to the procedures that use them; validate their use.'
            row['validation_required']=['source interpretation and procedure evidence linkage']
        else:
            # Each clause needs its own executable mapping. Never inherit a
            # parent's status into eligibility, remediation or other siblings.
            if kind=='clause' and identifier in PARTIAL:
                file,note=PARTIAL[identifier]
                row.update(implementation_status='partial',implementation_files=[file],remaining=note)
        if kind=='solution':
            row['method_code']=identifier
            row['geometry_family']=FAMILIES.get(int(anchor.split('.')[1]),'GENERAL').lower().replace('-',' ')
            row['domain_rules']='See source clause and its notes; dimensional/loading applicability must be translated and validated before general use.'
            row['assessment_levels']='Selected through Part 9 eligibility; presence in the solution catalogue does not establish assessment-level applicability.'
            row['paired_solution']=('R'+identifier[1:]) if area=='9B' and identifier!='KNCC' else ('K'+identifier[1:]) if area=='9C' else None
            if identifier in ['KCSCLE1','KCSCLE2','RCSCLE1','RCSCLE2']:
                # 0.99.41 (EDR-H82): back to partial while plan package P3 was open; 0.99.60 (EDR-H97): P3 delivered, implemented pending review.
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/engine.py','backend/ffs/crack_front.py','backend/ffs/weight_function.py','backend/ffs/fad_points.py','backend/ffs/pressure.py','backend/ffs/longitudinal.py'],remaining='Implemented: inside and outside surfaces (Tables 9B.12/9B.13), pressure by the full Eqs. 9B.187/9B.188 or the G0 Example 9.5 form, polynomial loading, heavy-wall 9C.124, the STEPs 8/9 rule, and the whole crack front. Crack front (whole front; 0.99.36, EDR-H75; search repaired 0.99.41, EDR-H82): endpoints by 9B.14.3, interior by the 9B.14.4 kernel as adopted by owner decision (EDR-H74), a 1-degree scan with both endpoint neighbourhoods to 1e-4 degrees and every local maximum refined, for automatic Table 9B.12/9B.13 and manual A0/A1 coefficients; every consumer (load cases, studies, reruns, comparisons, limiting flaw, tearing, Annex 9I, reports, the FAD chart) takes the governing point over the whole front (docs/CRACK_FRONT_ROUTE_MATRIX.md). 0.99.60 (EDR-H97, plan P3 delivered): the saved assessment takes the printed a/c domain, 0 < a/c <= 2.0, with Q by Eq. 9B.16 above 1 and the 9B.5.10.2(e) long-crack blend of the table rows with Table 9B.10 below 0.03125, paired with Eq. 9C.85 or, in a heavy wall, Table 9C.2 (tabulated to 2.0; a heavy-wall long crack is refused for want of a node), on both surfaces, with growth to a/c = 2.0; validated against the longitudinal calculator at a/c = 1 and the two blend/table boundaries from both sides; the published-example reproductions stay endpoint-only by design. Independent review and engineering qualification remain.')
            elif identifier in ['KCTCC1','RCTCC1','KCTCC2','RCTCC2']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/through_wall.py','backend/ffs/engine.py'],remaining='KCTCL/RCTCL: Tables 9B.6/9B.7 with pressure or membrane/bending, both surfaces; growth refused for through-wall (R-22); LBB critical length. Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KCTCL','RCTCL']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/through_wall.py','backend/ffs/engine.py'],remaining='KCTCC1/KCTCC2 with RCTCC1/RCTCC2: pressure with axial force and moment (Eqs. 9B.162–9B.175, 9C.51–9C.61), both surfaces; circumferential LBB (0.99.20). Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KCSCCL1','RCSCCL1','KCSCCL2','RCSCCL2','KCSCCE1','RCSCCE1','KCSCCE2','RCSCCE2']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/circumferential.py','backend/ffs/engine.py'],remaining='KCSCCL1/2, KCSCCE1/2 with paired reference stresses (Tables 9B.11/9B.14/9B.15), deepest point and both tips; validated against PTB-14 Examples 9.6/9.7. Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KSTC','RSTC','KSSCCL1','RSSCCL1','KSSCCL2','RSSCCL2','KSSCCE1','RSSCCE1','KSSCCE2','RSSCCE2']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/sphere.py','backend/ffs/engine.py'],remaining='KSTC, KSSCCL1/2, KSSCCE1/2 (Tables 9B.16–9B.20) with sphere Mt/Ms and Eqs. 9C.109/9C.110; pressure forms checked against the thick-sphere Lamé stress. Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KPTC','RPTC','KPSCL1','RPSCL1','KPSCE1','RPSCE1','KPSCE2','RPSCE2']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/plate.py','backend/ffs/engine.py'],remaining='KPTC, KPSCL1, KPSCE1, KPSCE2 with the Table 9B.3 / Eq. 9B.41 width options (0.99.6); checked against the Griffith limit and Table 9B.12 at t/Ri = 0. Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KPECL','RPECL','KPECE1','RPECE1','KPECE2','RPECE2','KCECLL','RCECLL','KCECCL','RCECCL','KCECLE','RCECLE','KCECCE','RCECCE','KSECCL','RSECCL','KSECCE','RSECCE']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/embedded.py','backend/ffs/engine.py'],remaining='KPEC*, KCEC*, KSEC* (Tables 9B.4/9B.5, the KPECE1 closed form with the Eq. 9B.86 sign reading of EDR-A19), points A, B and C; 9.3.6.6 recategorization check (0.99.17). Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KPSCL2','RPSCL2','KPSCE3','RPSCE3','KCSCLL3','RCSCLL3','KCSCCL3','RCSCCL3','KCSCLE3','RCSCLE3','KCSCCE3','RCSCCE3','KSSCCL3','RSSCCL3','KSSCCE3','RSSCCE3']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/weight_function.py','backend/ffs/engine.py'],remaining='9B.14 weight-function families (KPSCL2, KPSCE3, KCSCLL3, KCSCLE3, KCSCCL3, KCSCCE3, KSSCCL3, KSSCCE3) at the deepest and surface points; uniform and linear identities exact; general crack-front positions are 9B.14.4 (partial, EDR-C123). Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KPHTC1','RPHTC1','KPHTC2','RPHTC2','KPHSC1','RPHSC1','KPHSC2','RPHSC2']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/hole.py','backend/ffs/engine.py'],remaining='KPHTC1/2, KPHSC1/2 with the biaxiality ratio, hole g factors and Eq. 9B.117 fw (EDR-C75); through-wall growth refused (R-22). Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KFWSCE1','RFWSCE1']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/fillet.py','backend/ffs/engine.py'],remaining='KFWSCE1/RFWSCE1 (Eqs. 9B.251–9B.260, Table 9B.22, Mk ≥ 1); reduces exactly to KPSCE1 at Mk = 1. Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KRCSCCL1','RRCSCCL1','KRCSCCL2','RRCSCCL2']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/ring.py','backend/ffs/engine.py'],remaining='KRCSCCL1/2 with RRCSCCL1/2 (Table 9B.21, trilinear; external ring under vacuum per 9B.9.1.2(f), EDR-C77). Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KBSCL','RBSCL','KBSCS','RBSCS','KBSCC','RBSCC','KBSC','RBSC']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/bar.py','backend/ffs/engine.py'],remaining='KBSCL, KBSCS, KBSCC, KBSC with paired reference stresses; bolt thread-root radius per EDR-C58. Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KNCC1','RNCC1','KNCC2','RNCC2']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/nozzle.py','backend/ffs/engine.py'],remaining='KNCC1/KNCC2 with RNCC1/RNCC2 (ktn at the bisector and wall surfaces, Pm basis EDR-C55, dn per EDR-C53). Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier in ['KCSCLL1','RCSCLL1','KCSCLL2','RCSCLL2']:
                row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/infinite_crack.py','backend/ffs/engine.py'],remaining='KCSCLL1/KCSCLL2 with RCSCLL1/RCSCLL2 (Table 9B.10, Eqs. 9B.176–9B.178), inside and outside surfaces. Engine route with a guided starter sample (coverage integration 0.99.3–0.99.10, matrix 50/50) and the STEPs 8/9 negative-K rule (0.99.23); independent validation against published or numerical benchmarks and engineering qualification remain.')
            elif identifier=='KNCC':
                row.update(implementation_status='reference_only',remaining='Source family reference; resolve against individually named nozzle solutions.')
        if kind=='table' and identifier in ('9F.4','9F.4M','9F.5','9F.5M'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/crack_growth.py'],
                       remaining='Constants transcribed as growth presets (checked against the rendered page and by unit conversion); independent review remains.')
        if kind=='table' and identifier in ('9B.8','9B.9'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/through_wall.py'],
                       remaining='Transcribed from the text layer (278 of 294 values OCR-matched, 16 render-checked); linear interpolation in t/Ri and per-row lambda limits are project choices; a probable duplicated row (Table 9B.9 outside G0 at t/Ri = 1/100 equals Table 9B.7 outside Gp) needs source verification.')
        if kind=='table' and identifier in ('9B.6','9B.7'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/through_wall.py'],
                       remaining='Transcribed from the text layer (280 of 294 values OCR-matched, 14 render-checked); linear interpolation in t/Ri and lambda <= 9 are project choices; Rm/t versus Ri/t basis (TWI 2007 finding for the 2000 edition) needs engineering verification.')
        if kind=='table' and identifier in ('9B.10','9C.1'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/infinite_crack.py'],
                       remaining=('Transcribed from PDF word positions (700 values, all OCR-corroborated); one probable typo flagged and used as printed; bilinear interpolation is a project choice. Independent review remains.' if identifier=='9B.10' else
                                  'Transcribed (20 rows, checked against the render); the printed "a/c" column is read as a/t for the infinite-length crack. Independent review and source clarification remain.'))
        if kind=='table' and identifier in ('9E.5','9E.6'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/coa.py'],
                       remaining='Transcribed (text layer; OCR cross-check of 324 coefficients, six OCR misses confirmed on the render); polynomial lambda range is a project limit. Independent review remains.')
        if kind=='table' and identifier in ('9E.3','9E.4'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/coa.py'],
                       remaining='Transcribed (text layer; OCR cross-check of 252 coefficients, one OCR sign drop resolved against the render); row groups identified as H0, H1, H5 by their c->0 limits. Independent review and source correction of the labels remain.')
        if kind=='table' and identifier in ('9E.1','9E.2'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/coa.py'],
                       remaining='Transcribed (text layer, OCR cross-check of all 336 coefficients) with c->0 limit check; Ri/t interpolation is a project choice. Independent review and publication/corrections remain.')
        if kind=='table' and identifier=='9C.2':
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/heavy_wall.py'],
                       remaining='Transcribed (text layer, OCR cross-check of all 280 F_ref values) and trilinearly interpolated; the internal column is used with full Eq. 9B.187. Independent review, interpolation approval, outside-crack use and publication/corrections remain.')
            row['work_package']='9C-HEAVY-WALL'
        if kind=='table' and identifier in ('9B.11','9B.14','9B.15'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/circumferential.py'],
                       remaining=('Transcribed from PDF word positions with an independent column read (700 values); a/t = 0 equals the flat-plate edge-crack values; bilinear interpolation is a project choice. Independent review remains.' if identifier=='9B.11' else
                                  'Transcribed from PDF word positions with an independent column read; t/Ri = 0 G0/G1 equal Table 9B.12/9B.13; nodes printed ">360°" carry no values; printed label discrepancies resolved by the table sequence (register EDR-A17). Independent review remains.'))
            row['work_package']='9BC-CYLINDERS'
        if kind=='table' and identifier in ('9F.2','9F.2M'):
            row.update(implementation_status='partial',implementation_files=['backend/ffs/properties.py'],
                       remaining='Jc columns transcribed from the rendered page (ten values each) for the 9F.4.12 toughness estimate; dJ/da columns not used. Independent transcription check remains.')
        if kind=='table' and identifier in ('9D.1','9D.1M'):
            row.update(implementation_status='partial',implementation_files=['backend/ffs/residual_9d.py'],
                       remaining='Heat input by welding process (SMAW/SAW/GTAW/GMAW, ferritic or stainless, average or upper bound) for the 9D.5.1 class when the procedure is unknown; the electrode/travel-speed notes are not modelled. Independent transcription check remains.')
        if kind=='table' and identifier=='9B.22':
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/fillet.py'],
                       remaining='Transcribed from PDF word positions with an independent column read (EDR-B18). Independent review remains.')
        if kind=='table' and identifier=='9B.21':
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/ring.py'],
                       remaining='Transcribed from PDF word positions with independent column reads (EDR-B17); trilinear interpolation is a project choice. Independent review remains.')
        if kind=='table' and identifier in ('9B.4','9B.5'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/embedded.py'],
                       remaining='Transcribed from PDF word positions with independent column reads (EDR-B16); interpolation is a project choice. Independent review remains.')
        if kind=='table' and identifier=='9B.2':
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/plate.py'],
                       remaining='Transcribed by hand and checked against the text layer (EDR-B15); the Eq. 9B.13 equation form is used and reproduces the tabulated values within 0.44 %. Independent review remains.')
        if kind=='table' and identifier in ('9B.16','9B.17','9B.18','9B.19','9B.20'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/sphere.py'],
                       remaining='Transcribed from PDF word positions with independent column reads (register EDR-B14); '+(
                           'evaluated per t/Ri row with per-row lambda project limits (EDR-C36), linear in t/Ri.' if identifier in ('9B.16','9B.17') else
                           'a/t = 0 rows equal the flat-plate values; bilinear interpolation.' if identifier=='9B.18' else
                           't/Ri = 0 and a/t = 0 rows equal Tables 9B.12/9B.13; unprinted a/c blocks are refused; trilinear interpolation.')+' Independent review remains.')
        if kind=='table' and identifier in ('9.2','9.2M'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/level1.py'],
                       remaining='Transcribed from the text layer (US and SI, carbon and low-alloy) with linear interpolation in SMYS (project choice); independent review remains.')
            row['work_package']='P9-LEVEL1'
        if kind=='figure' and identifier in ('9.12','9.13','9.14','9.15','9.16','9.17','9.18','9.12M','9.13M','9.14M','9.15M','9.16M','9.17M','9.18M'):
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/level1.py'],
                       remaining='Screening curves read from the PDF vector paths (50-vertex polylines, tick-calibrated); US/SI agree within 0.2 mm; PTB-14 Examples 9.1/9.2 reproduced. Independent review remains.')
            row['work_package']='P9-LEVEL1'
        if kind=='table' and identifier in ['9.3','9B.12','9B.13']:
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/interaction_table.py' if identifier=='9.3' else 'backend/ffs/cylinder_tables.py'],remaining='Transcription/interpolation implemented; independent review, source publication/corrections and full procedure applicability remain.')
            row['work_package']='P9-FAD' if identifier=='9.3' else '9BC-CYLINDERS'
        # Formula rows remain explicit gaps until their individual code/evidence mapping
        # is reviewed; a parent method's partial status does not validate all formulas.
        if kind=='equation':
            row['implementation_status']='mapping_pending'
            row['remaining']='Reconcile this individual equation with code and independent evidence; parent procedure status alone does not establish equation coverage. Mapping pending does not mean the formula is absent from code.'
            row['definition_status']='standalone_label_located' if 'definition_pdf_page' in row else 'definition_location_review_required'
        if kind=='equation' and identifier in {'9B.187','9B.189','9B.190','9C.8','9C.18','9C.19','9C.32','9C.48','9C.49','9C.85','9C.86'}:
            row.update(implementation_status='partial',
                       implementation_files=['backend/ffs/pressure.py','backend/ffs/engine.py'],
                       remaining='Mapped and numerically checked in explicit inside-pressure mode at base/edge, t/Ri < 1. Full equation domains, alternative branches and independent engineering qualification remain.')
            row['validation_evidence']=['tests/test_pressure_solution.py','docs/PRESSURE_SOLUTION_INCREMENT.md']
        if kind=='equation' and identifier in {'9.1','9.2','9.3','9.4','9.5','9.6','9.7','9.10'}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/characterization.py'],
                       remaining='Evaluated for a single surface flaw in the characterization step; embedded/branched/multiple flaws and engineering qualification remain.')
            row['validation_evidence']=['tests/test_characterization.py','docs/CHARACTERIZATION_INCREMENT.md']
        if kind=='equation' and identifier in {'9D.1','9D.2','9D.3','9D.4'}|{f'9D.{n}' for n in range(14,25)}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/residual_9d.py'],
                       remaining='Evaluated for a longitudinal flaw at a cylinder seam or girth weld; other joints, pressure-test reduction and engineering qualification remain.')
            row['validation_evidence']=['tests/test_residual_9d.py','docs/RESIDUAL_9D_INCREMENT.md']
        if kind=='equation' and identifier in {f'9D.{n}' for n in range(28,49)}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/residual_9d.py'],
                       remaining='9D.10 corner-joint / branch-connection distribution or attenuation term (EDR-C79); independent review remains.')
        if kind=='equation' and identifier in {'9D.64','9D.65'}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/residual_9d.py'],
                       remaining='Evaluated for a repair-weld profile at a longitudinal inside-surface cylinder flaw; the fourth-order representation over the crack face and engineering qualification remain.')
            row['validation_evidence']=['tests/test_repair_weld.py','docs/REPAIR_WELD_INCREMENT.md']
        if kind=='equation' and identifier in {'9F.134','9F.135','9F.136','9F.140','9F.141','9F.144','9F.145','9F.146'}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/crack_growth.py'],
                       remaining='Used in the constant-amplitude growth calculator; variable amplitude, environment and remaining-life acceptance (9.5) remain.')
            row['validation_evidence']=['tests/test_crack_growth.py','docs/CRACK_GROWTH_INCREMENT.md']
        if kind=='equation' and identifier in {'9F.171','9F.172','9F.173','9F.174'}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/remaining_life.py'],
                       remaining='Used in the 9.5.1 remaining-life workflow; data selection (9F.5.6), unit conversion (9F.5.7) and independent review of the K definition (EDR-C32) and limits (EDR-C34) remain.')
            row['validation_evidence']=['tests/test_remaining_life.py','docs/REMAINING_LIFE_INCREMENT.md']
        if kind=='equation' and identifier in {f'9F.{n}' for n in range(54,86)}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/master_curve.py'],
                       remaining='Evaluated for the Master Curve toughness provider; T0 Options B-D, service shifts and engineering qualification remain.')
            row['validation_evidence']=['tests/test_master_curve.py','docs/MASTER_CURVE_INCREMENT.md']
        if kind=='equation' and identifier in {f'9E.{n}' for n in range(1,31)}|{'9E.31','9E.32'}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/coa.py'],
                       remaining='Through-wall longitudinal cylinder crack COA; circumferential and sphere solutions, leak rate and LBB remain.')
            row['validation_evidence']=['tests/test_coa.py','docs/COA_9E_INCREMENT.md']
        if kind=='equation' and identifier=='9.21':
            row.update(implementation_status='partial',implementation_files=['backend/ffs/lbb.py'],
                       remaining='Evaluated in the stateless leak-before-break calculator for a longitudinal cylinder crack; other geometries remain.')
            row['validation_evidence']=['tests/test_lbb.py','docs/LBB_INCREMENT.md']
        if kind=='equation' and identifier in {f'9B.{n}' for n in range(162,176) if n not in (163,)}|{f'9C.{n}' for n in range(51,64)}|{'9C.99','9C.100'}:
            row.update(implementation_status='implemented_pending_review',implementation_files=['backend/ffs/through_wall.py','backend/ffs/engine.py'],
                       remaining='Evaluated in the circumferential through-wall calculator and, since 0.99.7, in the assessment route (KCTCC1/KCTCC2, 9C.99/9C.100 at a/t = 1); engineering qualification remains.')
            row['validation_evidence']=['tests/test_through_wall.py','tests/test_circ_through_wall.py','docs/CIRC_THROUGH_WALL_INCREMENT.md']
        if kind=='equation' and identifier in {'9B.157','9B.159','9B.160','9B.161','9C.47'}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/through_wall.py'],
                       remaining='Evaluated in the stateless through-wall longitudinal crack calculator; engine integration and engineering qualification remain.')
            row['validation_evidence']=['tests/test_through_wall.py','docs/THROUGH_WALL_INCREMENT.md']
        if kind=='equation' and identifier in {'9B.176','9B.177','9B.178','9C.50','9C.64','9C.65','9C.66'}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/infinite_crack.py'],
                       remaining='Evaluated in the infinite-length longitudinal crack calculator (KCSCLL1 pressure, KCSCLL2 polynomial with crack-face pressure; tensile branch); engineering qualification remains.')
            row['validation_evidence']=['tests/test_infinite_crack.py','docs/INFINITE_CRACK_INCREMENT.md']
        if kind=='equation' and identifier in {'9C.4','9C.5'}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/engine.py','backend/ffs/infinite_crack.py'],
                       remaining='Pm/Pb from fourth-order polynomial coefficients for the semi-elliptical polynomial modes and RCSCLL2; the curve fit of a general distribution and engineering qualification remain.')
            row['validation_evidence']=['tests/test_infinite_crack.py']
        if kind=='equation' and identifier=='9C.124':
            row.update(implementation_status='partial',implementation_files=['backend/ffs/heavy_wall.py','backend/ffs/engine.py'],
                       remaining='sigma_ref = F_ref*p for the semi-elliptical axial inside crack with full Eq. 9B.187; other tables, outside cracks and engineering qualification remain.')
            row['validation_evidence']=['tests/test_heavy_wall.py','docs/HEAVY_WALL_INCREMENT.md']
        if kind=='equation' and identifier in {f'9B.{n}' for n in range(267,281)}:
            row.update(implementation_status='partial',implementation_files=['backend/ffs/engine.py'],
                       remaining='Endpoint M/N, polynomial superposition and G2-G4 closed forms evaluated at base/edge only; checked against independent weight-function integration. General crack-front positions (9B.14.4) and engineering qualification remain.')
            row['validation_evidence']=['tests/test_pressure_solution.py','docs/CLAUDE_REVIEW_0150.md']
        # 0.98.3: the coverage map names how each covered item is reproduced (mode, files, tests); unnamed rows get the mode
        # their status and kind imply. Modes never raise a status above what the map or the rules above gave.
        if row['id'] in COVERAGE:
            row.update(deepcopy(COVERAGE[row['id']]))
        row['coverage_mode']=row.get('coverage_mode') or default_mode(row)
        row['dependencies']=['SOURCE-QUALIFICATION']
        if area=='9B':row['dependencies'].append('matching 9C reference stress and Part 9 applicability')
        if area in ('9B','9C','9D','9E','9F'):row['dependencies'].append('Part 9 input classification, method selection and assessment workflow')
    # 0.99.41 (EDR-H82, Codex R-54/R36-05, plan package P4): every other semi-elliptical or elliptical crack route is assessed at its endpoints
    # only. That is stated on its row, so a row does not read as covering 9.4.3.2 STEP 12.2's critical location along the front.
    for row in items.values():
        sid=row['source_id']
        # 0.99.43 (EDR-H84, Codex L1): matched by the crack shape in the source title, not by a code pattern (which missed KPHSC1/2,
        # RPHSC1/2, the nozzle corner and the bar/bolt rows); tests/test_front_repair_09941.py checks every such row.
        if (row['kind']=='solution' and CURVED_FRONT.search(row['title']) and sid not in ('KCSCLE1','KCSCLE2','RCSCLE1','RCSCLE2')
                and row['implementation_status']!='reference_only'):
            row['remaining']=(row.get('remaining') or '').rstrip()+(' Crack front (plan P4, open): K and the FAD are evaluated at the route\'s tabulated points only (its endpoints, or the points its '
                                                                  'solution gives); the critical location along the front (9.4.3.2 STEP 12.2) is not searched '
                                                                  '(docs/CRACK_FRONT_ROUTE_MATRIX.md).')
    # Validate continuous equation numbering against every labelled source formula.
    eq_counts={'9':23,'9A':0,'9B':300,'9C':124,'9D':65,'9E':32,'9F':178}
    for area,count in eq_counts.items():
        found={r['source_id'] for r in items.values() if r['kind']=='equation' and r['area']==area}
        assert found=={f'{area}.{n}' for n in range(1,count+1)},(area,found)
    entries=sorted(items.values(),key=lambda r:(list(AREAS).index(r['area']),r['pdf_pages'][0],r['kind'],r['source_id']))
    summary={area:{'pdf_pages':list(bounds),'items':sum(r['area']==area for r in entries),
                   'kinds':dict(Counter(r['kind'] for r in entries if r['area']==area)),
                   'statuses':dict(Counter(r['implementation_status'] for r in entries if r['area']==area)),
                   'coverage_modes':dict(Counter(r['coverage_mode'] for r in entries if r['area']==area and r['coverage_mode']))} for area,bounds in AREAS.items()}
    document={'id':'api-579-2021-part9-af-coverage','version':'2.0.70','application_version':'0.99.74','engine_version':'0.68.1',
              'source':{'filename':PDF.name,'sha256':SOURCE_HASH,'pdf_pages':1478,'publication_status':'unverified','owner_response':'Publication status unknown'},
              'scope':'All Part 9 and Annexes 9A–9F; mandatory dependencies are tracked, not silently excluded.',
              'inventory_status':'annexes_9a_to_9f_mapped_pending_independent_review_part_9_mapping_in_progress',
              'dependency_mapping_status':'Cross-references and principal external standards recorded; mandatory/optional classification and transitive requirements remain for engineering review.',
              'qualification_status':'no_complete_assessment_method_qualified',
              'interpretation':'This is the coverage backlog, not executable code or a completion percentage. Indexed clauses include their unnumbered subparagraphs; titles may be first-line excerpts. Every equation, captioned table/figure and named solution is separately indexed. Formula mapping remains open even where a parent method is partially implemented.',
              'reconciliation':{'source_pages_scanned':482,'contents_clauses_checked':len(toc),'contents_only_headings':missing_toc,'equation_sequences':eq_counts,'standalone_heading_corrections':['9E.1','9.10'],'solution_naming_note':'9B.8.2 uses KNCC in the body; Table 9B.1 and PDF 559 use KNCC2. Both are retained, with KNCC treated as an alias requiring interpretation.','independent_inventory_review':'pending'},
              'summary':summary,'work_packages':PACKAGES,'external_dependencies':sorted(dependencies.values(),key=lambda x:x['reference']), 'entries':entries}
    output=ROOT/'backend/ffs/data/coverage_2021.json';output.write_text(json.dumps(document,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'entries':len(entries),'external_dependencies':len(dependencies),'summary':summary,'contents_only_headings':missing_toc},indent=2))

if __name__=='__main__':main()
