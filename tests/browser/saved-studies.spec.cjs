const {test,expect,openExample,tab,reloadToExample} = require('./fixtures.cjs');
const {readFile} = require('node:fs/promises');
const {randomUUID} = require('node:crypto');
const path = require('node:path');

const fixturePath=name=>path.resolve(__dirname,'../../docs/fixtures',name);

let savedRequest;
test.beforeAll(async()=>{savedRequest=JSON.parse(await readFile(fixturePath('saved-study-request.json'),'utf8'));});
const busyDone=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
async function seedStudy(request,{projectId=null,name}={}){
  const body={...structuredClone(savedRequest),project_id:projectId,idempotency_key:randomUUID()};
  if(name)body.study.name=name;
  if(name)body.expected_study_hash=(await (await request.post('/api/studies/preview',{data:body.study})).json()).study_hash;
  const response=await request.post('/api/studies',{data:body});
  expect(response.status(),await response.text()).toBe(201);
  return response.json();
}
async function createProject(request,name){
  const response=await request.post('/api/projects',{data:{name,description:''}});
  expect(response.ok(),await response.text()).toBeTruthy();return response.json();
}
async function openStudies(page){
  const list=page.waitForResponse(r=>/\/api\/studies\?/.test(r.url())&&r.request().method()==='GET');
  await tab(page,'Studies');await list;
  await expect(page.locator('#saved-studies tbody')).not.toContainText('Loading');
}
async function startStudy(page,variable='temperature',values='60'){
  await page.locator('#study-start').click();
  await page.locator('#study-variable').selectOption(variable);await page.locator('#study-values').fill(values);
  await page.locator('#study-add-values').click();await expect(page.locator('#error')).toBeHidden();
}
async function preview(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview')&&r.request().method()==='POST');
  await page.locator('#study-preview').click();
  const result=await response;expect(result.status()).toBe(200);
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','current');
  return result.json();
}
const saveResponse=page=>page.waitForResponse(r=>r.url().endsWith('/api/studies')&&r.request().method()==='POST');
async function save(page){
  const response=saveResponse(page);await page.locator('#study-save').click();
  const result=await response;expect([200,201]).toContain(result.status());
  await expect(page.locator('#study-state-chip')).toContainText('SAVED ·');
  return result.json();
}
async function openSaved(page,id){
  const response=page.waitForResponse(r=>r.url().endsWith(`/api/studies/${id}`));
  await page.locator(`[data-saved-open="${id}"]`).first().click();await response;
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',id);
}
const row=(page,id)=>page.locator(`[data-result-case="${id}"]`);

test('a saved preview reopens after reload with identical results and no calculation',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await openStudies(page);await expect(page.locator('#saved-page')).toHaveText('No saved studies');
  await startStudy(page,'temperature','40, 60');
  await expect(page.locator('#study-state-chip')).toHaveText('UNSAVED WORKING STUDY');
  const shown=await preview(page);
  await expect(page.locator('#study-save-project')).toHaveValue('');
  const record=await save(page);
  expect(record.preview).toEqual(shown);expect(record.project_id).toBeNull();
  await expect(page.locator('#study-save')).toBeDisabled();
  await expect(page.locator('#study-results .original-note')).toContainText('Original preview note');
  await expect(page.locator(`[data-saved-row="${record.id}"]`)).toContainText('Standalone');
  await expect(page.locator(`[data-saved-row="${record.id}"]`)).toContainText('3 / 0 / 0');

  await reloadToExample(page);await busyDone(page);
  const calculations=[];
  page.on('request',r=>{if(r.method()==='POST'&&/\/api\/(calculate|studies\/preview|applicability)$/.test(r.url()))calculations.push(r.url());});
  await openStudies(page);await openSaved(page,record.id);
  await expect(page.locator('#saved-record')).toContainText('SAVED IMMUTABLE STUDY');
  await expect(page.locator('#saved-record')).toContainText(record.id);
  await expect(page.locator('#saved-record')).toContainText('Standalone');
  await expect(page.locator('.original-note')).toContainText('Original preview note');
  for(const [id,kr] of [['baseline','0.8894'],['temperature-1','0.9551'],['temperature-2','0.8204']]){
    await expect(row(page,id)).toHaveAttribute('data-status','calculated');await expect(row(page,id)).toContainText(kr);
  }
  await expect(page.locator('[data-case-label], #study-preview, #study-save, #study-add-values, [data-case-replace]')).toHaveCount(0);
  await expect(page.locator('#report')).toBeHidden();
  expect(calculations).toEqual([]);
  expect(await (await page.request.get(`/api/studies/${record.id}`)).json()).toEqual(record);
});

test('standalone and project records filter and paginate without touching the working study',async({page})=>{
  const plant=await createProject(page.request,'Plant A');
  for(let i=0;i<7;i++)await seedStudy(page.request,{projectId:plant.id});
  for(let i=0;i<5;i++)await seedStudy(page.request);
  await openExample(page);await openStudies(page);
  await startStudy(page,'pressure','280');
  await expect(page.locator('#saved-page')).toHaveText('1–10 of 12');
  await expect(page.locator('[data-saved-row]')).toHaveCount(10);
  await expect(page.locator('#saved-prev')).toBeDisabled();
  await page.locator('#saved-next').click();
  await expect(page.locator('#saved-page')).toHaveText('11–12 of 12');
  await expect(page.locator('[data-saved-row]')).toHaveCount(2);await expect(page.locator('#saved-next')).toBeDisabled();
  await page.locator('#saved-prev').click();await expect(page.locator('#saved-page')).toHaveText('1–10 of 12');
  await page.locator('#saved-filter').selectOption(plant.id);
  await expect(page.locator('#saved-page')).toHaveText('1–7 of 7');
  for(const r of await page.locator('[data-saved-row]').all())await expect(r).toContainText('Plant A');
  await expect(page.locator('[data-case-row]')).toHaveCount(2);
  await expect(page.locator('#assessment-title')).toHaveText('Example 9.5');
  await preview(page);await page.locator('#study-save-project').selectOption(plant.id);
  const record=await save(page);
  expect(record.project_id).toBe(plant.id);expect(record.project_name).toBe('Plant A');
  await expect(page.locator('#saved-page')).toHaveText('1–8 of 8');
  await page.locator('#saved-filter').selectOption('');await expect(page.locator('#saved-page')).toHaveText('1–10 of 13');
});

test('incomplete and blocked cases stay visible; an editable copy saves a new linked record',async({page})=>{
  const plant=await createProject(page.request,'Plant B');
  const source=await seedStudy(page.request,{projectId:plant.id});
  await openExample(page);await openStudies(page);await openSaved(page,source.id);
  await expect(row(page,'pressure-280')).toHaveAttribute('data-status','incomplete');
  await expect(row(page,'pressure-280')).toContainText('Enter manual ξ');
  await expect(row(page,'pressure-280')).toContainText('X = 0.82879621');
  await expect(row(page,'depth-021')).toHaveAttribute('data-status','blocked');
  await expect(row(page,'depth-021')).toContainText('Geometry differs from the source example');
  await expect(page.locator('#study-envelope')).toHaveAttribute('data-envelope','incomplete');
  await expect(page.locator('#saved-record')).toContainText('Plant B');

  await page.locator('#saved-copy').click();
  await expect(page.locator('#study-state-chip')).toHaveText('EDITABLE COPY · UNSAVED');
  await expect(page.locator('.study-grid')).toContainText(`Editable copy of saved study ${source.id}`);
  await expect(page.locator('[data-case-row="baseline"]')).toContainText('BASELINE');
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','empty');
  await page.locator('[data-case-label="pressure-280"]').fill('Pressure 280 psi · ξ still needed');
  await page.locator('#study-variable').selectOption('temperature');await page.locator('#study-values').fill('60');await page.locator('#study-add-values').click();
  await preview(page);
  await expect(page.locator('#study-save-project')).toHaveValue(plant.id);
  const copy=await save(page);
  expect(copy.id).not.toBe(source.id);expect(copy.source_study_id).toBe(source.id);expect(copy.project_id).toBe(plant.id);
  expect(copy.preview.cases.map(c=>c.status)).toEqual(['calculated','incomplete','blocked','calculated']);
  expect(copy.preview.cases[2].error.message).toContain('Geometry differs');
  expect(copy.preview.summary.envelope_status).toBe('incomplete');
  expect(await (await page.request.get(`/api/studies/${source.id}`)).json()).toEqual(source);
  await expect(page.locator(`[data-saved-row="${copy.id}"]`)).toContainText(`copy of ${source.id.slice(0,8)}`);
  await openSaved(page,copy.id);
  await page.locator(`#saved-record [data-saved-open="${source.id}"]`).click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',source.id);
  await page.locator('#saved-close').click();
  await expect(page.locator('[data-case-label="pressure-280"]')).toHaveValue('Pressure 280 psi · ξ still needed');
});

test.describe('intentional save failures',()=>{
test.use({expectedResourceErrors:[['404','409','ERR_FAILED'].map(code=>({pathname:'/api/studies',code})),{}]});
test('failed saves keep work, retries reuse the key, and a late save cannot relabel newer inputs',async({page})=>{
  const missing=await page.request.post('/api/studies',{data:{...savedRequest,project_id:'missing-project',idempotency_key:randomUUID()}});
  expect(missing.status()).toBe(404);
  expect((await (await page.request.get('/api/studies')).json()).total).toBe(0);
  await openExample(page);await openStudies(page);await startStudy(page);await preview(page);
  const keys=[];
  const capture=route=>{const body=route.request().postDataJSON();keys.push(body.idempotency_key);return body;};
  // Stale preview fingerprint at the real server.
  await page.route('**/api/studies',async route=>{if(route.request().method()!=='POST')return route.fallback();const body=capture(route);await route.continue({postData:JSON.stringify({...body,expected_study_hash:'0'.repeat(64)})});});
  let attempt=saveResponse(page);await page.locator('#study-save').click();expect((await attempt).status()).toBe(409);
  await expect(page.locator('.study-save-error')).toContainText('Run the preview again, then save');
  await page.unroute('**/api/studies');
  // Missing project at the real server.
  await page.route('**/api/studies',async route=>{if(route.request().method()!=='POST')return route.fallback();const body=capture(route);await route.continue({postData:JSON.stringify({...body,project_id:'missing-project'})});});
  attempt=saveResponse(page);await page.locator('#study-save').click();expect((await attempt).status()).toBe(404);
  await expect(page.locator('.study-save-error')).toContainText('Choose another project or Standalone');
  await page.unroute('**/api/studies');
  // Network failure, then a retry with the same body.
  await page.route('**/api/studies',async route=>{if(route.request().method()!=='POST')return route.fallback();capture(route);await route.abort('failed');});
  await page.locator('#study-save').click();
  await expect(page.locator('.study-save-error')).toContainText('could not confirm whether the study was saved');
  await page.unroute('**/api/studies');
  await expect(page.locator('#study-state-chip')).toHaveText('UNSAVED WORKING STUDY');
  await expect(page.locator('[data-case-row]')).toHaveCount(2);
  await page.route('**/api/studies',async route=>{if(route.request().method()!=='POST')return route.fallback();capture(route);await route.continue();});
  const record=await save(page);await page.unroute('**/api/studies');
  expect(new Set(keys).size,'every retry of the unchanged body reuses one key').toBe(1);
  expect(keys).toHaveLength(4);
  const retry=await page.request.post('/api/studies',{data:{study:record.preview.request,expected_study_hash:record.preview.study_hash,project_id:null,source_study_id:null,idempotency_key:keys[0]}});
  expect(retry.status()).toBe(200);expect(await retry.json()).toEqual(record);
  expect((await (await page.request.get('/api/studies')).json()).total).toBe(1);

  // A save that finishes after the inputs changed refreshes the list only.
  await page.locator('[data-case-label="temperature-1"]').fill('Second trial');await preview(page);
  let release;const held=new Promise(resolve=>{release=resolve;});
  await page.route('**/api/studies',async route=>{if(route.request().method()!=='POST')return route.fallback();const response=await route.fetch();await held;await route.fulfill({response});});
  const late=saveResponse(page);await page.locator('#study-save').click();
  await expect(page.locator('#study-save')).toBeDisabled();
  await page.locator('[data-case-label="temperature-1"]').fill('Third trial');
  release();expect((await late).status()).toBe(201);
  await expect(page.locator('#status')).toContainText('current inputs or destination have changed and are not saved');
  await expect(page.locator('#study-state-chip')).toHaveText('UNSAVED WORKING STUDY');
  await expect(page.locator('#saved-page')).toHaveText('1–2 of 2');
  await page.unroute('**/api/studies');
  await preview(page);await expect(page.locator('#study-save')).toBeEnabled();
  await expect(page.locator('#study-save-panel')).toContainText('NOT SAVED');
});

test('lost save acknowledgement retries the committed archive without a duplicate',async({page})=>{
  await openExample(page);await openStudies(page);await startStudy(page);await preview(page);
  const bodies=[];
  page.on('request',r=>{if(r.method()==='POST'&&r.url().endsWith('/api/studies'))bodies.push(r.postDataJSON());});
  let committed;
  await page.route('**/api/studies',async route=>{
    if(route.request().method()!=='POST')return route.fallback();
    const response=await route.fetch();expect(response.status()).toBe(201);committed=await response.json();
    await route.abort('failed');
  });
  await page.locator('#study-save').click();
  await expect(page.locator('.study-save-error')).toContainText('could not confirm whether the study was saved');
  expect((await (await page.request.get('/api/studies')).json()).total).toBe(1);
  await expect(page.locator('#study-state-chip')).toHaveText('UNSAVED WORKING STUDY');
  await page.unroute('**/api/studies');
  const retry=saveResponse(page);const reopened=await save(page);
  expect((await retry).status()).toBe(200);expect(reopened).toEqual(committed);
  expect(bodies).toHaveLength(2);expect(bodies[0]).toEqual(bodies[1]);
  expect((await (await page.request.get('/api/studies')).json()).total).toBe(1);
});
});

test('changing the save destination preserves the preview and requires a new archive',async({page})=>{
  const project=await createProject(page.request,'Destination project');
  await openExample(page);await openStudies(page);await startStudy(page);const shown=await preview(page);
  const original=await save(page);expect(original.project_id).toBeNull();
  await page.locator('#study-save-project').selectOption(project.id);
  await expect(page.locator('#study-save')).toBeEnabled();
  await expect(page.locator('#study-state-chip')).toHaveText('UNSAVED WORKING STUDY');
  let release;const held=new Promise(resolve=>{release=resolve;});
  await page.route('**/api/studies',async route=>{
    if(route.request().method()!=='POST')return route.fallback();
    const response=await route.fetch();await held;await route.fulfill({response});
  });
  const pending=saveResponse(page);await page.locator('#study-save').click();
  await page.locator('#study-save-project').selectOption('');release();
  const changed=await (await pending).json();
  expect(changed.project_id).toBe(project.id);expect(changed.preview).toEqual(shown);
  expect(changed.id).not.toBe(original.id);
  await expect(page.locator('#study-save')).toBeEnabled();
  await expect(page.locator('#study-state-chip')).toHaveText('UNSAVED WORKING STUDY');
  expect(await (await page.request.get(`/api/studies/${original.id}`)).json()).toEqual(original);
  await page.unroute('**/api/studies');
});

test('delayed opens cannot replace newer edits or reopen a closed saved view',async({page})=>{
  const first=await seedStudy(page.request),second=await seedStudy(page.request);
  await openExample(page);await openStudies(page);await startStudy(page);await preview(page);
  let release;let held=new Promise(resolve=>{release=resolve;});
  await page.route(`**/api/studies/${second.id}`,async route=>{
    const response=await route.fetch();await held;await route.fulfill({response});
  });
  let request=page.waitForRequest(r=>r.url().endsWith(`/api/studies/${second.id}`));
  let completed=page.waitForResponse(r=>r.url().endsWith(`/api/studies/${second.id}`));
  await page.locator(`[data-saved-open="${second.id}"]`).click();await request;
  await page.locator('#study-name').fill('Newer working name');release();await (await completed).finished();
  await page.evaluate(()=>new Promise(requestAnimationFrame));
  await expect(page.locator('#saved-record')).toHaveCount(0);
  await expect(page.locator('#study-name')).toHaveValue('Newer working name');
  await openSaved(page,first.id);
  held=new Promise(resolve=>{release=resolve;});
  request=page.waitForRequest(r=>r.url().endsWith(`/api/studies/${second.id}`));
  completed=page.waitForResponse(r=>r.url().endsWith(`/api/studies/${second.id}`));
  await page.locator(`[data-saved-open="${second.id}"]`).click();await request;
  await page.locator('#saved-close').click();release();await (await completed).finished();
  await page.evaluate(()=>new Promise(requestAnimationFrame));
  await expect(page.locator('#saved-record')).toHaveCount(0);
  await openSaved(page,first.id);await expect(page.locator('#saved-copy')).toBeEnabled();
  await page.unroute(`**/api/studies/${second.id}`);
});

test('an editable copy asks before replacing unsaved work, and opening a record keeps it',async({page})=>{
  const record=await seedStudy(page.request);
  await openExample(page);await openStudies(page);await startStudy(page,'pressure','250, 300');
  await openSaved(page,record.id);
  await expect(page.locator('#saved-close')).toHaveText('Back to working study');
  page.once('dialog',dialog=>{expect(dialog.message()).toContain('unsaved working study');dialog.dismiss();});
  await page.locator('#saved-copy').click();
  await expect(page.locator('#saved-record')).toBeVisible();
  await page.locator('#saved-close').click();
  await expect(page.locator('[data-case-row]')).toHaveCount(3);
  await expect(page.locator('[data-case-row="pressure-2"]')).toBeVisible();
  await openSaved(page,record.id);
  page.once('dialog',dialog=>dialog.accept());
  await page.locator('#saved-copy').click();
  await expect(page.locator('#study-state-chip')).toHaveText('EDITABLE COPY · UNSAVED');
  await expect(page.locator('[data-case-row]')).toHaveCount(3);
  await expect(page.locator('[data-case-row="depth-021"]')).toBeVisible();
});

test('saved study JSON is the exact GET record',async({page})=>{
  const record=await seedStudy(page.request,{name:'Export <b>check</b>'});
  await openExample(page);await openStudies(page);await openSaved(page,record.id);
  await expect(page.locator('#saved-record h2')).toHaveText('Export <b>check</b>');
  const downloaded=page.waitForEvent('download');await page.locator('#saved-export').click();
  const json=JSON.parse(await readFile(await (await downloaded).path(),'utf8'));
  expect(json.format).toBe('ffs-saved-study');expect(json.saved_to_workspace).toBe(true);
  expect(Number.isNaN(Date.parse(json.exported_at))).toBe(false);
  expect(json.record).toEqual(await (await page.request.get(`/api/studies/${record.id}`)).json());
  expect(json.record.preview.study_hash).toBe(record.preview.study_hash);
  expect(json.record.preview.cases.map(c=>c.result?.input_hash??null)).toEqual(record.preview.cases.map(c=>c.result?.input_hash??null));
});

test('saved studies survive an actual server restart',async({page,appServer})=>{
  await openExample(page);await openStudies(page);await startStudy(page);await preview(page);
  const record=await save(page);
  await appServer.restart();await page.goto(appServer.url);await expect(page.locator('#home')).toBeVisible();
  await page.locator('#nav-reference').click();await page.locator('#reference-view [data-example="sample-9-5"]').click();await expect(page.locator('.results-row')).toBeVisible();
  await openStudies(page);await expect(page.locator(`[data-saved-row="${record.id}"]`)).toBeVisible();
  await openSaved(page,record.id);await expect(row(page,'temperature-1')).toHaveAttribute('data-status','calculated');
  expect(await (await page.request.get(appServer.url+`/api/studies/${record.id}`)).json()).toEqual(record);
});

test('saved-study controls stay reachable without page overflow',async({page})=>{
  const plant=await createProject(page.request,'A project with a fairly long descriptive name');
  const record=await seedStudy(page.request,{projectId:plant.id});
  await openExample(page);await openStudies(page);await startStudy(page);await preview(page);
  const fits=async label=>{const s=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));expect(s.scroll,label).toBeLessThanOrEqual(s.width+2);};
  for(const width of [1440,1024,390]){
    await page.setViewportSize({width,height:1000});
    for(const id of ['#study-save','#study-save-project','#saved-filter','#saved-next'])await expect(page.locator(id)).toBeVisible();
    await fits(`working study at ${width}px`);
  }
  await openSaved(page,record.id);
  for(const width of [390,1024,1440]){
    await page.setViewportSize({width,height:1000});
    for(const id of ['#saved-copy','#saved-export','#saved-close'])await expect(page.locator(id)).toBeVisible();
    await fits(`saved view at ${width}px`);
  }
  await page.setViewportSize({width:390,height:1000});
  const open=page.locator(`[data-saved-row="${record.id}"] [data-saved-open]`);await open.scrollIntoViewIfNeeded();await expect(open).toBeVisible();
});

test.afterEach(async({page},testInfo)=>{
  if(!page.isClosed())await testInfo.attach('final-page',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
