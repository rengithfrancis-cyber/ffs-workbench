const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('issuance: an accepted record is issued from the review card, the package prints ISSUED, a later print is a rendition and a second issuance supersedes',async({page,context,request})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Run to issue');
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Basis & revisions');
  await expect(page.locator('#issuance-block')).toContainText('Issuance needs an accepted record');
  // accept through the review card, then the issuance form appears
  await page.locator('#review-state').selectOption('accepted');
  await page.locator('#review-role').selectOption('approver');await page.locator('#review-name').fill('H. B.');
  for(const sel of await page.locator('[data-dispo]').all()){const opts=await sel.locator('option').allTextContents();await sel.selectOption(opts.includes('justified')?'justified':'accepted as is');}
  for(const note of await page.locator('[data-dispo-note]').all()){await note.fill('basis stated in the record');}
  await page.locator('#review-submit').click();
  await expect(page.locator('#review-state-card .chip')).toContainText('ACCEPTED');
  await expect(page.locator('#issuance-block')).toContainText('Issue the package');
  await page.locator('#issuance-conclusion').selectOption('fit_with_conditions');
  await page.locator('#issuance-text').fill('Fit for continued service to the next inspection.');
  await page.locator('#issuance-ref').fill('ACME-42');await page.locator('#issuance-issuer').fill('H. B.');
  let response=page.waitForResponse(r=>r.url().includes('/api/issuances/')&&r.request().method()==='POST');
  await page.locator('#issuance-submit').click();
  let res=await response;expect(res.status(),await res.text()).toBe(201);const iss=await res.json();
  await expect(page.locator('#issuance-list')).toContainText('ISSUED '+iss.id.slice(0,8).toUpperCase());
  await expect(page.locator('#issuance-rendition')).toContainText('byte-identical');
  const pkg=await request.get(`/api/issued/${iss.id}/package.html`);
  expect(pkg.status()).toBe(200);const html=await pkg.text();
  expect(html).toContain('ISSUED '+iss.id.slice(0,8).toUpperCase());expect(html).toContain('Fit for continued service to the next inspection.');expect(html).toContain('not an equipment acceptance');expect(html).toContain('Fit for service with conditions');
  const print=await (await request.get(`/api/assessments/${saved.id}/engineering-report`)).text();
  expect(print).toContain('RENDITION, bytes identical to the issued package');
  // the engineering report opened from the UI is the rendition
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('.review-mark').first()).toContainText('RENDITION');
  await expect(report.locator('body')).toContainText('Issuance');
  await report.close();
  // a second issuance needs a reason, then supersedes the first
  await expect(page.locator('#issuance-block')).toContainText('Issue again');
  await page.locator('#issuance-issuer').fill('H. B.');
  await page.locator('#issuance-submit').click();
  await expect(page.locator('#issuance-error')).toContainText('reason');
  await page.locator('#issuance-reason').fill('conclusion restated after the client review');
  response=page.waitForResponse(r=>r.url().includes('/api/issuances/')&&r.request().method()==='POST');
  await page.locator('#issuance-submit').click();
  res=await response;expect(res.status(),await res.text()).toBe(201);
  await expect(page.locator('#issuance-list li').first()).toContainText('ISSUED');
  await expect(page.locator('#issuance-list li').nth(1)).toContainText('SUPERSEDED '+iss.id.slice(0,8).toUpperCase());
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
