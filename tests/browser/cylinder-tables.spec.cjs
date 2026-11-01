const {readFile}=require('node:fs/promises');
const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

async function automatic(page,{interaction=true}={}){
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');
  if(interaction)await page.locator('#interaction-mode').selectOption('table_9_3');
}

test('automatic cylinder coefficients follow inside geometry and preserve US SI results',async({page},testInfo)=>{
  await openExample(page);await automatic(page);
  const original=await runCurrent(page);
  expect(original.coefficient_provenance.lookup.table).toBe('9B.12');
  expect(original.coefficient_provenance.lookup.corners).toHaveLength(1);
  await tab(page,'Assessment');await expect(page.locator('#depth')).toBeEditable();await page.locator('#depth').fill('.3');
  const changed=await runCurrent(page);
  expect(changed.fad.complete).toBe(true);expect(changed.disposition).toBe('not_evaluated');
  expect(changed.coefficient_provenance.a0).not.toEqual(original.coefficient_provenance.a0);
  await tab(page,'Method & coefficients');await page.locator('#coefficient-lookup summary').click();
  await expect(page.locator('#coefficient-lookup')).toContainText(changed.coefficient_provenance.lookup.dataset_sha256);
  await expect(page.locator('#coefficient-lookup')).toContainText('unverified');
  await testInfo.attach('cylinder-lookup-desktop',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  const lookupMeta=page.locator('#coefficient-lookup .coefficient-lookup-meta');
  await expect(lookupMeta).toContainText(changed.coefficient_provenance.lookup.dataset_sha256);
  expect(await lookupMeta.evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
  await testInfo.attach('cylinder-lookup-narrow',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.locator('#lr-max').fill('1');await expect(page.locator('#coefficient-lookup')).toHaveCount(0);
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  const si=await runCurrent(page);
  for(let i=0;i<2;i++)expect(si.fad.points[i].kr).toBeCloseTo(changed.fad.points[i].kr,12);
});

test('outside automatic table stays surface bound with fixed geometry and zero crack face pressure',async({page},testInfo)=>{
  await openExample(page,'demethanizer-cd1-2');await automatic(page);
  const first=await runCurrent(page);
  expect(first.coefficient_provenance.lookup.table).toBe('9B.13');
  expect(first.coefficient_provenance.lookup.surface).toBe('outside');
  await tab(page,'Assessment');await expect(page.locator('#depth')).toHaveAttribute('readonly','');
  await expect(page.locator('#pressure')).toBeDisabled();const changed=await runCurrent(page);   // 0.92.1: greyed out in table mode
  expect(changed.primary_loading.crack_face_pressure).toBe(0);expect(changed.fad.points).toEqual(first.fad.points);
  expect(changed.applicability.checks.find(c=>c.id==='outside_coordinate_source').status).toBe('requires_review');
  await tab(page,'Method & coefficients');await page.locator('#coefficient-lookup summary').click();
  await testInfo.attach('outside-cylinder-lookup',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  const catalog=await (await page.request.get('/api/catalog')).json();
  const example=catalog.examples.find(e=>e.id==='demethanizer-cd1-2');
  const request={example_id:'demethanizer-cd1-2',inputs:example.inputs,coefficients:{mode:'table_9b'}};
  request.inputs.depth+=.01;
  const rejection=await page.request.post('/api/calculate',{data:request});expect(rejection.status()).toBe(422);
  expect(await rejection.text()).toContain('original geometry');
});

test('automatic coefficient depth study archives corners and prints without recalculating',async({page,context},testInfo)=>{
  await openExample(page);await automatic(page);await runCurrent(page);
  await tab(page,'Studies');await page.locator('#study-start').click();
  await page.locator('#study-variable').selectOption('depth');
  await page.locator('#study-values').fill('.21,.25,.81');await page.locator('#study-add-values').click();
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview')&&r.request().method()==='POST');
  await page.locator('#study-preview').click();const preview=await (await pending).json();
  expect(preview.summary.counts).toEqual({calculated:3,incomplete:0,blocked:1});
  expect(preview.cases[1].result.coefficient_provenance.lookup.corners).toHaveLength(4);
  await expect(page.locator('[data-result-case="depth-3"]')).toHaveAttribute('data-status','blocked');
  const saving=page.waitForResponse(r=>r.url().endsWith('/api/studies')&&r.request().method()==='POST');
  await page.locator('#study-save').click();const record=await (await saving).json();expect(record.preview).toEqual(preview);
  await page.locator(`[data-saved-open="${record.id}"]`).click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',record.id);
  const posts=[];context.on('request',r=>{if(r.method()==='POST')posts.push(r.url());});
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#saved-report').click()]);
  await expect(report.locator('body')).toContainText('Recorded cylinder coefficient lookup');
  await expect(report.locator('body')).toContainText('Coefficient corner 4');
  await expect(report.locator('body')).toContainText('599–615 (table range)');
  await expect(report.locator('body')).toContainText(preview.cases[1].result.coefficient_provenance.lookup.dataset_sha256);
  await report.emulateMedia({media:'print'});
  const pdf=await report.pdf({path:testInfo.outputPath('cylinder-coefficients-study-report.pdf'),format:'A4',printBackground:true});
  await testInfo.attach('printed-cylinder-coefficients-study-report',{body:pdf,contentType:'application/pdf'});
  await testInfo.attach('cylinder-coefficients-study-archive',{body:Buffer.from(JSON.stringify(record,null,2)),contentType:'application/json'});
  expect(posts).toEqual([]);
  expect(await (await page.request.get('/api/studies/'+record.id)).json()).toEqual(record);
});

test('automatic coefficients cannot reuse published xi and source mode remains explicit',async({page})=>{
  await openExample(page);const original=await runCurrent(page);
  await automatic(page,{interaction:false});
  const pending=await runCurrent(page);expect(pending.fad.complete).toBe(false);
  expect(pending.fad.points.every(p=>p.xi===null)).toBe(true);
  await page.locator('#interaction-mode').selectOption('table_9_3');expect((await runCurrent(page)).fad.complete).toBe(true);
  await page.locator('#coefficient-mode').selectOption('example');
  await page.locator('#interaction-mode').selectOption('published_example');
  const restored=await runCurrent(page);expect(restored.points).toEqual(original.points);expect(restored.fad).toEqual(original.fad);
  await expect(page.locator('#coefficient-lookup')).toHaveCount(0);
});

test('complete A F inventory lists all solution identifiers and downloads the source backlog',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Reference library');
  const panel=page.locator('#coverage-inventory');
  await expect(panel.locator('[data-inventory-area]')).toHaveCount(7);
  await expect(panel).toContainText('1652 SOURCE ITEMS');
  await panel.locator('summary').click();await expect(panel.locator('[data-solution]')).toHaveCount(101);
  await expect(panel.locator('[data-solution="KCSCLE1"]')).toContainText('implemented pending review');await expect(panel.locator('[data-solution="KCSCLE1"]')).toContainText('EDR-H75');   // 0.99.36: whole crack front; 0.99.41 (R-54): partial while plan P3 was open; 0.99.60 (EDR-H97): P3 delivered
  await expect(panel.locator('[data-solution="KCSCLE1"]')).toContainText('a/c <= 2.0');
  await expect(panel.locator('[data-solution="RPHTC1"]')).toContainText('implemented pending review');   // 0.99.23 (EDR-H62): families reconciled
  await expect(panel).toContainText('Equation-level mapping');
  const downloaded=page.waitForEvent('download');await page.locator('#coverage-export').click();
  const download=await downloaded;expect(download.suggestedFilename()).toBe('part9-af-coverage-2021.json');
  const inventory=JSON.parse(await readFile(await download.path(),'utf8'));
  expect(inventory.entries).toHaveLength(1652);expect(inventory.qualification_status).toBe('no_complete_assessment_method_qualified');
  const clauses=new Map(inventory.entries.filter(r=>r.kind==='clause').map(r=>[r.source_id,r]));
  for(const id of ['9.8.3','9.8.4'])expect(clauses.get(id).implementation_status).toBe('implemented_pending_review');
  // 0.16.0 maps 9.2.2 and 9.4.3.1 to their own eligibility checks; 0.99.15 completes 9.2.2 (EDR-H54).
  expect(clauses.get('9.4.3.1').implementation_status).toBe('implemented_pending_review');   // 0.99.34 (EDR-H73): literal Level 2 policy
  expect(clauses.get('9.4.3.2').implementation_status).toBe('implemented_pending_review');
  expect(clauses.get('9.2.2').implementation_status).toBe('implemented_pending_review');
  for(const [id,pages] of [['9B.14.3',[567]],['9B.5',[545]],['9F.4.7.2',[893]]])expect(clauses.get(id).pdf_pages).toEqual(pages);
  const rows=await (await page.request.get('/api/coverage?area=9F&kind=equation&limit=200')).json();expect(rows.total).toBe(178);
  await panel.locator('summary').click();
  await testInfo.attach('af-inventory-desktop',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  await testInfo.attach('af-inventory-narrow',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
