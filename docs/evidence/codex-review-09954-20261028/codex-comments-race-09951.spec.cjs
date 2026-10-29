const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const out=path.resolve('../evidence');
test('a delayed pre-reply comments response must not erase the displayed saved reply',async({page,request})=>{
 await openExample(page);await tab(page,'Method & coefficients');
 await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
 await runCurrent(page);const saved=await saveSnapshot(page,'Independent comments race');
 await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
 await expect(page.locator('body')).toHaveAttribute('aria-busy','false');await tab(page,'Basis & revisions');
 await expect(page.locator('#comments-state-card .chip')).toContainText('NONE');
 await page.locator('#comment-name').fill('Reviewer');await page.locator('#comment-body').fill('Check the material basis');
 await page.locator('#comment-submit').click();await expect(page.locator('#comments-state-card .chip')).toContainText('1 OPEN OF 1');
 let release,captured,delivered;let first=true;
 const gate=new Promise(r=>release=r),ready=new Promise(r=>captured=r),done=new Promise(r=>delivered=r);
 await page.route('**/api/comments/**',async route=>{
  if(route.request().method()==='GET'&&first){first=false;const response=await route.fetch();captured();await gate;await route.fulfill({response});delivered();}
  else await route.continue();
 });
 await page.locator('[data-reply]').first().click();await ready;
 await page.locator('#comment-role').selectOption('author');await page.locator('#comment-name').fill('Author');
 await page.locator('#comment-body').fill('Basis checked and confirmed');
 await page.locator('#comment-submit').click();
 await expect(page.locator('.comment-reply')).toContainText('Basis checked and confirmed');
 const before=await page.locator('#comments-state-card').innerText();
 const late=page.waitForResponse(r=>r.url().includes('/api/comments/')&&r.request().method()==='GET');
 release();await done;await (await late).finished();
 // Allow the fulfilled response and its DOM update through the browser's render cycle.
 await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
 const persisted=await (await request.get(`/api/comments/assessment/${saved.id}`)).json();
 const after=await page.locator('#comments-state-card').innerText();
 fs.writeFileSync(path.join(out,'comments-race.json'),JSON.stringify({before,after,persisted},null,2));
 await page.screenshot({path:path.join(out,'comments-race.png'),fullPage:true});
 expect(persisted.threads[0].replies).toHaveLength(1);
 expect(after).toContain('Basis checked and confirmed');
});
