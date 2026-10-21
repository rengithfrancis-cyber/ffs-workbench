const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// 0.99.18 (EDR-H57): the 9.4.3.5 limiting flaw size and the level outcome are shown with the run.
test('the limiting flaw size is found with the run and the level outcome is shown',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');
  await page.locator('#limiting-flaw-on').check();
  const result=await runCurrent(page);
  expect(['limiting_flaw_found','limited_by_domain','no_limit_within_range']).toContain(result.limiting_flaw.status);
  expect(result.level_outcome.disposition).toBe('not_evaluated');
  await tab(page,'Assessment');
  await expect(page.locator('#limiting-flaw-result')).toBeVisible();
  await expect(page.locator('#level-outcome')).toContainText('Level 2');
});
