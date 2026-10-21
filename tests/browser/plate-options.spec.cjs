const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// 0.99.6 (EDR-H45): the plate tool's options are in the assessment form — the 9B.3.4.2(d) shell modification takes the assessment
// inside radius, the Table 9B.3 route and the Eq. 9B.41 width factor run and save — and the stress-analysis form exposes the Eq. 9B.6
// net-section terms and the Eq. 9C.21 area correction its API already took (Codex coverage audit gaps 3 and 4).
test('plate options and stress-analysis inputs reach the forms',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await expect(page.locator('#plt-opt-coefficients')).toHaveValue('note_h_table_9b_12');
  await expect(page.locator('#plt-opt-shell')).toHaveValue('none');
  await page.locator('#plt-opt-membrane_stress').fill('20000');await page.locator('#plt-opt-bending_stress').fill('4000');
  await page.locator('#plt-opt-stress_source').fill('Plate options (test)');
  await page.locator('#plt-opt-shell').selectOption('cylinder_longitudinal');
  await expect(page.locator('#plt-note')).toContainText('shell radius');
  const shell=await runCurrent(page);
  expect(shell.method).toBe('KPSCE1');expect(shell.plate_solution.shell).toBe('cylinder_longitudinal');
  expect(shell.plate_solution.shell_correction.ms).toBeGreaterThan(1);
  expect(shell.trace.find(r=>r.symbol==='Ms')).toBeTruthy();
  await tab(page,'Assessment');
  await expect(page.locator('label[for="inside_radius"]')).not.toContainText('not used');
  await expect(page.locator('label[for="pressure"]')).toContainText('not used');
  // Eq. 9B.41 width factor with a finite width (shell back to none), then the Table 9B.3 route for a polynomial.
  await tab(page,'Method & coefficients');
  await page.locator('#plt-opt-shell').selectOption('none');
  await page.locator('#plt-opt-half_width').fill('8');await page.locator('#plt-opt-width_correction').selectOption('eq_9b_41');
  const width=await runCurrent(page);
  expect(width.plate_solution.width_correction).toBe('eq_9b_41');expect(width.plate_solution.points[0].g.fwm).toBeGreaterThan(1);
  await page.locator('#plt-opt-loading').selectOption('polynomial');
  await expect(page.locator('#plt-opt-width_correction')).toHaveCount(0);
  await page.locator('#plt-opt-s0').fill('20000');await page.locator('#plt-opt-s1').fill('-1000');
  await page.locator('#plt-opt-coefficients').selectOption('table_9b_3');
  const poly=await runCurrent(page);
  expect(poly.method).toBe('KPSCE2');expect(poly.plate_solution.coefficients_route).toBe('table_9b_3');expect(poly.plate_solution.g_source).toMatch(/9B\.4[4-7]/);   // the example's a/c = 0.125 takes the 9B.46/9B.47 fallback of the Table 9B.3 route

  // Stress analysis: the net-section terms and the area correction.
  await tab(page,'Stress analysis · 9B.2/9C.2');
  await page.locator('#sa-profile_kind').selectOption('polynomial');
  await page.locator('#sa-thickness').fill('1');await page.locator('#sa-c0').fill('10');await page.locator('#sa-c1').fill('5');
  await page.locator('#sa-use_net_section').check();
  for(const [k,v] of [['ns_sigma5','8'],['ns_sigma6','-4'],['ns_inside_radius','9'],['ns_x_over_t','0.5'],['ns_xg','1'],['ns_yg','2']])await page.locator('#sa-'+k).fill(v);
  for(const [k,v] of [['inside_radius','60'],['half_length','2'],['depth','0.5'],['crack_area','2'],['reference_area','5']])await page.locator('#sa-'+k).fill(v);
  const response=page.waitForResponse(r=>r.url().endsWith('/api/stress-analysis'));
  await page.locator('#sa-run').click();
  const res=await response;const body=await res.json();
  expect(res.status(),JSON.stringify(body)).toBe(200);
  expect(body.profile.net_section.value).toBeCloseTo(13.7,9);expect(body.shell.surface.net_section_areas.equation).toBe('9C.21');
  await expect(page.locator('#sa-profile')).toContainText('Eq. 9B.6');
  await expect(page.locator('#sa-shell')).toContainText('9C.21');
});
