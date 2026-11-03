const {test,expect,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.36 (EDR-H75): a new longitudinal cylinder assessment evaluates the whole crack front. At a/t = 0.6, a/c = 0.4 and 458 psi both
// endpoints are inside the FAD but the front near φ = 86° is not: the result names the interior point and the criterion is not met.
test('the whole crack front decides the FAD of a new longitudinal cylinder assessment',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Crack front');
  await page.locator('#start-title-input').fill('Deep seam crack');
  await page.locator('#ns-component').selectOption('cylinder');
  await expect(page.locator('input[name="start-route"][value="cyl_long_surface"]')).toBeChecked();
  await page.locator('#start-submit').click();await busy(page);
  await page.getByRole('tab',{name:'Method & coefficients',exact:true}).click();await busy(page);
  await page.locator('#pressure-sif').selectOption('equation_9b_187');   // the full Eq. 9B.187
  await page.getByRole('tab',{name:'Assessment',exact:true}).click();await busy(page);
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.6'],['half_length','1.5'],['pressure','458'],['yield_strength','38000'],['residual_stress','0'],['toughness','53.5231']]);   // 0.99.72: the material inputs are on Material & stress; the fixture goes there and back
  const run=page.waitForResponse(r=>/\/api\/drafts\/[^/]+\/runs$/.test(r.url()));
  if(await page.locator('#journey [data-journey-run]').count())await page.locator('#journey [data-journey-run]').click();else await page.locator('#run').click();
  const record=await (await run).json();await busy(page);
  expect(record.result.crack_front.complete).toBe(true);
  expect(record.result.crack_front.governing.location).toBe('interior');
  expect(record.result.fad.points.every(p=>p.within_envelope)).toBe(true);
  expect(record.result.fad.status).toBe('outside_envelope');
  expect(record.result.level_outcome.criterion).toBe('not_met');
  await expect(page.locator('#crack-front-note')).toContainText('on the crack front');
  await expect(page.locator('#crack-front-note')).toContainText('higher than at either endpoint');
});
