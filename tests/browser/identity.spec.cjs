const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

// Two refusals are part of the scenario: a save without a user (401) and a sign-in with a wrong password (401).
test.use({expectedResourceErrors:[[{pathname:'/api/assessments',code:'401'},{pathname:'/api/auth/login',code:'401'}],{}]});

test('identity: an open workspace gets its first account, changes are stamped with the signed-in user, the audit log lists them, and signing out closes the workspace to changes',async({page})=>{
  await page.goto('/');
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#identity')).toContainText('Open workspace');
  // create the first account (an approver) and sign in
  await page.locator('#first-account').click();
  await expect(page.locator('#account-dialog')).toBeVisible();
  await page.locator('#account-username').fill('lead.approver');
  await page.locator('#account-name').fill('L. Approver');
  await page.locator('#account-password').fill('approve-2026!');
  await page.locator('#account-form').getByRole('button',{name:'Create and sign in'}).click();
  await expect(page.locator('#account-dialog')).not.toBeVisible();
  await expect(page.locator('#identity')).toContainText('L. Approver');
  await expect(page.locator('#identity')).toContainText('approver');
  // a saved run is stamped by the account: review and comment forms show the account instead of a typed name
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Run by approver');
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Basis & revisions');
  await expect(page.locator('#review-actor')).toContainText('L. Approver');
  await expect(page.locator('#review-name')).toHaveCount(0);
  await expect(page.locator('#comment-actor')).toContainText('L. Approver');
  await page.locator('#comment-body').fill('Checked against the source report');
  await page.locator('#comment-submit').click();
  await expect(page.locator('.comment-thread').first()).toContainText('L. Approver (approver)');
  // the audit log and the accounts page under Development
  await page.locator('#open-development').click();
  await page.locator('[data-devtab="audit"]').click();
  await expect(page.locator('#dev-audit')).toContainText('Run saved');
  await expect(page.locator('#dev-audit')).toContainText('Comment added');
  await expect(page.locator('#dev-audit')).toContainText('Account created');
  await expect(page.locator('#dev-audit tbody tr').first()).toContainText('L. Approver (approver,administrator)');   // 0.99.1: the first account also administers
  await page.locator('[data-devtab="accounts"]').click();
  await expect(page.locator('#dev-accounts')).toContainText('lead.approver');
  await page.locator('#new-username').fill('author1');await page.locator('#new-display').fill('A. Author');
  await page.locator('#new-role').selectOption('author');await page.locator('#new-password').fill('author-2026!');
  await page.locator('#new-user-submit').click();
  await expect(page.locator('#dev-accounts')).toContainText('A. Author');
  // sign out: the workspace now needs a user for every change; saving opens the sign-in dialog
  await page.locator('#sign-out').click();
  await expect(page.locator('#identity')).toContainText('Not signed in');
  await page.locator('#dev-back').click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await page.locator('#save').click();await page.locator('#snapshot-name').fill('Refused');
  await page.locator('#save-form').getByRole('button',{name:'Save run',exact:true}).click();
  await expect(page.locator('#signin-dialog')).toBeVisible();
  await page.locator('#signin-username').fill('author1');await page.locator('#signin-password').fill('wrong');
  await page.locator('#signin-form').getByRole('button',{name:'Sign in'}).click();
  await expect(page.locator('#signin-error')).toContainText('Unknown user or wrong password');
  await page.locator('#signin-password').fill('author-2026!');
  await page.locator('#signin-form').getByRole('button',{name:'Sign in'}).click();
  await expect(page.locator('#signin-dialog')).not.toBeVisible();
  await expect(page.locator('#identity')).toContainText('A. Author');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
