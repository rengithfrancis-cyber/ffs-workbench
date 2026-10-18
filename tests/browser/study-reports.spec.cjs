const {test,expect,openExample,tab} = require('./fixtures.cjs');
const {readFile} = require('node:fs/promises');
const {randomUUID} = require('node:crypto');
const path = require('node:path');

async function archive(request,study){
  const previewResponse=await request.post('/api/studies/preview',{data:study});
  expect(previewResponse.status(),await previewResponse.text()).toBe(200);
  const preview=await previewResponse.json();
  const response=await request.post('/api/studies',{data:{study,expected_study_hash:preview.study_hash,idempotency_key:randomUUID()}});
  expect(response.status(),await response.text()).toBe(201);
  return response.json();
}
async function fixtureStudy(){
  return JSON.parse(await readFile(path.resolve(__dirname,'../../docs/fixtures/study-preview-request.json'),'utf8'));
}
async function openRecord(page,record){
  await tab(page,'Studies');
  await page.locator(`[data-saved-open="${record.id}"]`).click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',record.id);
}
async function openReport(page,context){
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#saved-report').click()]);
  await expect(report.locator('.eyebrow')).toHaveText('FFS WORKBENCH / SAVED IMMUTABLE STUDY');
  return report;
}

test('saved study report preserves mixed case evidence without recalculating',async({page,context},testInfo)=>{
  const study=await fixtureStudy();study.name='Pressure and depth · report';
  const record=await archive(page.request,study);
  await openExample(page);await openRecord(page,record);
  const posts=[];
  context.on('request',request=>{if(request.method()==='POST')posts.push(request.url());});
  const report=await openReport(page,context);
  await expect(report.locator('h1')).toHaveText(study.name);
  await expect(report.locator('body')).toContainText(record.preview.study_hash);
  await expect(report.locator('.study-case')).toHaveCount(3);
  for(const [id,status] of [['baseline','calculated'],['pressure-280','incomplete'],['depth-021','blocked']])
    await expect(report.locator(`[data-case-id="${id}"]`)).toHaveAttribute('data-status',status);
  await expect(report.locator('[data-case-id="pressure-280"]')).toContainText('Enter manual ξ');
  await expect(report.locator('[data-case-id="depth-021"]')).toContainText('Geometry differs');
  await expect(report.locator('[data-case-id="depth-021"]')).toContainText('Recorded method settings');
  await expect(report.locator('body')).toContainText('Original preview note (before archiving)');
  await expect(report.locator('footer')).toContainText('No calculation was rerun');
  await report.emulateMedia({media:'print'});
  const pdf=await report.pdf({path:testInfo.outputPath('saved-study-report.pdf'),format:'A4',printBackground:true});
  await testInfo.attach('printed-saved-study-report',{body:pdf,contentType:'application/pdf'});
  expect(posts).toEqual([]);
  expect(await (await page.request.get('/api/studies/'+record.id)).json()).toEqual(record);
});

test('outside study report preserves zero face pressure and fixed-geometry explanations',async({page,context},testInfo)=>{
  await openExample(page,'demethanizer-cd1-2');
  await testInfo.attach('outside-desktop',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  const catalog=await (await page.request.get('/api/catalog')).json();
  const example=catalog.examples.find(e=>e.id==='demethanizer-cd1-2');
  const calculation={example_id:example.id,inputs:structuredClone(example.inputs),
    fad:{base_constraint:'plane_stress',edge_constraint:'plane_stress',interaction_mode:'published_example',lr_max:1}};
  const changed=structuredClone(calculation);changed.inputs.pressure=800;
  const record=await archive(page.request,{name:'CD1-2 outside pressure context',cases:[
    {id:'source',label:'Source 500 psi',calculation},{id:'pressure',label:'Context 800 psi',calculation:changed}]});
  await tab(page,'Studies');await page.locator('#study-start').click();
  await expect(page.locator('#study-variable-note')).toContainText('context only');
  await expect(page.locator('#study-variable-note')).toContainText('stays zero');
  await page.locator('#study-variable').selectOption('depth');
  await expect(page.locator('#study-variable-note')).toContainText('blocked even with manual');
  await page.locator('[data-saved-open="'+record.id+'"]').click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',record.id);
  const report=await openReport(page,context);
  for(const id of ['source','pressure']){
    const evidence=report.locator(`[data-case-id="${id}"]`);
    await expect(evidence).toContainText('physical coordinate origin unverified');
    await expect(evidence).toContainText('9B.13');
    await expect(evidence.locator('tr').filter({has:report.getByRole('cell',{name:'pc',exact:true})}).locator('td').nth(2)).toHaveText('0');
  }
  expect(record.preview.cases[0].result.lr).toBe(record.preview.cases[1].result.lr);
  await expect(report.locator('[data-case-id="pressure"]')).toHaveAttribute('data-status','incomplete');
  await report.emulateMedia({media:'print'});
  const pdf=await report.pdf({path:testInfo.outputPath('outside-study-report.pdf'),format:'A4',printBackground:true});
  await testInfo.attach('printed-outside-study-report',{body:pdf,contentType:'application/pdf'});
});

test('study report stays tied to its saved record while an editable copy changes',async({page,context},testInfo)=>{
  const study=await fixtureStudy();study.name='Study <b>literal title</b>';
  const record=await archive(page.request,study);
  await openExample(page);await tab(page,'Studies');
  await page.locator('#study-start').click();
  await expect(page.locator('#saved-report')).toHaveCount(0);
  await page.locator('[data-saved-open="'+record.id+'"]').click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',record.id);
  const report=await openReport(page,context);
  const original=await (await page.request.get('/api/studies/'+record.id+'/report')).text();
  await expect(report.locator('h1')).toHaveText(study.name);
  await expect(report.locator('h1 b')).toHaveCount(0);
  page.once('dialog',dialog=>dialog.accept());await page.locator('#saved-copy').click();
  await page.locator('#study-name').fill('New working name');
  await expect(page.locator('#saved-report')).toHaveCount(0);
  expect(await (await page.request.get('/api/studies/'+record.id+'/report')).text()).toBe(original);
  await report.setViewportSize({width:390,height:1000});
  const size=await report.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
  expect(size.scroll).toBeLessThanOrEqual(size.width+2);
  await testInfo.attach('narrow-study-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
});

test.afterEach(async({page},testInfo)=>{
  if(!page.isClosed())await testInfo.attach('final-page',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
