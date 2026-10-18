const {test,expect,openExample,runCurrent,tab,saveSnapshot,fillInputs}=require('./fixtures.cjs');

test('fillet-weld tee-joint cracks run in the main assessment, save, reopen and report with worked equations',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('fillet');
  await expect(page.locator('#fillet-options')).toBeVisible();
  await expect(page.locator('#crack-orientation')).toHaveCount(0);await expect(page.locator('#ring-options')).toHaveCount(0);await expect(page.locator('#lbb-options')).toHaveCount(0);
  await expect(page.locator('#coefficient-mode')).toBeDisabled();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('#fwj-method-note')).toContainText('Table 9B.22');
  await expect(page.locator('#subtitle')).toContainText('KFWSCE1');
  await expect(page.locator('label[for="base-constraint"]')).toContainText('Deepest-point (source B)');
  await tab(page,'Assessment');
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.05'],['half_length','0.3']]);
  await expect(page.locator('label[for="pressure"]')).toContainText('not used');
  await tab(page,'Method & coefficients');
  for(const [k,v] of [['weld_toe_radius','0.03'],['weld_angle_degrees','45'],['attachment_length','1'],['membrane_stress','15000'],['bending_stress','5000']])await page.locator(`#fwj-opt-${k}`).fill(v);
  await page.locator('#fwj-opt-stress_source').fill('Joint stresses from a hand calculation (test)');
  const shallow=await runCurrent(page);
  expect(shallow.method).toBe('KFWSCE1');expect(shallow.component_geometry).toBe('fillet');expect(shallow.points.map(p=>p.position)).toEqual(['base','edge']);
  expect(shallow.fillet_solution.points[1].mkm.mk).toBeGreaterThan(1.5);
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.33');

  // Saved and reported.
  const saved=await saveSnapshot(page,'Fillet toe crack');
  expect(saved.request.fillet.weld_toe_radius).toBe(0.03);expect(saved.request.fillet.weld_angle_degrees).toBe(45);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('9B.250');
  await expect(report.locator('body')).toContainText('Figure 9B.33');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await testInfo.attach('fillet-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
  await report.close();

  // SI switch keeps Kr.
  await page.locator('#units').selectOption('SI');
  const shallowSI=await runCurrent(page);expect(shallowSI.fad.points[0].kr).toBeCloseTo(shallow.fad.points[0].kr,8);

  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#component-geometry')).toHaveValue('fillet');await expect(page.locator('#fwj-opt-weld_angle_degrees')).toHaveValue('45');
  await page.locator('#component-geometry').selectOption('ring');await expect(page.locator('#ring-options')).toBeVisible();
  await page.locator('#component-geometry').selectOption('cylinder');await expect(page.locator('#crack-orientation')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
