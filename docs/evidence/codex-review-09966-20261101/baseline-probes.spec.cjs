const {test,expect,openExample,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.66: Codex's closure review of 0.99.65 (docs/CODEX_REVIEW_09965.md), R-85 again. An edit classified as "staged" was skipped by the
// ledger on the assumption that the owner's notice predicate covered every field; the review predicate checked notes and dispositions
// only, the profile predicate text, source and result only, so a reviewer name, a review outcome or the profile x-column choice got
// "No unsaved work was found" and was lost on reload. Each in-place owner now compares its complete editable state with the baseline
// taken when its object was first seen, and a staged record is listed whenever its owner still differs. Codex's probes, inverted.

async function upgradeServer(page){
  await page.route('**/api/health',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
}
const tabVisible=page=>page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
const items=page=>page.locator('#update-banner .update-unsaved li');
const BODY=JSON.parse(fs.readFileSync(path.join(__dirname,'../../docs/evidence/codex-review-09952-20261028/constraint-request.json'),'utf8'));
async function savedRecordReviewCard(page,request,name){
  const a=await request.post('/api/assessments',{data:{...BODY,name}});expect(a.status()).toBe(201);const record=await a.json();
  await page.goto('/');await busy(page);
  await page.locator(`#history [data-snapshot="${record.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await expect(page.locator('#review-card')).toHaveAttribute('data-id',record.id);
  return record;
}

for(const action of ['reply','resolve'])for(const before of [false,true])test('independent '+action+' baseline, notice before choice = '+before,async({page,request})=>{
 const a=await request.post('/api/assessments',{data:{...BODY,name:'Reply baseline'}});expect(a.status()).toBe(201);const rec=await a.json();
 const c=await request.post(`/api/comments/assessment/${rec.id}`,{data:{body:'Existing thread',author_name:'Fixture',author_role:'reviewer'}});expect(c.status()).toBe(201);
 await page.goto('/');await busy(page);await page.locator(`#history [data-snapshot="${rec.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
 await expect(page.locator('[data-reply]')).toHaveCount(1);
 if(before){await upgradeServer(page);await tabVisible(page);await expect(page.locator('#update-banner')).toContainText('No unsaved work');}
 await page.locator(`[data-${action}]`).click();await expect(page.locator('#comment-cancel')).toBeVisible();
 if(!before){await upgradeServer(page);await tabVisible(page);}
 const banner=page.locator('#update-banner');
 await expect(banner).toContainText('No unsaved work was found');
 if(before){await tab(page,'Assessment');await tab(page,'Basis & revisions');await expect(banner).toContainText('a comment being written');}
 await page.screenshot({path:`${action}-baseline-${before}.png`,fullPage:true});
 await page.locator('#comment-cancel').click();await expect(page.locator('#comment-cancel')).toHaveCount(0);
 // The live UI should notify without an extra focus event, but force a harmless tab render to inventory current state too.
 await tab(page,'Assessment');await tab(page,'Basis & revisions');
 if(before)await expect(banner).toContainText('No unsaved work');
 else await expect(banner).toContainText('a comment being written');
});
