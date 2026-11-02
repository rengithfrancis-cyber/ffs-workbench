const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

async function selectTable(page){
  await tab(page,'Method & coefficients');
  await page.locator('#interaction-mode').selectOption('table_9_3');
}

test('indexed toughness uses the recorded default cap and retains explicit overrides',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await tab(page,'Assessment');await page.locator('#temperature').fill('300');
  const result=await runCurrent(page);expect(result.material.toughness).toBe(100000);expect(result.material.cap_applied).toBe(true);
  await tab(page,'Material & stress');await expect(page.locator('#property-results')).toContainText('Unknown-chemistry default');
  await expect(page.locator('#property-results')).toContainText('Recorded cap 100 ksi√in');
  await testInfo.attach('indexed-default-cap',{body:await page.locator('#property-results').screenshot(),contentType:'image/png'});
  await page.locator('[data-reveal-field="upper_shelf_toughness"]').click();await page.locator('#property-upper_shelf_toughness').fill('150');   // 0.99.69: the default cap is shown, the override revealed
  const override=await runCurrent(page);expect(override.material.toughness).toBe(150000);
  expect(override.disposition).toBe('not_evaluated');
  await expect(page.locator('#property-results')).toContainText('User-supplied override');
});

test('automatic Table 9.3 is explicit, traceable, unit equivalent and handles zero primary stress',async({page},testInfo)=>{
  await openExample(page);await selectTable(page);
  const original=await runCurrent(page);
  expect(original.fad.points[0].xi).toBeCloseTo(1.1012178062089588,13);
  expect(original.fad.points[0].xi_lookup.source.publication_status).toBe('unverified');
  await expect(page.locator('#interaction-trace')).toContainText('publication status unverified');
  await tab(page,'Assessment');await page.locator('#pressure').fill('280');
  const changed=await runCurrent(page);expect(changed.fad.complete).toBe(true);
  expect(changed.fad.points[0].xi).not.toBe(original.fad.points[0].xi);
  await page.locator('#units').selectOption('SI');
  const si=await runCurrent(page);
  for(let i=0;i<2;i++)expect(si.fad.points[i].kr).toBeCloseTo(changed.fad.points[i].kr,12);
  await page.locator('#pressure').fill('0');const zero=await runCurrent(page);
  expect(zero.fad.complete).toBe(true);
  for(const point of zero.fad.points){expect(point.x).toBeNull();expect(point.phi).toBe(point.phi0);expect(point.xi_lookup).toBeUndefined();}
  await tab(page,'Method & coefficients');await page.locator('#interaction-mode').selectOption('manual');
  expect((await runCurrent(page)).fad.complete).toBe(false);
  await tab(page,'Reference library');await expect(page.locator('body')).toContainText('Standards and benchmarks');
  await expect(page.locator('body')).toContainText('Before production use');
  await testInfo.attach('registered-source-library',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});

test('automatic study saves lookup corners and prints archived provenance without recalculation',async({page,context},testInfo)=>{
  await openExample(page);await selectTable(page);
  await tab(page,'Studies');await page.locator('#study-start').click();
  await page.locator('#study-values').fill('280,350');await page.locator('#study-add-values').click();
  await page.locator('#study-variable').selectOption('depth');await page.locator('#study-values').fill('.21');await page.locator('#study-add-values').click();
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview')&&r.request().method()==='POST');
  await page.locator('#study-preview').click();const preview=await (await pending).json();
  expect(preview.summary.counts).toEqual({calculated:3,incomplete:0,blocked:1});
  await expect(page.locator('[data-result-case="pressure-1"]')).toHaveAttribute('data-status','calculated');
  await expect(page.locator('[data-result-case="depth-1"]')).toHaveAttribute('data-status','blocked');
  const saving=page.waitForResponse(r=>r.url().endsWith('/api/studies')&&r.request().method()==='POST');
  await page.locator('#study-save').click();const record=await (await saving).json();
  expect(record.preview).toEqual(preview);
  await page.locator(`[data-saved-open="${record.id}"]`).click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',record.id);
  const posts=[];context.on('request',r=>{if(r.method()==='POST')posts.push(r.url());});
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#saved-report').click()]);
  await expect(report.locator('body')).toContainText('Recorded Table 9.3 lookup');
  await expect(report.locator('body')).toContainText('Corner Lr');
  await expect(report.locator('body')).toContainText(preview.cases[0].result.fad.points[0].xi_lookup.dataset_sha256);
  await expect(report.locator('body')).toContainText('FOR ASME COMMITTEE USE ONLY');
  await report.emulateMedia({media:'print'});
  const pdf=await report.pdf({path:testInfo.outputPath('automatic-study-report.pdf'),format:'A4',printBackground:true});
  await testInfo.attach('printed-automatic-study-report',{body:pdf,contentType:'application/pdf'});
  await testInfo.attach('automatic-study-archive',{body:Buffer.from(JSON.stringify(record,null,2)),contentType:'application/json'});
  expect(posts).toEqual([]);
  expect(await (await page.request.get('/api/studies/'+record.id)).json()).toEqual(record);
});

test('new interaction mode preserves outside restrictions and enforces source geometry bounds',async({page})=>{
  await openExample(page,'demethanizer-cd1-2');await selectTable(page);const first=await runCurrent(page);
  await tab(page,'Assessment');await expect(page.locator('#depth')).toHaveAttribute('readonly','');
  await expect(page.locator('#pressure')).toBeDisabled();await expect(page.locator('#pressure-unused')).toContainText('keeps its source primary polynomial');   // 0.92.1: greyed out
  const changed=await runCurrent(page);expect(changed.primary_loading.crack_face_pressure).toBe(0);
  expect(changed.fad.points).toEqual(first.fad.points);
  expect(changed.applicability.checks.find(c=>c.id==='outside_coordinate_source').status).toBe('requires_review');
  await openExample(page);await selectTable(page);await page.locator('#coefficient-mode').selectOption('manual');
  await page.locator('#copy-coefficients').click();await page.locator('#coefficient-author').fill('Synthetic browser check');
  await page.locator('#coefficient-source').fill('Original rows for domain rejection test only');
  await tab(page,'Assessment');await page.locator('#depth').fill('.81');await tab(page,'Method & coefficients');
  await page.locator('#bind-geometry').click();await page.locator('#run').click();
  await expect(page.locator('[data-check="coefficient_binding"]')).toHaveAttribute('data-status','not_satisfied');
  await expect(page.locator('[data-check="coefficient_binding"]')).toContainText('2021 cylinder domain');
});
