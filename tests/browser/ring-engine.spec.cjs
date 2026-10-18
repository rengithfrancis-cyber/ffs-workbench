const {test,expect,openExample,runCurrent,tab,saveSnapshot,fillInputs}=require('./fixtures.cjs');

test('ring-stiffened cylinder cracks run in the main assessment, save, reopen and report with worked equations',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('ring');
  await expect(page.locator('#ring-options')).toBeVisible();
  await expect(page.locator('#crack-orientation')).toHaveCount(0);await expect(page.locator('#bar-options')).toHaveCount(0);await expect(page.locator('#lbb-options')).toHaveCount(0);
  await expect(page.locator('#coefficient-mode')).toBeDisabled();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('#rng-method-note')).toContainText('Table 9B.21');
  await expect(page.locator('label[for="base-constraint"]')).toContainText('Crack-front (360°)');
  await expect(page.locator('#edge-constraint')).toHaveCount(0);
  await tab(page,'Assessment');
  await fillInputs(page,[['inside_radius','50'],['thickness','1'],['depth','0.4'],['half_length','0.4'],['pressure','100']]);
  await expect(page.locator('label[for="pressure"]')).toContainText('K = pMp');
  await expect(page.locator('label[for="half_length"]')).toContainText('unused');
  await tab(page,'Method & coefficients');
  for(const [k,v] of [['ring_area','4'],['stress_id','3000'],['stress_od','1500']])await page.locator(`#rng-opt-${k}`).fill(v);
  await page.locator('#rng-opt-stress_source').fill('Ring surface stresses from the shell analysis (test)');
  const one=await runCurrent(page);
  expect(one.method).toBe('KRCSCCL1');expect(one.component_geometry).toBe('ring');expect(one.points.map(p=>p.position)).toEqual(['base']);
  await expect(page.locator('#subtitle')).toContainText('KRCSCCL1');   // the header names the active method, not the template's (0.56.1)
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.28(a)');

  // Both toes, saved and reported.
  await tab(page,'Method & coefficients');
  await page.locator('#rng-opt-cracks').selectOption('both');
  const both=await runCurrent(page);
  expect(both.method).toBe('KRCSCCL2');expect(both.ring_solution.points[0].mp).toBeLessThan(one.ring_solution.points[0].mp);
  const saved=await saveSnapshot(page,'Ring both toes');
  expect(saved.request.ring.cracks).toBe('both');expect(saved.request.ring.ring_area).toBe(4);
  await tab(page,'Assessment');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('9C.114');
  await expect(report.locator('body')).toContainText('Figure 9B.28(a)');
  await expect(report.locator('body')).toContainText('Table 9B.21 Interpolation Corners');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await testInfo.attach('ring-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
  await report.close();

  // SI switch keeps Kr (Ar converts as area).
  await page.locator('#units').selectOption('SI');
  const bothSI=await runCurrent(page);expect(bothSI.fad.points[0].kr).toBeCloseTo(both.fad.points[0].kr,8);

  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#component-geometry')).toHaveValue('ring');await expect(page.locator('#rng-opt-cracks')).toHaveValue('both');
  await expect(page.locator('#rng-opt-ring_area')).toHaveValue('4');
  await page.locator('#component-geometry').selectOption('bar');await expect(page.locator('#bar-options')).toBeVisible();
  await page.locator('#component-geometry').selectOption('cylinder');await expect(page.locator('#crack-orientation')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
