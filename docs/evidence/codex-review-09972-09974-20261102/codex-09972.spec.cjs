const {test,expect,openExample,tab,runCurrent}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');const out=path.resolve(__dirname,'../../../codex-review-09974-evidence');
const busy=p=>expect(p.locator('body')).toHaveAttribute('aria-busy','false');
test('moved material fields round-trip units and preserve request and result',async({page})=>{
 await openExample(page);await tab(page,'Material & stress');
 let sent=page.waitForRequest(r=>r.method()==='POST'&&/\/api\/calculate$/.test(r.url()));const before=await runCurrent(page);const a=(await sent).postDataJSON();
 await tab(page,'Assessment');await page.locator('#units').selectOption('SI');await busy(page);await tab(page,'Material & stress');
 expect(Number(await page.locator('#yield_strength').inputValue())).toBeCloseTo(262.0007771404,4);
 await tab(page,'Assessment');await page.locator('#units').selectOption('US');await busy(page);await tab(page,'Material & stress');
 sent=page.waitForRequest(r=>r.method()==='POST'&&/\/api\/calculate$/.test(r.url()));const after=await runCurrent(page);const b=(await sent).postDataJSON();
 for(const key of ['yield_strength','toughness','residual_stress'])expect(b.inputs[key]).toBeCloseTo(a.inputs[key],7);
 expect(after.material.toughness).toBeCloseTo(before.material.toughness,7);
 fs.writeFileSync(path.join(out,'editor-unit-roundtrip.json'),JSON.stringify({before:a,after:b},null,2));
});
test('new material designation and moved fields restore from browser pending work',async({page})=>{
 await page.goto('/');await busy(page);await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Independent pending');await page.locator('#start-title-input').fill('Pending material');await page.locator('#start-submit').click();await busy(page);
 await tab(page,'Material & stress');await page.locator('#material-designation').fill('Independent steel');await page.locator('#yield_strength').fill('41000');await page.locator('#toughness').fill('85');await page.locator('#residual_stress').fill('12000');
 await page.reload();await busy(page);await page.locator('#resume-pending').click();await busy(page);await tab(page,'Material & stress');
 await expect(page.locator('#material-designation')).toHaveValue('Independent steel');await expect(page.locator('#yield_strength')).toHaveValue('41000');await expect(page.locator('#toughness')).toHaveValue('85');await expect(page.locator('#residual_stress')).toHaveValue('12000');
 await page.screenshot({path:path.join(out,'editor-pending-restored.png'),fullPage:true});
});
