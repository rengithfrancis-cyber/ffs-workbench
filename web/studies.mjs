// Scenario-study state helpers. Every case is an independent full CalculationRequest
// snapshot; nothing here calculates engineering quantities or rebinds evidence.
export const MIN_CASES = 2;
export const MAX_CASES = 25;
export const LABEL_LIMIT = 120;

export const studyVariables = {
  pressure: {label: 'Pressure', unit: 'stress'},
  temperature: {label: 'Temperature', unit: 'temperature'},
  depth: {label: 'Crack depth, a', unit: 'length'},
};

const inputLabels = {
  unit_system: 'Unit system', inside_radius: 'Inside radius', thickness: 'Thickness', depth: 'Crack depth',
  half_length: 'Crack half-length', pressure: 'Pressure', residual_stress: 'Uniform residual stress',
  yield_strength: 'Yield strength', toughness: 'Supplied toughness', temperature: 'Temperature',
};
const inputUnits = {inside_radius: 'length', thickness: 'length', depth: 'length', half_length: 'length', pressure: 'stress',
  residual_stress: 'stress', yield_strength: 'stress', toughness: 'toughness', temperature: 'temperature'};
const sectionLabels = {coefficients: 'Coefficient inputs', fad: 'FAD / interaction inputs', pressure_reference: 'Pressure reference choice', pressure_sif: 'Pressure SIF method', crack_length: 'Crack length',
  material: 'Material method', stress_profiles: 'Stress profiles', applicability: 'Applicability declarations / reviews'};

export function unitLabels(unitSystem) {
  return unitSystem === 'SI' ? {length: 'mm', stress: 'MPa', temperature: '°C', toughness: 'MPa√m'}
    : {length: 'in', stress: 'psi', temperature: '°F', toughness: 'psi√in'};
}

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

export function createStudy(calculation, {name = 'Scenario study', label = 'Baseline'} = {}) {
  return {name, baselineId: 'baseline', cases: [{id: 'baseline', label, calculation: structuredClone(calculation)}]};
}

export function baselineCase(study) {
  return study.cases.find(c => c.id === study.baselineId) || null;
}

export function uniqueId(study, prefix) {
  const stem = String(prefix).toLowerCase().replace(/[^a-z0-9_-]+/g, '-').replace(/^[^a-z0-9]+/, '').slice(0, 40) || 'case';
  const used = new Set(study.cases.map(c => c.id));
  for (let n = 1; ; n++) if (!used.has(`${stem}-${n}`)) return `${stem}-${n}`;
}

function requireRoom(study, adding) {
  if (study.cases.length + adding > MAX_CASES) throw new Error(`A study holds at most ${MAX_CASES} cases. Remove cases before adding ${adding} more.`);
}
function requireExample(study, calculation) {
  const expected = baselineCase(study)?.calculation.example_id ?? study.cases[0]?.calculation.example_id;
  if (expected && calculation.example_id !== expected)
    throw new Error(`The current inputs use ${calculation.example_id}, but this study uses ${expected}. Start a new study to change the example; cases from different examples are not mixed.`);
}

// Strict list parsing: blanks, words, Infinity and NaN are rejected, never read as zero.
export function parseCaseValues(text) {
  const tokens = String(text ?? '').split(/[\s,;]+/).filter(Boolean);
  if (!tokens.length) throw new Error('Enter at least one case value.');
  return tokens.map(token => {
    const value = /^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(token) ? Number(token) : NaN;
    if (!Number.isFinite(value)) throw new Error(`“${token}” is not a finite number.`);
    return value;
  });
}

export function variableNote(variable, calculation, example = {}) {
  if (example.surface === 'outside' && variable === 'pressure')
    return 'Changes assessment pressure as context only. Crack-face pressure stays zero and imported stresses do not change. Published ξ still requires the original pressure; changed cases need automatic Table 9.3 or reviewed manual ξ.';
  if (example.surface === 'outside' && variable === 'depth')
    return 'Outside-surface report reproductions require their original geometry. Changed-depth cases remain blocked even with manual coefficient rows until physical stress coordinates and method domains are verified.';
  const polynomial = calculation.example_id !== 'sample-9-5';
  if (variable === 'pressure') return polynomial
    ? 'Changes crack-face pressure only. Imported primary stress coefficients do not change with pressure; capture a case from the editor to change them. Published ξ applies only to the original loading, so changed cases need automatic Table 9.3 or reviewed manual ξ.'
    : 'Membrane stress follows P·Ri/t. Published ξ applies only to the original loading, so changed pressure cases need automatic Table 9.3 or reviewed manual ξ selected in the editor.';
  if (variable === 'temperature') return calculation.material?.mode === 'indexed_curve'
    ? 'Kmat is recalculated from the selected indexed curve with its supplied Tref. Yield strength and stress profiles stay at their supplied values.'
    : 'Toughness is a supplied value: changing temperature does not change Kmat, yield strength or any other material property in these cases.';
  return calculation.coefficients?.mode === 'table_9b'
    ? 'Changes crack depth only. Automatic cylinder coefficients are looked up for each case within the implemented geometry domain; no extrapolation is allowed. Select automatic Table 9.3 or provide reviewed manual ξ when interaction is required.'
    : 'Changes crack depth only. Example coefficients are fixed to their geometry and manual coefficients remain bound to their recorded ratios. Select automatic cylinder tables in the editor and replace the case, or enter reviewed manual coefficients for each new geometry.';
}

export function variableCases(study, variable, values) {
  if (!studyVariables[variable]) throw new Error('Choose pressure, temperature or crack depth.');
  if (!Array.isArray(values) || !values.length || values.some(v => typeof v !== 'number' || !Number.isFinite(v))) throw new Error('Case values must be finite numbers.');
  const base = baselineCase(study);
  if (!base) throw new Error('This study has no baseline case.');
  requireRoom(study, values.length);
  const unit = unitLabels(base.calculation.inputs.unit_system)[studyVariables[variable].unit];
  const working = {...study, cases: [...study.cases]};
  const added = values.map(value => {
    const calculation = structuredClone(base.calculation);
    calculation.inputs[variable] = value;
    const entry = {id: uniqueId(working, variable), label: `${studyVariables[variable].label} ${value} ${unit}`.slice(0, LABEL_LIMIT), calculation};
    working.cases.push(entry);
    return entry;
  });
  return {...study, cases: working.cases, added: added.map(c => c.id)};
}

export function addCase(study, calculation, label) {
  requireExample(study, calculation);
  requireRoom(study, 1);
  const id = uniqueId(study, 'case');
  return {...study, cases: [...study.cases, {id, label: (label || `Case ${study.cases.length + 1}`).slice(0, LABEL_LIMIT), calculation: structuredClone(calculation)}]};
}

// Replacement keeps the case ID and label; only the calculation snapshot changes.
export function replaceCase(study, id, calculation) {
  requireExample(study, calculation);
  if (!study.cases.some(c => c.id === id)) throw new Error('That case is no longer in the study.');
  return {...study, cases: study.cases.map(c => c.id === id ? {...c, calculation: structuredClone(calculation)} : c)};
}

export function renameCase(study, id, label) {
  return {...study, cases: study.cases.map(c => c.id === id ? {...c, label: String(label)} : c)};
}

export function removeCase(study, id) {
  if (id === study.baselineId) throw new Error('The baseline case cannot be removed. Replace it or discard the study.');
  return {...study, cases: study.cases.filter(c => c.id !== id)};
}

export function caseCalculation(study, id) {
  const entry = study.cases.find(c => c.id === id);
  return entry ? structuredClone(entry.calculation) : null;
}

export function validateStudy(study) {
  const problems = [];
  if (!String(study.name).trim()) problems.push('Enter a study name.');
  if (String(study.name).trim().length > LABEL_LIMIT) problems.push(`Shorten the study name to ${LABEL_LIMIT} characters.`);
  if (study.cases.length < MIN_CASES) problems.push(`Add at least ${MIN_CASES} cases.`);
  if (study.cases.length > MAX_CASES) problems.push(`Use at most ${MAX_CASES} cases.`);
  if (new Set(study.cases.map(c => c.calculation.example_id)).size > 1) problems.push('All cases must use the same example.');
  study.cases.forEach((c, i) => {
    const name = String(c.label).trim() || `case ${i + 1}`;
    if (!String(c.label).trim()) problems.push(`Case ${i + 1} needs a label.`);
    if (String(c.label).trim().length > LABEL_LIMIT) problems.push(`Shorten the label of ${name} to ${LABEL_LIMIT} characters.`);
    const inputs = c.calculation.inputs, blank = [];
    for (const [key, value] of Object.entries(inputs)) {
      if (key === 'unit_system') continue;
      // The API retains all scalar inputs, including inactive provider values.
      // They still must be finite; a method choice does not make them optional.
      const values = Array.isArray(value) ? value : [value];
      if (values.some(v => typeof v !== 'number' || !Number.isFinite(v))) blank.push(key === 'primary_stress' ? 'primary stress coefficients' : inputLabels[key] || key);
    }
    if (blank.length) problems.push(`${name}: blank or nonnumeric ${blank.join(', ')}.`);
  });
  return problems;
}

export function studyRequest(study) {
  return {name: String(study.name).trim(), cases: study.cases.map(c => ({id: c.id, label: String(c.label).trim(), calculation: structuredClone(c.calculation)}))};
}

// Differences from the baseline, in each case's own recorded units.
export function changedInputs(baseline, calculation) {
  if (!baseline) return [];
  const a = baseline.inputs, b = calculation.inputs, changes = [];
  if (a.unit_system !== b.unit_system) {
    changes.push({key: 'unit_system', label: inputLabels.unit_system, from: a.unit_system, to: b.unit_system, unit: ''});
    changes.push({key: 'values', label: 'Dimensional inputs', from: 'not compared', to: 'different unit systems', unit: ''});
  } else {
    const units = unitLabels(b.unit_system);
    for (const key of Object.keys(inputLabels)) {
      if (key !== 'unit_system' && !same(a[key], b[key])) changes.push({key, label: inputLabels[key], from: a[key], to: b[key], unit: units[inputUnits[key]] || ''});
    }
    if (!same(a.primary_stress, b.primary_stress)) changes.push({key: 'primary_stress', label: 'Primary stress coefficients', from: (a.primary_stress || []).join(', '), to: (b.primary_stress || []).join(', '), unit: units.stress});
  }
  for (const key of Object.keys(sectionLabels)) {
    if (!same(baseline[key] ?? null, calculation[key] ?? null)) changes.push({key, label: sectionLabels[key], from: null, to: null, unit: '', section: true});
  }
  return changes;
}

// Values reported by the engine for one case; no quantities are derived here.
export function caseSummary(entry) {
  const r = entry.result, fad = r?.fad || null;
  const point = position => fad?.points.find(p => p.position === position) || null;
  const messages = [];
  if (entry.error) messages.push(entry.error.message);
  if (r && !fad) messages.push('FAD calculation was not requested for this case.');
  for (const p of fad?.points || []) if (p.missing) messages.push(`${p.position}: ${p.missing}`);
  const lookups = entry.status === 'incomplete' && fad ? fad.points.filter(p => p.kr === null && p.x !== null).map(p => ({position: p.position, lr: fad.lr, x: p.x})) : [];
  return {lr: r ? r.lr : null, krBase: point('base')?.kr ?? null, krEdge: point('edge')?.kr ?? null,
    envelope: fad?.status ?? null, applicability: r?.applicability?.status ?? null, sifUnit: r?.sif_unit ?? null, messages, lookups};
}

export function studyExport(response, exportedAt = new Date().toISOString()) {
  return {format: 'ffs-study-preview', saved_to_workspace: false,
    persistence_note: 'Unsaved study preview. It was not archived in the workspace database; this file is the only record of these inputs and results.',
    exported_at: exportedAt, preview: structuredClone(response)};
}

// Map a 422 location (body.cases.N....) back to the user's case label.
export function describeValidationError(detail, request) {
  if (typeof detail === 'string') return detail;
  return (detail || []).map(item => {
    const loc = (item.loc || []).slice(1);
    let where = loc.join('.');
    if (loc[0] === 'cases' && Number.isInteger(loc[1])) {
      const label = request?.cases?.[loc[1]]?.label;
      where = `${label ? `“${label}”` : `case ${loc[1] + 1}`}${loc.length > 2 ? ' · ' + loc.slice(2).join('.') : ''}`;
    }
    return `${where || 'request'}: ${item.msg}`;
  }).join('; ');
}

// Saved studies (archive contract 1.0.0). Records are immutable; editing goes through a copy.
export const SAVED_PAGE_SIZE = 10;

// The command archives exactly the request that produced the displayed preview.
export function saveCommand(preview, {projectId = null, sourceStudyId = null} = {}) {
  return {study: structuredClone(preview.request), expected_study_hash: preview.study_hash,
    project_id: projectId || null, source_study_id: sourceStudyId || null};
}

// Reuse a retry key only for an identical body; any change needs a new key.
export function retryKey(command, pending, newKey = () => crypto.randomUUID()) {
  return pending && same(pending.command, command) ? pending.key : newKey();
}

// Working model for "Create editable copy": the baseline is the archived first case.
export function editableCopy(record) {
  const request = record.preview.request;
  return {name: request.name, baselineId: request.cases[0].id,
    cases: request.cases.map(c => ({id: c.id, label: c.label, calculation: structuredClone(c.calculation)})),
    projectId: record.project_id ?? null, sourceStudyId: record.id};
}

export function savedStudyExport(record, exportedAt = new Date().toISOString()) {
  return {format: 'ffs-saved-study', saved_to_workspace: true, exported_at: exportedAt, record: structuredClone(record)};
}

// The archived preview keeps its original "not saved" limitation for hash verification.
export function isOriginalPreviewNote(text) {
  return /not saved to the workspace/i.test(String(text));
}

export function pageText({total, limit, offset, items}) {
  if (!total) return 'No saved studies';
  return `${offset + 1}–${Math.min(offset + (items?.length ?? limit), total)} of ${total}`;
}

export function saveErrorMessage(status, detail, request) {
  // Save locations are body.study.cases.N…; map them like preview locations.
  const items = Array.isArray(detail) ? detail.map(d => (d.loc || [])[1] === 'study' ? {...d, loc: [d.loc[0], ...d.loc.slice(2)]} : d) : detail;
  const text = describeValidationError(items, request ? {cases: request.study?.cases} : null);
  if (status === 409) return `${text || 'The save conflicted with the current preview.'} Run the preview again, then save. Your study inputs are unchanged.`;
  if (status === 404) return `${text || 'Not found.'} Choose another project or Standalone; your study inputs are unchanged.`;
  if (status === 422) return `The save request was rejected: ${text}`;
  return text || `The study could not be saved (HTTP ${status}). Your study inputs are unchanged.`;
}
