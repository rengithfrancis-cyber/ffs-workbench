const {test,expect,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const out=path.resolve('../evidence');
const busy=p=>expect(p.locator('body')).toHaveAttribute('aria-busy','false');
test('late comment POST for record A must not clear the draft on record B',async({page,request})=>{
 const body=JSON.parse(fs.readFileSync(path.join(out,'constraint-request.json')));
 const a=await request.post('/api/assessments',{data:{...body,name:'Write race A'}});expect(a.status()).toBe(201);const A=await a.json();
 const b=await request.post('/api/assessments',{data:{...body,name:'Write race B'}});expect(b.status()).toBe(201);const B=await b.json();
 await page.goto('/');await busy(page);
 await page.locator(`#history [data-snapshot="${A.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
 await expect(page.locator('#comments-card')).toHaveAttribute('data-id',A.id);
 await expect(page.locator('#comment-body')).toBeVisible();
 let release,captured,delivered,first=true;
 const gate=new Promise(r=>release=r),ready=new Promise(r=>captured=r),done=new Promise(r=>delivered=r);
 await page.route('**/api/comments/**',async route=>{
  if(route.request().method()==='POST'&&first){first=false;const response=await route.fetch();captured();await gate;await route.fulfill({response});delivered();}
  else await route.continue();
 });
 await page.locator('#comment-name').fill('Reviewer A');await page.locator('#comment-body').fill('Saved comment on A');
 await page.locator('#comment-submit').click();await ready;
 await page.locator(`#history [data-snapshot="${B.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
 await expect(page.locator('#comments-card')).toHaveAttribute('data-id',B.id);
 await expect(page.locator('#comments-state-card .chip')).toContainText('NONE');
 await page.locator('#comment-name').fill('Reviewer B');await page.locator('#comment-body').fill('Unsaved material review for B');
 const before=await page.locator('#comment-body').inputValue();
 let triggeredRead;
 page.on('request',r=>{if(r.url().endsWith(`/api/comments/assessment/${B.id}`)&&r.method()==='GET')triggeredRead=r;});
 const late=page.waitForResponse(r=>r.url().endsWith(`/api/comments/assessment/${A.id}`)&&r.request().method()==='POST');
 const settle=()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
 release();await done;await (await late).finished();await settle();
 // Current code refreshes B after A's completion; corrected code need not issue that read.
 if(triggeredRead){await (await triggeredRead.response()).finished();await settle();}
 const after=await page.locator('#comment-body').inputValue();
 const persistedA=await (await request.get(`/api/comments/assessment/${A.id}`)).json();
 const persistedB=await (await request.get(`/api/comments/assessment/${B.id}`)).json();
 fs.writeFileSync(path.join(out,'comment-write-race.json'),JSON.stringify({A:A.id,B:B.id,before,after,persistedA,persistedB},null,2));
 await page.screenshot({path:path.join(out,'comment-write-race.png'),fullPage:true});
 expect(persistedA.comments).toHaveLength(1);expect(persistedB.comments).toHaveLength(0);
 expect(after).toBe(before);
});
