const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.37 (UI-001, EDR-H76): the review's J-test and flow-stress cut-off case. Changing the display units must not change the physical inputs:
// the same Kr, Lr and cut-off before and after US → SI, with the request fields converted (J 1000 in·lb/in² → 175.127 kJ/m², E 29e6 psi →
// 199948 MPa, tensile 70 ksi → 482.6 MPa).
test('switching units keeps the J-test toughness and the flow-stress cut-off physically unchanged',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await page.locator('#lr-max-basis').selectOption('flow_stress');
  await page.locator('#tensile-strength').fill('70000');await page.locator('#cutoff-source').fill('Mill certificate (test)');
  await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('test_data');
  await page.locator('#property-material-test_input').selectOption('j');
  await page.locator('#property-test_j').fill('1000');await page.locator('#property-modulus').fill('29000000');
  await page.locator('#property-material-reference_source').fill('J test report (test)');
  await page.locator('#property-material-applicability_note').fill('Base metal at temperature (test)');
  const us=await runCurrent(page);
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');await busy(page);
  const req=page.waitForRequest(r=>/\/api\/calculate$/.test(r.url())&&r.method()==='POST');
  const si=await runCurrent(page);
  const sent=JSON.parse((await req).postData());
  expect(sent.material.test_j).toBeCloseTo(175.12683524647636,6);expect(sent.material.modulus).toBeCloseTo(29e6*0.006894757293168361,4);
  expect(sent.fad.tensile_strength).toBeCloseTo(70000*0.006894757293168361,6);
  expect(si.fad.lr_max_assessment).toBeCloseTo(us.fad.lr_max_assessment,9);
  expect(si.lr).toBeCloseTo(us.lr,9);
  si.fad.points.forEach((p,i)=>expect(p.kr).toBeCloseTo(us.fad.points[i].kr,8));
  await tab(page,'Material & stress');
  await expect(page.locator('#property-test_j')).toHaveValue(/^175\.12/);
});

// 0.99.37 (UI-002): a worked sample keeps the units its values are stored in; its fill-in never copies them into another unit system.
test('a worked sample starts in its own units',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#nav-learn').click();await page.locator('[data-sample="sample-01"]').click();
  await expect(page.locator('#start-units')).toBeDisabled();
  await expect(page.locator('#start-units')).toHaveAttribute('title',/keeps the units/);
});

// 0.99.37 (UI-021): a library E (assessment temperature) goes only to methods that take E at the assessment temperature, and every claimed
// value is compared. Distinct values: library 25e6, upper-shelf method 28e6 before applying; a test-data E (test temperature) is never touched.
test('applying a library material sets E where the active method uses it and leaves a test-temperature E alone',async({page})=>{
  const made=await page.request.post('/api/library/materials',{data:{name:'Test plate',specification:'SA-516-70',product_form:'plate',material_group:'medium_carbon_steel',
    material_class:'c_mn',unit_system:'US',yield_rt:38000,tensile_rt:70000,modulus:25e6,modulus_note:'test value',provenance:{source:'Unit test'}}});
  expect(made.status()).toBe(201);const id=(await made.json()).id;
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('upper_shelf_charpy');
  await page.locator('#property-cv_upper_shelf').fill('40');await page.locator('#property-modulus').fill('28000000');
  await page.locator('#library-material').selectOption(id);await page.locator('#library-apply').click();await busy(page);
  await expect(page.locator('#property-modulus')).toHaveValue('25000000');
  await expect(page.locator('#material-applied')).toContainText('E in the toughness method matches');
  // a test-data E stays the test record's own
  await page.locator('#material-mode').selectOption('test_data');
  await page.locator('#property-material-test_input').selectOption('j');
  await page.locator('#property-test_j').fill('1000');await page.locator('#property-modulus').fill('30000000');
  await page.locator('#library-material').selectOption(id);await page.locator('#library-apply').click();await busy(page);
  await expect(page.locator('#property-modulus')).toHaveValue('30000000');
  await expect(page.locator('#material-applied')).toContainText('E recorded only');
});

// 0.99.37 (UI-003/UI-004, EDR-H77): on a flat plate the load-case pressure is disabled (the route takes no pressure) and the Annex 2C
// cylinder component check is unavailable, with the reason.
test('a flat plate disables the load-case pressure and the cylinder component check',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await page.locator('#plt-opt-membrane_stress').fill('12000');await page.locator('#plt-opt-bending_stress').fill('2000');
  await page.locator('#plt-opt-half_width').fill('8');await page.locator('#plt-opt-stress_source').fill('Plate stress (test)');
  await tab(page,'Assessment');
  await page.locator('#load-case-add').click();
  await expect(page.locator('[data-case-field="pressure"][data-case-index="0"]')).toBeDisabled();
  await expect(page.locator('[data-case-field="pressure"][data-case-index="0"]')).toHaveAttribute('title',/does not use/);
  await expect(page.locator('#load-case-destinations')).toContainText('Pressure → not used by this route');
  await tab(page,'Material & stress');
  await expect(page.locator('#component-enabled')).toBeDisabled();
  await expect(page.locator('#component-unavailable')).toContainText('cylindrical shell');
});
