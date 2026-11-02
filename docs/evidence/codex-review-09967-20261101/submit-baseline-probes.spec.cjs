const {test,expect,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.67: Codex's closure review of 0.99.66 (docs/CODEX_REVIEW_09966.md), R-85 narrowed to the comment thread target. The comment
// draft's baseline was taken at first observation, so a Reply or Resolve chosen before the first notice inventory was captured as the
// clean state (no warning; a false warning after cancel), and a choice made while the notice was visible did not refresh it, because the
// target buttons fire no input event. The baseline is now taken where the clean draft is created (after the actor prefill, before any
// command) and every target command refreshes the notice. Codex's four probes (Reply/Resolve × notice before/after), inverted.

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

async function heldPost(page,id){
 let release,ready;const gate=new Promise(r=>release=r),arrived=new Promise(r=>ready=r);
 await page.route(`**/api/comments/assessment/${id}`,async route=>{if(route.request().method()!=='POST')return route.continue();const response=await route.fetch();ready();await gate;await route.fulfill({response});});
 return {release,arrived};
}
for(const field of ['name','role','body'])test('independent pending comment '+field+' baseline',async({page,request})=>{
 const rec=await recordWithThread(page,request,'Pending baseline '+field);
 await page.locator('#comment-name').fill('Original author');await page.locator('#comment-body').fill('Posted comment');
 await upgradeHealth(page);await tabVisible(page);
 const held=await heldPost(page,rec.id);await page.locator('#comment-submit').click();await held.arrived;
 if(field==='role')await page.locator('#comment-role').selectOption('approver');
 else await page.locator('#comment-'+field).fill('LATE UNSAVED '+field);
 held.release();await expect(page.locator('#status')).toContainText('Comment added');
 const banner=page.locator('#update-banner');
 if(field==='body')await expect(banner).toContainText('a comment being written');
 else await expect(banner).toContainText('No unsaved work was found');
 await page.screenshot({path:`pending-${field}.png`,fullPage:true});
 const data=await(await request.get(`/api/comments/assessment/${rec.id}`)).json();
 const posted=data.threads.find(t=>t.body==='Posted comment');expect(posted.author_name).toBe('Original author');expect(posted.author_role).toBe('reviewer');
 await page.unroute(`**/api/comments/assessment/${rec.id}`);
 if(field!=='body'){
  await page.locator('#update-reload').click();await busy(page);await expect(page.locator('#home')).toBeVisible();
  await page.locator(`#history [data-snapshot="${rec.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  if(field==='role')await expect(page.locator('#comment-role')).toHaveValue('reviewer');
  else await expect(page.locator('#comment-name')).not.toHaveValue('LATE UNSAVED name');
 }
});
test('independent old-record completion changes the new record baseline',async({page,request})=>{
 const A=await recordWithThread(page,request,'A pending');
 const br=await request.post('/api/assessments',{data:{...BODY,name:'B unchanged'}});expect(br.status()).toBe(201);const B=await br.json();
 // Reload once so the new saved record is present in navigation.
 await page.reload();await busy(page);await page.locator(`#history [data-snapshot="${A.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
 await page.locator('#comment-name').fill('Author A');await page.locator('#comment-body').fill('A saved message');
 await upgradeHealth(page);await tabVisible(page);
 const held=await heldPost(page,A.id);await page.locator('#comment-submit').click();await held.arrived;
 await page.locator(`#history [data-snapshot="${B.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
 await expect(page.locator('#comment-name')).toHaveValue('');
 await tab(page,'Assessment');await tab(page,'Basis & revisions');
 await expect(page.locator('#update-banner')).toContainText('No unsaved work was found');
 held.release();await expect(page.locator('#status')).toContainText('Comment added');
 await expect(page.locator('#comment-name')).toHaveValue('');
 await expect(page.locator('#update-banner')).toContainText('a comment being written');
 await page.screenshot({path:'cross-record-baseline.png',fullPage:true});
 await page.unroute(`**/api/comments/assessment/${A.id}`);
});
