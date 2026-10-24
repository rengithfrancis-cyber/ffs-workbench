// Independent regression probes. Root may run using the isolated browser fixture; this agent did not launch a server/browser.
// Tests assert the defect explicitly so a pass means the documented reproduction was observed on d65bd9e.
const fs=require('node:fs'),path=require('node:path');
const {test,expect,openExample,tab}=require('../snapshot/tests/browser/fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

test('review: a stale hole route changes the reference reproduction FAD default',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await expect(page.locator('#interaction-mode')).toHaveValue('published_example');
  await page.locator('#component-geometry').selectOption('hole');
  await page.locator('#nav-reference').click();
  const request=page.waitForRequest(r=>r.method()==='POST'&&/\/api\/calculate$/.test(r.url()));
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&/\/api\/calculate$/.test(r.url()));
  await page.locator('#reference-view [data-example="sample-9-5"]').click();
  const sent=(await request).postDataJSON(),out=await (await response).json();await busy(page);
  expect(sent.hole).toBeUndefined();expect(sent.fad.interaction_mode).toBe('table_9_3');
  expect(out.method).toBe('KCSCLE1');
  await testInfo.attach('reference-after-hole',{body:JSON.stringify({sent,out},null,2),contentType:'application/json'});
});

test('review: typing a non-unit entered cutoff leaves Eq 9.23 enabled',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#lr-max').fill('0.9');
  await expect(page.locator('#fad-curve-choice option[value="eq_9_23"]')).toBeEnabled();
  await page.locator('#fad-curve-choice').selectOption('eq_9_23');
  await expect(page.locator('#eq923-conflict')).toHaveCount(0);
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&/\/api\/calculate$/.test(r.url()));
  await page.locator('#run').click();
  const r=await response,body=await r.json();await busy(page);
  expect(r.status()).toBe(422);
  await testInfo.attach('cutoff-rejection',{body:JSON.stringify(body,null,2),contentType:'application/json'});
});

test('review: incomplete contradictory template presents cylinder then starts plate',async({page},testInfo)=>{
  await page.goto('/');await busy(page);
  const body=JSON.parse(fs.readFileSync(path.join(__dirname,'incomplete-template-request.json'),'utf8'));
  const made=await page.request.post('/api/templates',{data:body});expect(made.status(),await made.text()).toBe(201);
  const saved=await made.json();await page.reload();await busy(page);
  await page.locator(`[data-template-start="${saved.id}"]`).click();
  await expect(page.locator('#ns-component')).toHaveValue('cylinder');
  await page.locator('#start-new-project').fill('Incomplete template review');
  await page.locator('#start-title-input').fill('Declared cylinder');
  await expect(page.locator('[name="start-route"]:checked')).toHaveValue('cyl_long_surface');
  await page.locator('#start-submit').click();await busy(page);
  await tab(page,'Method & coefficients');
  await expect(page.locator('#component-geometry')).toHaveValue('plate');
  await testInfo.attach('accepted-template',{body:JSON.stringify(saved,null,2),contentType:'application/json'});
});

test('review: changing an already started sample to a plate retains cylinder guidance',async({page})=>{
  await page.goto('/');await busy(page);await page.locator('#nav-learn').click();
  await page.locator('[data-sample="sample-01"]').click();
  await expect(page.locator('#start-submit')).toBeEnabled();
  await page.locator('#start-submit').click();await busy(page);
  await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await tab(page,'Assessment');
  await expect(page.locator('#sample-panel')).toBeVisible();
  await expect(page.locator('#sample-panel')).toContainText('Sample:');
});
