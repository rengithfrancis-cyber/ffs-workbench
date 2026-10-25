const fs=require('node:fs'),path=require('node:path');
const {test,expect}=require(path.join(process.env.FFS_REVIEW_SOURCE||path.join(__dirname,'snapshot'),'tests/browser/fixtures.cjs'));
const rows=JSON.parse(fs.readFileSync(path.join(__dirname,'partial-probe.json'),'utf8'));
for(const name of ['null_load_case','missing_cases','null_cases','null_declarations']){
 test(`accepted ${name} template cannot start`,async({page},info)=>{
  await page.goto('/');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  const body=rows.find(r=>r.name===name).request;
  const made=await page.request.post('/api/templates',{data:body});expect(made.status()).toBe(201);const t=await made.json();
  const read=await (await page.request.get('/api/templates/'+t.id)).json();expect(read.route_check.consistent).toBe(true);
  await page.reload();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await page.locator(`[data-template-start="${t.id}"]`).click();
  await page.waitForLoadState('networkidle');
  await expect(page.locator('[name="start-route"]:checked')).toHaveValue('cyl_circ_surface');
  await page.locator('#start-new-project').fill(name);await page.locator('#start-title-input').fill(name);
  await page.locator('#start-submit').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#error')).toBeVisible();
  await expect(page.locator('#error')).toContainText(/Cannot (read properties|convert undefined or null)/);
  await info.attach('accepted-but-unusable',{body:JSON.stringify({name,request:body,route_check:read.route_check,error:await page.locator('#error').innerText()},null,2),contentType:'application/json'});
 });
}
