const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

// 0.99.8 (EDR-H47): a crack at a hole in a plate is a component of the assessment — the corner crack KPHSC2 and the through-wall edge
// crack KPHTC1 run, save and report; the hole radius, biaxiality and stresses live in the hole options; the depth is unused for the
// through-wall solutions.
test('cracks at a hole in a plate run in the main assessment, save and report',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('hole');
  await expect(page.locator('#hole-options')).toBeVisible();
  await expect(page.locator('#hol-opt-shape')).toHaveValue('sc2');
  await page.locator('#hol-opt-hole_radius').fill('1');await page.locator('#hol-opt-half_width').fill('10');
  await page.locator('#hol-opt-membrane_stress').fill('20000');await page.locator('#hol-opt-bending_stress').fill('3000');
  await page.locator('#hol-opt-stress_source').fill('Bolt-hole stresses (test)');
  await tab(page,'Assessment');
  await page.locator('#depth').fill('0.3');await page.locator('#half_length').fill('0.5');await page.locator('#thickness').fill('1');
  await expect(page.locator('label[for="inside_radius"]')).toContainText('not used');
  await expect(page.locator('label[for="pressure"]')).toContainText('not used');
  const corner=await runCurrent(page);
  expect(corner.method).toBe('KPHSC2');expect(corner.component_geometry).toBe('hole');
  expect(corner.points.map(p=>p.location)).toEqual(['deepest_point','surface_point']);
  expect(corner.hole_solution.reference_stress.branch).toContain('RPHSC2');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  const saved=await saveSnapshot(page,'Bolt-hole corner crack');
  expect(saved.request.hole.shape).toBe('sc2');expect(saved.request.hole.hole_radius).toBe(1);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Crack at a Hole in a Plate');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await report.close();
  // Through-wall single edge crack: biaxiality replaces the half-width, one crack, depth unused.
  await tab(page,'Method & coefficients');
  await page.locator('#hol-opt-shape').selectOption('tc1');
  await expect(page.locator('#hol-opt-cracks')).toHaveCount(0);await expect(page.locator('#hol-opt-half_width')).toHaveCount(0);
  await page.locator('#hol-opt-biaxiality').fill('0.5');
  const tw=await runCurrent(page);
  expect(tw.method).toBe('KPHTC1');expect(tw.points.map(p=>p.location)).toEqual(['crack_tip']);
  await tab(page,'Assessment');
  await expect(page.locator('label[for="depth"]')).toContainText('not used');
});
