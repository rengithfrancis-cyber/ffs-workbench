const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

async function newCylinder(page,title){
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Controls');
  await page.locator('#start-title-input').fill(title);await page.locator('#ns-component').selectOption('cylinder');
  await page.locator('#start-submit').click();await busy(page);
}

// 0.99.39 (UI review U5, EDR-H80)
test('a generic assessment: FAD re-enabled shows and sends Table 9.3; no example preset (UI-015, UI-017)',async({page})=>{
  await newCylinder(page,'FAD default');
  await page.getByRole('tab',{name:'Method & coefficients',exact:true}).click();await busy(page);
  await page.locator('#fad-enabled').uncheck();await page.locator('#fad-enabled').check();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('#interaction-mode option[value="published_example"]')).toHaveCount(0);
  await page.getByRole('tab',{name:'Material & stress',exact:true}).click();
  await expect(page.locator('#example-properties')).toHaveCount(0);
});

test('Eq. 9.23 is unavailable with a non-unit cut-off, with a repair to Eq. 9.22 (UI-018)',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#fad-curve-choice').selectOption('eq_9_23');
  await page.locator('#lr-max-basis').selectOption('c_mn');await page.locator('#cutoff-source').fill('C-Mn plate (test)');
  await tab(page,'Assessment');await tab(page,'Method & coefficients');
  await expect(page.locator('#fad-curve-choice option[value="eq_9_23"]')).toBeDisabled();
  await expect(page.locator('#eq923-conflict')).toContainText('Lr,max = 1.0');
  await page.locator('#eq923-to-922').click();
  await expect(page.locator('#fad-curve-choice')).toHaveValue('eq_9_22');
});

test('the Walker exponent is entered, sent and changes the growth (UI-019)',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Remaining life · 9.5.1');
  await page.locator('#rl-enabled').check();
  await page.locator('#rl-preset').selectOption('custom');await page.locator('#rl-law').selectOption('walker');
  await page.locator('#rl-c').fill('3.6e-10');await page.locator('#rl-n').fill('3');
  await page.locator('#rl-min_load_factor').fill('0.5');
  await page.locator('#rl-data_basis').fill('Walker constants (test)');await page.locator('#rl-environment').fill('Air (test)');
  const run=async m=>{await page.locator('#rl-walker_m').fill(m);
    const req=page.waitForRequest(r=>/\/api\/calculate$/.test(r.url())&&r.method()==='POST');const res=page.waitForResponse(r=>/\/api\/calculate$/.test(r.url()));
    await page.locator('#rl-run').click();const body=JSON.parse((await req).postData());const out=await (await res).json();await busy(page);return [body,out];};
  const [b0,r0]=await run('0');const [b5,r5]=await run('0.5');
  expect(b0.remaining_life.growth.walker_m).toBe(0);expect(b5.remaining_life.growth.walker_m).toBe(0.5);
  expect(r5.remaining_life.steps.step_6.life).not.toBe(r0.remaining_life.steps.step_6.life);
});

test.describe('template fetch failure',()=>{
test.use({expectedResourceErrors:[{pathname:'/api/templates',code:'ERR_FAILED'}]});   // the deliberately failed fetch
test('a failed template fetch is not shown as an empty library (UI-023)',async({page})=>{
  await page.route('**/api/templates',r=>r.request().method()==='GET'?r.abort('failed'):r.continue());
  await page.goto('/');await busy(page);
  await expect(page.locator('#templates-error')).toContainText('not an empty library');
  await expect(page.locator('#templates-count')).toHaveText('not loaded');
  await page.unroute('**/api/templates');
  await page.locator('#templates-retry').click();
  await expect(page.locator('#templates-count')).toHaveText('0 saved');
});
});

test('a draft copied from an outside-surface reproduction does not offer Save as template (UI-022)',async({page})=>{
  await openExample(page,'demethanizer-cd1-2');
  await page.getByRole('tab',{name:'Basis & revisions',exact:true}).click();await page.locator('#basis-create').click();
  if(await page.locator('#project-name').isVisible()){await page.locator('#project-name').fill('Outside copies');await page.locator('#project-submit').click();await busy(page);
    if(!(await page.locator('#draft-title').isVisible()))await page.locator('#basis-create').click();}
  await page.locator('#draft-title').fill('CD1-2 copy');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();await busy(page);
  await page.getByRole('tab',{name:'Basis & revisions',exact:true}).click();
  await expect(page.locator('#save-template')).toHaveCount(0);
  await expect(page.locator('#template-unavailable')).toContainText('cannot be a template');
});
