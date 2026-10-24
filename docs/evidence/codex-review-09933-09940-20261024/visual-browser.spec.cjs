const {test,expect}=require('./snapshot/tests/browser/fixtures.cjs');
test('review: capture production destinations at desktop and mobile widths',async({page},testInfo)=>{
  for(const width of [1440,390]){
    await page.setViewportSize({width,height:900});await page.goto('/');
    await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
    await testInfo.attach(`home-${width}`,{body:await page.screenshot(),contentType:'image/png'});
    await page.locator('#home [data-home-view="learn"]').click();
    await expect(page.locator('#home-view-search')).toBeVisible();
    await testInfo.attach(`learn-${width}`,{body:await page.screenshot(),contentType:'image/png'});
    await page.goto('/#reference');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
    await testInfo.attach(`reference-${width}`,{body:await page.screenshot(),contentType:'image/png'});
    await page.goto('/#tools');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
    await testInfo.attach(`tools-${width}`,{body:await page.screenshot(),contentType:'image/png'});
  }
});
