const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('load cases: an upset case added on the Assessment tab runs with the base case, governs when more severe, is saved on the run and printed as a table',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');
  await expect(page.locator('#load-cases-card .chip').first()).toContainText('BASE ONLY');
  await page.locator('#load-case-add').click();
  await page.locator('[data-case-field="label"][data-case-index="0"]').fill('Upset 150 %');
  const base=Number(await page.locator('#pressure').inputValue());
  await page.locator('[data-case-field="pressure"][data-case-index="0"]').fill(String(base*1.5));
  await page.locator('#load-cases-basis').fill('Operating envelope (demo)');
  await expect(page.locator('#load-cases-card .chip').first()).toContainText('1 + BASE');
  await runCurrent(page);
  await expect(page.locator('.load-case-results')).toBeVisible();
  await expect(page.locator('[data-case-result="1"]')).toContainText('GOVERNING');
  await expect(page.locator('[data-case-result="1"]')).toContainText('Upset 150 %');
  const saved=await saveSnapshot(page,'With load cases');
  expect(saved.request.load_cases.cases[0].label).toBe('Upset 150 %');
  expect(saved.result.load_cases.governing.label).toBe('Upset 150 %');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Load Cases (9.4.3.2 STEP 1)');
  await expect(report.locator('body')).toContainText('Upset 150 %');
  await report.close();
  // reopening the saved run restores its cases as the working state
  await openExample(page);
  await expect(page.locator('#load-cases-card .chip').first()).toContainText('BASE ONLY');
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Assessment');
  await expect(page.locator('[data-case-field="label"][data-case-index="0"]')).toHaveValue('Upset 150 %');
  await expect(page.locator('#load-cases-basis')).toHaveValue('Operating envelope (demo)');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
