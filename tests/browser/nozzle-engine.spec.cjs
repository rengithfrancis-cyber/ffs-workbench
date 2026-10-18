const {test,expect,openExample,runCurrent,tab,saveSnapshot,fillInputs}=require('./fixtures.cjs');

test('nozzle corner cracks run in the main assessment, save, reopen and report with worked equations',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('nozzle');
  await expect(page.locator('#nozzle-options')).toBeVisible();
  await expect(page.locator('#crack-orientation')).toHaveCount(0);await expect(page.locator('#embedded-options')).toHaveCount(0);await expect(page.locator('#lbb-options')).toHaveCount(0);
  await expect(page.locator('#coefficient-mode')).toBeDisabled();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('#noz-method-note')).toContainText('kta');
  await expect(page.locator('label[for="base-constraint"]')).toContainText('Bisector');
  await tab(page,'Assessment');
  await fillInputs(page,[['inside_radius','30'],['thickness','1'],['depth','0.2'],['half_length','0.4']]);
  await expect(page.locator('label[for="depth"]')).toContainText('Corner crack radius');
  await expect(page.locator('label[for="pressure"]')).toContainText('not used');
  await tab(page,'Method & coefficients');
  for(const [k,v] of [['nozzle_thickness','0.8'],['nozzle_diameter','12'],['nominal_stress','15000'],['scf','2.5']])await page.locator(`#noz-opt-${k}`).fill(v);
  await page.locator('#noz-opt-stress_source').fill('Corner stress from a nozzle stress analysis (test)');
  const m=await runCurrent(page);
  expect(m.method).toBe('KNCC1');expect(m.component_geometry).toBe('nozzle');expect(m.points.map(p=>p.position)).toEqual(['base','edge']);
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.27');

  // KNCC2 with a cubic stress, saved and reported.
  await tab(page,'Method & coefficients');
  await page.locator('#noz-opt-loading').selectOption('cubic');
  await expect(page.locator('#edge-constraint')).toHaveCount(0);await expect(page.locator('#noz-opt-scf')).toHaveCount(0);
  await expect(page.locator('label[for="noz-opt-s1"]')).toContainText('psi/in');
  await page.locator('#noz-opt-s0').fill('30000');await page.locator('#noz-opt-s1').fill('-20000');
  const c=await runCurrent(page);
  expect(c.method).toBe('KNCC2');expect(c.points.map(p=>p.position)).toEqual(['base']);
  const saved=await saveSnapshot(page,'Nozzle cubic');
  expect(saved.request.nozzle.loading).toBe('cubic');expect(saved.request.nozzle.nozzle_diameter).toBe(12);
  await tab(page,'Assessment');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('9C.111');
  await expect(report.locator('body')).toContainText('Figure 9B.27');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await testInfo.attach('nozzle-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
  await report.close();

  // SI switch keeps Kr (σ1 converts as stress/length).
  await page.locator('#units').selectOption('SI');
  const cSI=await runCurrent(page);expect(cSI.fad.points[0].kr).toBeCloseTo(c.fad.points[0].kr,8);

  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#component-geometry')).toHaveValue('nozzle');await expect(page.locator('#noz-opt-loading')).toHaveValue('cubic');
  await expect(page.locator('#noz-opt-nozzle_diameter')).toHaveValue('12');
  await page.locator('#component-geometry').selectOption('embedded');await expect(page.locator('#embedded-options')).toBeVisible();
  await page.locator('#component-geometry').selectOption('cylinder');await expect(page.locator('#crack-orientation')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
