const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('materials library: a material added under Development is applied on the Material tab at the assessment temperature, the run records the reference, and an edited yield is recorded beside the library value',async({page,context})=>{
  await page.goto('/');
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await page.locator('#open-development').click();
  await page.locator('[data-devtab="materials"]').click();
  await expect(page.locator('#dev-materials')).toContainText('No materials yet');
  await page.locator('#mat-name').fill('SA-516 Grade 70');await page.locator('#mat-spec').fill('SA-516-70');
  await page.locator('#mat-group').selectOption('medium_carbon_steel');
  await expect(page.locator('#mat-class')).toHaveValue('c_mn');
  await page.locator('#mat-yield').fill('38000');await page.locator('#mat-tensile').fill('70000');
  await page.locator('#mat-src').fill('ASME BPVC II-D');await page.locator('#mat-ref').fill('Table Y-1 (demo)');
  await page.locator('#mat-submit').click();
  await expect(page.locator('#dev-materials tbody tr')).toHaveCount(1);
  await expect(page.locator('#dev-materials tbody')).toContainText('Medium Carbon Steel');
  // apply it on the Material tab
  await page.locator('#dev-back').click();
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Material & stress');
  await expect(page.locator('#library-card')).toContainText('1 MATERIALS');
  await page.locator('#library-material').selectOption({index:1});
  await page.locator('#library-apply').click();
  await expect(page.locator('#material-reference')).toContainText('SA-516 Grade 70');
  await expect(page.locator('#material-reference')).toContainText('Table 2E.7');
  const applied=Number(await page.locator('#yield_strength').inputValue());                           // 0.99.72: the yield is on this tab
  expect(applied).toBeGreaterThan(30000);expect(applied).toBeLessThan(45000);expect(applied).not.toBe(38000);
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Library run');
  expect(saved.request.material_reference.name).toBe('SA-516 Grade 70');
  expect(saved.result.material_reference.yield_edited).toBe(false);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Material (library, 2E.2.1)');
  await expect(report.locator('body')).toContainText('applied as entered');
  await report.close();
  // editing the yield after applying is recorded, not blocked
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#library-material').selectOption({index:1});await page.locator('#library-apply').click();
  await expect(page.locator('#material-reference')).toBeVisible();
  await page.locator('#yield_strength').fill('40000');await page.locator('#yield_strength').dispatchEvent('input');   // 0.99.72
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(page.locator('#material-reference')).toContainText('edited after applying');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
