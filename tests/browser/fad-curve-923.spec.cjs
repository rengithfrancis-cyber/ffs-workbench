const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

// 0.99.14 (EDR-H53): Figure 9.19 note 4 — with Lr,max = 1.0 the FAD may be Eq. 9.23; the choice runs, is saved and is plotted.
test('the Eq. 9.23 FAD curve can be chosen with Lr,max = 1.0, is saved and plotted',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await page.locator('#fad-curve-choice').selectOption('eq_9_23');
  const result=await runCurrent(page);
  expect(result.fad.curve).toBe('eq_9_23');
  await tab(page,'Assessment');
  await expect(page.locator('#current-fad')).toHaveAttribute('data-fad-curve','general_9_23');
  const saved=await saveSnapshot(page,'Eq 9.23');
  expect(saved.request.fad.curve).toBe('eq_9_23');
  expect(saved.result.fad.curve_reference).toContain('Eq. 9.23');
});
