const fs=require('node:fs'),path=require('node:path');
const {test,expect,openExample,runCurrent,tab,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const PARTIAL=path.join(__dirname,'../../docs/evidence/codex-review-09941-09942-partial-20261024');
const read=name=>JSON.parse(fs.readFileSync(path.join(PARTIAL,name),'utf8'));

// 0.99.43 (EDR-H84): the positive forms of the cases Codex prepared in its incomplete review of 0.99.41–0.99.42
// (transitions-browser-cases.spec.cjs.txt and applicability independent-applicability.spec.cjs in that review's workspace).

test('H1: a crack at a hole offers only the full-thickness residual fit',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('hole');
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(page.locator('#property-residual-weld')).toHaveValue('tee_joint');
  await expect(page.locator('#property-residual-profile_fit option[value="crack_face"]')).toBeDisabled();   // 0.99.42: enabled
  await expect(page.locator('#property-residual-direction option[value="parallel"]')).toBeEnabled();
});

test('T42-1: a template with an empty circumferential block is checked as circumferential',async({page})=>{
  await page.goto('/');await busy(page);
  const made=await page.request.post('/api/templates',{data:read('empty-circ-template.json')});
  expect(made.status()).toBe(422);                                                                          // 0.99.42: 201 as longitudinal
});

test('T42-2: a cylinder edited to a plate saves as a plate template with a derived declaration',async({page})=>{
  await page.goto('/');await busy(page);await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Edited route');
  await page.locator('#start-title-input').fill('Cylinder then plate');await page.locator('#ns-component').selectOption('cylinder');
  await page.locator('#start-submit').click();await busy(page);
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','275'],['yield_strength','38000'],['residual_stress','0'],['toughness','53.5231']]);
  await runCurrent(page);await busy(page);
  await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('plate');
  await tab(page,'Basis & revisions');await page.locator('#save-template').click();await page.locator('#tpl-name').fill('Plate template');
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&/\/api\/templates$/.test(r.url()));
  await page.locator('#tpl-submit').click();const r=await response,sent=r.request().postDataJSON();
  expect(sent.declaration).toBeNull();                                                                     // 0.99.42: a guessed pressure declaration
  expect(r.status()).toBe(201);const t=await r.json();
  expect(t.route).toBe('plt_surface');expect(t.declaration.component).toBe('plate');expect(t.declaration.loading).toBe('membrane_bending');
});

test('T42-3: a consistent legacy template starts on its reconciled route with its values',async({page})=>{
  const legacy={...read('legacy-alternative-template.json'),id:'legacy-ring-both',revision:1,created_by:'review fixture'};
  await page.route('**/api/templates',async route=>route.request().method()==='GET'?route.fulfill({status:200,contentType:'application/json',body:JSON.stringify([legacy])}):route.continue());
  await page.goto('/');await busy(page);await page.locator('[data-template-start="legacy-ring-both"]').click();
  await page.waitForLoadState('networkidle');await page.locator('#start-project').selectOption('__new');   // 0.99.47: the dialog has loaded before it is filled
  await page.locator('#start-new-project').fill('Legacy route');await page.locator('#start-title-input').fill('Two toes');
  await expect(page.locator('[name="start-route"]:checked')).toHaveValue('ring_both');                      // 0.99.42: ring_one, then refused
  await page.locator('#start-submit').click();await busy(page);
  await expect(page.locator('#error')).toBeHidden();await expect(page.locator('#start-dialog')).toHaveJSProperty('open',false);
});

test('T42-4: a late solution-guide response leaves the typed cut-off focused',async({page})=>{
  await openExample(page);
  let release,held=false;const gate=new Promise(resolve=>{release=resolve;});
  await page.route('**/api/solution-guide',async route=>{const response=await route.fetch();held=true;await gate;await route.fulfill({response});});
  try{
    await tab(page,'Method & coefficients');await expect.poll(()=>held).toBe(true);
    await page.locator('#lr-max').fill('0.9');await expect(page.locator('#lr-max')).toBeFocused();
    const response=page.waitForResponse(r=>/\/api\/solution-guide$/.test(r.url()));release();await response;
    await expect(page.locator('#solution-guide-card')).not.toContainText('Finding the solutions');
    await expect(page.locator('#lr-max')).toBeFocused();await expect(page.locator('#lr-max')).toHaveValue('0.9');   // 0.99.42: focus lost
    await expect(page.locator('#fad-curve-choice option[value="eq_9_23"]')).toBeDisabled();
  }finally{release();}
});
