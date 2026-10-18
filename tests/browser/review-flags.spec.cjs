const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('review flags: the Basis tab lists the STEP inputs without a recorded basis, a sourced uniform residual clears its flag, saved runs show a badge',async({page})=>{
  await openExample(page);
  await tab(page,'Basis & revisions');
  await expect(page.locator('#review-flags-card')).toBeVisible();
  await expect(page.locator('#review-flags-card .chip')).toContainText('OPEN');
  await expect(page.locator('#review-flags-card')).toContainText('STEP 2 · Residual stress: uniform value without a basis');
  await expect(page.locator('#review-flags-card')).toContainText('STEP 12 · Lr cut-off entered without a material basis');
  await tab(page,'Material & stress');
  await page.locator('#property-residual-source').fill('PTB-14 Example 9.5 printed residual stress');
  await tab(page,'Basis & revisions');
  await expect(page.locator('#review-flags-card')).not.toContainText('STEP 2 · Residual stress');
  await tab(page,'Method & coefficients');
  await page.locator('#lr-max-basis').selectOption('unknown');
  await tab(page,'Basis & revisions');
  await expect(page.locator('#review-flags-card')).not.toContainText('STEP 12');
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  const r=await runCurrent(page);
  expect(r.stress_profiles.residual.sourced).toBe(true);
  await saveSnapshot(page,'Flagged run');
  await expect(page.locator('#history .history-item').first()).toContainText('flag');   // evidence fields are empty for a plain save
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
