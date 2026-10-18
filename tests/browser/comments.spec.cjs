const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('comments: a reviewer anchors a comment to a STEP, the author replies, the thread is resolved and the report prints the appendix',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Run to comment');
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Basis & revisions');
  await expect(page.locator('#comments-state-card')).toBeVisible();
  await expect(page.locator('#comments-state-card .chip')).toContainText('NONE');
  // an empty comment is refused by the server and shown inline
  await page.locator('#comment-name').fill('H. B.');
  await page.locator('#comment-submit').click();
  await expect(page.locator('#comment-error')).not.toHaveText('');
  await page.locator('#comment-step').selectOption('2');
  await page.locator('#comment-body').fill('Residual stress must follow Annex 9D');
  await page.locator('#comment-submit').click();
  await expect(page.locator('#comments-state-card .chip')).toContainText('1 OPEN OF 1');
  await expect(page.locator('.comment-thread').first()).toContainText('STEP 2');
  // reply, then resolve
  await page.locator('[data-reply]').first().click();
  await page.locator('#comment-role').selectOption('author');await page.locator('#comment-name').fill('A. N.');
  await page.locator('#comment-body').fill('Agreed, 9D.11 applies');
  await page.locator('#comment-submit').click();
  await expect(page.locator('.comment-reply').first()).toContainText('Agreed, 9D.11 applies');
  await page.locator('[data-resolve]').first().click();
  await expect(page.locator('#comments-state-card h3')).toContainText('Resolve');
  await page.locator('#comment-role').selectOption('reviewer');await page.locator('#comment-name').fill('H. B.');
  await page.locator('#comment-body').fill('Re-run with 9D.11.1');
  await page.locator('#comment-submit').click();
  await expect(page.locator('#comments-state-card .chip')).toContainText('0 OPEN OF 1');
  await expect(page.locator('.comment-thread.resolved')).toHaveCount(1);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('.comments-appendix')).toContainText('Review Comments');
  await expect(report.locator('.comments-appendix')).toContainText('STEP 2');
  await expect(report.locator('.comments-appendix')).toContainText('Resolved by H. B.');
  await report.close();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
