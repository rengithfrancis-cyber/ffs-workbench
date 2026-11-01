const {test,expect}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.63: Codex's closure review of 0.99.62 (docs/CODEX_REVIEW_09962.md), R-85 again. A calculator preset (Load PTB-14 Example 9.6)
// replaces the tool's form state without an input event, so the notice said "No unsaved work was found" and the reload lost the
// inputs. Each tool's form is now compared with the baseline recorded when it first appeared. Codex's probe is repeated inverted.

async function upgradeHealth(page){
  await page.route('**/api/health',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
}
const tabVisible=page=>page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});

test('R-85: a calculator preset is inventoried as changed inputs; the notice never says no unsaved work',async({page})=>{
  await page.goto('/#tools');await busy(page);
  await page.locator('[data-open-tool="circumferential"]').click();await busy(page);
  const before=await page.locator('#cc-inside_radius').inputValue();
  await page.locator('[data-cc-example="9.6"]').click();
  await expect(page.locator('#cc-inside_radius')).toHaveValue('244.47');expect(before).not.toBe('244.47');
  await upgradeHealth(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toBeVisible();
  await expect(banner).not.toContainText('No unsaved work');                                                     // 0.99.62: "No unsaved work was found"
  await expect(banner).toContainText('inputs changed or selected in the Circumferential crack calculator');
  await expect(banner).toContainText('not kept across a reload');
});

test('R-85 control: a calculator opened and left untouched reports no unsaved work; typing in it is then inventoried once',async({page})=>{
  await page.goto('/#tools');await busy(page);
  await page.locator('[data-open-tool="circumferential"]').click();await busy(page);
  await upgradeHealth(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('No unsaved work was found');
  await page.locator('#cc-inside_radius').fill('99');
  await expect(banner).toContainText('inputs changed or selected in the Circumferential crack calculator');
  await expect(banner).not.toContainText('inputs typed or selected in the Circumferential crack tab');              // the calculator entry covers the typed one
  expect(await banner.locator('.update-unsaved li').count()).toBe(1);
});
