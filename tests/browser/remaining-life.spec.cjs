const {test,expect,openExample,tab,saveSnapshot}=require('./fixtures.cjs');

async function runRemaining(page){
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&/\/api\/calculate$/.test(r.url()));
  await page.locator('#rl-run').click();
  const res=await response;const body=await res.json();expect(res.status(),JSON.stringify(body)).toBe(200);
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');await expect(page.locator('#error')).toBeHidden();
  return body;
}

test('remaining-life workflow runs in the assessment for fatigue and stress corrosion, saves, reopens and reports',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Remaining life · 9.5.1');
  await expect(page.locator('#rl-result')).toContainText('NOT INCLUDED');
  await page.locator('#rl-enabled').check();
  await page.locator('#rl-preset').selectOption('welded_upper');
  await page.locator('#rl-required_cycles').fill('5000');await page.locator('#rl-life_margin').fill('2');
  await page.locator('#rl-data_basis').fill('Table 9F.5 upper bound, steels in air');await page.locator('#rl-environment').fill('Air, 50 °F');
  await page.locator('#rl-monitoring').fill('UT at each turnaround');
  const fatigue=await runRemaining(page);
  const rl=fatigue.remaining_life;
  expect(rl.mechanism).toBe('fatigue');expect(rl.stop).toBe('fad_outside_envelope');expect(rl.steps.step_6.status).toBe('limiting_size_reached');
  expect(fatigue.coefficient_provenance.mode).toBe('table_9b');
  await expect(page.locator('#rl-summary')).toContainText('cycles');await expect(page.locator('#rl-chart')).toBeVisible();
  await expect(page.locator('#rl-steps')).toContainText('STEP 7');

  // Stress corrosion (Eq. 9F.171) with a time period.
  await page.locator('#rl-mechanism').selectOption('scc');
  await page.locator('#rl-d').fill('0.0000001');await page.locator('#rl-tn').fill('2');await page.locator('#rl-k_threshold').fill('10');
  await page.locator('#rl-required_hours').fill('8760');
  await page.locator('#rl-environment').fill('Caustic service, 120 °F');
  const scc=await runRemaining(page);
  expect(scc.remaining_life.life_unit).toBe('hours');expect(scc.remaining_life.time_law.equation).toBe('9F.171');
  await expect(page.locator('#rl-summary')).toContainText('years');
  await testInfo.attach('remaining-life',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  const saved=await saveSnapshot(page,'Example 9.5 remaining life');
  expect(saved.request.remaining_life.mechanism).toBe('scc');
  await tab(page,'Assessment');await expect(page.locator('#rl-card-summary')).toContainText('hours');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Remaining Life Assessment, 9.5.1.2');
  await expect(report.locator('body')).toContainText('STEP 6 – Remaining life');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await report.close();

  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Remaining life · 9.5.1');
  await expect(page.locator('#rl-enabled')).toBeChecked();await expect(page.locator('#rl-mechanism')).toHaveValue('scc');
  await expect(page.locator('#rl-d')).toHaveValue('1e-7');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
