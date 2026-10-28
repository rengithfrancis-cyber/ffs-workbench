const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

test('9.3.6 characterization previews, applies to a and c, is recorded and becomes stale after an edit',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');
  await expect(page.locator('#characterization-state')).toHaveText('NOT RECORDED');
  await page.locator('#characterization-summary').click();                                            // 0.99.49: the derivation sits under a and c, closed until used
  await page.locator('#char-measured_length').fill('4');await page.locator('#char-measured_length').dispatchEvent('change');
  await page.locator('#char-length_method').selectOption('option_2');
  for(const [key,value] of [['alpha','30'],['sigma1','16500'],['sigma2','8250'],['measured_depth','0.25']]){
    await page.locator(`#char-${key}`).fill(value);await page.locator(`#char-${key}`).dispatchEvent('change');
  }
  await page.locator('#char-source').fill('UT/MT inspection record 42');await page.locator('#char-source').dispatchEvent('change');
  await expect(page.locator('#characterization-apply')).toBeDisabled();
  const previewed=page.waitForResponse(r=>r.url().endsWith('/api/characterization'));
  await page.locator('#characterization-preview').click();const preview=await (await previewed).json();
  const ratio=0.75+0.125*Math.sqrt(3)/2+0.0625;
  expect(preview.half_length).toBeCloseTo(2*ratio,12);expect(preview.depth).toBe(0.25);
  await expect(page.locator('#characterization-result')).toContainText('9.3.6.2(b)');
  await page.locator('#characterization-apply').click();
  await expect(page.locator('#half_length')).toHaveValue(String(preview.half_length));
  await expect(page.locator('#characterization-state')).toHaveText('RECORDED');
  const result=await runCurrent(page);
  expect(result.characterization.matches_inputs).toBe(true);expect(result.characterization.source).toBe('UT/MT inspection record 42');
  expect(result.applicability.checks.find(c=>c.id==='characterization').status).toBe('satisfied');
  await testInfo.attach('characterization-applied',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await tab(page,'Assessment');await page.locator('#depth').fill('0.3');
  const stale=await runCurrent(page);
  expect(stale.characterization.matches_inputs).toBe(false);
  expect(stale.applicability.checks.find(c=>c.id==='characterization').status).toBe('requires_review');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
