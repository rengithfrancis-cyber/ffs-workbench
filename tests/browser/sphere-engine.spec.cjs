const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('sphere cracks run in the main assessment, save, reopen and report with worked equations',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('sphere');
  await expect(page.locator('#sphere-options')).toBeVisible();
  await expect(page.locator('#crack-orientation')).toHaveCount(0);await expect(page.locator('#crack-type')).toHaveCount(0);await expect(page.locator('#lbb-options')).toHaveCount(0);
  await expect(page.locator('#coefficient-mode')).toBeDisabled();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('#sph-method-note')).toContainText('Table 9B.19');
  await expect(page.locator('label[for="edge-constraint"]')).toContainText('Surface-point');
  const semi=await runCurrent(page);
  expect(semi.method).toBe('KSSCCE1');expect(semi.component_geometry).toBe('sphere');expect(semi.points.map(p=>p.position)).toEqual(['base','edge']);
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.23');
  await expect(page.locator('#depth')).not.toHaveAttribute('readonly',/.*/);

  // Through-wall with membrane and bending stress (KSTC, Eq. 9B.203).
  await tab(page,'Method & coefficients');
  await page.locator('#sph-opt-shape').selectOption('through_wall');
  await expect(page.locator('#sph-opt-loading')).toHaveValue('pressure');
  await page.locator('#sph-opt-loading').selectOption('membrane_bending');
  await page.locator('#sph-opt-membrane_stress').fill('16000');await page.locator('#sph-opt-bending_stress').fill('500');
  await page.locator('#sph-opt-stress_source').fill('Shell stress from the vessel FEA (test)');
  await expect(page.locator('label[for="base-constraint"]')).toContainText('Inside-surface');
  const tw=await runCurrent(page);
  expect(tw.method).toBe('KSTC');expect(tw.points.map(p=>p.location)).toEqual(['inside_surface','outside_surface']);
  const saved=await saveSnapshot(page,'Sphere through-wall');
  expect(saved.request.sphere.loading).toBe('membrane_bending');
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.21');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Reference Stress Solution, 9C.6.1');
  await expect(report.locator('body')).toContainText('Figure 9B.21');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await testInfo.attach('sphere-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
  await report.close();

  // 360° outside crack; SI switch keeps Kr.
  await tab(page,'Method & coefficients');
  await page.locator('#sph-opt-shape').selectOption('360');await page.locator('#sph-opt-surface').selectOption('outside');await page.locator('#sph-opt-loading').selectOption('pressure');
  await expect(page.locator('#edge-constraint')).toHaveCount(0);
  const ring=await runCurrent(page);expect(ring.method).toBe('KSSCCL1');
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  const ringSI=await runCurrent(page);expect(ringSI.fad.points[0].kr).toBeCloseTo(ring.fad.points[0].kr,8);

  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#component-geometry')).toHaveValue('sphere');await expect(page.locator('#sph-opt-shape')).toHaveValue('through_wall');
  await expect(page.locator('#sph-opt-membrane_stress')).toHaveValue('16000');
  await page.locator('#component-geometry').selectOption('cylinder');await expect(page.locator('#crack-orientation')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
