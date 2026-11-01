const {test,expect}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.31: the PE comments of 24 October 2026 (Comments.pptx), C-1 to C-6, as the browser shows them.
test.describe('start dialog and geometry',()=>{
  test.use({expectedResourceErrors:[{pathname:'/api/solution-guide',code:'ERR_FAILED'}]});   // the deliberately aborted guide request
test('getting started, start dialog and cylinder geometry follow the PE comments',async({page})=>{
  await page.goto('/');await busy(page);
  // C-1: the ordered list numbers the steps; the step titles carry no second number.
  const steps=page.locator('#getting-started li b');
  await expect(steps.first()).toHaveText('New assessment');
  await expect(page.locator('#getting-started')).not.toContainText('1 · ');

  // C-5: with the server unreachable the dialog says so in the workbench's words, not the browser's "Failed to fetch".
  await page.route('**/api/solution-guide',r=>r.abort('failed'));
  await page.locator('#home-new-assessment').click();
  await expect(page.locator('#start-form')).toContainText('No response from the workbench server');
  await expect(page.locator('#start-form')).not.toContainText('Failed to fetch');
  await page.unroute('**/api/solution-guide');
  // C-2: the dialog does not claim that nothing is saved (a new project is created on Start).
  await expect(page.locator('#start-form')).not.toContainText('Nothing is saved');
  // C-4: a cylinder offers no weld, the longitudinal seam and the circumferential girth only, with the angled-weld note.
  await page.locator('#ns-component').selectOption('cylinder');
  await expect(page.locator('#ns-joint option')).toHaveText(['No weld','Longitudinal seam','Circumferential girth']);
  await page.locator('#ns-joint').selectOption('longitudinal_seam');
  await expect(page.locator('#ns-joint-help')).toContainText('9.3.6.2');
  // a nozzle offers its own joints; returning to the cylinder resets a joint the cylinder does not have
  await page.locator('#ns-component').selectOption('nozzle');
  await expect(page.locator('#ns-joint option')).toHaveText(['No weld','Nozzle corner joint','Piping branch']);
  await expect(page.locator('#ns-joint')).toHaveValue('none');
  await page.locator('#ns-joint').selectOption('nozzle_corner');
  await page.locator('#ns-component').selectOption('cylinder');
  await expect(page.locator('#ns-joint')).toHaveValue('none');
  // C-5: force and moment on a longitudinal crack states why no solution is offered.
  await page.locator('#ns-crack').selectOption('surface');await page.locator('#ns-orientation').selectOption('longitudinal');
  await page.locator('#ns-loading').selectOption('force_moment');
  await expect(page.locator('#start-loading-reason')).toContainText('parallel to a longitudinal crack');
  await page.locator('#ns-loading').selectOption('pressure');
  const route=page.locator('input[name="start-route"][value="cyl_long_surface"]');
  await expect(route).toBeChecked();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('PE comments');
  await page.locator('#start-title-input').fill('C-3 limits');
  await page.locator('#start-submit').click();await busy(page);

  // C-3: the 9B.5.10.2(d) limits are checked as the geometry is typed.
  for(const [k,v] of [['inside_radius','20'],['thickness','0.25'],['depth','0.1'],['half_length','0.3']])await page.locator('#'+k).fill(v);
  const limits=page.locator('#cyl-limits');
  await expect(limits).toContainText('9B.5.10.2(d)');
  await expect(limits).not.toHaveClass(/warn/);
  await expect(limits).toContainText('φ = 90°');
  await page.locator('#half_length').fill('0.05');   // a/c = 2: the printed limit, taken since 0.99.60 (EDR-H97) with Q by Eq. 9B.16
  await expect(limits).not.toHaveClass(/warn/);
  await expect(limits).toContainText('Q by Eq. 9B.16');
  await page.locator('#half_length').fill('0.04');   // a/c = 2.5: beyond Tables 9B.12/9B.13
  await expect(limits).toHaveClass(/warn/);
  await expect(limits).toContainText('Outside the limits: a/c');
  await page.locator('#depth').fill('0.22');await page.locator('#half_length').fill('1');   // a/t = 0.88
  await expect(limits).toContainText('Outside the limits: a/t');
  await page.locator('#depth').fill('0.1');
  await expect(limits).not.toHaveClass(/warn/);

});
});

test('the flaw figure cites the printed page of the code',async({page})=>{
  const {openExample}=require('./fixtures.cjs');
  await openExample(page,'demethanizer-cd1-1');
  await expect(page.locator('#flaw-figure-card')).toContainText('Figure 9B.15 · page 9B-235');
  await expect(page.locator('#flaw-figure-card')).not.toContainText('PDF 759');
});
