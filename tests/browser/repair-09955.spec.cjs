const {test,expect,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const BODY=JSON.parse(fs.readFileSync(path.join(__dirname,'../../docs/evidence/codex-review-09952-20261028/constraint-request.json'),'utf8'));

// 0.99.55: Codex's closure review of 0.99.54 (docs/CODEX_REVIEW_09954.md), R-83. Codex's two probes (codex-explicit-reply-09954.spec.cjs
// and the reply case of codex-completion-09954.spec.cjs in the evidence) are repeated here without their screenshots and stored JSON,
// with a control that a reply save with nothing composed afterwards still clears its target, and a cancel chosen during the save. On
// 0.99.54 the completed reply save cleared the thread target of the reply typed while it was pending, which was then saved as a new thread.

async function savedAssessment(request,name){
  const a=await request.post('/api/assessments',{data:{...BODY,name}});expect(a.status(),await a.text()).toBe(201);return a.json();
}
async function openBasis(page,id){
  await page.locator(`#history [data-snapshot="${id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await expect(page.locator('#comments-card')).toHaveAttribute('data-id',id);
}
async function holdNextPost(page,pattern){
  let release,captured,delivered,first=true;
  const gate=new Promise(r=>release=r),ready=new Promise(r=>captured=r),done=new Promise(r=>delivered=r);
  await page.route(pattern,async route=>{
    if(route.request().method()==='POST'&&first){first=false;const response=await route.fetch();captured();await gate;await route.fulfill({response});delivered();}
    else await route.continue();
  });
  return {ready,release,done};
}
// A root comment, then Reply chosen and 'First reply' submitted with its response held. Returns the root id and the hold.
async function rootAndHeldReply(page,request,name){
  const A=await savedAssessment(request,name);await page.goto('/');await busy(page);await openBasis(page,A.id);
  await page.locator('#comment-name').fill('Reviewer');await page.locator('#comment-body').fill('Root thread');await page.locator('#comment-submit').click();
  await expect(page.locator('.comment-thread')).toHaveCount(1);
  const root=await page.locator('[data-reply]').first().getAttribute('data-reply');
  await page.locator('[data-reply]').first().click();await expect(page.locator('#comment-cancel')).toBeVisible();
  await page.locator('#comment-body').fill('First reply');
  const held=await holdNextPost(page,'**/api/comments/**');await page.locator('#comment-submit').click();await held.ready;
  return {A,root,held};
}
const heading=page=>page.locator('#comments-state-card h3.section-title');

test('R-83: a second reply typed while the first reply save is pending stays a reply to the same thread',async({page,request})=>{
  const {A,root,held}=await rootAndHeldReply(page,request,'Reply target typed');
  await page.locator('#comment-body').fill('Second reply typed while saving');
  held.release();await held.done;
  await expect(page.locator('.comment-reply')).toContainText('First reply');
  await expect(page.locator('#comment-body')).toHaveValue('Second reply typed while saving');
  await expect(heading(page)).toContainText('Reply');                                                           // 0.99.54: New comment
  await page.locator('#comment-submit').click();await expect(page.locator('#comment-body')).toHaveValue('');
  await expect(heading(page)).toContainText('New comment');
  const stored=await (await request.get(`/api/comments/assessment/${A.id}`)).json();
  expect(stored.comments.find(c=>c.body==='Second reply typed while saving').parent_id).toBe(root);           // 0.99.54: null
  expect(stored.comments.find(c=>c.body==='First reply').parent_id).toBe(root);
  expect(stored.threads).toHaveLength(1);
});

test('R-83: choosing Reply again on the same thread while its save is pending keeps that target',async({page,request})=>{
  const {A,root,held}=await rootAndHeldReply(page,request,'Reply target chosen again');
  const reread=page.waitForResponse(r=>r.url().endsWith(`/api/comments/assessment/${A.id}`)&&r.request().method()==='GET');
  await page.locator('[data-reply]').first().click();await (await reread).finished();
  await expect(page.locator('.comment-reply')).toContainText('First reply');
  await page.locator('#comment-body').fill('Second reply typed while saving');
  held.release();await held.done;
  await expect(page.locator('#comment-body')).toHaveValue('Second reply typed while saving');
  await expect(heading(page)).toContainText('Reply');
  await page.locator('#comment-submit').click();await expect(page.locator('#comment-body')).toHaveValue('');
  const stored=await (await request.get(`/api/comments/assessment/${A.id}`)).json();
  expect(stored.comments.find(c=>c.body==='Second reply typed while saving').parent_id).toBe(root);           // 0.99.54: null
  expect(stored.threads).toHaveLength(1);
});

test('R-83 control: a reply save with nothing composed afterwards clears its target; a cancel chosen during the save holds',async({page,request})=>{
  const first=await rootAndHeldReply(page,request,'Reply target cleared');
  first.held.release();await first.held.done;
  await expect(page.locator('.comment-reply')).toContainText('First reply');
  await expect(page.locator('#comment-body')).toHaveValue('');
  await expect(heading(page)).toContainText('New comment');                                                     // unchanged composition: target cleared
  await expect(page.locator('#comment-cancel')).toHaveCount(0);
  // Cancel chosen while a reply save is pending: the form stays a new comment after the save completes.
  await page.locator('[data-reply]').first().click();await expect(page.locator('#comment-cancel')).toBeVisible();
  await page.locator('#comment-body').fill('Second reply');
  const held=await holdNextPost(page,'**/api/comments/**');await page.locator('#comment-submit').click();await held.ready;
  await page.locator('#comment-cancel').click();await expect(heading(page)).toContainText('New comment');
  held.release();await held.done;
  await expect(page.locator('.comment-reply')).toHaveCount(2);
  await expect(heading(page)).toContainText('New comment');
  await expect(page.locator('#comment-body')).toHaveValue('');
  const stored=await (await request.get(`/api/comments/assessment/${first.A.id}`)).json();
  expect(stored.comments.filter(c=>c.parent_id===first.root)).toHaveLength(2);expect(stored.threads).toHaveLength(1);
});
