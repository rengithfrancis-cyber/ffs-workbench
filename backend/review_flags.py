"""Review flags: the single statement of what a record still owes before an engineer can rely on it (0.81.0, EDR-H18).

A flag is derived from the request and the recorded basis only, so the same function serves saved runs, drafts and the
engineering report. Flags never change a result; they are the product's reading of 9.3.4.3, 9.3.5, 9.3.6 and 9.4.3.2
against what was recorded. The demo workspace must carry none (the demo exemplar rule, tests/test_demo_exemplar.py).
"""

WELDED = ('cylinder', 'sphere', 'plate', 'embedded', 'nozzle', 'ring', 'fillet')
# 0.98.0 (enterprise review E-04): a flag is either a missing mandatory *evidence* requirement of the record (the standard says the
# input shall come from data or an Annex, and the record carries no basis for it) or a *confirmation* the engineer owes about a
# recorded choice. An evidence flag cannot be dispositioned "accepted as is": the reviewer states the evidence in a justification
# note or returns the record. The classification is a project reading for the PEs to confirm (EDR-H37).
EVIDENCE_FLAGS = ('residual_not_sourced', 'residual_zero', 'load_evidence_missing', 'toughness_evidence_missing', 'inspection_evidence_missing')
FLAGS_VERSION = '1.1.0'


def kind_of(code):
    return 'evidence' if code in EVIDENCE_FLAGS else 'confirmation'


def geometry_of(request):
    for key in ('fillet', 'ring', 'bar', 'nozzle', 'embedded', 'plate', 'sphere', 'circumferential'):
        if request.get(key) is not None:
            return 'cylinder' if key == 'circumferential' else key
    return 'cylinder'


def review_flags(request, basis=None):
    """List of {code, step, title, detail} for a calculation request dict and its recorded basis dict (may be empty)."""
    basis = basis or {}
    flags = []

    def flag(code, step, title, detail):
        flags.append({'code': code, 'step': step, 'title': title, 'detail': detail, 'kind': kind_of(code)})

    geometry = geometry_of(request)
    profiles = request.get('stress_profiles') or {}
    residual = profiles.get('residual') or {'mode': 'uniform'}
    if residual.get('mode') == 'uniform' and geometry != 'bar' and not (residual.get('source') or '').strip():
        value = (request.get('inputs') or {}).get('residual_stress', 0)
        if value:
            flag('residual_not_sourced', 2, 'Residual stress: uniform value without a basis',
                 '9.3.4.3(c): residual stress at a weld is determined by Annex 9D. Select an Annex 9D distribution for the joint, or '
                 'record the source of the uniform value (test data, source report, remote from welds).')
        else:
            flag('residual_zero', 2, 'Residual stress: zero without a basis',
                 '9.3.4.3(c): welding residual stress shall be included unless the flaw is remote from all welds. Select an Annex 9D '
                 'distribution, or record why zero applies.')
    if not (basis.get('load_source') or '').strip():
        flag('load_evidence_missing', 1, 'Loading evidence not recorded',
             '9.3.4: the loads and the stress analysis basis (STEP 1 and STEP 2) are not recorded in the assessment basis.')
    material = request.get('material') or {'mode': 'supplied'}
    if material.get('mode') == 'supplied' and not (basis.get('material_source') or '').strip():
        flag('toughness_evidence_missing', 4, 'Fracture toughness: supplied value without evidence',
             '9.4.3.2 STEP 4: use actual data for the component (record its source) or an Annex 9F estimate (9F.4.2, 9F.4.3, 9F.4.4, 9F.4.12).')
    if not (basis.get('inspection_source') or '').strip():
        flag('inspection_evidence_missing', 5, 'Inspection and sizing evidence not recorded',
             '9.4.3.2 STEP 5 / 9.3.6: the flaw dimensions come from inspection data; record the inspection and sizing basis.')
    fad = request.get('fad') or {}
    if fad and fad.get('lr_max_basis', 'entered') == 'entered':
        flag('cutoff_entered', 12, 'Lr cut-off entered without a material basis',
             'STEP 12.1 / Figure 9.19 note 2: select the material class, the flow-stress basis with the tensile strength, or state that '
             'the strain-hardening characteristics are unknown (cut-off 1.0).')
    if (fad or {}).get('redundancy_cutoff'):
        flag('cutoff_extended', 12, 'Lr cut-off extended for a redundant structure',
             'Figure 9.19 note 3 / 9C.2.5.2(b): the extension needs an analysis confirming that plasticity at the cracked section is contained '
             'and, for ferritic steels, that constraint does not induce cleavage; an engineer confirms the recorded basis.')
    if material.get('constraint_9h'):
        flag('constraint_9h', 4, 'Toughness raised by the Annex 9H constraint adjustment',
             '9H.1.2: carbon and low-alloy steels in the transition region, surface-breaking flaws, stresses representable by membrane and bending over '
             'the crack depth, brittle fracture only; an engineer confirms the limits and the linearisation.')
    if residual.get('mode') == 'annex_9d' and residual.get('pressure_test'):
        flag('pressure_test_reduction', 2, 'Residual stress reduced for a pressure test',
             '9D.4.2: a reduction may be used if the effect can be quantified; Annex O of reference [4] is to be used with caution for vessels. '
             'An engineer confirms the quantified factor.')
    tee = request.get('tee_junction')
    if tee is not None and not (tee.get('stiffness_note') or '').strip():
        flag('tee_junction_stiffness', 8, '9B.12.2 route: stiffness condition not addressed',
             '9B.12.2: the general solution is conservative only while the crack does not significantly reduce the junction stiffness; '
             'record the statement.')
    return flags


def summarize(flags):
    return {'count': len(flags), 'steps': sorted({f['step'] for f in flags}), 'codes': [f['code'] for f in flags]}
