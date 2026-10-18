const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('Annex 9F/9D levers: a Master Curve arrest shift with hydrogen and a redundancy cut-off are entered, run, saved and printed with their basis',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  // Figure 9.19 note 3: C-Mn class, then the redundancy extension
  await page.locator('#lr-max-basis').selectOption('c_mn');
  await page.locator('#cutoff-source').fill('SA-516-70 plate (test)');
  await page.locator('[data-lever-add="red"]').click();
  await page.locator('[data-red-path="lr_max"]').fill('1.6');
  await page.locator('[data-red-path="collapse_basis"]').fill('Limit analysis of the stiffened shell (test)');
  await page.locator('[data-red-path="constraint_note"]').fill('Upper-shelf temperature (test)');
  // Master Curve with crack-arrest and hydrogen adjustments
  await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('master_curve');
  await page.locator('#property-reference_temperature').fill('0');
  await page.locator('#property-material-reference_source').fill('ASTM E1921 report (test)');
  await page.locator('#property-material-applicability_note').fill('Ferritic plate (test)');
  await page.locator('[data-lever-add="t0"]').click();
  await page.locator('[data-lever-path="loading_rate"]').selectOption('arrest');
  await page.locator('[data-lever-toggle="hydrogen"]').check();
  await page.locator('[data-lever-path="hydrogen.concentration_ppm"]').fill('3');
  await page.locator('[data-lever-path="basis"]').fill('Hydrogen service, crack-arrest check (test)');
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Levers');
  expect(saved.result.fad.lr_max_assessment).toBe(1.6);
  const adj=saved.result.material.t0_adjustment;
  expect(adj.loading_rate).toBe('arrest');expect(adj.t0_used).toBeGreaterThan(90);
  expect(saved.request.material.t0_adjustments.hydrogen.material).toBe('2.25cr_1mo');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Master Curve T0 Adjustments (9F.4.5–9F.4.7)');
  await expect(report.locator('body')).toContainText('Figure 9.19 note 3');
  await expect(report.locator('body')).toContainText('Lr cut-off extended for a redundant structure');
  await report.close();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
