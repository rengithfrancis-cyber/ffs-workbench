const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');
const {randomUUID}=require('node:crypto');

async function full(page){
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');
  await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await page.locator('#interaction-mode').selectOption('table_9_3');
}

test('full pressure mode shows all influence factors and restores the example path',async({page},testInfo)=>{
  await openExample(page);const legacy=await runCurrent(page);
  await full(page);const result=await runCurrent(page);
  expect(result.pressure_solution.equation).toBe('9B.187');
  expect(result.pressure_solution.reference_stress.pb).toBe(.1375);
  expect(result.points[0].kp).toBeCloseTo(15.582586110802982,10);
  expect(result.lr).toBeGreaterThan(legacy.lr);
  await tab(page,'Calculation trace');
  await expect(page.locator('#view')).toContainText('Full Eq. 9B.187 uses G0–G4');
  await expect(page.locator('#view')).not.toContainText('n/a');
  await testInfo.attach('full-pressure-trace',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await tab(page,'Method & coefficients');
  await page.setViewportSize({width:390,height:844});
  await expect(page.locator('#pressure-sif-note')).toContainText('t/Ri < 1');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
  await testInfo.attach('full-pressure-method-narrow',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.locator('#pressure-sif').selectOption('example_g0');
  await page.locator('#coefficient-mode').selectOption('example');
  await page.locator('#interaction-mode').selectOption('published_example');
  const restored=await runCurrent(page);
  expect(restored.points).toEqual(legacy.points);expect(restored.fad).toEqual(legacy.fad);
});

test('returning to the G0 method drops the hidden manual A1 row',async({page})=>{
  await openExample(page);const legacy=await runCurrent(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('manual');
  await page.locator('#copy-coefficients').click();
  await page.locator('#coefficient-author').fill('Browser test analyst');
  await page.locator('#coefficient-source').fill('PTB-14 Example 9.5 coefficient row');
  await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await expect(page.locator('[aria-label="A1 coefficient 0"]')).toBeVisible();
  await page.locator('#pressure-sif').selectOption('example_g0');
  await expect(page.locator('[aria-label="A1 coefficient 0"]')).toHaveCount(0);
  const pending=page.waitForRequest(r=>r.method()==='POST'&&r.url().endsWith('/api/calculate'));
  const result=await runCurrent(page);const sent=(await pending).postDataJSON();
  expect(sent.pressure_sif).toBe('example_g0');expect(sent.coefficients.a1).toBeNull();
  expect(result.points.map(p=>p.kp)).toEqual(legacy.points.map(p=>p.kp));
});

test('heavy-wall full pressure uses Table 9C.2 in the editor trace and refuses a/t below the table',async({page},testInfo)=>{
  await openExample(page);await full(page);
  await tab(page,'Assessment');
  await page.locator('#inside_radius').fill('10');await page.locator('#thickness').fill('15');
  await page.locator('#depth').fill('6');await page.locator('#half_length').fill('24');
  const result=await runCurrent(page);
  expect(result.pressure_solution.reference_branch).toBe('heavy_wall_9c14');
  expect(result.pressure_solution.reference_stress.f_ref).toBe(1.09);
  expect(result.lr).toBeCloseTo(1.09*275/38000,14);
  await tab(page,'Calculation trace');
  await expect(page.locator('#view')).toContainText('9C.124, heavy-wall F_ref·p');
  await expect(page.locator('#view')).toContainText('Table 9C.2, internal crack');
  await testInfo.attach('heavy-wall-trace',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await tab(page,'Assessment');await page.locator('#depth').fill('2');await page.locator('#run').click();
  await expect(page.locator('#error')).toContainText('Applicability check not satisfied');
  await expect(page.locator('[data-check="coefficient_binding"]')).toHaveAttribute('data-status','not_satisfied');
  await expect(page.locator('[data-check="coefficient_binding"]')).toContainText('a/t = 0.133333 is outside Table 9C.2');
});

test('full pressure unit conversion and zero pressure use the paired branch',async({page})=>{
  await openExample(page);await full(page);const us=await runCurrent(page);
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');const si=await runCurrent(page);
  for(let i=0;i<2;i++)expect(si.fad.points[i].kr).toBeCloseTo(us.fad.points[i].kr,12);
  expect(si.lr).toBeCloseTo(us.lr,12);
  await page.locator('#pressure').fill('0');const zero=await runCurrent(page);
  expect(zero.lr).toBe(0);expect(zero.points.every(p=>p.kp===0)).toBe(true);
  expect(zero.fad.points.every(p=>p.xi===1)).toBe(true);
});

test('full pressure study manual dialog requires A1 from the selected case',async({page},testInfo)=>{
  await openExample(page);await full(page);await runCurrent(page);
  await tab(page,'Studies');await page.locator('#study-start').click();
  await page.locator('#study-variable').selectOption('depth');await page.locator('#study-values').fill('.21');await page.locator('#study-add-values').click();
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview')&&r.request().method()==='POST');
  await page.locator('#study-preview').click();const preview=await (await pending).json();
  const coefficients=preview.cases.find(c=>c.id==='depth-1').result.coefficient_provenance;
  // Change the main editor; the working study still carries its own full mode.
  await tab(page,'Method & coefficients');await page.locator('#pressure-sif').selectOption('example_g0');
  await tab(page,'Studies');await page.locator('[data-case-data="depth-1"]').click();
  await expect(page.locator('#study-data-a1')).toBeVisible();
  await expect(page.locator('#study-data-form')).toContainText('Full Eq. 9B.187');
  await page.locator('#study-data-a0').fill(coefficients.a0.join(' '));
  await page.locator('#study-data-source').fill('Synthetic copy for binding check');await page.locator('#study-data-author').fill('Browser test');
  await page.locator('#study-data-coefficients').click();
  await expect(page.locator('#study-data-dialog .dialog-error')).toContainText('A1 needs exactly 7');
  await page.locator('#study-data-a1').fill(coefficients.a1.join(' '));
  await page.locator('#study-data-coefficients').click();
  const next=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview')&&r.request().method()==='POST');
  await page.locator('#study-preview').click();const updated=await (await next).json();
  const entry=updated.cases.find(c=>c.id==='depth-1');expect(entry.status).toBe('calculated');
  expect(entry.result.pressure_solution.mode).toBe('equation_9b_187');
  expect(entry.result.coefficient_provenance.a1).toEqual(coefficients.a1);
  await testInfo.attach('full-pressure-manual-study',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});

test('full pressure saved study prints shell and heavy-wall evidence and blocks points outside Table 9C.2',async({page,context},testInfo)=>{
  await openExample(page);const catalog=await (await page.request.get('/api/catalog')).json();
  const example=catalog.examples.find(e=>e.id==='sample-9-5');
  const calculation={example_id:example.id,inputs:example.inputs,coefficients:{mode:'table_9b'},pressure_sif:'equation_9b_187',
    fad:{base_constraint:'plane_strain',edge_constraint:'plane_stress',interaction_mode:'table_9_3',lr_max:1}};
  const heavy=structuredClone(calculation);heavy.inputs.inside_radius=1;heavy.inputs.depth=0.1;
  const thick=structuredClone(calculation);thick.inputs.inside_radius=1;
  const study={name:'Full inside pressure, shell and heavy wall',cases:[{id:'full',label:'Full 9B.187',calculation},{id:'heavy',label:'Heavy wall below Table 9C.2',calculation:heavy},{id:'thick',label:'Heavy wall t/Ri = 1',calculation:thick}]};
  const preview=await (await page.request.post('/api/studies/preview',{data:study})).json();
  expect(preview.cases[1].status).toBe('blocked');expect(preview.cases[1].error.message).toContain('outside Table 9C.2');
  expect(preview.cases[2].status).toBe('calculated');expect(preview.cases[2].result.pressure_solution.reference_branch).toBe('heavy_wall_9c14');
  const response=await page.request.post('/api/studies',{data:{study,expected_study_hash:preview.study_hash,idempotency_key:randomUUID()}});
  expect(response.status()).toBe(201);const record=await response.json();
  const posts=[];context.on('request',r=>{if(r.method()==='POST')posts.push(r.url());});
  const report=await context.newPage();await report.goto(new URL('/api/studies/'+record.id+'/report',page.url()).href);
  await expect(report.locator('[data-case-id="full"]')).toContainText('Recorded full pressure solution');
  await expect(report.locator('[data-case-id="full"]')).toContainText('Bracket sum');
  await expect(report.locator('[data-case-id="heavy"]')).not.toContainText('Partial results');
  await expect(report.locator('[data-case-id="thick"]')).toContainText('Recorded Table 9C.2 lookup');
  await expect(report.locator('[data-case-id="thick"]')).toContainText('Heavy-wall geometry factor, F_ref (Table 9C.2)');
  await report.emulateMedia({media:'print'});
  const pdf=await report.pdf({path:testInfo.outputPath('full-pressure-study-report.pdf'),format:'A4',printBackground:true});
  await testInfo.attach('printed-full-pressure-study-report',{body:pdf,contentType:'application/pdf'});
  await testInfo.attach('full-pressure-study-archive',{body:Buffer.from(JSON.stringify(record,null,2)),contentType:'application/json'});
  expect(posts).toEqual([]);expect(await (await page.request.get('/api/studies/'+record.id)).json()).toEqual(record);
});
