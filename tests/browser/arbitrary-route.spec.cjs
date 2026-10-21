const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

// 0.99.9 (EDR-H48): an arbitrary through-wall stress σ(x) is a route of the assessment — the 9B.14 weight-function solutions run, save and
// report like the other components; σ(x) is entered as points in the arbitrary-stress options.
test('arbitrary-stress weight-function solutions run in the main assessment, save and report',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('arbitrary');
  await expect(page.locator('#arbitrary-options')).toBeVisible();
  await expect(page.locator('#arb-opt-family')).toHaveValue('cyl_long_semi');
  for(const [i,s] of [[0,'12000'],[1,'10000'],[2,'8000'],[3,'6000'],[4,'4000']])await page.locator('#arb-s'+i).fill(s);
  await page.locator('#arb-opt-stress_source').fill('Hoop stress from the FE model (test)');
  const semi=await runCurrent(page);
  expect(semi.method).toBe('KCSCLE3');expect(semi.component_geometry).toBe('arbitrary');
  expect(semi.points.map(p=>p.location)).toEqual(['deepest_point','surface_point']);
  expect(semi.coefficient_provenance.mode).toBe('weight_function');
  await tab(page,'Assessment');
  await expect(page.locator('label[for="pressure"]')).toContainText('not used');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  const saved=await saveSnapshot(page,'Seam crack with σ(x)');
  expect(saved.request.arbitrary.family).toBe('cyl_long_semi');expect(saved.request.arbitrary.stress_points.length).toBe(5);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('9B.14 weight function');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await report.close();
  // A 360° circumferential crack: deepest point only; the pressure feeds σmc.
  await tab(page,'Method & coefficients');
  await page.locator('#arb-opt-family').selectOption('cyl_circ_360');
  const full=await runCurrent(page);
  expect(full.method).toBe('KCSCCL3');expect(full.points.map(p=>p.location)).toEqual(['deepest_point']);
  await tab(page,'Assessment');
  await expect(page.locator('label[for="pressure"]')).toContainText('σmc');
});
