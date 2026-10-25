const fs=require('node:fs');
const {test,expect,tab}=require('./fixtures.cjs');
const cases=JSON.parse(fs.readFileSync('../evidence/browser-cases.json','utf8'));
const results=[];
test('Independent: accepted model value errors and every route open all editor steps',async({page})=>{
 test.setTimeout(1200000);
 for(const row of cases){
  const name=row.body.name;
  const r=await page.request.post('/api/templates',{data:row.body});
  expect(r.status(),name).toBe(201);const id=(await r.json()).id;
  await page.goto('/');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await page.locator(`[data-template-start="${id}"]`).click();await page.waitForLoadState('networkidle');
  await expect(page.locator('[name="start-route"]:checked'),name).toHaveValue(row.route);
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill(name);await page.locator('#start-title-input').fill(name);
  await page.locator('#start-submit').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#error'),name).toBeHidden();
  for(const label of ['Assessment','Material & stress','Method & coefficients','Applicability','Basis & revisions']){
   await tab(page,label);await expect(page.locator('body')).toHaveAttribute('aria-busy','false');await expect(page.locator('#error'),name+' '+label).toBeHidden();
  }
  results.push({name,route:row.route,error:row.error,opened:true});
  fs.writeFileSync('../evidence/browser-probe-results.json',JSON.stringify(results,null,2));
 }
});
