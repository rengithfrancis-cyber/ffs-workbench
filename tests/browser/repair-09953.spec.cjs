const {test,expect,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const BODY=JSON.parse(fs.readFileSync(path.join(__dirname,'../../docs/evidence/codex-review-09952-20261028/constraint-request.json'),'utf8'));
const settle=page=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));

// 0.99.53: Codex's closure review of 0.99.52 (docs/CODEX_REVIEW_09952.md), R-81. Codex's held-save probe
// (codex-write-race-09952.spec.cjs in the evidence) is repeated here without its evidence files, with a
// same-record variant (edits typed after Submit survive the save) and the review-card variant. On 0.99.52 the
// completed save on A cleared the draft being typed on B and refreshed B's card.

async function twoSavedAssessments(request,label){
  const a=await request.post('/api/assessments',{data:{...BODY,name:`${label} A`}});expect(a.status(),await a.text()).toBe(201);
  const b=await request.post('/api/assessments',{data:{...BODY,name:`${label} B`}});expect(b.status(),await b.text()).toBe(201);
  return [await a.json(),await b.json()];
}
async function openBasis(page,id){
  await page.locator(`#history [data-snapshot="${id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await expect(page.locator('#comments-card')).toHaveAttribute('data-id',id);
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

test('R-81: a late comment save on record A leaves the draft being typed on record B alone',async({page,request})=>{
  const [A,B]=await twoSavedAssessments(request,'Write race');
  await page.goto('/');await busy(page);await openBasis(page,A.id);
  const held=await holdNextPost(page,'**/api/comments/**');
  await page.locator('#comment-name').fill('Reviewer A');await page.locator('#comment-body').fill('Saved comment on A');
  await page.locator('#comment-submit').click();await held.ready;
  await openBasis(page,B.id);await expect(page.locator('#comments-state-card .chip')).toContainText('NONE');
  await page.locator('#comment-name').fill('Reviewer B');await page.locator('#comment-body').fill('Unsaved material review for B');
  const reads=[];page.on('request',r=>{if(r.url().endsWith(`/api/comments/assessment/${B.id}`)&&r.method()==='GET')reads.push(r);});
  const late=page.waitForResponse(r=>r.url().endsWith(`/api/comments/assessment/${A.id}`)&&r.request().method()==='POST');
  held.release();await held.done;await (await late).finished();await settle(page);
  await expect(page.locator('#comment-body')).toHaveValue('Unsaved material review for B');                 // 0.99.52: ''
  await expect(page.locator('#comment-name')).toHaveValue('Reviewer B');
  expect(reads).toHaveLength(0);                                                                               // B's card was not refreshed by A's save
  const persistedA=await (await request.get(`/api/comments/assessment/${A.id}`)).json();
  const persistedB=await (await request.get(`/api/comments/assessment/${B.id}`)).json();
  expect(persistedA.comments).toHaveLength(1);expect(persistedB.comments).toHaveLength(0);
  await expect(page.locator('#status')).toContainText('Comment added');
  // back on A the saved comment is listed and its form is clear
  await openBasis(page,A.id);await expect(page.locator('.comment-thread')).toContainText('Saved comment on A');
  await expect(page.locator('#comment-body')).toHaveValue('');
});

test('R-81: text typed after Submit on the same record survives the save; only what was sent is cleared',async({page,request})=>{
  const [A]=await twoSavedAssessments(request,'Late edit');
  await page.goto('/');await busy(page);await openBasis(page,A.id);
  const held=await holdNextPost(page,'**/api/comments/**');
  await page.locator('#comment-name').fill('Reviewer');await page.locator('#comment-body').fill('First note');
  await page.locator('#comment-submit').click();await held.ready;
  await page.locator('#comment-body').fill('Second note, typed while the first was saving');
  held.release();await held.done;
  await expect(page.locator('.comment-thread')).toContainText('First note');
  await expect(page.locator('#comment-body')).toHaveValue('Second note, typed while the first was saving');   // 0.99.52: ''
  await page.locator('#comment-submit').click();
  await expect(page.locator('.comment-thread')).toHaveCount(2);
  await expect(page.locator('#comment-body')).toHaveValue('');
});

test('R-81: a late review event on record A leaves the review notes being typed on record B alone',async({page,request})=>{
  const [A,B]=await twoSavedAssessments(request,'Review race');
  await page.goto('/');await busy(page);await openBasis(page,A.id);
  await expect(page.locator('#review-state-card .chip')).toContainText('UNREVIEWED');
  const held=await holdNextPost(page,'**/api/reviews/**');
  await page.locator('#review-state').selectOption('submitted');await page.locator('#review-name').fill('Author A');
  await page.locator('#review-submit').click();await held.ready;
  await openBasis(page,B.id);await expect(page.locator('#review-state-card .chip')).toContainText('UNREVIEWED');
  await page.locator('#review-name').fill('Reviewer B');await page.locator('#review-notes').fill('Unsaved review notes for B');
  const late=page.waitForResponse(r=>r.url().endsWith(`/api/reviews/assessment/${A.id}`)&&r.request().method()==='POST');
  held.release();await held.done;await (await late).finished();await settle(page);
  await expect(page.locator('#review-notes')).toHaveValue('Unsaved review notes for B');                      // 0.99.52: ''
  await expect(page.locator('#review-name')).toHaveValue('Reviewer B');
  await expect(page.locator('#review-state-card .chip')).toContainText('UNREVIEWED');
  const reviewA=await (await request.get(`/api/reviews/assessment/${A.id}`)).json();
  expect(reviewA.current.state).toBe('submitted');
  await openBasis(page,A.id);await expect(page.locator('#review-state-card .chip')).toContainText('SUBMITTED');
});
