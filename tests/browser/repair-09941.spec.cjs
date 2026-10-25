const {test,expect,openExample,runCurrent,tab,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.41 (R-56, EDR-H82): Codex's Example 9.5 paris_temperature law. Switching US → SI converts the nested law constants
// (C 1e-10 → 1.914371380335531e-9 mm/cycle·(MPa√m)^-3, ΔK_th 5 → 5.494217470543774 MPa√m) and the remaining life is unchanged
// (0.99.40: 19.14 times longer).
test('switching units keeps a custom 9F.5 law and its remaining life physically unchanged',async({page})=>{
  await openExample(page);await tab(page,'Remaining life · 9.5.1');
  await page.locator('#rl-enabled').check();await page.locator('#rl-preset').selectOption('custom');
  await page.locator('#rl-law').selectOption('paris_temperature');
  for(const [k,v] of Object.entries({c:'1e-10',n:'3',threshold:'5',modulus_ratio:'1'}))await page.locator('#rl-ax-'+k).fill(v);
  await page.locator('#rl-target_cycles').fill('100000000');await page.locator('#rl-data_basis').fill('Repair test: custom Annex 9F law');await page.locator('#rl-environment').fill('Air');
  const us=await runCurrent(page);
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');await busy(page);
  await tab(page,'Remaining life · 9.5.1');
  expect(Number(await page.locator('#rl-ax-c').inputValue())).toBeCloseTo(1.914371380335531e-9,20);
  expect(Number(await page.locator('#rl-ax-threshold').inputValue())).toBeCloseTo(5.494217470543774,10);
  const sent=page.waitForRequest(r=>/\/api\/calculate$/.test(r.url())&&r.method()==='POST');
  const si=await runCurrent(page);const request=JSON.parse((await sent).postData());
  expect(request.remaining_life.growth.annex_law.c).toBeCloseTo(1.914371380335531e-9,20);
  expect(si.remaining_life.steps.step_6.life/us.remaining_life.steps.step_6.life).toBeCloseTo(1,6);
});

// 0.99.41 (R-58, EDR-H82): Codex's plate case. A malformed nonblank load-case polynomial keeps its text, shows why, and stops the run before
// any request; the corrected 100 ksi case reaches the solver (Lr 3.6306346, outside the envelope).
test('a malformed load-case polynomial is an error, not the base case',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await page.locator('#plt-opt-loading').selectOption('polynomial');await page.locator('#plt-opt-s0').fill('20000');
  for(let n=1;n<5;n++)await page.locator('#plt-opt-s'+n).fill('0');
  await page.locator('#plt-opt-half_width').fill('8');await page.locator('#plt-opt-stress_source').fill('Repair test');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');await fillInputs(page,[['thickness','1'],['depth','0.3'],['half_length','1.2'],['yield_strength','40000'],['residual_stress','0'],['toughness','80']]);
  await page.locator('#load-case-add').click();await page.locator('#load-cases-basis').fill('Repair test envelope');
  const field=page.locator('[data-case-field="primary_stress"][data-case-index="0"]');
  await field.fill('100000,0,0,0,typo');
  await expect(page.locator('#case-error-0')).toContainText('"typo" is not a finite number');
  await expect(field).toHaveAttribute('aria-invalid','true');
  let calls=0;page.on('request',r=>{if(/\/api\/calculate$/.test(r.url()))calls++;});
  await page.locator('#run').click();await busy(page);
  await expect(page.locator('#error')).toContainText('primary stress');
  expect(calls).toBe(0);
  await expect(field).toHaveValue('100000,0,0,0,typo');
  await field.fill('100000,0,0,0,0');await expect(page.locator('#case-error-0')).toHaveText('');
  const r=await runCurrent(page);
  expect(r.load_cases.cases[1].lr).toBeCloseTo(3.6306346431,7);expect(r.load_cases.cases[1].status).toBe('outside_envelope');
});

// 0.99.41 (R-52, EDR-H82): the crack front's interior maximum is plotted and labelled on the FAD with the endpoints.
test('the FAD chart shows the crack-front interior maximum',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');await fillInputs(page,[['depth','0.6'],['half_length','1.5'],['residual_stress','0']]);
  const r=await runCurrent(page);
  expect(r.fad.crack_front.interior_maximum.kr).toBeGreaterThan(0);
  await expect(page.locator('#fad-interior-legend')).toContainText('Crack front φ =');
  await expect(page.locator('#current-fad [data-point="interior"]')).toHaveCount(1);
});
