const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.52: Codex's closure review of 0.99.51 (docs/CODEX_REVIEW_09951.md), R-79. Codex's held-response probe
// (codex-comments-race-09951.spec.cjs in the evidence) is repeated here without its evidence files, and a second
// one holds the read started by Resolve. Both failed on 0.99.51: the older response replaced the newer card.

async function threadOnASavedRun(page,name){
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await runCurrent(page);const saved=await saveSnapshot(page,name);
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await expect(page.locator('#comments-state-card .chip')).toContainText('NONE');
  await page.locator('#comment-name').fill('Reviewer');await page.locator('#comment-body').fill('Check the material basis');
  await page.locator('#comment-submit').click();await expect(page.locator('#comments-state-card .chip')).toContainText('1 OPEN OF 1');
  return saved;
}

// Holds the first GET of the comments thread after `arm()` is called, until `release()`; later GETs pass through.
async function holdNextCommentsRead(page){
  let release,captured,delivered,first=true;
  const gate=new Promise(r=>release=r),ready=new Promise(r=>captured=r),done=new Promise(r=>delivered=r);
  await page.route('**/api/comments/**',async route=>{
    if(route.request().method()==='GET'&&first){first=false;const response=await route.fetch();captured();await gate;await route.fulfill({response});delivered();}
    else await route.continue();
  });
  return {ready,release,done};
}

const settle=page=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));

test('R-79: a delayed pre-reply comments response does not erase the displayed saved reply',async({page,request})=>{
  const saved=await threadOnASavedRun(page,'Comments race: reply');
  const held=await holdNextCommentsRead(page);
  await page.locator('[data-reply]').first().click();await held.ready;
  await page.locator('#comment-role').selectOption('author');await page.locator('#comment-name').fill('Author');
  await page.locator('#comment-body').fill('Basis checked and confirmed');
  await page.locator('#comment-submit').click();
  await expect(page.locator('.comment-reply')).toContainText('Basis checked and confirmed');
  const late=page.waitForResponse(r=>r.url().includes('/api/comments/')&&r.request().method()==='GET');
  held.release();await held.done;await (await late).finished();await settle(page);
  const persisted=await (await request.get(`/api/comments/assessment/${saved.id}`)).json();
  expect(persisted.threads[0].replies).toHaveLength(1);
  await expect(page.locator('#comments-state-card')).toContainText('Basis checked and confirmed');   // 0.99.51: the reply vanished
  await expect(page.locator('.comment-reply')).toHaveCount(1);
});

test('R-79: a delayed pre-resolve comments response does not reopen the displayed resolved thread',async({page,request})=>{
  const saved=await threadOnASavedRun(page,'Comments race: resolve');
  const held=await holdNextCommentsRead(page);
  await page.locator('[data-resolve]').first().click();await held.ready;
  await page.locator('#comment-name').fill('Reviewer');await page.locator('#comment-body').fill('Confirmed against the mill certificate');
  await page.locator('#comment-submit').click();
  await expect(page.locator('#comments-state-card .chip')).toContainText('0 OPEN OF 1');
  const late=page.waitForResponse(r=>r.url().includes('/api/comments/')&&r.request().method()==='GET');
  held.release();await held.done;await (await late).finished();await settle(page);
  const persisted=await (await request.get(`/api/comments/assessment/${saved.id}`)).json();
  expect(persisted.summary.open).toBe(0);
  await expect(page.locator('#comments-state-card .chip')).toContainText('0 OPEN OF 1');            // 0.99.51: back to "1 OPEN OF 1"
  await expect(page.locator('.comment-thread.resolved')).toHaveCount(1);
  await expect(page.locator('[data-resolve]')).toHaveCount(0);
});
