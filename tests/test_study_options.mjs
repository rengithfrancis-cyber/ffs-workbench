import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {MAX_CASES, createStudy, baselineCase, parseCaseValues, variableNote, variableCases, addCase, replaceCase, renameCase,
  removeCase, caseCalculation, validateStudy, studyRequest, changedInputs, caseSummary, studyExport, describeValidationError,
  saveCommand, retryKey, editableCopy, savedStudyExport, isOriginalPreviewNote, pageText, saveErrorMessage} from '../web/studies.mjs';

const fixture = JSON.parse(await readFile(new URL('../docs/fixtures/study-preview-request.json', import.meta.url), 'utf8'));
const baseline = () => structuredClone(fixture.cases[0].calculation);
// A manual-coefficient, manual-ξ request with a recorded review: bindings that must survive copying.
function boundRequest() {
  const c = baseline();
  c.coefficients = {mode: 'manual', method: 'KCSCLE1', a0: [1, -2, 3, -4, 5, -6, 7], a1: null,
    geometry: {t_over_ri: 1/60, a_over_c: .125, a_over_t: .2}, source: 'Row source', entered_by: 'Analyst'};
  c.fad.interaction_mode = 'manual';
  c.fad.base = {xi: 1.1, bound_lr: .445, bound_x: .83, source: 'Table 9.3'};
  c.fad.edge = {xi: 1.09, bound_lr: .445, bound_x: .78, source: 'Table 9.3'};
  c.applicability.reviews.inspection = {status: 'satisfied', reviewer: 'R', evidence: 'UT', bound_scope: 'abc123'};
  return c;
}

test('captured cases are independent deep copies of the source input', () => {
  const source = boundRequest(), before = structuredClone(source);
  let study = createStudy(source, {name: 'S', label: 'Base'});
  source.inputs.pressure = 999; source.coefficients.a0[0] = 42; source.fad.base.xi = 9;
  assert.equal(baselineCase(study).calculation.inputs.pressure, 275);
  assert.equal(baselineCase(study).calculation.coefficients.a0[0], 1);
  study = addCase(study, before, 'Captured');
  before.inputs.depth = .5;
  assert.equal(study.cases[1].calculation.inputs.depth, .2);
  const opened = caseCalculation(study, study.cases[1].id);
  opened.inputs.pressure = 1;
  assert.equal(study.cases[1].calculation.inputs.pressure, 275, 'opening a case must not alter the stored snapshot');
  const request = studyRequest(study);
  request.cases[0].calculation.inputs.temperature = -1;
  assert.equal(study.cases[0].calculation.inputs.temperature, 50);
});

test('variable cases change exactly one input and preserve coefficient, ξ and review bindings', () => {
  const study = createStudy(boundRequest()), base = baselineCase(study).calculation;
  for (const [variable, value] of [['pressure', 280], ['temperature', 60], ['depth', .21]]) {
    const next = variableCases(study, variable, [value]), added = next.cases.at(-1);
    assert.equal(added.calculation.inputs[variable], value);
    const expected = structuredClone(base); expected.inputs[variable] = value;
    assert.deepEqual(added.calculation, expected, `${variable} case must equal the baseline except ${variable}`);
    assert.deepEqual(changedInputs(base, added.calculation).map(c => c.key), [variable]);
  }
  const several = variableCases(study, 'pressure', [250, 300, 325]);
  assert.deepEqual(several.cases.map(c => c.id), ['baseline', 'pressure-1', 'pressure-2', 'pressure-3']);
  assert.equal(several.cases[2].label, 'Pressure 300 psi');
  assert.deepEqual(study.cases.map(c => c.id), ['baseline'], 'the original study is not mutated');
});

test('labels use the baseline units', () => {
  const si = baseline(); si.inputs.unit_system = 'SI';
  const study = variableCases(createStudy(si), 'temperature', [10]);
  assert.equal(study.cases[1].label, 'Temperature 10 °C');
  assert.equal(variableCases(createStudy(si), 'depth', [5]).cases[1].label, 'Crack depth, a 5 mm');
});

test('case values reject blanks, words and nonfinite entries instead of reading zero', () => {
  assert.deepEqual(parseCaseValues(' 250, 300;325 1e2 -4.5 .5 '), [250, 300, 325, 100, -4.5, .5]);
  for (const bad of ['', '   ', ',,', 'abc', '12abc', 'Infinity', 'NaN', '1,,x', '0x10'])
    assert.throws(() => parseCaseValues(bad), /Enter at least one|not a finite number/, JSON.stringify(bad));
  const study = createStudy(baseline());
  assert.throws(() => variableCases(study, 'pressure', [NaN]), /finite/);
  assert.throws(() => variableCases(study, 'pressure', [null]), /finite/);
  assert.throws(() => variableCases(study, 'yield_strength', [1]), /pressure, temperature or crack depth/);
});

test('studies stay bounded and on one example', () => {
  let study = createStudy(baseline());
  study = variableCases(study, 'pressure', Array.from({length: MAX_CASES - 1}, (_, i) => 200 + i));
  assert.equal(study.cases.length, MAX_CASES);
  assert.throws(() => variableCases(study, 'pressure', [1]), /at most 25/);
  assert.throws(() => addCase(study, baseline()), /at most 25/);
  const other = baseline(); other.example_id = 'demethanizer-cd1-1';
  assert.throws(() => addCase(createStudy(baseline()), other), /Start a new study/);
  const two = addCase(createStudy(baseline()), baseline(), 'Two');
  assert.throws(() => replaceCase(two, two.cases[1].id, other), /Start a new study/);
});

test('replacement keeps the case ID and label, rename and remove are explicit', () => {
  let study = variableCases(createStudy(baseline()), 'pressure', [280]);
  const changed = baseline(); changed.fad.interaction_mode = 'manual';
  study = replaceCase(study, 'pressure-1', changed);
  assert.equal(study.cases[1].id, 'pressure-1');
  assert.equal(study.cases[1].label, 'Pressure 280 psi');
  assert.equal(study.cases[1].calculation.inputs.pressure, 275);
  assert.equal(study.cases[1].calculation.fad.interaction_mode, 'manual');
  assert.throws(() => replaceCase(study, 'missing', changed), /no longer/);
  study = renameCase(study, 'pressure-1', 'Trial A');
  assert.equal(study.cases[1].label, 'Trial A');
  assert.throws(() => removeCase(study, 'baseline'), /cannot be removed/);
  assert.deepEqual(removeCase(study, 'pressure-1').cases.map(c => c.id), ['baseline']);
});

test('validation reports blank labels, too few cases and blank inputs without changing them', () => {
  let study = createStudy(baseline(), {name: '  '});
  assert.deepEqual(validateStudy(study), ['Enter a study name.', 'Add at least 2 cases.']);
  const blank = baseline(); blank.inputs.pressure = null; blank.inputs.primary_stress[1] = NaN;
  study = renameCase(addCase({...study, name: 'S'}, blank, 'Blank'), 'baseline', ' ');
  const problems = validateStudy(study);
  assert.ok(problems.includes('Case 1 needs a label.'));
  assert.ok(problems.some(p => /Blank: blank or nonnumeric Pressure, primary stress coefficients/.test(p)), problems.join('|'));
  assert.equal(study.cases[1].calculation.inputs.pressure, null);
  // Inactive scalars are still required by the CalculationRequest schema.
  const indexed = baseline(); indexed.material = {mode: 'indexed_curve'}; indexed.inputs.toughness = null;
  assert.ok(validateStudy(addCase(createStudy(baseline(), {name: 'S'}), indexed)).some(p => /Supplied toughness/.test(p)));
  for (const profiles of [undefined, {residual: {mode: 'polynomial'}}]) {
    const residual = baseline(); residual.stress_profiles = profiles; residual.inputs.residual_stress = null;
    assert.ok(validateStudy(addCase(createStudy(baseline()), residual)).some(p => /Uniform residual stress/.test(p)));
  }
});

test('changed inputs list section differences and refuse cross-unit numeric comparisons', () => {
  const base = boundRequest(), other = structuredClone(base);
  other.fad.base.xi = 1.2; other.material = {mode: 'indexed_curve'};
  assert.deepEqual(changedInputs(base, other).map(c => c.key), ['fad', 'material']);
  other.inputs.unit_system = 'SI';
  assert.deepEqual(changedInputs(base, other).slice(0, 2).map(c => c.key), ['unit_system', 'values']);
});

test('case summaries pass engine values through and expose manual ξ lookup coordinates', () => {
  const missing = 'Enter manual ξ.';
  const incomplete = {id: 'p', status: 'incomplete', error: null, result: {lr: .45, sif_unit: 'ksi√in', applicability: {status: 'requires_review'},
    fad: {status: 'incomplete', lr: .45, points: [{position: 'base', kr: null, x: .83, missing}, {position: 'edge', kr: null, x: .78, missing}]}}};
  const s = caseSummary(incomplete);
  assert.deepEqual([s.lr, s.krBase, s.krEdge, s.envelope], [.45, null, null, 'incomplete']);
  assert.deepEqual(s.lookups, [{position: 'base', lr: .45, x: .83}, {position: 'edge', lr: .45, x: .78}]);
  assert.equal(s.messages.length, 2);
  const blocked = caseSummary({id: 'd', status: 'blocked', result: null, error: {code: 'calculation_blocked', message: 'Geometry differs.'}});
  assert.deepEqual([blocked.lr, blocked.envelope, blocked.messages], [null, null, ['Geometry differs.']]);
});

test('export wraps the exact response as an unsaved preview', () => {
  const response = {study_hash: 'h', request: {cases: [{id: 'a'}]}, cases: [{result: {input_hash: 'x'}}]};
  const out = studyExport(response, '2026-10-15T00:00:00Z');
  assert.equal(out.saved_to_workspace, false);
  assert.match(out.persistence_note, /Unsaved/);
  assert.deepEqual(out.preview, response);
  out.preview.cases[0].result.input_hash = 'y';
  assert.equal(response.cases[0].result.input_hash, 'x');
});

test('validation errors name the case label', () => {
  const request = {cases: [{label: 'Base'}, {label: 'Trial <b>'}]};
  assert.equal(describeValidationError([{loc: ['body', 'cases', 1, 'calculation', 'inputs', 'pressure'], msg: 'Input should be a valid number'}], request),
    '“Trial <b>” · calculation.inputs.pressure: Input should be a valid number');
  assert.equal(describeValidationError([{loc: ['body', 'name'], msg: 'too long'}], request), 'name: too long');
  assert.equal(describeValidationError('plain', request), 'plain');
  assert.match(variableNote('temperature', baseline()), /does not change Kmat/);
});

test('the backend example response is summarized without deriving values', async () => {
  const response = JSON.parse(await readFile(new URL('../docs/fixtures/study-preview-response.json', import.meta.url), 'utf8'));
  const summaries = Object.fromEntries(response.cases.map(c => [c.status, {entry: c, s: caseSummary(c)}]));
  const {entry: done, s: calculated} = summaries.calculated;
  assert.equal(calculated.lr, done.result.lr);
  assert.deepEqual([calculated.krBase, calculated.krEdge], done.result.fad.points.map(p => p.kr));
  assert.equal(calculated.envelope, done.result.fad.status);
  assert.deepEqual(calculated.lookups, []);
  const {entry: open, s: incomplete} = summaries.incomplete;
  assert.deepEqual(incomplete.lookups, open.result.fad.points.map(p => ({position: p.position, lr: open.result.fad.lr, x: p.x})));
  assert.ok(incomplete.messages.every(m => /manual ξ/.test(m)));
  assert.deepEqual(summaries.blocked.s.messages, [summaries.blocked.entry.error.message]);
  // Each result pairs with its request snapshot by index, as the contract specifies.
  response.cases.forEach((c, i) => assert.equal(response.request.cases[i].id, c.id));
  const request = response.request, base = request.cases[0].calculation;
  assert.deepEqual(changedInputs(base, request.cases[1].calculation).map(c => c.key), ['pressure']);
  assert.deepEqual(changedInputs(base, request.cases[2].calculation).map(c => c.key), ['depth']);
  assert.deepEqual(studyExport(response, 't').preview, response);
});

test('study help follows the selected template surface without changing captured inputs', () => {
  const outside = baseline(); outside.example_id = 'demethanizer-ab1-2';
  const before = structuredClone(outside);
  assert.match(variableNote('pressure', outside, {surface:'outside'}), /context only.*stays zero/);
  assert.match(variableNote('depth', outside, {surface:'outside'}), /blocked even with manual/);
  assert.match(variableNote('pressure', baseline(), {surface:'inside'}), /P·Ri\/t/);
  const inside = baseline(); inside.example_id = 'demethanizer-cd1-1';
  assert.match(variableNote('pressure', inside, {surface:'inside'}), /crack-face pressure only/);
  assert.match(variableNote('depth', inside, {surface:'inside'}), /replace the case/);
  const automatic={...inside,coefficients:{mode:'table_9b'}};
  assert.match(variableNote('depth',automatic,{surface:'inside'}), /looked up for each case/);
  assert.match(variableNote('depth',automatic,{surface:'outside'}), /remain blocked/);
  assert.deepEqual(outside, before);
});

const savedRecord = JSON.parse(await readFile(new URL('../docs/fixtures/saved-study-response.json', import.meta.url), 'utf8'));
const savedRequest = JSON.parse(await readFile(new URL('../docs/fixtures/saved-study-request.json', import.meta.url), 'utf8'));

test('save command archives the displayed preview request and hash, never results', () => {
  const preview = savedRecord.preview;
  const command = saveCommand(preview, {projectId: '', sourceStudyId: null});
  assert.deepEqual(Object.keys(command).sort(), ['expected_study_hash', 'project_id', 'source_study_id', 'study']);
  assert.deepEqual(command, {study: savedRequest.study, expected_study_hash: savedRequest.expected_study_hash, project_id: null, source_study_id: null});
  command.study.cases[0].calculation.inputs.pressure = 1;
  assert.equal(preview.request.cases[0].calculation.inputs.pressure, 275, 'command is a deep copy');
  assert.equal(saveCommand(preview, {projectId: 'p1', sourceStudyId: 's1'}).project_id, 'p1');
});

test('retry keys are reused only for an identical save body', () => {
  let n = 0; const next = () => `key-${++n}`;
  const command = saveCommand(savedRecord.preview);
  const first = retryKey(command, null, next);
  assert.equal(first, 'key-1');
  assert.equal(retryKey(structuredClone(command), {command, key: first}, next), 'key-1', 'network retry keeps the key');
  for (const changed of [{...command, project_id: 'p'}, {...command, source_study_id: 's'}, {...command, expected_study_hash: '0'.repeat(64)},
    {...command, study: {...command.study, name: 'Renamed'}}])
    assert.notEqual(retryKey(changed, {command, key: first}, next), first);
  assert.match(retryKey(command, null), /^[0-9a-f-]{36}$/, 'default key is a UUID');
});

test('editable copy restores the archived baseline ID, links the source and leaves the record unchanged', () => {
  const record = structuredClone(savedRecord);
  record.project_id = 'project-1';
  record.preview.request.cases.reverse(); // the baseline is whatever the archived first case is
  const before = structuredClone(record);
  const copy = editableCopy(record);
  assert.equal(copy.baselineId, record.preview.request.cases[0].id);
  assert.equal(baselineCase(copy).id, copy.baselineId);
  assert.deepEqual([copy.sourceStudyId, copy.projectId, copy.name], [record.id, 'project-1', record.preview.request.name]);
  assert.deepEqual(copy.cases.map(c => c.id), record.preview.request.cases.map(c => c.id));
  assert.ok(!('result' in copy) && !('preview' in copy) && !('id' in copy), 'no saved identity or results');
  const edited = variableCases(renameCase(copy, copy.cases[1].id, 'Changed'), 'temperature', [60]);
  edited.cases[0].calculation.inputs.pressure = 1;
  assert.deepEqual(record, before, 'editing the copy never alters the archived record');
  assert.deepEqual(studyRequest(editableCopy(record)), {name: before.preview.request.name, cases: before.preview.request.cases}, 'an unedited copy re-previews the same request');
});

test('saved export wraps the exact record; the original preview note is identified, not rewritten', () => {
  const out = savedStudyExport(savedRecord, 't');
  assert.deepEqual(out, {format: 'ffs-saved-study', saved_to_workspace: true, exported_at: 't', record: savedRecord});
  out.record.preview.limitations.pop();
  assert.equal(savedRecord.preview.limitations.length, 4);
  assert.deepEqual(savedRecord.preview.limitations.map(isOriginalPreviewNote), [false, false, false, true]);
});

test('pagination text and save error messages', () => {
  assert.equal(pageText({total: 0, limit: 10, offset: 0, items: []}), 'No saved studies');
  assert.equal(pageText({total: 23, limit: 10, offset: 10, items: Array(10)}), '11–20 of 23');
  assert.equal(pageText({total: 23, limit: 10, offset: 20, items: Array(3)}), '21–23 of 23');
  assert.match(saveErrorMessage(409, 'The preview no longer matches.'), /no longer matches\. Run the preview again, then save\. Your study inputs are unchanged\./);
  assert.match(saveErrorMessage(404, 'Project not found.'), /Choose another project or Standalone/);
  assert.match(saveErrorMessage(422, [{loc: ['body', 'study', 'cases', 1, 'label'], msg: 'too long'}], {study: {cases: [{label: 'A'}, {label: 'B'}]}}), /rejected: “B” · label: too long/);
});
