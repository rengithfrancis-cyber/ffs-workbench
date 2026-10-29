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


const scenarios=[
 {name:'same Reply without new text',actions:['reply1'],text:null,target:'reply1'},
 {name:'switch thread without new text',actions:['reply2'],text:null,target:'reply2'},
 {name:'switch thread with new text',actions:['reply2'],text:'Later reply for root two',target:'reply2'},
 {name:'choose Resolve then type during earlier reply save',actions:['resolve1'],text:'Resolution after saved reply',target:'resolve1'},
 {name:'cancel then compose a root comment',actions:['cancel'],text:'New root after cancel',target:'root'},
 {name:'cancel and reselect the same thread without text',actions:['cancel','reply1'],text:null,target:'reply1'},
 {name:'Resolve then Reply chooses the latest action',actions:['resolve1','reply2'],text:'Reply after abandoning resolution',target:'reply2'},
 {name:'switch to another Resolve target',actions:['resolve2'],text:'Resolution for root two',target:'resolve2'}
];
for(const scenario of scenarios)test('composition edge: '+scenario.name,async({page,request})=>{
 const {A,root,held}=await rootAndHeldReply(page,request,scenario.name);
 const response=await request.post(`/api/comments/assessment/${A.id}`,{data:{body:'Root two',author_name:'Independent reviewer',author_role:'reviewer'}});expect(response.status(),await response.text()).toBe(201);const secondRoot=(await response.json()).id;
 // Refresh through an existing Reply action so both roots become visible.
 const rr=page.waitForResponse(r=>r.url().endsWith(`/api/comments/assessment/${A.id}`)&&r.request().method()==='GET');await page.locator(`[data-reply="${root}"]`).click();await(await rr).finished();await expect(page.locator('.comment-thread')).toHaveCount(2);
 for(const action of scenario.actions){
 const selector=action==='cancel'?'#comment-cancel':`[data-${action.startsWith('reply')?'reply':'resolve'}="${action.endsWith('1')?root:secondRoot}"]`;
 const read=page.waitForResponse(r=>r.url().endsWith(`/api/comments/assessment/${A.id}`)&&r.request().method()==='GET');await page.locator(selector).click();await(await read).finished();await page.evaluate(()=>new Promise(r=>requestAnimationFrame(r)));
 }
 if(scenario.text!==null)await page.locator('#comment-body').fill(scenario.text);
 const completedRead=page.waitForResponse(r=>r.url().endsWith(`/api/comments/assessment/${A.id}`)&&r.request().method()==='GET');held.release();await held.done;await(await completedRead).finished();
 await expect(page.locator('#comment-body')).toHaveValue(scenario.text||'');await expect(heading(page)).toContainText(scenario.target.startsWith('reply')?'Reply':scenario.target.startsWith('resolve')?'Resolve the thread':'New comment');
 const text=scenario.text||'Follow-up typed after completion';if(!scenario.text)await page.locator('#comment-body').fill(text);
 await page.locator('#comment-submit').click();await expect(page.locator('#comment-body')).toHaveValue('');await expect(heading(page)).toContainText('New comment');
 const stored=await(await request.get(`/api/comments/assessment/${A.id}`)).json();const saved=stored.comments.find(c=>c.body===text);expect(saved).toBeTruthy();
 expect(saved.parent_id).toBe(scenario.target.startsWith('reply')?(scenario.target.endsWith('1')?root:secondRoot):null);
 expect(saved.resolves).toBe(scenario.target.startsWith('resolve')?(scenario.target.endsWith('1')?root:secondRoot):null);
});
