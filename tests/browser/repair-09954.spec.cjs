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

test('R-82: review notes typed while a same-record save is pending survive it; the fields left unchanged are cleared',async({page,request})=>{
  const A=await savedAssessment(request,'Review late edit');
  await page.goto('/');await busy(page);await openBasis(page,A.id);
  const held=await holdNextPost(page,'**/api/reviews/**');
  await page.locator('#review-state').selectOption('submitted');await page.locator('#review-name').fill('Author A');
  await page.locator('#review-notes').fill('First submitted review');
  await page.locator('#review-submit').click();await held.ready;
  await page.locator('#review-notes').fill('Second review typed during save');
  held.release();await held.done;
  await expect(page.locator('#review-state-card .chip')).toContainText('SUBMITTED');
  const r=await (await request.get(`/api/reviews/assessment/${A.id}`)).json();
  expect(r.current.notes).toBe('First submitted review');
  await expect(page.locator('#review-notes')).toHaveValue('Second review typed during save');                  // 0.99.53: ''
  await expect(page.locator('#review-name')).toHaveValue('');                                                   // sent and unchanged: cleared
  await expect(page.locator('#review-state')).toHaveValue('reviewed');
  await expect(page.locator('#status')).toContainText('Review recorded');
});

test('R-82: a disposition entered while a same-record review save is pending survives it and is cleared by its own save',async({page,request})=>{
  const A=await savedAssessment(request,'Disposition late edit');
  await page.goto('/');await busy(page);await openBasis(page,A.id);
  const flag=page.locator('[data-dispo]').first(),note=page.locator('[data-dispo-note]').first();await expect(flag).toBeVisible();
  const held=await holdNextPost(page,'**/api/reviews/**');
  await page.locator('#review-name').fill('Reviewer');await page.locator('#review-notes').fill('Reviewed without dispositions');
  await page.locator('#review-submit').click();await held.ready;
  await flag.selectOption('justified');await note.fill('Disposition typed during the save');
  held.release();await held.done;
  await expect(page.locator('#review-state-card .chip')).toContainText('REVIEWED');
  await expect(page.locator('[data-dispo]').first()).toHaveValue('justified');                                  // 0.99.53: ''
  await expect(page.locator('[data-dispo-note]').first()).toHaveValue('Disposition typed during the save');
  await expect(page.locator('#review-notes')).toHaveValue('');
  await page.locator('#review-name').fill('Reviewer');await page.locator('#review-submit').click();
  await expect(page.locator('.review-history li').first()).toContainText('justified — Disposition typed during the save');
  await expect(page.locator('[data-dispo]').first()).toHaveValue('');                                          // sent by this save and unchanged: cleared
  await expect(page.locator('[data-dispo-note]').first()).toHaveValue('');
});

test('R-82: issuance text typed while a same-record issuance save is pending survives it; the issuer sent is cleared',async({page,request})=>{
  const A=await savedAssessment(request,'Issuance late edit');
  await page.goto('/');await busy(page);await openBasis(page,A.id);await acceptRecord(page);
  const held=await holdNextPost(page,'**/api/issuances/**');
  await page.locator('#issuance-issuer').fill('Issuer A');await page.locator('#issuance-text').fill('First issued conclusion');
  await page.locator('#issuance-submit').click();await held.ready;
  await page.locator('#issuance-text').fill('Second conclusion typed during save');
  held.release();await held.done;
  await expect(page.locator('#issuance-list')).toContainText('ISSUED');
  await expect(page.locator('#issuance-text')).toHaveValue('Second conclusion typed during save');              // 0.99.53: ''
  await expect(page.locator('#issuance-issuer')).toHaveValue('');                                               // sent and unchanged: cleared
  await expect(page.locator('#status')).toContainText('Package issued');
  const issued=await (await request.get(`/api/issuances/assessment/${A.id}`)).json();
  expect(issued.issuances).toHaveLength(1);expect(issued.current.conclusion_text).toBe('First issued conclusion');
});
