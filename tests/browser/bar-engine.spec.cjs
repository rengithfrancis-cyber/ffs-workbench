const {test,expect,openExample,runCurrent,tab,saveSnapshot,fillInputs}=require('./fixtures.cjs');

test('round bar and bolt cracks run in the main assessment, save, reopen and report with worked equations',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('bar');
  await expect(page.locator('#bar-options')).toBeVisible();
  await expect(page.locator('#crack-orientation')).toHaveCount(0);await expect(page.locator('#nozzle-options')).toHaveCount(0);await expect(page.locator('#lbb-options')).toHaveCount(0);
  await expect(page.locator('#coefficient-mode')).toBeDisabled();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('#edge-constraint')).toHaveCount(0);
  await tab(page,'Assessment');
  await fillInputs(page,[['thickness','2'],['depth','0.4'],['half_length','0.4']]);
  await expect(page.locator('label[for="thickness"]')).toContainText('Bar diameter');
  await expect(page.locator('label[for="pressure"]')).toContainText('not used');
  await tab(page,'Method & coefficients');
  await page.locator('#bar-opt-membrane_stress').fill('20000');await page.locator('#bar-opt-bending_stress').fill('5000');
  await page.locator('#bar-opt-stress_source').fill('Bar tension and bending (test)');
  const s1=await runCurrent(page);
  expect(s1.method).toBe('KBSCS');expect(s1.component_geometry).toBe('bar');expect(s1.points.map(p=>p.position)).toEqual(['base']);
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.31');

  // Bolt from F and M, saved and reported.
  await page.locator('#depth').fill('0.3');
  await tab(page,'Method & coefficients');
  await page.locator('#bar-opt-shape').selectOption('bolt');await page.locator('#bar-opt-loading').selectOption('force_moment');
  await expect(page.locator('label[for="bar-opt-axial_force"]')).toContainText('Rth');
  await page.locator('#bar-opt-axial_force').fill('50000');await page.locator('#bar-opt-bending_moment').fill('8000');
  const b=await runCurrent(page);
  expect(b.method).toBe('KBSC');expect(b.bar_solution.membrane_stress).toBeCloseTo(50000/Math.PI,6);
  const saved=await saveSnapshot(page,'Bolt thread root');
  expect(saved.request.bar.shape).toBe('bolt');expect(saved.request.bar.axial_force).toBe(50000);
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.32');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('9C.121');
  await expect(report.locator('body')).toContainText('Figure 9B.32');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await testInfo.attach('bar-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
  await report.close();

  // SI switch keeps Kr (force and moment convert too).
  await page.locator('#units').selectOption('SI');
  const bSI=await runCurrent(page);expect(bSI.fad.points[0].kr).toBeCloseTo(b.fad.points[0].kr,8);

  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#component-geometry')).toHaveValue('bar');await expect(page.locator('#bar-opt-shape')).toHaveValue('bolt');
  await expect(page.locator('#bar-opt-axial_force')).toHaveValue('50000');
  await page.locator('#component-geometry').selectOption('nozzle');await expect(page.locator('#nozzle-options')).toBeVisible();
  await page.locator('#component-geometry').selectOption('cylinder');await expect(page.locator('#crack-orientation')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
