const fs=require('node:fs'),path=require('node:path');
const {test,expect,openExample,runCurrent,tab,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const EVIDENCE=path.join(__dirname,'../../docs/evidence/codex-review-09933-09940-20261024');

// 0.99.42 (EDR-H83): the positive forms of Codex's prepared browser cases for R-57 and R-60–R-66 (transitions/browser-cases.spec.cjs,
// applicability/independent-u3.spec.cjs, controls/browser-probes.spec.cjs).

test('R-64: a reference example keeps its published interaction whatever route was open before',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('hole');
  await page.locator('#nav-reference').click();
  const request=page.waitForRequest(r=>r.method()==='POST'&&/\/api\/calculate$/.test(r.url()));
  await page.locator('#reference-view [data-example="sample-9-5"]').click();
  const sent=(await request).postDataJSON();await busy(page);
  expect(sent.hole).toBeUndefined();expect(sent.fad.interaction_mode).toBe('published_example');      // 0.99.40: table_9_3
});

test('R-65: a typed cut-off updates Eq. 9.23 at once and the field keeps its focus',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');await page.waitForLoadState('networkidle');await busy(page);
  const option=page.locator('#fad-curve-choice option[value="eq_9_23"]');
  await page.locator('#lr-max').fill('0.9');
  await expect(option).toBeDisabled();await expect(page.locator('#lr-max')).toBeFocused();
  await page.locator('#lr-max').fill('1');await expect(option).toBeEnabled();
  await page.locator('#fad-curve-choice').selectOption('eq_9_23');
  await page.locator('#lr-max').fill('0.95');
  await expect(page.locator('#eq923-conflict')).toContainText('Lr,max = 1.0');await expect(page.locator('#lr-max')).toBeFocused();
  await page.locator('#eq923-to-922').click();await expect(page.locator('#fad-curve-choice')).toHaveValue('eq_9_22');
});

test('R-60: a template whose calculation contradicts its declaration is refused even when incomplete',async({page})=>{
  await page.goto('/');await busy(page);
  const body=JSON.parse(fs.readFileSync(path.join(EVIDENCE,'transitions/incomplete-template-request.json'),'utf8'));
  const made=await page.request.post('/api/templates',{data:body});
  expect(made.status()).toBe(422);expect(await made.text()).toContain('does not describe the route');      // 0.99.40: 201
});

test('R-66: changing the route of a started sample detaches its guidance',async({page})=>{
  await page.goto('/');await busy(page);await page.locator('#nav-learn').click();
  await page.locator('[data-sample="sample-01"]').click();
  await page.locator('#start-submit').click();await busy(page);
  await tab(page,'Assessment');await expect(page.locator('#sample-panel')).toBeVisible();
  await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('plate');
  await expect(page.locator('#status')).toContainText('route was changed');
  await tab(page,'Assessment');
  await expect(page.locator('#sample-panel')).toHaveCount(0);
});

test('R-63: both tee-joint residual directions are offered on a plate',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(page.locator('#property-residual-weld')).toHaveValue('tee_joint');
  const select=page.locator('#property-residual-direction');
  await expect(select.locator('option[value="perpendicular"]')).toBeEnabled();
  await expect(select.locator('option[value="parallel"]')).toBeEnabled();
  await expect(select.locator('..').locator('.residual-refused')).toHaveCount(0);
});

test('R-61: a full-extent tee declaration offers no finite semi-elliptical route',async({page})=>{
  await page.goto('/');await busy(page);await page.locator('#home-new-assessment').click();
  await page.locator('#ns-component').selectOption('fillet_tee_joint');
  await page.locator('#ns-attachment').selectOption('flat_plate');
  await page.locator('#ns-extent').selectOption('full');
  await page.locator('#ns-loading').selectOption('polynomial');
  await expect(page.locator('input[name="start-route"][value="fillet_general"]')).toBeDisabled();
  await page.locator('#ns-extent').selectOption('finite');
  await expect(page.locator('input[name="start-route"][value="fillet_general"]')).toBeEnabled();
});

test('R-57: a spherical shell cannot take the cylinder component check',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('sphere');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');await fillInputs(page,[['inside_radius','100'],['thickness','2'],['depth','0.5'],['half_length','2'],['pressure','300'],['yield_strength','40000'],['residual_stress','0'],['toughness','100']]);
  await tab(page,'Material & stress');
  await expect(page.locator('#component-enabled')).toBeDisabled();
  await expect(page.locator('#component-unavailable')).toContainText('spherical shell');
});

test('R-62: temperature stays a load-case field when the toughness is at its cap',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('plate');
  await page.locator('#plt-opt-loading').selectOption('polynomial');await page.locator('#plt-opt-s0').fill('20000');
  for(let n=1;n<5;n++)await page.locator('#plt-opt-s'+n).fill('0');
  await page.locator('#plt-opt-half_width').fill('8');await page.locator('#plt-opt-stress_source').fill('Repair test');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('#material-curve').selectOption('KIC');await page.locator('#property-reference_temperature').fill('0');
  await page.locator('[data-reveal-field="upper_shelf_toughness"]').click();await page.locator('#property-upper_shelf_toughness').fill('100');await page.locator('#property-material-reference_source').fill('Repair test');await page.locator('#property-material-applicability_note').fill('Temperature-indexed curve');
  await tab(page,'Assessment');await fillInputs(page,[['thickness','1'],['depth','0.3'],['half_length','1.2'],['yield_strength','40000'],['residual_stress','0'],['temperature','300']]);
  await runCurrent(page);
  await page.locator('#load-case-add').click();
  await expect(page.locator('[data-case-field="temperature"][data-case-index="0"]')).toBeEnabled();      // 0.99.40: disabled at the cap
});
