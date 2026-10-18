// Manual study-case inputs only. Engineering results and eligibility stay on the server.
import {parseCaseValues, replaceCase} from './studies.mjs';

const positions = ['base', 'edge'];
const finite = value => typeof value === 'number' && Number.isFinite(value);
const same = (left, right) => JSON.stringify(left) === JSON.stringify(right);

export function geometryBinding(inputs) {
  const {inside_radius: ri, thickness: t, depth: a, half_length: c} = inputs;
  if (![ri, t, a, c].every(v => finite(v) && v > 0) || a >= t || a > c)
    throw new Error('This case needs valid Ri, t, a and c with 0 < a < t and a ≤ c before entering coefficients.');
  const geometry = {t_over_ri: t / ri, a_over_c: a / c, a_over_t: a / t};
  if (!Object.values(geometry).every(v => finite(v) && v > 0))
    throw new Error('This case exceeds the supported geometry range.');
  return geometry;
}

function metadata(value, label) {
  const text = String(value ?? '').trim();
  if (!text || text.length > 2000) throw new Error(`${label} must contain 1–2000 characters.`);
  return text;
}

export function coefficientRow(text, label) {
  let values;
  try { values = parseCaseValues(text); }
  catch { throw new Error(`${label} needs exactly 7 finite numbers separated by spaces, commas or semicolons.`); }
  if (values.length !== 7) throw new Error(`${label} needs exactly 7 finite numbers.`);
  return values;
}

export function needsA1(calculation, example) {
  return example?.method === 'KCSCLE2' || calculation.pressure_sif === 'equation_9b_187';
}

export function withManualCoefficients(calculation, example, fields) {
  if (example?.id !== calculation.example_id || !['KCSCLE1', 'KCSCLE2'].includes(example.method)
      || !['inside', 'outside'].includes(example.surface))
    throw new Error('The matching method and surface must be available in the example library.');
  const coefficients = {mode: 'manual', method: example.method, surface: example.surface,
    a0: coefficientRow(fields.a0, 'A0'),
    a1: needsA1(calculation, example) ? coefficientRow(fields.a1, 'A1') : null,
    geometry: geometryBinding(calculation.inputs), source: metadata(fields.source, 'Coefficient source'),
    entered_by: metadata(fields.enteredBy, 'Entered by')};
  return {...structuredClone(calculation), coefficients};
}

// Hold an immutable opening snapshot. Generation also catches edits to labels,
// destinations and new previews, even if a case later returns to the same values.
export function dataSession(study, id, generation, preview) {
  const entry = study?.cases.find(c => c.id === id);
  if (!entry) throw new Error('This study case no longer exists.');
  return {id, generation, entry: structuredClone(entry), preview: preview ? structuredClone(preview) : null};
}

export function applyCaseData(study, session, generation, calculation) {
  const entry = study?.cases.find(c => c.id === session.id);
  if (generation !== session.generation || !same(entry, session.entry))
    throw new Error('The study changed while this dialog was open. Close it and reopen this case before applying data.');
  return replaceCase(study, session.id, calculation);
}

export function xiContext(preview, id) {
  const requested = preview?.request?.cases?.filter(c => c.id === id) || [];
  const found = preview?.cases?.filter(c => c.id === id) || [];
  if (requested.length !== 1 || found.length !== 1)
    return {reason: 'Run a current study preview before entering ξ for this case.', points: []};
  const result = found[0].result, fad = result?.fad;
  if (!fad || !finite(fad.lr) || fad.lr < 0)
    return {reason: found[0].error?.message || 'This case has no usable FAD result. Resolve its inputs and preview again.', points: []};
  const points = positions.map(position => {
    const matches = fad.points.filter(p => p.position === position);
    const stress = result.points.filter(p => p.position === position);
    const point = matches.length === 1 ? matches[0] : null;
    const zero = stress.length === 1 && stress[0].k_sr === 0;
    const eligible = !!point && !zero && finite(point.x) && point.x >= 0;
    return {position, lr: fad.lr, x: point?.x ?? null, eligible,
      reason: zero ? 'No secondary/residual driving force; ξ is not needed.'
        : eligible ? null : 'No usable X for this crack tip; the interaction branch cannot be completed here.'};
  });
  return {reason: null, points};
}

export function withManualXi(calculation, context, fields) {
  if (!calculation.fad || !context.points.some(p => p.eligible))
    throw new Error('Preview this case with usable Lr/X coordinates before entering ξ.');
  const fad = {...structuredClone(calculation.fad), interaction_mode: 'manual'};
  let supplied = 0;
  for (const position of positions) {
    const point = context.points.find(p => p.position === position);
    if (!point?.eligible) continue; // Preserve unsupported/zero-driving-force entries unchanged.
    const value = String(fields[position]?.xi ?? '').trim();
    const source = String(fields[position]?.source ?? '').trim();
    if (!value && !source) { fad[position] = null; continue; }
    let values;
    try { values = parseCaseValues(value); } catch { values = []; }
    if (values.length !== 1 || values[0] < 0)
      throw new Error(`Enter a finite, nonnegative ${position} ξ, or leave both its value and source blank.`);
    if (!finite(point.lr) || point.lr < 0 || !finite(point.x) || point.x < 0)
      throw new Error('The preview has no usable Lr/X coordinates. Preview again.');
    fad[position] = {xi: values[0], bound_lr: point.lr, bound_x: point.x, source: metadata(source, `${position} ξ source`)};
    supplied++;
  }
  if (!supplied) throw new Error('Enter at least one ξ and its source. Blank crack tips remain pending.');
  return {...structuredClone(calculation), fad};
}
