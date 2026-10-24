const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

async function check(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/applicability')&&r.request().method()==='POST');
  await page.locator('#check-applicability').click();
  const result=await (await response).json();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  return result;
}

test('Part 9 conditions copy source values, convert Lmsd and report the literal Level 2 limits',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Applicability');
  await expect(page.locator('#part9-conditions')).toContainText('PTB-14');
  await page.locator('#example-declarations').click();
  await expect(page.locator('#declare-discontinuity-distance')).toHaveValue('30');
  await expect(page.locator('#declare-creep_range')).toHaveValue('below_creep_range');
  const met=await check(page);
  expect(met.level_2_eligibility.literal_9_4_3_1_cross_reference).toBe('met');
  expect(met.level_2_eligibility.part_9_2_2_a_to_d).toBe('met');
  await expect(page.locator('#level2-eligibility-summary')).toContainText('limits: met');
  await expect(page.locator('[data-check="level2_discontinuity_distance"]')).toContainText('19.718 in');
  await testInfo.attach('eligibility-example-9-5',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  await tab(page,'Applicability');
  expect(Number(await page.locator('#declare-discontinuity-distance').inputValue())).toBeCloseTo(762,9);
  const si=await check(page);
  expect(si.level_2_eligibility.literal_9_4_3_1_cross_reference).toBe('met');
  await page.locator('#declare-crack_growth').selectOption('growth_expected');
  const blocked=await check(page);
  expect(blocked.calculation_allowed).toBe(false);expect(blocked.blocking_checks).toContain('part9_crack_growth');
  await page.locator('#run').click();
  await expect(page.locator('#error')).toBeVisible();
});

test('a literal Level 2 limit failure stays visible without blocking the Demethanizer reproduction',async({page},testInfo)=>{
  await openExample(page,'demethanizer-cd1-1');
  const plain=await runCurrent(page);
  await tab(page,'Applicability');await page.locator('#example-declarations').click();
  await expect(page.locator('#declare-discontinuity-distance')).toHaveValue('0');
  const result=await runCurrent(page);
  expect(result.points).toEqual(plain.points);
  expect(result.applicability.calculation_allowed).toBe(true);
  expect(result.applicability.level_2_eligibility.literal_9_4_3_1_cross_reference).toBe('not_met');
  await tab(page,'Applicability');
  await expect(page.locator('[data-check="level2_wall_thickness"]')).toHaveAttribute('data-status','not_satisfied');
  await expect(page.locator('[data-check="level2_wall_thickness"]')).toContainText('level 2 eligibility');
  await expect(page.locator('[data-check="level2_eligibility"]')).toHaveAttribute('data-status','not_satisfied');   // 0.99.34 (EDR-H73): Level 3 required
  await expect(page.locator('[data-check="level2_eligibility"]')).toContainText('Level 3 Assessment (9.4.4) is required');
  expect(result.applicability.level_2_eligibility.state).toBe('not_eligible');expect(result.level_outcome.required_level).toBe(3);
  await expect(page.locator('#level2-cross-reference-note')).toContainText('EDR-H73');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
  await testInfo.attach('eligibility-demethanizer-narrow',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
