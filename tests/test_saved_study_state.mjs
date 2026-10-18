// Exercise the real application handlers with controlled transport timing. These
// checks do not launch a browser and do not replace the desktop browser scenarios.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import * as studies from '../web/studies.mjs';
import * as properties from '../web/property-options.mjs';

const source = await readFile(new URL('../web/app.js', import.meta.url), 'utf8');
const record = JSON.parse(await readFile(new URL('../docs/fixtures/saved-study-response.json', import.meta.url), 'utf8'));
const bootstrap = "try {\n  if(await signInGate())throw {gate:true};\n  state.catalog=await api('/api/catalog');";
assert.equal(source.split(bootstrap).length, 2, 'Identify the application bootstrap explicitly');
const handlers = source.split(bootstrap)[0].replace(/^import .*;\n/gm, '');
const response = (body, status = 200) => ({ok: status < 400, status, json: async () => structuredClone(body)});
function deferred() {let resolve; const promise = new Promise(r => {resolve = r;}); return {promise, resolve};}

function app(fetch) {
  const nodes = new Map();
  const node = selector => {
    if (!nodes.has(selector)) nodes.set(selector, {textContent: '', disabled: false, hidden: false});
    return nodes.get(selector);
  };
  const dependencies = {...studies, ...properties, fetch,
    document: {querySelector: node, querySelectorAll: () => []},
    window: {addEventListener() {}, scrollTo() {}, confirm: () => true}};
  const controller = new Function(...Object.keys(dependencies), handlers + `
    render = () => {}; updateHeader = () => {};
    refreshStudyResults = () => {}; refreshSavedList = () => {};
    return {state, saveStudy, bindStudySave, studySavedCurrent, studyChanged,
      openSavedStudy, bindSavedRecord, loadSavedList};
  `)(...Object.values(dependencies));
  Object.assign(controller.state, {tab: 'studies', study: studies.editableCopy(record),
    studyResult: structuredClone(record.preview), projects: []});
  controller.state.study.sourceStudyId = null;
  controller.selectProject = id => {controller.bindStudySave(); node('#study-save-project').onchange({target: {value: id}});};
  return {...controller, node};
}

test('changing a saved destination requires a new save but preserves the preview', async () => {
  const a = app(async url => url === '/api/studies' ? response(record, 201) : response({items: [], total: 0, limit: 10, offset: 0}));
  await a.saveStudy();
  assert.equal(a.studySavedCurrent(), true);
  const preview = a.state.studyResult;
  a.selectProject('other-project');
  assert.equal(a.studySavedCurrent(), false);
  assert.equal(a.state.studyResult, preview);
});

test('a project changed while saving is not marked saved by the old response', async () => {
  const held = deferred();
  const a = app(async url => url === '/api/studies' ? held.promise : response({items: [], total: 0, limit: 10, offset: 0}));
  const saving = a.saveStudy();
  a.selectProject('other-project');
  held.resolve(response(record, 201)); await saving;
  assert.equal(a.studySavedCurrent(), false);
  assert.equal(a.state.study.projectId, 'other-project');
});

test('a lost acknowledgement is uncertain and retry resolves the same archive', async () => {
  const commands = [];
  const a = app(async (url, options) => {
    if (url !== '/api/studies') return response({items: [], total: 0, limit: 10, offset: 0});
    commands.push(JSON.parse(options.body));
    if (commands.length === 1) throw new TypeError('Response lost after server commit');
    return response(record, 200);
  });
  await a.saveStudy();
  assert.match(a.state.studySaveError, /could not confirm/i);
  assert.doesNotMatch(a.state.studySaveError, /nothing was saved/i);
  assert.equal(a.studySavedCurrent(), false);
  await a.saveStudy();
  assert.deepEqual(commands[0], commands[1]);
  assert.equal(a.studySavedCurrent(), true);
});

test('a malformed successful response retains the retry and cannot claim a saved record', async () => {
  for (const body of [{}, null, {...record, project_id: 'wrong-project'}]) {
    const a = app(async () => response(body, 201));
    await a.saveStudy();
    assert.equal(a.studySavedCurrent(), false);
    assert.ok(a.state.studyPendingSave);
    assert.match(a.state.studySaveError, /could not confirm/i);
  }
});

test('editing while an archive opens invalidates the late response and clears its busy state', async () => {
  const held = deferred(), a = app(() => held.promise);
  const opening = a.openSavedStudy(record.id);
  a.state.study.name = 'Newer working study'; a.studyChanged(false);
  held.resolve(response(record)); await opening;
  assert.equal(a.state.savedRecord, null);
  assert.equal(a.state.savedOpenBusy, false);
  assert.equal(a.state.study.name, 'Newer working study');
});

test('closing during a pending open leaves copy controls available on the next view', async () => {
  const held = deferred(), a = app(() => held.promise);
  a.state.savedRecord = structuredClone(record); a.bindSavedRecord();
  const opening = a.openSavedStudy('another-record');
  a.node('#saved-close').onclick();
  held.resolve(response({...record, id: 'another-record'})); await opening;
  assert.equal(a.state.savedRecord, null);
  assert.equal(a.state.savedOpenBusy, false);
});

test('missing project filter actually reloads all projects before claiming a fallback', async () => {
  const urls = [];
  const a = app(async url => {
    urls.push(url);
    return url.includes('project_id=') ? response({detail: 'Project not found.'}, 404)
      : response({items: [{id: 'standalone'}], total: 1, limit: 10, offset: 0});
  });
  a.state.savedFilter = 'missing';
  a.state.savedList = {items: [{id: 'old-project-row'}], total: 1, offset: 0, limit: 10};
  await a.loadSavedList();
  assert.equal(urls.length, 2);
  assert.equal(a.state.savedFilter, '');
  assert.equal(a.state.savedList.items[0].id, 'standalone');
  assert.equal(a.state.savedListBusy, false);
});

test('late filtered-list responses cannot replace the latest selection', async () => {
  const held = deferred(), a = app(url => url.includes('project_id=old') ? held.promise : response({items: [{id: 'latest'}], total: 1, limit: 10, offset: 0}));
  a.state.savedFilter = 'old'; const first = a.loadSavedList();
  a.state.savedFilter = 'new'; await a.loadSavedList();
  held.resolve(response({items: [{id: 'old'}], total: 1, limit: 10, offset: 0})); await first;
  assert.equal(a.state.savedList.items[0].id, 'latest');
  assert.equal(a.state.savedListBusy, false);
});
