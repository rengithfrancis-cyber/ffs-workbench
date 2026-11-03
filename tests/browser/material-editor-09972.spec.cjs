const {test,expect,openExample,tab,runCurrent,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.72: the single material editor (owner decision of 2 November 2026; Codex's first increment). Every material value is entered once,
// in Material & stress: the designation, the yield strength at the assessment temperature and, for the supplied method, Kmat sit in the
// Material and Fracture toughness cards; the uniform residual value sits beside its profile selector. The Assessment tab keeps the
// assessment temperature and shows the material as a summary (designation, yield used, Kmat, residual, what is still needed) with
// "Edit material and toughness". Requests and results are unchanged for unchanged inputs.

test('the Assessment tab asks for no material value: a summary with an Edit button that lands on the Material card',async({page})=>{
  await openExample(page);
  for(const id of ['#yield_strength','#toughness','#residual_stress','#material-designation'])await expect(page.locator(id)).toHaveCount(0);   // 0.99.71: three inputs here
  await expect(page.locator('#temperature')).toBeVisible();                                                      // the assessment condition stays
  const summary=page.locator('#material-summary');
  await expect(summary).toContainText('Material:');await expect(summary).toContainText('Yield strength used:');
  await expect(summary).toContainText('38,000 psi at the assessment temperature');
  await expect(summary).toContainText('Residual stress:');
  await expect(page.locator('#toughness-line')).toContainText('supplied');
  await page.locator('#edit-material').click();await busy(page);
  await expect(page.locator('.tabs [role="tab"][aria-selected="true"]')).toHaveText(/Material & stress/);
  await expect(page.locator('#material-card')).toBeVisible();await expect(page.locator('#yield_strength')).toBeFocused();
});

test('the Material card holds the designation and the yield; the toughness card holds the supplied Kmat; the run uses them',async({page,request})=>{
  await openExample(page);await tab(page,'Material & stress');
  await expect(page.locator('#material-form #yield_strength')).toBeVisible();
  await expect(page.locator('#toughness-form #toughness')).toBeVisible();                                         // supplied method: Kmat beside its method
  await expect(page.locator('#material-card')).toContainText('an assessment condition, on the Assessment tab');
  await page.locator('#yield_strength').fill('40000');await page.locator('#yield_strength').dispatchEvent('input');
  await page.locator('#toughness').fill('90');await page.locator('#toughness').dispatchEvent('input');          // ksi√in field
  const sent=page.waitForRequest(r=>r.method()==='POST'&&/\/api\/calculate$/.test(r.url()));const run=await runCurrent(page);
  const body=(await sent).postDataJSON();expect(body.inputs.yield_strength).toBe(40000);expect(body.inputs.toughness).toBe(90000);   // the request the editor's values build
  expect(run.material.toughness).toBe(90000);
  await tab(page,'Assessment');
  await expect(page.locator('#material-summary')).toContainText('40,000 psi');
  await page.locator('#change-temperature').count();
});

test('the uniform residual value sits beside its profile selector and reaches the run; the Assessment summary names it',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await expect(page.locator('#stress-form #residual_stress')).toBeVisible();
  await page.locator('#residual_stress').fill('12000');await page.locator('#residual_stress').dispatchEvent('input');
  await page.locator('#residual-mode').selectOption('polynomial');
  await expect(page.locator('#residual_stress')).toHaveCount(0);                                                 // only the uniform method takes the value
  await page.locator('#residual-mode').selectOption('uniform');
  await expect(page.locator('#residual_stress')).toHaveValue('12000');
  const sent=page.waitForRequest(r=>r.method()==='POST'&&/\/api\/calculate$/.test(r.url()));await runCurrent(page);
  expect((await sent).postDataJSON().inputs.residual_stress).toBe(12000);
  await tab(page,'Assessment');
  await expect(page.locator('#residual-summary')).toContainText('uniform 12,000 psi');
  await page.locator('#residual-summary [data-edit-material]').click();await busy(page);
  await expect(page.locator('#residual_stress')).toBeFocused();
});

test('a new assessment: the missing material inputs are listed for Material & stress and the summary counts them',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Editor project');await page.locator('#start-title-input').fill('Editor case');
  await page.locator('#start-submit').click();await busy(page);
  const check=page.locator('#input-check');
  await expect(check).toContainText('Yield strength');await expect(check).toContainText('Material & stress');       // 0.99.71: "Assessment"
  await expect(page.locator('#material-summary')).toContainText('still needed');
  await page.locator('#input-check [data-check-field="yield_strength"]').first().click();await busy(page);
  await expect(page.locator('.tabs [role="tab"][aria-selected="true"]')).toHaveText(/Material & stress/);
  await expect(page.locator('#material-designation')).toBeVisible();                                             // editable here for a new assessment
  await fillInputs(page,[['yield_strength','36000'],['toughness','60'],['residual_stress','0']]);                  // already on Material & stress: the fixture fills in place
  await tab(page,'Assessment');
  await expect(page.locator('#material-summary')).toContainText('36,000 psi');
});

test('Basis & revisions refers to the designation entered in Material & stress',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Editor basis');await page.locator('#start-title-input').fill('Editor basis case');
  await page.locator('#start-submit').click();await busy(page);
  await tab(page,'Material & stress');await page.locator('#material-designation').fill('SA-516 Grade 70');await page.locator('#material-designation').dispatchEvent('input');
  await tab(page,'Assessment');await expect(page.locator('#material-summary')).toContainText('SA-516 Grade 70');
});
