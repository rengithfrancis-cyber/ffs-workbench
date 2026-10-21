const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('Annex 9H: the constraint adjustment on a Master Curve toughness raises Kmat, is saved with its steps and printed',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('master_curve');
  await page.locator('#property-reference_temperature').fill('0');
  await page.locator('#property-material-reference_source').fill('ASTM E1921 report (test)');
  await page.locator('#property-material-applicability_note').fill('Ferritic plate (test)');
  await runCurrent(page);
  const plain=await page.evaluate(()=>document.querySelector('#property-results')?.textContent||'');
  await page.locator('[data-c9h-add]').click();
  await page.locator('[data-c9h="material_note"]').fill('SA-516-70 in the transition region (test)');
  await page.locator('[data-c9h="linearity_note"]').fill('Membrane hoop stress (test)');
  // 0.99.12 (Codex R-20): the example's primary K comes from pressure, so 9H needs the primary stress linearisation supplied with its basis.
  await page.locator('[data-c9h="primary_membrane"]').fill('17000');await page.locator('[data-c9h="primary_bending"]').fill('300');
  await page.locator('[data-c9h="primary_basis"]').fill('Hoop stress p·Ri/t with p/2 bending, linearised over the depth (test)');
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Annex 9H');
  const c9=saved.result.material.constraint_9h;
  expect(c9.delta_t0).toBeLessThan(0);
  expect(c9.table).toContain('9H.3');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Constraint-Modified Toughness, Annex 9H');
  await expect(report.locator('body')).toContainText('Toughness raised by the Annex 9H constraint adjustment');
  await report.close();
  expect(plain.length).toBeGreaterThan(0);
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
