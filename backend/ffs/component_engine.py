"""Adapter from an assessment request to the Annex 2C cylinder and Part 3 brittle fracture steps (backend.ffs.component).

Calculated in US units; the record keeps the US values (used by Table 3.4, whose equations are US-based, Note 2) and the
same quantities in the request's unit system for display.
"""
from types import SimpleNamespace

from .component import COMPONENT_VERSION, brittle_fracture, cylinder
from .units import MM_PER_INCH, MPA_PER_PSI


def component_block(request, values):
    """values: the engine's US-unit inputs (corroded assessment Ri and t, pressure, temperature in °F)."""
    options = request.component
    si = request.inputs.unit_system == 'SI'
    length = (lambda v: v/MM_PER_INCH) if si else (lambda v: v)
    stress = (lambda v: v/MPA_PER_PSI) if si else (lambda v: v)
    temperature = (lambda v: v*9/5 + 32) if si else (lambda v: v)
    tn, loss, fca, t_sl = (length(options.thickness_nominal), length(options.loss), length(options.fca),
                           length(options.supplemental_thickness))
    s = stress(options.allowable_stress)
    r, t, p = values['inside_radius'], values['thickness'], values['pressure']
    shell = cylinder(p, r, t, s, options.e_longitudinal, options.e_circumferential, t_sl, options.formula)
    unit_shell = cylinder(p, r, t, s, 1.0, 1.0, t_sl, options.formula)
    shell['sigma_max_e1'] = unit_shell['sigma_max']
    corroded = tn - loss - fca
    notes = []
    if abs(corroded - t) > max(1e-6, 1e-4*t):
        notes.append(f'The assessment thickness t differs from tn − LOSS − FCA ({corroded:.6g} in); Annex 2C uses the assessment t and Ri.')
    record = {'calculator_version': COMPONENT_VERSION, 'name': options.name, 'formula': options.formula,
              'unit_system': request.inputs.unit_system, 'us': {'pressure': p, 'radius': r, 'thickness': t, 'allowable': s,
                                                              'thickness_nominal': tn, 'loss': loss, 'fca': fca, 'supplemental_thickness': t_sl,
                                                              'e_longitudinal': options.e_longitudinal, 'e_circumferential': options.e_circumferential,
                                                              'shell': shell},
              'notes': notes, 'source_pdf_pages': [99, 100]}
    to_length = (lambda v: v*MM_PER_INCH) if si else (lambda v: v)
    to_stress = (lambda v: v*MPA_PER_PSI) if si else (lambda v: v)
    record['display'] = {'tmin': to_length(shell['tmin']), 'mawp': to_stress(shell['mawp']), 'sigma_max': to_stress(shell['sigma_max']),
                         'circumferential': {k: (to_length(v) if k == 'tmin' else to_stress(v) if k in ('mawp', 'sigma_m') else v)
                                             for k, v in shell['circumferential'].items()},
                         'longitudinal': {k: (to_length(v) if k == 'tmin' else to_stress(v) if k in ('mawp', 'sigma_m') else v)
                                          for k, v in shell['longitudinal'].items()}}
    bf = options.brittle_fracture
    if bf is not None:
        spec = SimpleNamespace(
            construction_code=bf.construction_code, cet=temperature(bf.cet) if bf.cet is not None else values['temperature'],
            thickness_nominal=tn, loss=loss, fca=fca, e_longitudinal=options.e_longitudinal, start=bf.start, curve=bf.curve,
            governing_thickness=length(bf.governing_thickness) if bf.governing_thickness else None,
            impact_test_temperature=temperature(bf.impact_test_temperature) if bf.impact_test_temperature is not None else None,
            specified_yield=stress(bf.specified_yield) if bf.specified_yield else None, pwht=bf.pwht, p1_group=bf.p1_group,
            weld_thickness=length(bf.weld_thickness) if bf.weld_thickness else None, allowable_room=stress(bf.allowable_room),
            rts_basis=bf.rts_basis, rating_pressure=stress(bf.rating_pressure) if bf.rating_pressure else None, assessment_pressure=p)
        record['brittle_fracture'] = {**brittle_fracture(spec, shell), 'source': bf.source,
                                      'temperature_unit': '°C' if si else '°F', 'calculated_in': '°F, psi, in (Table 3.4 Note 2)'}
    return record
