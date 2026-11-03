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


test.beforeEach(async({request},info)=>{const h=await request.get('/api/health');expect(h.headers()['x-ffs-version']).toBe('0.99.76');expect(await (await request.get('/app.js')).text()).toContain("FRONTEND_VERSION='0.99.76'");await info.attach('served-version',{body:await h.text(),contentType:'application/json'});});

const fs=require('node:fs'),path=require('node:path');const out=path.resolve(__dirname,'../../../codex-review-09976-evidence');
test('method choice survives repeated conversion and reverting choice clears warning',async({page})=>{
 await newMembraneBending(page);await openBuilder(page,null);await newerServer(page);const b=page.locator('#update-banner');await expect(b).not.toContainText(PROFILE_ITEM);
 await page.locator('#profile-method').selectOption('membrane_bending');await away(page);await expect(b).toContainText(PROFILE_ITEM);
 for(const unit of ['SI','US','SI']){await page.locator('#units').selectOption(unit);await busy(page);await away(page);await expect(b).toContainText(PROFILE_ITEM);}
 await page.locator('#profile-method').selectOption('points');await away(page);await expect(b).not.toContainText(PROFILE_ITEM);
});
test('distance points comments and source survive conversion and explicit reset clears baseline',async({page})=>{
 await newMembraneBending(page);await openBuilder(page,null);await newerServer(page);const b=page.locator('#update-banner');
 await page.locator('#profile-x-basis').selectOption('distance');await page.locator('#profile-points').fill('# measured FEA\n0 25000\n0.25 22500\n0.5 20000\n0.75 17500\n1 15000');await page.locator('#profile-source').fill('Independent FEA');await away(page);
 for(const unit of ['SI','US']){await page.locator('#units').selectOption(unit);await busy(page);await away(page);await expect(b).toContainText(PROFILE_ITEM);await expect(page.locator('#profile-points')).toHaveValue(/# measured FEA/);await expect(page.locator('#profile-source')).toHaveValue('Independent FEA');}
 await page.locator('#profile-points').fill('');await page.locator('#profile-source').fill('');await page.locator('#profile-x-basis').selectOption('x_over_t');await away(page);await expect(b).not.toContainText(PROFILE_ITEM);
});
test('same-turn input then units retains warning before settleEdits',async({page})=>{
 await newMembraneBending(page);await openBuilder(page,null);await newerServer(page);
 await page.evaluate(()=>{const input=document.querySelector('#profile-points');input.value='0 25000\n0.25 22500\n0.5 20000\n0.75 17500\n1 15000';input.dispatchEvent(new Event('input',{bubbles:true}));const units=document.querySelector('#units');units.value='SI';units.dispatchEvent(new Event('change',{bubbles:true}));});
 await busy(page);await away(page);await expect(page.locator('#update-banner')).toContainText(PROFILE_ITEM);await expect(page.locator('#profile-points')).toHaveValue(/^0 172.368/);
 fs.writeFileSync(path.join(out,'same-turn.json'),JSON.stringify({banner:await page.locator('#update-banner').innerText(),points:await page.locator('#profile-points').inputValue()},null,2));
});
test('unapplied source-only work remains warned and no entries are silently persisted',async({page})=>{
 await newMembraneBending(page);await openBuilder(page,null);await page.locator('#profile-source').fill('Unapplied stress report');await newerServer(page);
 await page.locator('#units').selectOption('SI');await busy(page);await away(page);await expect(page.locator('#update-banner')).toContainText(PROFILE_ITEM);await expect(page.locator('#update-banner')).toContainText('lost on reload');
 await page.screenshot({path:path.join(out,'source-warning.png'),fullPage:true});await page.locator('#update-reload').click();await busy(page);await page.locator('#resume-pending').click();await busy(page);await openBuilder(page,null);await expect(page.locator('#profile-source')).toHaveValue('');
});
