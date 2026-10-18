const {test,expect,openExample,runCurrent,tab,saveSnapshot,reloadToExample} = require('./fixtures.cjs');

test('outside reproduction enforces fixed source inputs and surface-specific methods',async({page})=>{
  await openExample(page,'demethanizer-cd1-2');
  await expect(page.locator('#flaw-figure-card .geometry-meta')).toContainText('outside surface');
  await expect(page.locator('#flaw-figure svg')).toHaveAttribute('aria-label',/outside surface/);
  await expect(page.locator('#inputs-form')).toContainText('Crack-face pressure pc = 0');
  for(const id of ['inside_radius','thickness','depth','half_length','stress_0','stress_4'])
    await expect(page.locator('#'+id)).toHaveAttribute('readonly','');
  const original=await runCurrent(page);
  await page.locator('#pressure').fill('800');
  const changed=await runCurrent(page);
  expect(changed.points).toEqual(original.points);expect(changed.lr).toBe(original.lr);
  expect(changed.fad.complete).toBe(false);
  expect(changed.primary_loading.crack_face_pressure).toBe(0);
  await page.locator('#pressure').fill('500');
  await tab(page,'Material & stress');
  await expect(page.locator('#residual-mode option[value="polynomial"]')).toBeDisabled();
  await expect(page.locator('#residual-mode option[value="weld_9_5"]')).toBeDisabled();
  await expect(page.locator('#secondary-mode option[value="polynomial"]')).toBeDisabled();
  await tab(page,'Applicability');await page.locator('#example-declarations').click();
  await expect(page.locator('#declare-crack_surface')).toHaveValue('outside');
  await expect(page.locator('#declare-stress_coordinate')).toHaveValue('source_report_polynomial');
  await runCurrent(page);
  await expect(page.locator('[data-check="outside_coordinate_source"]')).toHaveAttribute('data-status','requires_review');
  await tab(page,'Method & coefficients');
  await expect(page.locator('#view')).toContainText('Table 9B.13');
  await page.locator('#coefficient-mode').selectOption('manual');
  await page.locator('#copy-coefficients').click();await page.locator('#coefficient-author').fill('Browser reviewer');
  const manual=await runCurrent(page);
  expect(manual.coefficient_provenance.surface).toBe('outside');
  expect(manual.points).toEqual(original.points);expect(manual.fad.complete).toBe(false);
  await tab(page,'Assessment');await expect(page.locator('#depth')).toHaveAttribute('readonly','');
  await page.setViewportSize({width:390,height:1000});
  const size=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
  expect(size.scroll).toBeLessThanOrEqual(size.width+2);
});

test('outside saved report and study retain the reported basis after reopening',async({page,context},testInfo)=>{
  await openExample(page,'demethanizer-ab1-2');
  const saved=await saveSnapshot(page,'AB1-2 outside source reproduction');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#report').click()]);
  await expect(report.locator('body')).toContainText('physical coordinate origin unverified');
  await expect(report.locator('body')).toContainText('Crack-face pressure is zero');
  await expect(report.locator('body')).toContainText('9B.13');
  await expect(report.locator('body')).not.toContainText('All polynomial coordinates start at the inside surface');
  await report.emulateMedia({media:'print'});
  const pdf=await report.pdf({path:testInfo.outputPath('outside-report.pdf'),format:'A4',printBackground:true});
  await testInfo.attach('printed-outside-report',{body:pdf,contentType:'application/pdf'});
  await tab(page,'Studies');await page.locator('#study-start').click();
  await page.locator('#study-variable').selectOption('temperature');await page.locator('#study-values').fill('-140');
  await page.locator('#study-add-values').click();
  await page.locator('#study-preview').click();
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','current');
  const response=page.waitForResponse(r=>r.url().endsWith('/api/studies')&&r.request().method()==='POST');
  await page.locator('#study-save').click();const record=await (await response).json();
  expect(record.preview.cases[0].result.primary_loading).toEqual(saved.result.primary_loading);
  await expect(page.locator('#study-state-chip')).toContainText('SAVED ·');
  await reloadToExample(page);
  const calculations=[];
  page.on('request',r=>{if(r.method()==='POST'&&/\/api\/(calculate|studies\/preview)$/.test(r.url()))calculations.push(r.url());});
  await tab(page,'Studies');await page.locator(`[data-saved-open="${record.id}"]`).click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',record.id);
  await expect(page.locator('#saved-record')).toContainText('SAVED IMMUTABLE STUDY');
  expect(calculations).toEqual([]);
  expect(await (await page.request.get('/api/studies/'+record.id)).json()).toEqual(record);
});

test.afterEach(async({page},testInfo)=>{
  if(!page.isClosed())await testInfo.attach('final-page',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
