const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calculate(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/leak-before-break'));
  await page.locator('#lbb-run').click();
  const result=await response;expect(result.ok(),await result.text()).toBeTruthy();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  return result.json();
}

test('leak-before-break steps: Eq. 9.21 flaw, critical through-wall length, leak area and detectability comparison',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Leak-before-break · 9.5.2');
  await expect(page.locator('#lbb-flaw_half_length')).toHaveValue('1.6');
  await page.locator('#lbb-residual_membrane').fill('0');
  await page.locator('#lbb-modulus').fill('29000000');
  await page.locator('#lbb-detectable_area').fill('0.001');await page.locator('#lbb-detectable_area_source').fill('Leak detection basis note');
  const result=await calculate(page);
  expect(result.lbb_flaw.half_length).toBe(2.6);expect(result.lbb_flaw.acceptable).toBe(false);
  expect(result.steps.step_2.status).toBe('determined');
  expect(result.steps.step_2.critical_half_length).toBeCloseTo(2.34792,4);
  expect(result.leak_area_critical.plasticity_applied).toBe(true);
  expect(result.steps.step_4.comparison.criterion).toBe('numerically_met');
  await expect(page.locator('#lbb-steps')).toContainText('Eq. 9.21');
  await expect(page.locator('#lbb-result')).toContainText('LBB FLAW OUTSIDE ENVELOPE');
  await expect(page.locator('#lbb-result')).toContainText('9.5.2.2(d)');
  await testInfo.attach('lbb',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.locator('#lbb-use_plasticity').uncheck();
  const elastic=await calculate(page);
  expect(elastic.leak_area_critical.basis).toBe('coa_elastic');
  await page.locator('#lbb-orientation').selectOption('circumferential');
  await page.locator('#lbb-moment').fill('2000000');
  const circumferential=await calculate(page);
  expect(circumferential.orientation).toBe('circumferential');expect(circumferential.steps.step_2.status).toBe('determined');
  await expect(page.locator('#lbb-basis')).toContainText('9E.2.2');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
