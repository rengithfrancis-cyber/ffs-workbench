const {test,expect,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.68: Codex's closure review of 0.99.67 (docs/CODEX_REVIEW_09967.md), R-85 again. The post-submit comment baseline (0.99.67) was
// built from the live draft after the await, so an author name or role edited while the save was in flight read as clean although the
// server had the earlier value, and the baseline was written against whichever comment draft was open, so a completion for record A
// reset record B's baseline (a false warning on B). The baseline is now fed the values the write carried, captured before the await,
// and bound to the draft that started it. Codex's four probes (late name, late role, late body control, cross-record), inverted.

async function upgradeHealth(page){
  await page.route('**/api/health',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
}
const tabVisible=page=>page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
const BODY=JSON.parse(fs.readFileSync(path.join(__dirname,'../../docs/evidence/codex-review-09952-20261028/constraint-request.json'),'utf8'));
async function recordWithThread(page,request,name){
  const a=await request.post('/api/assessments',{data:{...BODY,name}});expect(a.status()).toBe(201);const rec=await a.json();
  const c=await request.post(`/api/comments/assessment/${rec.id}`,{data:{body:'Existing thread',author_name:'Fixture',author_role:'reviewer'}});expect(c.status()).toBe(201);
  await page.goto('/');await busy(page);await page.locator(`#history [data-snapshot="${rec.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await expect(page.locator('[data-reply]')).toHaveCount(1);
  return rec;
}
// Holds the successful POST response after the server has committed it, until release().
async function heldPost(page,id){
  let release,ready;const gate=new Promise(r=>release=r),arrived=new Promise(r=>ready=r);
  await page.route(`**/api/comments/assessment/${id}`,async route=>{if(route.request().method()!=='POST')return route.continue();const response=await route.fetch();ready();await gate;await route.fulfill({response});});
  return {release,arrived};
}

for(const field of ['role'])test('independent settled late metadata '+field,async({page,request})=>{
 const rec=await recordWithThread(page,request,'Settled metadata '+field);
 await page.locator('#comment-name').fill('Author');await page.locator('#comment-body').fill('Sent body');
 await upgradeHealth(page);await tabVisible(page);
 const held=await heldPost(page,rec.id);await page.locator('#comment-submit').click();await held.arrived;
 if(field==='role')await page.locator('#comment-role').selectOption('approver');
 if(field==='step')await page.locator('#comment-step').selectOption('7');
 if(field==='label')await page.locator('#comment-label').fill('Later section');
 held.release();await expect(page.locator('#status')).toContainText('Comment added');
 await tab(page,'Assessment');await tab(page,'Basis & revisions');
 await expect(page.locator('#update-banner')).toContainText('No unsaved work was found');
 const data=await(await request.get(`/api/comments/assessment/${rec.id}`)).json();const saved=data.threads.find(t=>t.body==='Sent body');
 expect(saved.author_role).toBe('reviewer');
 await page.unroute(`**/api/comments/assessment/${rec.id}`);
});
