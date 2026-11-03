const {test,expect,tab,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.76: Codex's review of 0.99.75 (docs/CODEX_REVIEW_09975.md), R-90 (P2). The 0.99.75 unit switch installed the converted builder as a
// new object, so the profile owner's clean baseline was retaken from its already-edited, already-converted fields and the update notice
// forgot the unapplied entries (a reload then lost them unwarned). The baseline now converts with the builder: an edited builder stays
// listed, an untouched one stays clean, and Apply or Close still clears the item. Codex's notice assertion, inverted, with its controls.

const PROFILE_ITEM='primary-stress profile';
async function newMembraneBending(page){
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('R-90 notice');await page.locator('#start-title-input').fill('unapplied entries across a unit switch');
  await page.locator('#ns-loading').selectOption('membrane_bending');
  await page.locator('#start-submit').click();await busy(page);
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','0'],['yield_strength','38000'],['residual_stress','0'],['toughness','80']]);
}
async function openBuilder(page,method='membrane_bending'){await page.locator('#profile-open').click();if(method)await page.locator('#profile-method').selectOption(method);}   // choosing a method is itself a recorded choice (0.99.66)
async function typeEntries(page,sm,sb){await page.locator('#profile-membrane').fill(String(sm));await page.locator('#profile-bending').fill(String(sb));}
// A newer server version is simulated through the health response and the foreground check, as in Codex's reproduction.
async function newerServer(page){
  await page.route('**/api/health',async route=>{const response=await route.fetch();await route.fulfill({response,headers:{...response.headers(),'x-ffs-version':'9.9.9'}});});
  await page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
  await expect(page.locator('#update-banner')).toBeVisible();
}
async function away(page){await tab(page,'Material & stress');await tab(page,'Assessment');await busy(page);}

test('an edited builder stays listed by the update notice across a unit switch, and the fate still names the reload',async({page})=>{
  await newMembraneBending(page);await openBuilder(page);await typeEntries(page,20000,5000);
  await newerServer(page);
  const banner=page.locator('#update-banner');await expect(banner).toContainText(PROFILE_ITEM);await expect(banner).toContainText('lost on reload');
  await page.locator('#units').selectOption('SI');await busy(page);
  await expect(page.locator('#profile-membrane')).toHaveValue(/^137\.895/);
  await expect(banner).toContainText(PROFILE_ITEM);                                                // Codex's failing assertion on 0.99.75
  await away(page);
  await expect(banner).toContainText(PROFILE_ITEM);await expect(banner).toContainText('lost on reload');
  await expect(page.locator('#profile-membrane')).toHaveValue(/^137\.895/);await expect(page.locator('#profile-bending')).toHaveValue(/^34\.4737/);
  await page.locator('#units').selectOption('US');await busy(page);await away(page);                 // and back again
  await expect(banner).toContainText(PROFILE_ITEM);await expect(page.locator('#profile-membrane')).toHaveValue(/^20000(\.0+)?$/);
});

test('an untouched builder is not listed before or after a unit switch (no permanent false warning)',async({page})=>{
  await newMembraneBending(page);await openBuilder(page,null);                                      // opened, nothing typed or chosen
  await newerServer(page);
  const banner=page.locator('#update-banner');await expect(banner).not.toContainText(PROFILE_ITEM);
  await page.locator('#units').selectOption('SI');await busy(page);await away(page);
  await expect(page.locator('#profile-builder')).toHaveCount(1);await expect(banner).not.toContainText(PROFILE_ITEM);
  await page.locator('#units').selectOption('US');await busy(page);await away(page);
  await expect(banner).not.toContainText(PROFILE_ITEM);
});

test('after a conversion, fitting and applying the converted entries clears the item',async({page})=>{
  await newMembraneBending(page);await openBuilder(page);await typeEntries(page,20000,5000);
  await newerServer(page);const banner=page.locator('#update-banner');await expect(banner).toContainText(PROFILE_ITEM);
  await page.locator('#units').selectOption('SI');await busy(page);await expect(banner).toContainText(PROFILE_ITEM);
  await expect(page.locator('#profile-apply')).toHaveCount(0);                                        // the old-unit fit is dropped (0.99.75)
  await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
  await expect(page.locator('#profile-builder')).toHaveCount(0);await away(page);
  await expect(banner).not.toContainText(PROFILE_ITEM);
  expect(Number(await page.locator('#stress_0').inputValue())).toBeCloseTo(172.36893,3);                // σ0 = σm + σb in MPa
});

test('after a conversion, closing the builder clears the item and reopening starts clean',async({page})=>{
  await newMembraneBending(page);await openBuilder(page);await typeEntries(page,20000,5000);
  await newerServer(page);const banner=page.locator('#update-banner');await expect(banner).toContainText(PROFILE_ITEM);
  await page.locator('#units').selectOption('SI');await busy(page);await expect(banner).toContainText(PROFILE_ITEM);
  await page.locator('#profile-close').click();await busy(page);await away(page);
  await expect(banner).not.toContainText(PROFILE_ITEM);
  await openBuilder(page,null);await away(page);
  await expect(banner).not.toContainText(PROFILE_ITEM);
  await page.locator('#profile-method').selectOption('membrane_bending');await typeEntries(page,150,30);await expect(banner).toContainText(PROFILE_ITEM);
});

test.beforeEach(async({request},info)=>{const h=await request.get('/api/health');expect(h.headers()['x-ffs-version']).toBe('0.99.76');expect(await (await request.get('/app.js')).text()).toContain("FRONTEND_VERSION='0.99.76'");await info.attach('served-version',{body:await h.text(),contentType:'application/json'});});
