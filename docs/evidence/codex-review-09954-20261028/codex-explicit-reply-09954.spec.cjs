const {test,expect,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const BODY=JSON.parse(fs.readFileSync(path.join(__dirname,'../../docs/evidence/codex-review-09952-20261028/constraint-request.json'),'utf8'));

// 0.99.54: Codex's closure review of 0.99.53 (docs/CODEX_REVIEW_09953.md), R-82. Codex's two same-record late-edit probes
// (codex-late-edits-09953.spec.cjs in the evidence) are repeated here without their screenshots, with the checks that the
// fields left unchanged are still cleared by the save, and a disposition typed while a review save is pending. On 0.99.53 the
// completed review or issuance save cleared the whole draft, so text typed after Submit on the same record was lost.

async function savedAssessment(request,name){
  const a=await request.post('/api/assessments',{data:{...BODY,name}});expect(a.status(),await a.text()).toBe(201);return a.json();
}
async function openBasis(page,id){
  await page.locator(`#history [data-snapshot="${id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await expect(page.locator('#review-card')).toHaveAttribute('data-id',id);
}
// Holds the first POST matching `pattern` after arming, until release(); everything else passes through.
async function holdNextPost(page,pattern){
  let release,captured,delivered,first=true;
  const gate=new Promise(r=>release=r),ready=new Promise(r=>captured=r),done=new Promise(r=>delivered=r);
  await page.route(pattern,async route=>{
    if(route.request().method()==='POST'&&first){first=false;const response=await route.fetch();captured();await gate;await route.fulfill({response});delivered();}
    else await route.continue();
  });
  return {ready,release,done};
}
async function acceptRecord(page){
  await page.locator('#review-state').selectOption('accepted');await page.locator('#review-name').fill('Accepting reviewer');
  for(const sel of await page.locator('[data-dispo]').all())await sel.selectOption('justified');
  for(const el of await page.locator('[data-dispo-note]').all())await el.fill('Fixture evidence for the test');
  await page.locator('#review-submit').click();
  await expect(page.locator('#review-state-card .chip')).toContainText('ACCEPTED');await expect(page.locator('#issuance-submit')).toBeVisible();
}


test('R-83: explicitly choosing Reply again while its prior save is pending keeps that target',async({page,request})=>{
 const A=await savedAssessment(request,'Reply target');await page.goto('/');await busy(page);await openBasis(page,A.id);
 await page.locator('#comment-name').fill('Reviewer');await page.locator('#comment-body').fill('Root thread');await page.locator('#comment-submit').click();await expect(page.locator('.comment-thread')).toHaveCount(1);
 const root=await page.locator('[data-reply]').first().getAttribute('data-reply');await page.locator('[data-reply]').first().click();await expect(page.locator('#comment-cancel')).toBeVisible();
 await page.locator('#comment-body').fill('First reply');const held=await holdNextPost(page,'**/api/comments/**');await page.locator('#comment-submit').click();await held.ready;
 const reread=page.waitForResponse(r=>r.url().endsWith(`/api/comments/assessment/${A.id}`)&&r.request().method()==='GET');await page.locator('[data-reply]').first().click();await(await reread).finished();await expect(page.locator('.comment-reply')).toContainText('First reply');
 await page.locator('#comment-body').fill('Second reply typed while saving');await page.screenshot({path:path.join(__dirname,'../../../evidence/explicit-reply-before.png'),fullPage:true});held.release();await held.done;await expect(page.locator('.comment-reply')).toContainText('First reply');await expect(page.locator('#comment-body')).toHaveValue('Second reply typed while saving');
 await page.locator('#comment-submit').click();await expect(page.locator('#comment-body')).toHaveValue('');
 const stored=await(await request.get(`/api/comments/assessment/${A.id}`)).json();const second=stored.comments.find(c=>c.body==='Second reply typed while saving');
 fs.writeFileSync(path.join(__dirname,'../../../evidence/explicit-reply-target.json'),JSON.stringify({root,second,stored},null,2));await page.screenshot({path:path.join(__dirname,'../../../evidence/explicit-reply-after.png'),fullPage:true});
 expect(second.parent_id).toBe(root);
});
