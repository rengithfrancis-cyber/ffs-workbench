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


test('R-82: review notes edited while a same-record save is pending survive completion',async({page,request})=>{
 const [A]=await twoSavedAssessments(request,'Review late edit');
 await page.goto('/');await busy(page);await openBasis(page,A.id);
 const held=await holdNextPost(page,'**/api/reviews/**');
 await page.locator('#review-state').selectOption('submitted');
 await page.locator('#review-name').fill('Independent reviewer');
 await page.locator('#review-notes').fill('First submitted review');
 await page.locator('#review-submit').click();await held.ready;
 await page.locator('#review-notes').fill('Second review typed during save');
 held.release();await held.done;
 await expect(page.locator('#review-state-card .chip')).toContainText('SUBMITTED');
 const r=await (await request.get(`/api/reviews/assessment/${A.id}`)).json();
 expect(r.current.notes).toBe('First submitted review');
 await page.screenshot({path:path.join(__dirname,'../../../evidence/review-late-edit.png'),fullPage:true});
 await expect(page.locator('#review-notes')).toHaveValue('Second review typed during save');
});

test('R-82: issuance text edited while a same-record save is pending survives completion',async({page,request})=>{
 const [A]=await twoSavedAssessments(request,'Issuance late edit');
 await page.goto('/');await busy(page);await openBasis(page,A.id);
 await page.locator('#review-state').selectOption('accepted');
 await page.locator('#review-name').fill('Independent reviewer');
 for(const sel of await page.locator('[data-dispo]').all())await sel.selectOption('justified');
 for(const el of await page.locator('[data-dispo-note]').all())await el.fill('Independent fixture evidence');
 await page.locator('#review-submit').click();
 await expect(page.locator('#review-state-card .chip')).toContainText('ACCEPTED');
 await expect(page.locator('#issuance-submit')).toBeVisible();
 const held=await holdNextPost(page,'**/api/issuances/**');
 await page.locator('#issuance-issuer').fill('Independent issuer');
 await page.locator('#issuance-text').fill('First issued conclusion');
 await page.locator('#issuance-submit').click();await held.ready;
 await page.locator('#issuance-text').fill('Second conclusion typed during save');
 held.release();await held.done;
 await expect(page.locator('#issuance-list')).toContainText('ISSUED');
 await page.screenshot({path:path.join(__dirname,'../../../evidence/issuance-late-edit.png'),fullPage:true});
 await expect(page.locator('#issuance-text')).toHaveValue('Second conclusion typed during save');
});
