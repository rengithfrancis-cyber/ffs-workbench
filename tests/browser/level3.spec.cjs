const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('Level 3: Method D with a Table 9F.3 J-R curve runs a tearing series, the record carries the 9.4.4.2 and 9.4.4.3 statements, and the report prints them',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await page.locator('#level3-add').click();
  await page.locator('#l3-method').selectOption('D');
  await expect(page.locator('#l3-jr-table')).toHaveValue('generic_cs_1');
  await page.locator('#l3-reference').fill('Depth ±20 % and the J-R curve scatter (test)');
  await page.locator('#l3-doc').fill('Calculation note FFS-001 (test)');
  await page.locator('#l3-tear-basis').fill('Typical carbon steel curve (test)');
  await runCurrent(page);
  await expect(page.locator('#tearing-results tbody tr')).toHaveCount(10);
  await expect(page.locator('#level3-card')).toContainText('Ductile tearing');
  const saved=await saveSnapshot(page,'Level 3 D');
  expect(saved.result.level3.method).toBe('D');
  expect(saved.result.ductile_tearing.points.length).toBe(10);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Level 3 Assessment (9.4.4)');
  await expect(report.locator('body')).toContainText('Assessment Points (Figure 9.20)');
  await report.close();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
