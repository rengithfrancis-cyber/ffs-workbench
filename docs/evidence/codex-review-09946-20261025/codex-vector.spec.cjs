const fs=require('node:fs');const {test,expect}=require('./fixtures.cjs');
test('Independent fixed-vector structural counterexample',async({page})=>{
 const body=JSON.parse(fs.readFileSync('../evidence/empty-vector-template.json','utf8'));
 const r=await page.request.post('/api/templates',{data:body});expect(r.status()).toBe(201);const id=(await r.json()).id;
 const t=await (await page.request.get('/api/templates/'+id)).json();expect(t.route_check.consistent).toBe(true);
 await page.goto('/');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 await page.locator(`[data-template-start="${id}"]`).click();await page.waitForLoadState('networkidle');
 await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Vector review');await page.locator('#start-title-input').fill('Empty vector');
 await page.locator('#start-submit').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 const fields=await page.locator('[name^="stress_"]').count();expect(fields).toBe(0);
 await page.locator('#run').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('#error')).toBeVisible();
 const result={status:r.status(),consistent:t.route_check.consistent,stress_fields:fields,error:await page.locator('#error').innerText(),body:await page.locator('#workspace-view').innerText()};
 fs.writeFileSync('../evidence/vector-browser-result.json',JSON.stringify(result,null,2));
 await page.screenshot({path:'../evidence/vector-browser.png',fullPage:true});
});
