const {test,expect,openExample,tab}=require('./fixtures.cjs');

// 0.99.11 (EDR-H50): the fatigue-growth and remaining-life forms offer the printed 9F.5 laws beyond the four Paris-type forms (custom
// constants), evaluated at every growth step by the laws tool's rate equations.
test('fatigue growth and remaining life accept the further 9F.5 laws',async({page})=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Fatigue growth · 9F.5');
  await page.locator('#growth-preset').selectOption('custom');
  await page.locator('#growth-law').selectOption('trilinear');
  await expect(page.locator('#growth-ax-transition_2')).toBeVisible();await expect(page.locator('#growth-c')).toHaveCount(0);
  for(const [k,v] of [['c1','1e-12'],['n1','6'],['c2','3.6e-10'],['n2','3'],['c3','1e-9'],['n3','3.2'],['transition_1','8'],['transition_2','60'],['threshold','2']])await page.locator('#growth-ax-'+k).fill(v);
  await page.locator('#growth-target_cycles').fill('2000');await page.locator('#growth-target_cycles').dispatchEvent('change');
  const response=page.waitForResponse(r=>r.url().endsWith('/api/crack-growth'));
  await page.locator('#growth-run').click();
  const res=await response;const grown=await res.json();expect(res.status(),JSON.stringify(grown)).toBe(200);
  expect(grown.law).toBe('trilinear');expect(grown.annex_law.transition_2).toBe(60);expect(grown.cycles).toBeGreaterThan(0);
  // Remaining life with NASGRO.
  await tab(page,'Remaining life · 9.5.1');
  await page.locator('#rl-enabled').check();
  await page.locator('#rl-preset').selectOption('custom');await page.locator('#rl-law').selectOption('nasgro');
  for(const [k,v] of [['c','3.6e-10'],['n','3'],['threshold','3'],['k_ic','150'],['closure_f','0.1'],['p','0.25'],['q','0.25']])await page.locator('#rl-ax-'+k).fill(v);
  await page.locator('#rl-data_basis').fill('NASGRO constants from test data (illustrative)');await page.locator('#rl-environment').fill('Air');
  const calc=page.waitForResponse(r=>r.request().method()==='POST'&&/\/api\/calculate$/.test(r.url()));
  await page.locator('#rl-run').click();
  const out=await calc;const body=await out.json();expect(out.status(),JSON.stringify(body)).toBe(200);
  expect(body.remaining_life.law.law).toBe('nasgro');expect(body.remaining_life.law.annex_law.k_ic).toBe(150);
});
