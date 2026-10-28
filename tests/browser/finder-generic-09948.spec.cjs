const {test,expect}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.48 (Codex finder review, .work/finder-crack-review): "crack" showed "0 found · Nothing in the catalog matches", also with a component.

test('“crack” lists the routes with a question, and a confirmed component narrows them',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-finder-query').fill('crack');await page.locator('#home-finder-go').click();
  await expect(page.locator('#finder-dialog')).toBeVisible();
  await expect(page.locator('#finder-broad')).toContainText('does not narrow');
  await expect(page.locator('#finder-results')).not.toContainText('Nothing in the catalog matches');
  await expect(page.locator('.finder-result').first()).toBeVisible();
  const all=parseInt(await page.locator('#finder-count').innerText());expect(all).toBeGreaterThan(20);
  await expect(page.locator('#finder-question')).toHaveAttribute('data-facet','component');
  await page.locator('[data-finder-answer="component:cylinder"]').click();
  await expect(page.locator('#finder-component')).toHaveValue('cylinder');
  await expect(page.locator('#finder-broad')).toContainText('confirmed facts');
  await expect.poll(async()=>parseInt(await page.locator('#finder-count').innerText())).toBeLessThan(all);
  await expect(page.locator('.finder-result').first()).toBeVisible();
});
