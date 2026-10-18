const {test,expect,openExample,runCurrent,tab,saveSnapshot,fillInputs}=require('./fixtures.cjs');

test('embedded cracks run in the main assessment, save, reopen and report with worked equations',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('embedded');
  await tab(page,'Assessment');
  await fillInputs(page,[['inside_radius','20'],['thickness','1'],['depth','0.1'],['half_length','0.4']]);
  await tab(page,'Method & coefficients');
  await expect(page.locator('#embedded-options')).toBeVisible();
  await expect(page.locator('#crack-orientation')).toHaveCount(0);await expect(page.locator('#plate-options')).toHaveCount(0);await expect(page.locator('#lbb-options')).toHaveCount(0);
  await expect(page.locator('#coefficient-mode')).toBeDisabled();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('#emb-method-note')).toContainText('Eqs. 9B.72–9B.89');
  await expect(page.locator('#emb-method-note')).not.toContainText('EDR-');
  await expect(page.locator('label[for="base-constraint"]')).toContainText('Governing tip');
  await page.locator('#emb-opt-d1').fill('0.35');
  await page.locator('#emb-opt-membrane_stress').fill('10000');await page.locator('#emb-opt-bending_stress').fill('2000');
  await page.locator('#emb-opt-stress_source').fill('Embedded crack membrane and bending stress (test)');
  const ell=await runCurrent(page);
  expect(ell.method).toBe('KPECE1');expect(ell.component_geometry).toBe('embedded');expect(ell.points.map(p=>p.position)).toEqual(['base','edge']);
  expect(['A','B']).toContain(ell.embedded_solution.base_tip);
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.3(a)');
  await expect(page.locator('label[for="pressure"]')).toContainText('not used');
  await expect(page.locator('label[for="depth"]')).toContainText('half-height');

  // Infinite-length embedded crack in a cylinder (KCECCL), saved and reported.
  await tab(page,'Method & coefficients');
  await page.locator('#emb-opt-component').selectOption('cylinder');
  await page.locator('#emb-opt-orientation').selectOption('circumferential');
  await page.locator('#emb-opt-shape').selectOption('infinite');
  await expect(page.locator('#edge-constraint')).toHaveCount(0);await expect(page.locator('#emb-opt-membrane_stress')).toHaveCount(0);
  await page.locator('#emb-opt-d1').fill('0.6');await page.locator('#emb-opt-s0').fill('12000');
  const inf=await runCurrent(page);
  expect(inf.method).toBe('KCECCL');expect(inf.points.map(p=>p.position)).toEqual(['base']);
  const saved=await saveSnapshot(page,'Embedded cylinder');
  expect(saved.request.embedded.d1).toBe(0.6);expect(saved.request.embedded.orientation).toBe('circumferential');
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.3(b)');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('9C.35');
  await expect(report.locator('body')).toContainText('Figure 9B.3(b)');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await testInfo.attach('embedded-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
  await report.close();

  // SI switch keeps Kr.
  await page.locator('#units').selectOption('SI');
  const infSI=await runCurrent(page);expect(infSI.fad.points[0].kr).toBeCloseTo(inf.fad.points[0].kr,8);

  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#component-geometry')).toHaveValue('embedded');await expect(page.locator('#emb-opt-shape')).toHaveValue('infinite');
  await expect(page.locator('#emb-opt-d1')).toHaveValue('0.6');
  await page.locator('#component-geometry').selectOption('plate');await expect(page.locator('#plate-options')).toBeVisible();
  await page.locator('#component-geometry').selectOption('cylinder');await expect(page.locator('#crack-orientation')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
