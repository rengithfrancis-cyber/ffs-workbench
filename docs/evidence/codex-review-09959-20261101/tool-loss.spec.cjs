const {test,expect}=require('./fixtures.cjs');
test('unsaved tool falsely advertised safe to reload',async({page})=>{
await page.goto('/#tools');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');await page.locator('[data-open-tool="level1"]').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const field=page.locator('input[type=number]:visible').first();const id=await field.getAttribute('id');await field.fill('123');
await page.route('**/api/health',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':'9.9.9'}});});
await page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
await expect(page.locator('#update-banner')).toContainText('Nothing unsaved is open; reloading loses no work.');
await page.locator('#update-reload').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');await page.locator('#nav-tools').click();await page.locator('[data-open-tool="level1"]').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');await expect(page.locator('#'+id)).not.toHaveValue('123');
});
