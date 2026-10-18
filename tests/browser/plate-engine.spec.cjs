const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('plate cracks run in the main assessment, save, reopen and report with worked equations',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await expect(page.locator('#plate-options')).toBeVisible();
  await expect(page.locator('#crack-orientation')).toHaveCount(0);await expect(page.locator('#sphere-options')).toHaveCount(0);await expect(page.locator('#lbb-options')).toHaveCount(0);
  await expect(page.locator('#coefficient-mode')).toBeDisabled();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('#plt-method-note')).toContainText('Newman–Raju');
  await page.locator('#plt-opt-membrane_stress').fill('12000');await page.locator('#plt-opt-bending_stress').fill('2000');
  await page.locator('#plt-opt-half_width').fill('8');
  await page.locator('#plt-opt-stress_source').fill('Plate membrane and bending stress (test)');
  const semi=await runCurrent(page);
  expect(semi.method).toBe('KPSCE1');expect(semi.component_geometry).toBe('plate');expect(semi.points.map(p=>p.position)).toEqual(['base','edge']);
  expect(semi.plate_solution.reference_stress.restraint).toBe('pin_jointed');
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.2(a)');
  await expect(page.locator('label[for="pressure"]')).toContainText('not used');

  // Through-wall plate crack (KPTC), saved and reported.
  await tab(page,'Method & coefficients');
  await page.locator('#plt-opt-shape').selectOption('through_wall');
  await expect(page.locator('#plt-opt-restraint')).toHaveCount(0);await expect(page.locator('#edge-constraint')).toHaveCount(0);
  await expect(page.locator('label[for="base-constraint"]')).toContainText('Crack-tip');
  const tw=await runCurrent(page);
  expect(tw.method).toBe('KPTC');expect(tw.points.map(p=>p.location)).toEqual(['crack_tip']);
  const saved=await saveSnapshot(page,'Plate through-wall');
  expect(saved.request.plate.half_width).toBe(8);
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.1');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Reference Stress Solution, 9C.3.1');
  await expect(report.locator('body')).toContainText('Figure 9B.1');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await testInfo.attach('plate-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
  await report.close();

  // Infinite-length crack with a polynomial; SI switch keeps Kr.
  await tab(page,'Method & coefficients');
  await page.locator('#plt-opt-shape').selectOption('infinite');
  await page.locator('#plt-opt-s0').fill('12000');
  const inf=await runCurrent(page);expect(inf.method).toBe('KPSCL1');
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  const infSI=await runCurrent(page);expect(infSI.fad.points[0].kr).toBeCloseTo(inf.fad.points[0].kr,8);

  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#component-geometry')).toHaveValue('plate');await expect(page.locator('#plt-opt-shape')).toHaveValue('through_wall');
  await expect(page.locator('#plt-opt-half_width')).toHaveValue('8');
  await page.locator('#component-geometry').selectOption('sphere');await expect(page.locator('#sphere-options')).toBeVisible();
  await page.locator('#component-geometry').selectOption('cylinder');await expect(page.locator('#crack-orientation')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
