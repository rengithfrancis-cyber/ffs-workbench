const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.38 (UI review U3, EDR-H78): the start dialog sets the facts a location fixes and offers only what the route supports.
test('ring, hole corner and residual choices follow the capability contract',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  // UI-005/006: a ring-stiffener toe crack is the 360° circumferential crack under pressure
  await page.locator('#ns-component').selectOption('ring_stiffened_cylinder');
  await expect(page.locator('#ns-orientation')).toHaveValue('circumferential');await expect(page.locator('#ns-extent')).toHaveValue('full');
  await expect(page.locator('#ns-joint option')).toHaveText(['No weld','Fillet-weld tee']);
  await expect(page.locator('input[name="start-route"][value="ring_one"]')).toBeEnabled();
  await page.locator('#ns-loading').selectOption('membrane_bending');
  await expect(page.locator('input[name="start-route"][value="ring_one"]')).toBeDisabled();
  // UI-010: a corner crack at a hole opens KPHSC2 directly
  await page.locator('#ns-component').selectOption('plate_with_hole');await page.locator('#ns-crack').selectOption('corner');
  await page.locator('#ns-loading').selectOption('membrane_bending');
  await expect(page.locator('input[name="start-route"][value="hole_kphsc2"]')).toBeEnabled();
  await expect(page.locator('input[name="start-route"][value="hole_kphsc1"]')).toHaveCount(0);
  await page.locator('#start-cancel').click();
  // UI-014: on a plate the nozzle corner-joint residual profiles are not offered
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await page.locator('#plt-opt-membrane_stress').fill('12000');await page.locator('#plt-opt-bending_stress').fill('2000');
  await page.locator('#plt-opt-half_width').fill('8');await page.locator('#plt-opt-stress_source').fill('Plate stress (test)');
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(page.locator('#property-residual-weld option[value="corner_joint"]')).toBeDisabled();
  await expect(page.locator('#property-residual-weld option[value="branch_connection"]')).toBeDisabled();
  await expect(page.locator('#property-residual-weld option[value="tee_joint"]')).toBeEnabled();
});
