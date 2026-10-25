"""Adapter from an assessment request to the Annex 2C cylinder and Part 3 brittle fracture steps (backend.ffs.component).

Calculated in US units; the record keeps the US values (used by Table 3.4, whose equations are US-based, Note 2) and the
same quantities in the request's unit system for display.
"""
from types import SimpleNamespace

from .component import COMPONENT_VERSION, brittle_fracture, cylinder
from .units import MM_PER_INCH, MPA_PER_PSI


def component_geometry(request):
    """0.99.42 (R-57, EDR-H83): the physical shell of the route — 'cylinder', 'sphere', 'plate' or 'bar' — from the route block itself, never from
    which inputs are in use (a pressure-loaded sphere uses the inside radius and the pressure too). Works on a request or on a namespace of the
    request's blocks (/api/input-relevance)."""
    g = lambda k: getattr(request, k, None)
    if g('bar') is not None:
        return 'bar'
    if g('fillet') is not None or g('plate') is not None or g('hole') is not None:
        return 'plate'
    if g('sphere') is not None:
        return 'sphere'
    if g('nozzle') is not None:
        return getattr(g('nozzle'), 'shell', None) or 'cylinder'
    if g('embedded') is not None:
        return getattr(g('embedded'), 'component', None) or 'plate'
    family = getattr(g('arbitrary'), 'family', None) or ''
    if family:
        return 'plate' if family.startswith('plate') else 'sphere' if family.startswith('sphere') else 'cylinder'
    return 'cylinder'                                  # the cylinder templates, the circumferential crack and the ring-stiffened cylinder


GEOMETRY_WORDS = {'sphere': 'a spherical shell', 'plate': 'a flat plate', 'bar': 'a round bar or bolt'}


def component_check_capability(request, used):
    """Whether the Annex 2C cylinder check (2C.3.3.1) applies to the route, and why not: the shell must be a cylinder, and its inside radius
    and pressure must be inputs of the route. The spherical-shell equations (2C.3.3.2) are not implemented."""
    geometry = component_geometry(request)
    if geometry != 'cylinder':
        return {'available': False, 'geometry': geometry,
                'reason': f'The route assesses {GEOMETRY_WORDS[geometry]}, not a cylindrical shell; the Annex 2C check here uses the cylinder equations (2C.3.3.1), and the '
                          'spherical-shell (2C.3.3.2) and other component equations are not implemented.'}
    if not (used['inside_radius']['used'] and used['pressure']['used']):
        return {'available': False, 'geometry': geometry,
                'reason': 'The Annex 2C cylinder check needs the inside radius and the pressure, which the selected route does not use.'}
    return {'available': True, 'geometry': geometry, 'reason': ''}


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
