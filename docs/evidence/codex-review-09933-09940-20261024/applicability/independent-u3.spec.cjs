// Independent read-only closure probes. Root runs these with snapshot fixtures and isolated DB.
const {test,expect,openExample,tab}=require('../snapshot/tests/browser/fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
test('U3 regression: tee residual directions accepted by engine are disabled by choices contract',async({page},info)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(page.locator('#property-residual-weld')).toHaveValue('tee_joint');
  const select=page.locator('#property-residual-direction');
  await expect(select.locator('option[value="perpendicular"]')).toBeDisabled();
  await expect(select.locator('option[value="parallel"]')).toBeDisabled();
  await expect(select.locator('..').locator('.residual-refused')).toBeVisible();
  await info.attach('tee-direction-evidence',{body:JSON.stringify(await select.locator('option').evaluateAll(os=>os.map(o=>({value:o.value,disabled:o.disabled}))),null,2),contentType:'application/json'});
  await info.attach('tee-direction-screenshot',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
test('U3 residual UI-013: full extent tee still offers a finite semi-elliptical general route',async({page},info)=>{
  await page.goto('/');await busy(page);await page.locator('#home-new-assessment').click();
  await page.locator('#ns-component').selectOption('fillet_tee_joint');
  await page.locator('#ns-attachment').selectOption('flat_plate');
  await page.locator('#ns-extent').selectOption('full');
  await page.locator('#ns-loading').selectOption('polynomial');
  await expect(page.locator('#ns-extent')).toHaveValue('full');
  await expect(page.locator('input[name="start-route"][value="fillet_general"]')).toBeEnabled();
  await expect(page.locator('input[name="start-route"][value="fillet_general"]').locator('..')).toContainText('KPSCE2');
  await info.attach('full-extent-tee-screenshot',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
