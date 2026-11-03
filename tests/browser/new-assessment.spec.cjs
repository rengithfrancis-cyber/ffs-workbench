const {test,expect,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.94.0 (EDR-H31): a first-time user starts a fillet-weld assessment with no template, enters only what the solution needs, is told
// exactly what is missing, and saves the run in a new project; unused inputs stay blank in the record; unsaved work survives a reload.
test('a new assessment from scratch: describe the flaw, enter what the solution needs, run and save',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Support clip welds');
  await page.locator('#start-title-input').fill('FW-1 toe crack');
  await page.locator('#ns-component').selectOption('fillet_tee_joint');
  await expect(page.locator('input[name="start-route"][value="fillet_kfwsce1"]')).toBeChecked();
  await expect(page.locator('.start-candidate',{hasText:'RECOMMENDED'})).toContainText('KFWSCE1');
  await page.locator('#start-submit').click();await busy(page);

  // Only the inputs the solution uses; the list says what is missing and where; nothing saved yet.
  await expect(page.locator('#draft-status')).toContainText('not saved yet');
  await expect(page.locator('#inside_radius')).toHaveCount(0);await expect(page.locator('#pressure')).toHaveCount(0);
  await expect(page.locator('#input-check')).toContainText('Fillet weld: Weld-toe radius, rw');
  await expect(page.locator('#input-check')).toContainText('Crack depth, a');
  await expect(page.locator('#journey li.current')).toContainText('Geometry and flaw size');
  await expect(page.locator('#breadcrumb')).toHaveText('Support clip welds');
  await expect(page.locator('#subtitle')).not.toContainText('Template');

  // Unsaved work is kept in the browser.
  await fillInputs(page,[['thickness','1'],['depth','0.05'],['half_length','0.3'],['yield_strength','38000'],['residual_stress','0'],['toughness','80']]);   // 0.99.72: the material inputs are on Material & stress; the fixture goes there and back
  await page.reload();await busy(page);
  await expect(page.locator('#pending-card')).toContainText('FW-1 toe crack');
  await page.locator('#resume-pending').click();await busy(page);
  await expect(page.locator('#depth')).toHaveValue('0.05');

  // The step guide takes the user to the weld geometry on Method & coefficients.
  await page.locator('#journey ol [data-step="geometry"]').click();await busy(page);
  await expect(page.getByRole('tab',{name:'Method & coefficients',exact:true})).toHaveAttribute('aria-selected','true');
  await expect(page.locator('#coefficient-mode option[value="example"]')).toHaveCount(0);
  for(const [k,v] of [['weld_toe_radius','0.03'],['attachment_length','1'],['membrane_stress','12000'],['bending_stress','4000']])await page.locator(`#fwj-opt-${k}`).fill(v);
  await page.locator('#fwj-opt-stress_source').fill('Hand calculation (test)');
  await page.locator('#journey [data-step="run"], #journey [data-journey-run]').first().click();
  await busy(page);
  const run=page.waitForResponse(r=>/\/api\/drafts\/[^/]+\/runs$/.test(r.url()));
  if(await page.locator('#journey [data-journey-run]').count())await page.locator('#journey [data-journey-run]').click();else await page.locator('#run').click();
  const record=await (await run).json();await busy(page);
  expect(record.request.example_id).toBe('new-pressure');
  for(const k of ['inside_radius','pressure','temperature'])expect(record.request.inputs[k]).toBeNull();
  expect(record.request.solution_selection.chosen).toBe('fillet_kfwsce1');
  expect(record.request.applicability.declarations.component).toBe('fillet_tee');
  await expect(page.getByRole('tab',{name:'Assessment',exact:true})).toHaveAttribute('aria-selected','true');
  await expect(page.locator('#next-steps')).toContainText('Add to this assessment');
  await expect(page.locator('#journey li.current')).toContainText('Results and next steps');
  await page.locator('#go-home').click();await busy(page);
  await expect(page.locator('.project-card',{hasText:'Support clip welds'})).toContainText('FW-1 toe crack');
  await expect(page.locator('#pending-card')).toHaveCount(0);
});

test('a route changed after the start is no longer recorded as the guide choice, and the run is not refused',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Plates');
  await page.locator('#start-title-input').fill('Plate crack');await page.locator('#ns-component').selectOption('plate');
  await expect(page.locator('#start-loading-note')).toContainText('membrane and bending');
  await page.locator('#start-submit').click();await busy(page);
  await page.getByRole('tab',{name:'Method & coefficients',exact:true}).click();
  await page.locator('#plt-opt-shape').selectOption('through_wall');await busy(page);
  for(const [k,v] of [['membrane_stress','10000'],['bending_stress','0']])await page.locator(`#plt-opt-${k}`).fill(v);
  await page.locator('#plt-opt-stress_source').fill('Test');
  await page.getByRole('tab',{name:'Assessment',exact:true}).click();
  await fillInputs(page,[['thickness','1'],['half_length','0.5'],['yield_strength','38000'],['residual_stress','0'],['toughness','80']]);
  const run=page.waitForResponse(r=>/\/api\/drafts\/[^/]+\/runs$/.test(r.url()));
  await page.locator('#run').click();
  const response=await run;expect(response.status()).toBe(201);
  const record=await response.json();expect(record.request.solution_selection??null).toBeNull();expect(record.request.plate.shape).toBe('through_wall');
});
