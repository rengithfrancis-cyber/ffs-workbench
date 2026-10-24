const {test,expect,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');
const {request}=require('@playwright/test');

// 0.97.0 (enterprise review E-01): in the accounts mode the browser shows only the sign-in dialog until a user signs in; no
// workspace data is requested before that, and signing out returns to the dialog.
const PASSWORD='browser-admin-password-1';
test.use({serverOptions:{access:'accounts',admin:'admin.one',password:PASSWORD},
          expectedResourceErrors:[{pathname:'/api/auth/login',code:'401'}]});

test('accounts mode: sign-in first, nothing loaded before it, sign-out returns to the dialog',async({page,baseURL})=>{
  const calls=[];page.on('request',r=>{const u=new URL(r.url());if(u.pathname.startsWith('/api/'))calls.push(u.pathname);});
  await page.goto('/');
  const dialog=page.locator('#signin-dialog');
  await expect(dialog).toBeVisible();
  await expect(page.locator('#signin-note')).toContainText('requires an account');
  await expect(page.locator('#signin-cancel')).toBeHidden();
  await page.keyboard.press('Escape');await expect(dialog).toBeVisible();
  expect(calls.filter(p=>p!=='/api/auth/session')).toEqual([]);
  await expect(page.locator('.project-card')).toHaveCount(0);

  await page.locator('#signin-username').fill('admin.one');await page.locator('#signin-password').fill('wrong-password-123');
  await page.locator('#signin-form button[type="submit"]').click();
  await expect(page.locator('#signin-error')).toHaveText('Unknown user or wrong password.');
  await expect(dialog).toBeVisible();

  await page.locator('#signin-password').fill(PASSWORD);
  await Promise.all([page.waitForEvent('load'),page.locator('#signin-form button[type="submit"]').click()]);
  await expect(page.locator('#home')).toBeVisible();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#identity')).toContainText('Test administrator');
  await expect(dialog).toBeHidden();
  const created=await page.request.post('/api/projects',{data:{name:'Signed-in project'}});expect(created.status()).toBe(201);
  await page.reload();await expect(page.locator('.project-card')).toContainText('Signed-in project');

  const anonymous=await request.newContext({baseURL});
  const refused=await anonymous.get('/api/projects');
  expect(refused.status()).toBe(401);expect(await refused.json()).toEqual({detail:'Sign in required.'});
  expect((await anonymous.get(`/api/projects/${(await created.json()).id}/report`)).status()).toBe(401);
  await anonymous.dispose();

  await Promise.all([page.waitForEvent('load'),page.locator('#sign-out').click()]);
  await expect(dialog).toBeVisible();
  await expect(page.locator('.project-card')).toHaveCount(0);
  expect((await page.request.get('/api/projects')).status()).toBe(401);
});

// 0.97.2 (Codex review R-04): a failed session check stops the bootstrap; nothing else is requested until a retry succeeds.
test.describe('session check failure',()=>{
  test.use({expectedResourceErrors:[{pathname:'/api/auth/session',code:'ERR_FAILED'}]});
  test('a failed session check loads nothing and offers a retry',async({page})=>{
    const calls=[];page.on('request',r=>{const u=new URL(r.url());if(u.pathname.startsWith('/api/'))calls.push(u.pathname);});
    await page.route('**/api/auth/session',route=>route.abort());
    await page.goto('/');
    await expect(page.locator('#error')).toContainText('did not answer the sign-in check');
    await expect(page.locator('#status')).toContainText('Workbench service unavailable');
    await page.waitForTimeout(300);
    expect(calls.filter(p=>p!=='/api/auth/session')).toEqual([]);
    await expect(page.locator('#signin-dialog')).toBeHidden();
    await page.unroute('**/api/auth/session');
    await Promise.all([page.waitForEvent('load'),page.locator('#session-retry').click()]);
    await expect(page.locator('#signin-dialog')).toBeVisible();
    expect(calls.filter(p=>p!=='/api/auth/session')).toEqual([]);
  });
});

// 0.98.0 (enterprise review E-04): the account that saved a record cannot accept it; the review card says so before the attempt and
// the server's refusal is shown inline. An evidence flag offers no "accepted as is" disposition.
test.describe('review independence',()=>{
// one rule only: Playwright reads a two-element array passed to test.use as a [value, options] pair
test.use({expectedResourceErrors:[{pattern:'^/api/reviews/assessment/[^/]+$',code:'403'}]});
test('the approver who saved a run cannot accept it, and evidence flags cannot be accepted as is',async({page})=>{
  await page.goto('/');
  await page.locator('#signin-username').fill('admin.one');await page.locator('#signin-password').fill(PASSWORD);
  await Promise.all([page.waitForEvent('load'),page.locator('#signin-form button[type="submit"]').click()]);
  await expect(page.locator('#home')).toBeVisible();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await page.locator('#nav-reference').click();await page.locator('#reference-view [data-example="sample-9-5"]').click();
  await expect(page.locator('.results-row')).toBeVisible();
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Run I saved myself');
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Basis & revisions');
  await expect(page.locator('#review-independence')).toContainText('You saved this record');
  await expect(page.locator('#review-independence')).toContainText('Test administrator (approver)');
  // the evidence flags offer only "justified" or "needs change"; the confirmation flag (Lr cut-off entered) keeps "accepted as is"
  const flagRows=page.locator('[data-dispo]');expect(await flagRows.count()).toBeGreaterThan(1);
  await expect(page.locator('[data-dispo] option[value="accepted_as_is"]')).toHaveCount(1);
  await expect(page.locator('[data-dispo="cutoff_entered"] option[value="accepted_as_is"]')).toHaveCount(1);
  const n=await flagRows.count();
  for(let i=0;i<n;i++){await flagRows.nth(i).selectOption('justified');}
  const notes=page.locator('[data-dispo-note]');
  for(let i=0;i<n;i++){await notes.nth(i).fill('Evidence stated for the browser check');}
  await page.locator('#review-state').selectOption('accepted');
  await page.locator('#review-submit').click();
  await expect(page.locator('#review-error')).toContainText('You saved this record');
  await expect(page.locator('#review-state-card .chip')).toContainText('UNREVIEWED');
  // submitting for review is allowed; the event records that the rule does not apply to it
  await page.locator('#review-state').selectOption('submitted');
  await page.locator('#review-submit').click();
  await expect(page.locator('#review-state-card .chip')).toContainText('SUBMITTED');
  await expect(page.locator('#review-independence')).toContainText('Not applicable to a "submitted" event');
});
});
