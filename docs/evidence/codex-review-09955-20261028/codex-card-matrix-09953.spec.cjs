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


async function accept(request,id){
 const r=await (await request.get(`/api/reviews/assessment/${id}`)).json();
 const res=await request.post(`/api/reviews/assessment/${id}`,{data:{state:'accepted',reviewer_name:'Fixture reviewer',reviewer_role:'approver',notes:'Disposable probe',dispositions:r.open_flags.map(f=>({code:f.code,disposition:'justified',note:'Disposable fixture evidence'}))}});
 expect(res.status(),await res.text()).toBe(201);
}
for(const kind of ['comments','reviews','issuances'])for(const fail of [false,true]){
 test(`${kind}: ${fail?'failed':'successful'} held save A leaves B draft and errors untouched`,async({page,request})=>{
 const [A,B]=await twoSavedAssessments(request,kind);
 if(kind==='issuances'){await accept(request,A.id);await accept(request,B.id);}
 await page.goto('/');await busy(page);await openBasis(page,A.id);
 let release,ready;const gate=new Promise(r=>release=r),captured=new Promise(r=>ready=r);
 let first=true;
 await page.route(`**/api/${kind}/**`,async route=>{
 if(route.request().method()!=='POST'||!first)return route.continue();
 first=false;const response=fail?null:await route.fetch();ready();await gate;
 if(fail)await route.fulfill({status:422,contentType:'application/json',body:JSON.stringify({detail:'Independent rejected A save'})});
 else await route.fulfill({response});
 });
 const cfg=kind==='comments'?['#comment-name','#comment-body','#comment-submit','#comment-error']:
 kind==='reviews'?['#review-name','#review-notes','#review-submit','#review-error']:
 ['#issuance-issuer','#issuance-text','#issuance-submit','#issuance-error'];
 if(kind==='reviews')await page.locator('#review-state').selectOption('submitted');
 await page.locator(cfg[0]).fill('A operator');await page.locator(cfg[1]).fill('A saved text');
 await page.locator(cfg[2]).click();await captured;
 await openBasis(page,B.id);await page.locator(cfg[0]).fill('B operator');await page.locator(cfg[1]).fill('B unsaved text');
 const reads=[];page.on('request',r=>{if(r.url().endsWith(`/api/${kind}/assessment/${B.id}`)&&r.method()==='GET')reads.push(r.url());});
 const done=page.waitForResponse(r=>r.url().endsWith(`/api/${kind}/assessment/${A.id}`)&&r.request().method()==='POST');
 release();await(await done).finished();await settle(page);
 await expect(page.locator(cfg[1])).toHaveValue('B unsaved text');await expect(page.locator(cfg[0])).toHaveValue('B operator');
 await expect(page.locator(cfg[3])).toHaveText('');expect(reads).toHaveLength(0);
 if(fail)await expect(page.locator('#status')).toContainText('Independent rejected A save');
 });
}
