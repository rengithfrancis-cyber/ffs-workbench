const {test,expect,openExample,runCurrent,tab,saveSnapshot,fillInputs}=require('./fixtures.cjs');

test('PE review: the 9B.12.2 general solution route from the fillet form, the austenitic toughness estimate, and the Step 9/10 statements in the report',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('fillet');
  await expect(page.locator('#fwj-general')).toBeVisible();
  await page.locator('#fwj-general-junction').selectOption('flat_plate');
  await page.locator('#fwj-use-general').click();
  await expect(page.locator('#component-geometry')).toHaveValue('plate');
  await expect(page.locator('#tee-junction')).toBeVisible();
  await page.locator('#tee-junction-weld').fill('6 mm fillet weld, 1 in attachment on a 1 in plate');
  await page.locator('#tee-junction-stress').fill('FE analysis of the uncracked junction including the weld geometry');
  await page.locator('#tee-junction-stiffness').fill('Shallow crack; junction stiffness unaffected');
  await page.locator('#plt-opt-membrane_stress').fill('15000');await page.locator('#plt-opt-bending_stress').fill('5000');
  await page.locator('#plt-opt-stress_source').fill('Uncracked tee-junction analysis');
  await tab(page,'Assessment');
  await fillInputs(page,[['thickness','1'],['depth','0.2'],['half_length','0.8'],['residual_stress','0']]);   // 0.99.72: the material inputs are on Material & stress; the fixture goes there and back   // no residual recorded → STEP 9 states KI^SR = 0
  await tab(page,'Method & coefficients');
  const r=await runCurrent(page);
  expect(r.general_solution.clause).toBe('9B.12.2(a)');expect(r.general_solution.solutions_listed).toContain('KPSCE3');
  expect(r.applicability.checks.find(c=>c.id==='tee_junction_general_solution').status).toBe('requires_review');
  // Austenitic stainless toughness from Table 9F.2 (9F.4.12).
  await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('austenitic_table');
  await page.locator('#property-material-condition').selectOption('gta_weld');
  await page.locator('#property-material-reference_source').fill('Table 9F.2, 316L GTA weld');
  await page.locator('#property-material-applicability_note').fill('No thermal degradation; no transition');
  const a=await runCurrent(page);
  expect(a.material.mode).toBe('austenitic_table');expect(a.material.j_c).toBe(1096.8);
  await testInfo.attach('pe-route',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  const saved=await saveSnapshot(page,'Tee junction via 9B.12.2');
  expect(saved.request.tee_junction.junction).toBe('flat_plate');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  const body=report.locator('body');
  await expect(body).toContainText('Tee-junction fillet weld, 9B.12.2 general solution');
  await expect(body).toContainText('Fracture Toughness of Austenitic Stainless Steel');
  await expect(body).toContainText('no residual or secondary stress is recorded for this run');
  await expect(body).toContainText('Crack-tip constraint, selected by the user');
  await report.close();
  await tab(page,'Method & coefficients');
  await page.locator('#tee-junction-remove').click();
  await expect(page.locator('#tee-junction')).toHaveCount(0);
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
