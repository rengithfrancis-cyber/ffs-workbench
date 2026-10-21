const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('solution guide: declaring a circumferential 360° flaw lists its Annex 9B candidates, applying a route sets the geometry, and the run records the choice with its alternatives',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await expect(page.locator('#solution-guide-card')).toBeVisible();
  await expect(page.locator('[data-candidate="cyl_long_surface"]')).toContainText('KCSCLE1 (9B.5.10)');
  await expect(page.locator('[data-candidate="cyl_long_surface_arbitrary"]')).toContainText('LOADING NOT OFFERED');   // 0.99.9: a route for a declared stress distribution, not for pressure
  // a fillet-weld tee joint shows both routes side by side
  await page.locator('#sg-component').selectOption('fillet_tee_joint');
  await expect(page.locator('.guide-compare')).toContainText('KFWSCE1');
  await expect(page.locator('[data-candidate="fillet_kfwsce1"]')).toContainText('AVAILABLE');
  await expect(page.locator('[data-candidate="fillet_general"]')).toContainText('AVAILABLE');
  // declare a 360° circumferential crack at a girth weld and apply its route
  await page.locator('#sg-component').selectOption('cylinder');
  await page.locator('#sg-orientation').selectOption('circumferential');
  await page.locator('#sg-extent').selectOption('full');
  await page.locator('#sg-joint').selectOption('circumferential_girth');
  await expect(page.locator('#guide-residual')).toContainText('9D.5.1');
  await expect(page.locator('[data-candidate="cyl_circ_surface"]')).toContainText('KCSCCL1');
  await page.locator('[data-apply-candidate="cyl_circ_surface"]').click();
  await expect(page.locator('#crack-orientation')).toHaveValue('circumferential');
  await expect(page.locator('[data-candidate="cyl_circ_surface"]')).toContainText('CHOSEN');
  await page.locator('#sg-reason').fill('Girth-weld indication, full circumference by UT');
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Guided route');
  expect(saved.result.solution_selection.solution_used).toBe('KCSCCL1');
  expect(saved.result.solution_selection.alternatives.map(a=>a.id)).toContain('cyl_circ_surface_arbitrary');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Solution Selection (Annex 9B/9C, 9D)');
  await expect(report.locator('body')).toContainText('Girth-weld indication');
  await report.close();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
