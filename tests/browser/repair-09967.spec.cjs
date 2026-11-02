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

for(const action of ['reply','resolve'])for(const before of [false,true])
test(`R-85: a ${action} target chosen ${before?'while the notice is shown':'before the first notice'} is listed at once; cancel clears it at once`,async({page,request})=>{
  await recordWithThread(page,request,`Thread target ${action} ${before}`);
  const banner=page.locator('#update-banner');
  if(before){await upgradeHealth(page);await tabVisible(page);await expect(banner).toContainText('No unsaved work was found');}
  await page.locator(`[data-${action}]`).click();await expect(page.locator('#comment-cancel')).toBeVisible();
  if(!before){await upgradeHealth(page);await tabVisible(page);}
  await expect(banner).toContainText('a comment being written');                                                 // 0.99.66: "No unsaved work was found" (no tab render needed)
  await expect(banner).toContainText('lost on reload unless it is added first');
  await page.locator('#comment-cancel').click();await expect(page.locator('#comment-cancel')).toHaveCount(0);
  await expect(banner).toContainText('No unsaved work was found');                                               // 0.99.66 (before=true): a false warning after cancel
  await tab(page,'Assessment');await tab(page,'Basis & revisions');
  await expect(banner).toContainText('No unsaved work was found');                                               // and still clean after a render
});

test('R-85: a reply typed and added clears the item; the thread choice is not kept as the clean state',async({page,request})=>{
  const rec=await recordWithThread(page,request,'Thread target added');
  await page.locator('[data-reply]').click();await expect(page.locator('#comment-cancel')).toBeVisible();
  await page.locator('#comment-name').fill('H. B.');await page.locator('#comment-body').fill('Reply added before the reload');
  await upgradeHealth(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('a comment being written');
  await page.locator('#comment-submit').click();await expect(page.locator('#status')).toContainText('Comment added');
  await expect(banner).toContainText('No unsaved work was found');
  const threads=await (await request.get(`/api/comments/assessment/${rec.id}`)).json();
  expect(JSON.stringify(threads)).toContain('Reply added before the reload');
});
