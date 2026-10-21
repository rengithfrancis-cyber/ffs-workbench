const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

// 0.99.7 (EDR-H46): a circumferential through-wall crack is a shape of the circumferential options — KCTCC1 under pressure and axial
// force, KCTCC2 with a net-section moment — and runs, saves and reports like the other circumferential shapes.
test('circumferential through-wall cracks run in the main assessment, save and report',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#crack-orientation').selectOption('circumferential');
  await page.locator('#cc-opt-shape').selectOption('through_wall');
  await expect(page.locator('#cc-opt-surface')).toHaveCount(0);
  await expect(page.locator('#circ-note')).toContainText('Eq. 9B.164');
  await page.locator('#cc-opt-axial_force').fill('100000');await page.locator('#cc-opt-moment').fill('5000000');
  const tw=await runCurrent(page);
  expect(tw.method).toBe('KCTCC2');expect(tw.crack_type).toBe('through_wall');expect(tw.crack_orientation).toBe('circumferential');
  expect(tw.points.map(p=>p.location)).toEqual(['inside_surface','outside_surface']);
  expect(tw.coefficient_provenance.table).toBe('9B.8/9B.9');expect(tw.through_wall_solution.reference_stress.branch).toBe('RCTCC2');
  await tab(page,'Assessment');
  await expect(page.locator('label[for="depth"]')).toContainText('not used');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  const saved=await saveSnapshot(page,'Girth through-wall crack');
  expect(saved.request.circumferential.shape).toBe('through_wall');expect(saved.request.circumferential.moment).toBe(5000000);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Reference Stress Solution, 9C.5.3');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await report.close();
  // The polynomial form: membrane and bending equivalents with crack-face pressure (KCTCC1); the axial force field disappears.
  await tab(page,'Method & coefficients');
  await page.locator('#cc-opt-loading').selectOption('polynomial');
  await expect(page.locator('#cc-opt-axial_force')).toHaveCount(0);
  await page.locator('#cc-opt-s0').fill('9000');await page.locator('#cc-opt-s1').fill('-2000');
  await page.locator('#cc-opt-stress_source').fill('Axial stress from the piping analysis (test)');
  const poly=await runCurrent(page);
  expect(poly.method).toBe('KCTCC1');expect(poly.primary_loading.equation).toBe('9B.162');
});
