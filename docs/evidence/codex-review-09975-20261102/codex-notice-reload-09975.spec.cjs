const {test,expect,tab,fillInputs,runCurrent}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const PSI_TO_MPA=0.006894757293168361;

// 0.99.75: Codex's review of 0.99.74 (docs/CODEX_REVIEW_09974.md), R-89 (P1). A unit switch converted the applied σ0–σ4 but neither the
// recorded membrane-and-bending basis nor the builder's staged σm and σb, so the basis read 20000/5000 "MPa" after an applied US entry
// (a run then reported the basis as not matching), and entries typed before the switch were built in the new units unconverted: SI values
// switched to US and built gave coefficients about 145 times too small and Lr 0.0041 instead of 0.5997. The shared unit transition now
// converts the basis and the staged entries and drops a result fitted in the old units. Codex's three reproductions, inverted.

async function newMembraneBending(page){
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('R-89 units');await page.locator('#start-title-input').fill('σm and σb across a unit switch');
  await page.locator('#ns-loading').selectOption('membrane_bending');
  await page.locator('#start-submit').click();await busy(page);
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','0'],['yield_strength','38000'],['residual_stress','0'],['toughness','80']]);
}
async function buildApply(page,sm,sb){
  if(!(await page.locator('#profile-builder').count()))await page.locator('#profile-open').click();
  await page.locator('#profile-method').selectOption('membrane_bending');
  await page.locator('#profile-membrane').fill(String(sm));await page.locator('#profile-bending').fill(String(sb));
  await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
}
const coefficient=async(page,i)=>Number(await page.locator(`#stress_${i}`).inputValue());


const fs=require('node:fs'),path=require('node:path');const version=process.env.EXPECT_FFS_VERSION||'0.99.75';const out=path.resolve(__dirname,'../../../codex-review-09975-evidence');
test('R90 reload drops the converted helper omitted from the notice',async({page,request})=>{
 const health=await request.get('/api/health');expect(health.headers()['x-ffs-version']).toBe(version);await test.info().attach('served-version',{body:await health.text(),contentType:'application/json'});
 await newMembraneBending(page);await page.locator('#profile-open').click();await page.locator('#profile-method').selectOption('membrane_bending');await page.locator('#profile-membrane').fill('20000');await page.locator('#profile-bending').fill('5000');
 await page.route('**/api/health',async route=>{const response=await route.fetch();await route.fulfill({response,headers:{...response.headers(),'x-ffs-version':'9.9.9'}});});
 await page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
 const banner=page.locator('#update-banner');await expect(banner).toContainText('primary-stress profile');const before=await banner.innerText();
 await page.locator('#units').selectOption('SI');await busy(page);await tab(page,'Material & stress');await tab(page,'Assessment');await busy(page);
 const after=await banner.innerText(),m=await page.locator('#profile-membrane').inputValue();
 fs.writeFileSync(path.join(out,'notice-'+version+'.json'),JSON.stringify({version,before,after,membrane:m},null,2));await page.screenshot({path:path.join(out,'notice-'+version+'.png'),fullPage:true});
 await expect(banner).not.toContainText('primary-stress profile');
 await page.locator('#update-reload').click();await busy(page);await page.locator('#resume-pending').click();await busy(page);await tab(page,'Assessment');await expect(page.locator('#profile-builder')).toHaveCount(0);await page.locator('#profile-open').click();await page.locator('#profile-method').selectOption('membrane_bending');await expect(page.locator('#profile-membrane')).toHaveValue('');await expect(page.locator('#profile-bending')).toHaveValue('');
 fs.writeFileSync(path.join(out,'notice-reload-loss.json'),JSON.stringify({version,before,after,converted_before_reload:m,after_reload_membrane:await page.locator('#profile-membrane').inputValue()},null,2));
});
