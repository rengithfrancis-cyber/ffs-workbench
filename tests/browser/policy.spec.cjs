const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

test('policy: an approver-grade policy set under Development shows its requirements on the Basis tab, refuses a save that breaks them and keeps an append-only history',async({page})=>{
  await page.goto('/');
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  // the default policy requires nothing
  await page.locator('#open-development').click();
  await page.locator('[data-devtab="policy"]').click();
  await expect(page.locator('#dev-policy .chip').first()).toContainText('DEFAULT');
  // set a residual-stress rule and refuse saves with open flags (an open workspace may set the policy)
  await page.locator('#policy-name').fill('Site policy');
  await page.locator('select[data-policy="residual_at_welds"]').selectOption('sourced_or_annex_9d');
  await page.locator('select[data-policy="save_with_open_flags"]').selectOption('block');
  await page.locator('#policy-save').click();
  await expect(page.locator('#dev-policy .chip').first()).toContainText('REVISION 1');
  await expect(page.locator('#policy-name')).toHaveValue('Site policy');
  // the Basis tab lists the requirements; the bare example breaks them
  await page.locator('#dev-back').click();
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await runCurrent(page);
  await tab(page,'Basis & revisions');
  await expect(page.locator('#review-flags-card')).toContainText('Workspace policy · Site policy');
  await expect(page.locator('.policy-list li.not_satisfied').first()).toContainText('BLOCKS SAVE');
  await tab(page,'Applicability');
  await expect(page.locator('[data-check-group="policy"]')).toContainText('Workspace policy');
  await expect(page.locator('[data-check="policy_residual_at_welds"]')).toHaveAttribute('data-status','not_satisfied');
  // the save is refused by the server with the policy's name and reason
  await page.locator('#save').click();await page.locator('#snapshot-name').fill('Bare run');
  const response=page.waitForResponse(r=>r.url().endsWith('/api/assessments')&&r.request().method()==='POST');
  await page.locator('#save-form').getByRole('button',{name:'Save run',exact:true}).click();
  expect((await response).status()).toBe(422);
  await expect(page.locator('#error')).toBeVisible();
  await expect(page.locator('#error')).toContainText('Workspace policy "Site policy" refuses this save');
  expect(await page.locator('#history [data-snapshot]').count()).toBe(0);
  // relaxing the policy appends revision 2
  await page.locator('#save-dialog').locator('#cancel-save').click();
  await page.locator('#open-development').click();
  await page.locator('[data-devtab="policy"]').click();
  await page.locator('select[data-policy="save_with_open_flags"]').selectOption('allow');
  await page.locator('select[data-policy="residual_at_welds"]').selectOption('any');
  await page.locator('#policy-save').click();
  await expect(page.locator('#dev-policy .chip').first()).toContainText('REVISION 2');
  await expect(page.locator('#dev-policy')).toContainText('2 revisions');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
