const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function runGrowth(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/crack-growth'));
  await page.locator('#growth-run').click();
  const result=await response;expect(result.ok(),await result.text()).toBeTruthy();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  return result.json();
}

test('fatigue growth runs from the current assessment, stops at limits and clears when inputs change',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Fatigue growth · 9F.5');
  await expect(page.locator('#growth-result')).toContainText('NOT RUN');
  await page.locator('#growth-target_cycles').fill('1000');await page.locator('#growth-target_cycles').dispatchEvent('change');
  const short=await runGrowth(page);
  expect(short.stop).toBe('target_cycles');expect(short.cycles).toBe(1000);expect(short.a).toBeGreaterThan(0.2);
  expect(short.history[0].delta_k_base).toBeCloseTo(15.582586110802982,9);
  await page.locator('#growth-preset').selectOption('welded_upper');
  await page.locator('#growth-target_cycles').fill('10000000');await page.locator('#growth-target_cycles').dispatchEvent('change');
  await page.locator('#growth-required_cycles').fill('4000');await page.locator('#growth-required_cycles').dispatchEvent('change');
  await page.locator('#growth-life_margin').fill('2');await page.locator('#growth-life_margin').dispatchEvent('change');
  const long=await runGrowth(page);
  expect(long.stop).toBe('fad_outside_envelope');
  expect(long.remaining_life.status).toBe('limiting_size_reached');
  expect(long.remaining_life.comparison.criterion).toBe(long.cycles>=8000?'numerically_met':'not_met');
  await expect(page.locator('#growth-life')).toContainText('Level 3');
  await expect(page.locator('#growth-life')).toContainText('Disposition: not evaluated');
  await expect(page.locator('#growth-summary')).toContainText('9F.5/9F.5M');
  await expect(page.locator('#growth-summary')).not.toContainText('PDF 920');
  await testInfo.attach('fatigue-growth',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await tab(page,'Assessment');await page.locator('#pressure').fill('300');await page.locator('#pressure').dispatchEvent('input');
  await tab(page,'Fatigue growth · 9F.5');
  await expect(page.locator('#growth-result')).toContainText('NOT RUN');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});

test('variable-amplitude growth builds a load block by Annex 14C rainflow counting',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Fatigue growth · 9F.5');
  await page.locator('#growth-target_cycles').fill('1000');await page.locator('#growth-target_cycles').dispatchEvent('change');
  const constant=await runGrowth(page);
  await page.locator('#growth-loading_mode').selectOption('block');
  await expect(page.locator('#growth-min_load_factor')).toHaveCount(0);
  await page.locator('#growth-history').fill('0 1 0.3 0.8 0 1 0.5 0.6');
  const counted=page.waitForResponse(r=>r.url().endsWith('/api/rainflow'));
  await page.locator('#growth-rainflow').click();
  const rainflow=await (await counted).json();
  expect(rainflow.block).toEqual([{cycles:2,min_factor:0,max_factor:1},{cycles:1,min_factor:0.3,max_factor:0.8},{cycles:1,min_factor:0.5,max_factor:0.6}]);
  await expect(page.locator('#growth-rainflow-note')).toContainText('4 full cycle(s)');
  await expect(page.locator('#growth-block_source')).toHaveValue(/rainflow count of a load-factor history \(8 points\)/);
  // Codex review 0.55.1 N1: typed block-source text must reach the request as text, not Number() -> null.
  await page.locator('#growth-block_source').fill('Operating spectrum A');
  const block=await runGrowth(page);
  expect(block.loading.mode).toBe('variable_amplitude_block');expect(block.loading.cycles_per_block).toBe(4);
  expect(block.loading.source).toBe('Operating spectrum A');
  expect(block.cycles).toBe(1000);expect(block.a).toBeGreaterThan(0.2);expect(block.a).toBeLessThan(constant.a);
  await expect(page.locator('#growth-summary')).toContainText('3-step block of 4 cycles');
  await page.locator('#growth-add-step').click();
  await page.locator('[data-block="3"][data-block-key="max_factor"]').fill('1.5');
  const rejected=page.waitForResponse(r=>r.url().endsWith('/api/crack-growth'));
  await page.locator('#growth-run').click();
  expect((await rejected).status()).toBe(422);
  await testInfo.attach('growth-spectrum',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
