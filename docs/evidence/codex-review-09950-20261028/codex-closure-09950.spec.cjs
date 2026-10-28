const {test,expect,openExample,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const out=path.resolve('../evidence');
const num=async(p,s,v)=>{await p.locator(s).fill(String(v));await p.locator(s).dispatchEvent('change');};

test('explicitly clearing ambient yield must remain independent after assessment yield changes',async({page})=>{
 await openExample(page);await tab(page,'Material & stress');
 await page.locator('#material-mode').selectOption('asme_viii');
 await page.locator('#property-specified_yield').fill('');
 await expect(page.locator('#property-specified_yield-note')).toContainText('Entered');
 await tab(page,'Assessment');await num(page,'#yield_strength',30400);
 await tab(page,'Material & stress');
 const value=await page.locator('#property-specified_yield').inputValue();
 const note=await page.locator('#property-specified_yield-note').innerText();
 fs.writeFileSync(path.join(out,'cleared-yield.json'),JSON.stringify({explicit_entry:null,assessment_after:30400,ambient_after:value,note},null,2));
 await page.screenshot({path:path.join(out,'cleared-yield.png'),fullPage:true});
 expect(value).toBe('');
});

test('explicit ambient yield remains independent across unit roundtrip',async({page})=>{
 await openExample(page);await tab(page,'Material & stress');
 await page.locator('#material-mode').selectOption('asme_viii');
 await page.locator('#property-specified_yield').fill('38000');await page.locator('#property-specified_yield').dispatchEvent('input');
 await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
 await page.locator('#units').selectOption('US');await num(page,'#yield_strength',30400);
 await tab(page,'Material & stress');
 expect(Number(await page.locator('#property-specified_yield').inputValue())).toBeCloseTo(38000,5);
});
