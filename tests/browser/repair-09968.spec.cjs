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

for(const field of ['name','role','body'])
test(`R-85: a comment ${field} edited while the save is in flight stays listed; the comment keeps the values it was sent with`,async({page,request})=>{
  const rec=await recordWithThread(page,request,'Late comment '+field);
  await page.locator('#comment-name').fill('Original author');await page.locator('#comment-body').fill('Posted comment');
  await upgradeHealth(page);await tabVisible(page);
  const held=await heldPost(page,rec.id);await page.locator('#comment-submit').click();await held.arrived;
  if(field==='role')await page.locator('#comment-role').selectOption('approver');
  else await page.locator('#comment-'+field).fill('LATE UNSAVED '+field);
  held.release();await expect(page.locator('#status')).toContainText('Comment added');
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('a comment being written');                                                 // 0.99.67 (name, role): "No unsaved work was found"
  await expect(banner).not.toContainText('No unsaved work');
  const data=await (await request.get(`/api/comments/assessment/${rec.id}`)).json();
  const posted=data.threads.find(t=>t.body==='Posted comment');expect(posted.author_name).toBe('Original author');expect(posted.author_role).toBe('reviewer');
  if(field==='role')await expect(page.locator('#comment-role')).toHaveValue('approver');else await expect(page.locator('#comment-'+field)).toHaveValue('LATE UNSAVED '+field);
});

test('R-85: a comment saved on record A does not change the baseline of record B opened meanwhile',async({page,request})=>{
  const A=await recordWithThread(page,request,'A pending');
  const br=await request.post('/api/assessments',{data:{...BODY,name:'B unchanged'}});expect(br.status()).toBe(201);const B=await br.json();
  await page.reload();await busy(page);await page.locator(`#history [data-snapshot="${A.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await page.locator('#comment-name').fill('Author A');await page.locator('#comment-body').fill('A saved message');
  await upgradeHealth(page);await tabVisible(page);
  const held=await heldPost(page,A.id);await page.locator('#comment-submit').click();await held.arrived;
  await page.locator(`#history [data-snapshot="${B.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await expect(page.locator('#comment-name')).toHaveValue('');
  await tab(page,'Assessment');await tab(page,'Basis & revisions');
  const banner=page.locator('#update-banner');await expect(banner).toContainText('No unsaved work was found');
  held.release();await expect(page.locator('#status')).toContainText('Comment added');
  await expect(page.locator('#comment-name')).toHaveValue('');
  await tab(page,'Assessment');await tab(page,'Basis & revisions');
  await expect(banner).toContainText('No unsaved work was found');                                               // 0.99.67: "a comment being written" on B
  const data=await (await request.get(`/api/comments/assessment/${A.id}`)).json();
  expect(data.threads.some(t=>t.body==='A saved message'&&t.author_name==='Author A')).toBe(true);
});

test('R-85 control: metadata unchanged during the save is the clean state afterwards',async({page,request})=>{
  const rec=await recordWithThread(page,request,'Unchanged metadata');
  await page.locator('#comment-name').fill('Steady author');await page.locator('#comment-label').fill('Section 4');await page.locator('#comment-body').fill('Steady comment');
  await upgradeHealth(page);await tabVisible(page);
  await page.locator('#comment-submit').click();await expect(page.locator('#status')).toContainText('Comment added');
  await expect(page.locator('#comment-name')).toHaveValue('Steady author');
  await expect(page.locator('#update-banner')).toContainText('No unsaved work was found');
  const data=await (await request.get(`/api/comments/assessment/${rec.id}`)).json();
  expect(data.threads.some(t=>t.body==='Steady comment'&&t.author_name==='Steady author')).toBe(true);
});
