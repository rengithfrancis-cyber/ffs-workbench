// Root-only runner; observed-defect reproduction, frozen d65bd9e.
const {test,expect,openExample,runCurrent,tab,fillInputs}=require('../snapshot/tests/browser/fixtures.cjs');
test('independent UI003: malformed nonblank polynomial silently becomes an assessed unchanged case',async({page},info)=>{
  await openExample(page);await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('plate');
  await page.locator('#plt-opt-loading').selectOption('polynomial');
  for(let n=0;n<5;n++)await page.locator('#plt-opt-s'+n).fill(n===0?'20000':'0');
  await page.locator('#plt-opt-half_width').fill('8');await page.locator('#plt-opt-stress_source').fill('Independent review');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');await fillInputs(page,[['thickness','1'],['depth','0.3'],['half_length','1.2'],['yield_strength','40000'],['residual_stress','0'],['toughness','80']]);
  await page.locator('#load-case-add').click();await expect(page.locator('[data-case-field="primary_stress"]')).toBeEnabled();
  await page.locator('[data-case-field="label"]').fill('5x intended');await page.locator('[data-case-field="primary_stress"]').fill('100000,0,0,0,typo');
  await page.locator('#load-cases-basis').fill('Independent review malformed polynomial');
  const sent=page.waitForRequest(r=>/\/api\/calculate$/.test(r.url())&&r.method()==='POST');const result=await runCurrent(page);const request=JSON.parse((await sent).postData());
  expect(request.load_cases.cases[0].primary_stress).toBeNull();
  expect(result.load_cases.cases[1].blocked).toBeNull();expect(result.load_cases.cases[1].status).toBe('within_envelope');
  expect(result.load_cases.cases[1].lr).toBeCloseTo(result.load_cases.cases[0].lr,12);
  const direct=await page.request.post('/api/calculate',{data:{...request,load_cases:{...request.load_cases,cases:[{label:'valid5x',primary_stress:[100000,0,0,0,0]}]}}});
  expect(direct.status()).toBe(200);const corrected=await direct.json();expect(corrected.load_cases.cases[1].status).toBe('outside_envelope');
  await info.attach('invalid-case-reproduction',{body:JSON.stringify({entered:'100000,0,0,0,typo',request,result,corrected},null,2),contentType:'application/json'});
});
