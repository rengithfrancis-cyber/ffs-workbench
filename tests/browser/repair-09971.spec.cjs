const {test,expect,tab,walkToRun}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.71: Codex's review of 0.99.70 (docs/CODEX_REVIEW_09970.md), R-87 again. The Learn panel's "Fill these values for me" wrote the
// Assessment yield without the shared transition (a linked 9D yield stayed stale and was still shown as "the Assessment yield strength";
// the mismatch was saved) and replaced the sample's material or profile without resetting the link flags (a replaced profile inherited the
// previous object's link and followed the next typed Assessment edit). The sample step is now one ordered transition: replaced objects
// start unlinked (the sample's own values), then a filled Assessment yield passes through assessmentYieldChanged. Codex's two
// reproductions, inverted.

const derived=(page,key)=>page.locator(`#derived-${key}`);
async function completedSample(page,id){
  await page.goto('/');await busy(page);await page.locator('#nav-learn').click();await page.locator(`[data-sample="${id}"]`).click();
  await page.locator('#start-submit').click();await busy(page);
  await walkToRun(page,`repair-09971 ${id}`);await busy(page);
  await expect(page.locator('#draft-status')).toContainText('Draft revision');
}

test('R-87 (A): a sample fill of the Assessment yield moves the linked 9D yield with it, and the saved draft carries one value',async({page})=>{
  test.setTimeout(120000);
  await completedSample(page,'sample-01');
  await tab(page,'Material & stress');await page.locator('#yield_strength').fill('30000');await page.locator('#yield_strength').dispatchEvent('input');   // 0.99.72
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(derived(page,'residual-yield_strength')).toContainText('30,000');
  for(const [sel,text] of [['#property-residual-source','WPS-12 (test)'],['#property-residual-applicability_note','As-welded (test)']])
    if(await page.locator(sel).count()){await page.locator(sel).fill(text);await page.locator(sel).dispatchEvent('input');}
  await page.locator('#journey ol [data-step="material"]').click();await page.locator('#sample-fill').click();await busy(page);
  await tab(page,'Material & stress');await expect(page.locator('#yield_strength')).toHaveValue('38000');
  await expect(derived(page,'residual-yield_strength')).toContainText('38,000');                                  // 0.99.70: "30,000 psi, the Assessment yield strength"
  await expect(page.locator('#property-yield_strength')).toHaveValue('38000');
  const saved=page.waitForResponse(r=>/\/api\/drafts\//.test(r.url())&&r.request().method()==='PUT');
  await page.locator('#save-draft').click();const put=await saved;expect(put.status(),await put.text()).toBe(200);
  const stored=(await put.json()).calculation;
  expect(stored.inputs.yield_strength).toBe(38000);expect(stored.stress_profiles.residual.yield_strength).toBe(38000);                 // 0.99.70: 38000 / 30000
});

test('R-87 (B): a sample profile that replaces a linked one starts as the sample\'s own value, not a link, and does not follow a later edit',async({page})=>{
  test.setTimeout(120000);
  await completedSample(page,'sample-06');
  await tab(page,'Material & stress');await page.locator('#yield_strength').fill('30000');await page.locator('#yield_strength').dispatchEvent('input');   // 0.99.72
  await tab(page,'Assessment');await tab(page,'Material & stress');
  if(await page.locator('[data-relink-field="residual-yield_strength"]').count())await page.locator('[data-relink-field="residual-yield_strength"]').click();
  await expect(derived(page,'residual-yield_strength')).toContainText('30,000');
  await page.locator('#journey ol [data-step="residual"]').click();await page.locator('#sample-fill').click();await busy(page);
  await tab(page,'Material & stress');
  await expect(page.locator('#property-yield_strength')).toBeVisible();                                          // 0.99.70: hidden behind "38,000 psi, the Assessment yield strength"
  await expect(page.locator('#property-yield_strength')).toHaveValue('38000');
  await expect(derived(page,'residual-yield_strength')).toHaveCount(0);
  await expect(page.locator('[data-relink-field="residual-yield_strength"]')).toContainText('30,000');            // the way back names the Assessment value
  await page.locator('#yield_strength').fill('41000');await page.locator('#yield_strength').dispatchEvent('input');
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(page.locator('#property-yield_strength')).toHaveValue('38000');                                   // 0.99.70: 41000, inherited link
});
