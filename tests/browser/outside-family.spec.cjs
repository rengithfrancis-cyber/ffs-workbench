const {test,expect,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.5 (EDR-C132/H44): an outside-surface longitudinal cylinder crack starts from the solution guide like any other route — the
// outside family, not a report reproduction — takes the full Eq. 9B.188 with Table 9B.13, runs, saves and can become a template.
test('an outside-surface longitudinal cylinder crack starts as a normal assessment and template',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Outside seam cracks');
  await page.locator('#start-title-input').fill('OD-1 longitudinal crack');
  await page.locator('#ns-component').selectOption('cylinder');await page.locator('#ns-surface').selectOption('outside');
  const route=page.locator('input[name="start-route"][value="cyl_long_surface"]');
  await expect(route).toBeEnabled();await expect(route).toBeChecked();
  await expect(page.locator('.start-candidate',{hasText:'RECOMMENDED'})).toContainText('KCSCLE1');
  await page.locator('#start-submit').click();await busy(page);

  // The family is the outside one: only the full Eq. 9B.188 pressure method, Pb = −p/2, Table 9B.13 rows; the general form, not a reproduction.
  await page.getByRole('tab',{name:'Method & coefficients',exact:true}).click();await busy(page);
  await expect(page.locator('#coefficient-mode')).toHaveValue('table_9b');
  await expect(page.locator('#pressure-sif option')).toHaveCount(1);
  await expect(page.locator('#pressure-sif')).toHaveValue('equation_9b_187');
  await expect(page.locator('#pressure-sif-note')).toContainText('Eq. 9B.188');
  await expect(page.locator('#pressure-reference')).toContainText('−p/2 (9C.50)');
  await expect(page.locator('#crack-type')).toHaveCount(1);
  await page.getByRole('tab',{name:'Assessment',exact:true}).click();await busy(page);
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','275'],['yield_strength','38000'],['residual_stress','0'],['toughness','80']]);   // 0.99.72: the material inputs are on Material & stress; the fixture goes there and back
  await page.locator('#journey [data-step="run"], #journey [data-journey-run]').first().click();await busy(page);
  const run=page.waitForResponse(r=>/\/api\/drafts\/[^/]+\/runs$/.test(r.url()));
  if(await page.locator('#journey [data-journey-run]').count())await page.locator('#journey [data-journey-run]').click();else await page.locator('#run').click();
  const record=await (await run).json();await busy(page);
  expect(record.request.example_id).toBe('new-pressure-outside');
  expect(record.request.pressure_sif).toBe('equation_9b_187');
  expect(record.result.primary_loading.equation).toBe('9B.188');
  expect(record.result.primary_loading.surface).toBe('outside');
  expect(record.result.coefficient_provenance.lookup.table).toBe('9B.13');
  expect(record.result.applicability.checks.find(c=>c.id==='outside_surface_family').status).toBe('satisfied');
  expect(record.result.applicability.checks.find(c=>c.id==='outside_coordinate_source')).toBeUndefined();
  await expect(page.locator('#next-steps')).toContainText('Add to this assessment');

  // The run becomes a template through the API the Templates card uses; it keeps the outside family.
  const made=await page.request.post('/api/templates',{data:{name:'OD seam crack',declaration:{component:'cylinder',crack:'surface',orientation:'longitudinal',extent:'finite',surface:'outside',loading:'pressure',joint:'none'},calculation:record.request,keep_steps:['geometry']}});
  expect(made.status()).toBe(201);
  const template=await made.json();
  expect(template.calculation.example_id).toBe('new-pressure-outside');expect(template.route).toBe('cyl_long_surface');
});
