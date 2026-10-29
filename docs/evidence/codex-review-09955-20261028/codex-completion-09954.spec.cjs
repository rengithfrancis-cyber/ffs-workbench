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


test('all mutable review fields and the whole disposition set survive later edits',async({page,request})=>{
 const A=await savedAssessment(request,'All review fields');await page.goto('/');await busy(page);await openBasis(page,A.id);
 await page.locator('#review-state').selectOption('submitted');await page.locator('#review-name').fill('First name');await page.locator('#review-role').selectOption('author');await page.locator('#review-notes').fill('First notes');
 const flags=page.locator('[data-dispo]'),notes=page.locator('[data-dispo-note]');expect(await flags.count()).toBeGreaterThan(1);
 await flags.first().selectOption('justified');await notes.first().fill('First flag evidence');
 const held=await holdNextPost(page,'**/api/reviews/**');await page.locator('#review-submit').click();await held.ready;
 await page.locator('#review-state').selectOption('returned');await page.locator('#review-name').fill('Later name');await page.locator('#review-role').selectOption('approver');await page.locator('#review-notes').fill('Later notes');
 await flags.nth(1).selectOption('justified');await notes.nth(1).fill('Later second flag evidence');
 held.release();await held.done;await expect(page.locator('#review-state-card .chip')).toContainText('SUBMITTED');
 for(const [id,value]of [['review-state','returned'],['review-name','Later name'],['review-role','approver'],['review-notes','Later notes']])await expect(page.locator('#'+id)).toHaveValue(value);
 await expect(notes.first()).toHaveValue('First flag evidence');await expect(notes.nth(1)).toHaveValue('Later second flag evidence');
 const stored=await(await request.get(`/api/reviews/assessment/${A.id}`)).json();expect(stored.current.reviewer_name).toBe('First name');expect(stored.current.notes).toBe('First notes');
});

test('all issuance fields including supersession reason survive later edits',async({page,request})=>{
 const A=await savedAssessment(request,'All issuance fields');await page.goto('/');await busy(page);await openBasis(page,A.id);await acceptRecord(page);
 await page.locator('#issuance-issuer').fill('First issuer');await page.locator('#issuance-text').fill('Initial conclusion');await page.locator('#issuance-submit').click();await expect(page.locator('#issuance-list li')).toHaveCount(1);
 await page.locator('#issuance-issuer').fill('Second issuer');await page.locator('#issuance-text').fill('Second conclusion');await page.locator('#issuance-ref').fill('Sent reference');await page.locator('#issuance-reason').fill('Sent replacement reason');
 const held=await holdNextPost(page,'**/api/issuances/**');await page.locator('#issuance-submit').click();await held.ready;
 for(const[id,value]of [['issuance-issuer','Later issuer'],['issuance-text','Later conclusion'],['issuance-ref','Later reference'],['issuance-reason','Later replacement reason']])await page.locator('#'+id).fill(value);
 await page.locator('#issuance-conclusion').selectOption('further_assessment');
 held.release();await held.done;await expect(page.locator('#issuance-list li')).toHaveCount(2);
 for(const[id,value]of [['issuance-issuer','Later issuer'],['issuance-text','Later conclusion'],['issuance-ref','Later reference'],['issuance-reason','Later replacement reason'],['issuance-conclusion','further_assessment']])await expect(page.locator('#'+id)).toHaveValue(value);
 const stored=await(await request.get(`/api/issuances/assessment/${A.id}`)).json();expect(stored.current.conclusion_text).toBe('Second conclusion');expect(stored.current.supersede_reason).toBe('Sent replacement reason');
});

test('review completion rechecks its card after the awaited workspace refresh',async({page,request})=>{
 const A=await savedAssessment(request,'Workspace race A'),B=await savedAssessment(request,'Workspace race B');await page.goto('/');await busy(page);await openBasis(page,A.id);
 let release,ready,first=true;const gate=new Promise(r=>release=r),captured=new Promise(r=>ready=r);
 await page.route('**/api/workspace',async route=>{if(first){first=false;const response=await route.fetch();ready();await gate;await route.fulfill({response});}else await route.continue();});
 await page.locator('#review-state').selectOption('submitted');await page.locator('#review-name').fill('A reviewer');await page.locator('#review-submit').click();await captured;
 await openBasis(page,B.id);await page.locator('#review-name').fill('B reviewer');await page.locator('#review-notes').fill('B unsaved notes');
 const reads=[];page.on('request',r=>{if(r.method()==='GET'&&r.url().endsWith(`/api/reviews/assessment/${B.id}`))reads.push(r.url());});
 const done=page.waitForResponse(r=>r.url().endsWith('/api/workspace'));release();await(await done).finished();await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
 await expect(page.locator('#review-notes')).toHaveValue('B unsaved notes');expect(reads).toHaveLength(0);
});

test('a second reply typed during a pending reply save keeps its thread target',async({page,request})=>{
 const A=await savedAssessment(request,'Reply target');await page.goto('/');await busy(page);await openBasis(page,A.id);
 await page.locator('#comment-name').fill('Reviewer');await page.locator('#comment-body').fill('Root thread');await page.locator('#comment-submit').click();await expect(page.locator('.comment-thread')).toHaveCount(1);
 const root=await page.locator('[data-reply]').first().getAttribute('data-reply');await page.locator('[data-reply]').first().click();await expect(page.locator('#comment-cancel')).toBeVisible();
 await page.locator('#comment-body').fill('First reply');const held=await holdNextPost(page,'**/api/comments/**');await page.locator('#comment-submit').click();await held.ready;
 await page.locator('#comment-body').fill('Second reply typed while saving');held.release();await held.done;await expect(page.locator('.comment-reply')).toContainText('First reply');await expect(page.locator('#comment-body')).toHaveValue('Second reply typed while saving');
 await page.locator('#comment-submit').click();await expect(page.locator('#comment-body')).toHaveValue('');
 const stored=await(await request.get(`/api/comments/assessment/${A.id}`)).json();const second=stored.comments.find(c=>c.body==='Second reply typed while saving');
 fs.writeFileSync(path.join(__dirname,'../../../evidence/reply-target.json'),JSON.stringify({root,second,stored},null,2));await page.screenshot({path:path.join(__dirname,'../../../evidence/reply-target.png'),fullPage:true});
 expect(second.parent_id).toBe(root);
});
