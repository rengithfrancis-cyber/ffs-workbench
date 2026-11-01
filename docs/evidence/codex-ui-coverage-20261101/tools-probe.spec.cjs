const {test,expect}=require('./fixtures.cjs');
for(const width of [1440,390])test(`all tools ${width}`,async({page})=>{
 test.setTimeout(120000);await page.setViewportSize({width,height:900});await page.goto('/#tools');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 const ids=await page.locator('[data-open-tool]').evaluateAll(xs=>xs.map(x=>x.dataset.openTool));expect(ids).toHaveLength(21);const rows=[];
 for(const id of ids){if(await page.locator('#nav-tools').isHidden())await page.locator('#nav-toggle').click();await page.locator('#nav-tools').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');await page.locator(`[data-open-tool="${id}"]`).click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');rows.push({id,width,scroll:await page.evaluate(()=>document.documentElement.scrollWidth)});}
 await test.info().attach('layouts',{body:JSON.stringify(rows),contentType:'application/json'});expect(rows.filter(x=>x.scroll>x.width+2)).toEqual([]);
});
