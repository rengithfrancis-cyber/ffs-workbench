const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');
const fs=require('node:fs');const path=require('node:path');
const out=path.resolve('../evidence');
const busy=p=>expect(p.locator('body')).toHaveAttribute('aria-busy','false');
const num=async(p,s,v)=>{await p.locator(s).fill(String(v));await p.locator(s).dispatchEvent('change');};
test('explicit ambient yield equal to assessment yield must remain independent',async({page})=>{
 await openExample(page);await tab(page,'Material & stress');
 await page.locator('#material-mode').selectOption('asme_viii');
 const initial=await page.locator('#property-specified_yield').inputValue();
 await num(page,'#property-specified_yield',initial);
 await tab(page,'Assessment');await num(page,'#yield_strength',Number(initial)*0.8);
 await tab(page,'Material & stress');
 const actual=await page.locator('#property-specified_yield').inputValue();
 fs.writeFileSync(path.join(out,'explicit-yield.json'),JSON.stringify({explicit_ambient:initial,assessment_after:Number(initial)*0.8,ambient_after:actual}));
 await page.screenshot({path:path.join(out,'explicit-yield.png'),fullPage:true});
 expect(actual).toBe(initial);
});
test('preview agrees with actual run for Annex 9H and zero residual profile',async({page,request})=>{
 const b=JSON.parse(fs.readFileSync(path.join(out,'constraint-request.json')));
 const save=await request.post('/api/assessments',{data:{...b,name:'Independent 9H preview'}});expect(save.status()).toBe(201);const rec=await save.json();
 await page.goto('/');await busy(page);await page.locator('#history button').filter({hasText:'Independent 9H preview'}).click();await busy(page);
 await tab(page,'Material & stress');await expect(page.locator('#material-preview')).toContainText('Kmat');
 const text=await page.locator('#material-preview').innerText();const r=await request.post('/api/calculate',{data:b});expect(r.ok()).toBeTruthy();const run=await r.json();
 fs.writeFileSync(path.join(out,'browser-preview.json'),JSON.stringify({text,actual:run.material},null,2));await page.screenshot({path:path.join(out,'constraint-preview.png'),fullPage:true});
 expect(text).toContain((run.material.toughness/1000).toFixed(2));
});
test('declared weld label agrees with default profile on embedded plate',async({page})=>{
 await openExample(page);await tab(page,'Method & coefficients');
 await page.locator('#sg-component').selectOption('plate');await page.locator('#sg-crack').selectOption('embedded');await page.locator('#sg-loading').selectOption('membrane_bending');await page.locator('#sg-joint').selectOption('repair');
 const buttons=page.locator('[data-apply-candidate]');await expect(buttons.first()).toBeVisible();await buttons.first().click();await busy(page);
 await tab(page,'Material & stress');await page.locator('#residual-mode').selectOption('annex_9d');
 const data={note:await page.locator('#residual-weld-note').innerText(),weld:await page.locator('#property-residual-weld').inputValue(),shell:await page.locator('#property-residual-shell').count()?await page.locator('#property-residual-shell').inputValue():null};
 fs.writeFileSync(path.join(out,'weld-default.json'),JSON.stringify(data,null,2));await page.screenshot({path:path.join(out,'weld-default.png'),fullPage:true});
 expect(data.weld).toBe('repair');
});
test('Master Curve on round bar must not crash the request checker',async({page,request})=>{
 const cases=JSON.parse(fs.readFileSync(path.join(out,'master-curve-500.json')));const b=cases.find(x=>x.sample==='sample-14').request;const baseline=structuredClone(b);baseline.material={mode:'supplied'};
 const catalog=await (await request.get('/api/samples')).json();fs.writeFileSync(path.join(out,'samples-api-shape.json'),JSON.stringify(catalog).slice(0,2000));
 baseline.inputs.toughness=50000;
 const save=await request.post('/api/assessments',{data:{...baseline,name:'Independent bar Master Curve'}});expect(save.status(),await save.text()).toBe(201);
 await page.goto('/');await busy(page);await page.locator('#history button').filter({hasText:'Independent bar Master Curve'}).click();await busy(page);
 await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('master_curve');await num(page,'#property-reference_temperature',0);
 await page.locator('#property-material-reference_source').fill('ASTM E1921 test');
 const resp=page.waitForResponse(r=>r.url().endsWith('/api/request-check')&&r.request().postDataJSON()?.material?.applicability_note==='Ferritic material');
 await page.locator('#property-material-applicability_note').fill('Ferritic material');const r=await resp;
 await page.screenshot({path:path.join(out,'master-curve-500.png'),fullPage:true});fs.writeFileSync(path.join(out,'master-curve-browser.json'),JSON.stringify({status:r.status(),text:await r.text(),page:await page.locator('#panel-properties').count()?await page.locator('#panel-properties').innerText():await page.locator('#material-preview').innerText()},null,2));expect(r.status()).toBe(200);
});
