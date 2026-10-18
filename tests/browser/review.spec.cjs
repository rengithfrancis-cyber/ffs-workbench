const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('engineering review: a saved run is UNREVIEWED until a reviewer dispositions its flags and accepts it; the report and the sidebar show the state',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Run to review');
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Basis & revisions');
  await expect(page.locator('#review-state-card')).toBeVisible();
  await expect(page.locator('#review-state-card .chip')).toContainText('UNREVIEWED');
  // acceptance without dispositions is refused by the server and shown inline
  await page.locator('#review-state').selectOption('accepted');
  await page.locator('#review-name').fill('H. B.');
  await page.locator('#review-submit').click();
  await expect(page.locator('#review-error')).toContainText('missing');
  // disposition every open flag, then accept
  const selects=page.locator('[data-dispo]');
  const n=await selects.count();expect(n).toBeGreaterThan(0);
  for(let i=0;i<n;i++){await selects.nth(i).selectOption('justified');}
  const notes=page.locator('[data-dispo-note]');
  for(let i=0;i<n;i++){await notes.nth(i).fill('Illustrative example record; basis stated in the review');}
  await page.locator('#review-role').selectOption('approver');
  await page.locator('#review-notes').fill('Accepted as a benchmark reproduction');
  await page.locator('#review-submit').click();
  await expect(page.locator('#review-state-card .chip')).toContainText('ACCEPTED');
  await expect(page.locator('#review-state-card')).toContainText('H. B.');
  await expect(page.locator(`#history [data-snapshot="${saved.id}"]`)).toContainText('Accepted');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('ACCEPTED by H. B. (approver)');
  await expect(report.locator('body')).toContainText('Engineering Review');
  await expect(report.locator('body')).toContainText('Not evaluated');
  await report.close();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
