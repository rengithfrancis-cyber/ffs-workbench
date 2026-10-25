const fs=require('node:fs'),path=require('node:path');
const {test:base,expect,openExample,tab}=require(path.join(process.env.FFS_REVIEW_SOURCE||path.join(__dirname,'snapshot'),'tests/browser/fixtures.cjs'));
const test=base.extend({browserErrors:[async({page},use,info)=>{
 const errors=[];page.on('pageerror',error=>errors.push({message:error.message,stack:error.stack}));
 await use();await info.attach('independent-page-errors',{body:JSON.stringify(errors,null,2),contentType:'application/json'});
 if(info.title.startsWith('valid defaulted'))expect(errors.some(e=>e.message.includes('toUpperCase'))).toBe(true);
 else expect(errors).toEqual([]);
},{auto:true}]});
test('reference example template save correctly derives its unique route',async({page},info)=>{
 await openExample(page,'demethanizer-cd1-1');
 await tab(page,'Basis & revisions');
 await page.locator('#basis-create').click();
 if(await page.locator('#project-name').isVisible()){
  await page.locator('#project-name').fill('Reference templates');await page.locator('#project-submit').click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  if(!(await page.locator('#draft-title').isVisible()))await page.locator('#basis-create').click();
 }
 await page.locator('#draft-title').fill('Copied reference');
 await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
 await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 await tab(page,'Basis & revisions');
 await page.locator('#save-template').click();await page.locator('#tpl-name').fill('Reference template review');
 const response=page.waitForResponse(r=>r.request().method()==='POST'&&r.url().endsWith('/api/templates'));
 await page.locator('#tpl-submit').click();const r=await response;
 await info.attach('reference-template-response',{body:JSON.stringify({status:r.status(),request:r.request().postDataJSON(),response:await r.json()},null,2),contentType:'application/json'});
 expect(r.status()).toBe(201);
});
test('valid defaulted circumferential template crashes when opened',async({page},info)=>{
 const body=JSON.parse(fs.readFileSync(path.join(__dirname,'correct-empty-circ-template.json'),'utf8'));
 await page.goto('/');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 const r=await page.request.post('/api/templates',{data:body});expect(r.status()).toBe(201);const t=await r.json();
 const check=await (await page.request.get('/api/templates/'+t.id)).json();expect(check.route_check.consistent).toBe(true);
 await page.reload();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 await page.locator(`[data-template-start="${t.id}"]`).click();
 await page.locator('#start-new-project').fill('Defaulted block');await page.locator('#start-title-input').fill('Correct circ declaration');
 await page.locator('#start-submit').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 await tab(page,'Method & coefficients');
 await expect(page.locator('#crack-orientation')).toHaveCount(0);
 await info.attach('accepted-template',{body:JSON.stringify(check,null,2),contentType:'application/json'});
 await info.attach('screen',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
