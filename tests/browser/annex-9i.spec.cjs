const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// 0.99.19 (EDR-H58): Annex 9I crack-front averaged K is recorded beside the peak-value FAD for a longitudinal surface flaw.
test('Annex 9I averaged K is evaluated with the run and shown beside the peak values',async({page})=>{
  await openExample(page,'demethanizer-cd1-1');await tab(page,'Assessment');
  await page.locator('#c9i-on').check();
  await page.locator('#c9i-material_note').fill('SA-516-70 in the transition region (test)');
  await page.locator('#c9i-linearity_note').fill('Linear over the depth (test)');
  const result=await runCurrent(page);
  expect(result.annex_9i.g0_average).toBeGreaterThan(0);
  expect(result.annex_9i.kp).toBeLessThan(result.points[0].kp);
  await tab(page,'Assessment');
  await expect(page.locator('#annex-9i-result')).toContainText('Annex 9I');
});
