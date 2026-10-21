const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('circumferential surface cracks run in the main assessment, save, reopen and report with worked equations',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#crack-orientation').selectOption('circumferential');
  await expect(page.locator('#circ-options')).toBeVisible();await expect(page.locator('#circ-method-note')).toContainText('Table 9B.14');
  await expect(page.locator('#crack-type')).toHaveCount(0);await expect(page.locator('#crack-length')).toHaveCount(0);
  await expect(page.locator('#lbb-options')).toBeVisible();   // 0.99.20 (EDR-H59): LBB for a semi-elliptical circumferential flaw
  await expect(page.locator('#coefficient-mode')).toBeDisabled();
  await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
  await expect(page.locator('label[for="base-constraint"]')).toContainText('Deepest-point');
  await expect(page.locator('label[for="edge-constraint"]')).toContainText('Surface-tip');
  await page.locator('#cc-opt-axial_force').fill('100000');
  const pressure=await runCurrent(page);
  expect(pressure.method).toBe('KCSCCE1');expect(pressure.crack_orientation).toBe('circumferential');
  expect(pressure.points.map(p=>p.position)).toEqual(['base','edge']);expect(pressure.coefficient_provenance.table).toBe('9B.14');
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure')).toHaveAttribute('data-state','ready');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.16');
  await expect(page.locator('#circ-loading-note')).toBeVisible();
  await expect(page.locator('#depth')).not.toHaveAttribute('readonly',/.*/);

  // Polynomial form with a net-section moment: KCSCCE2 / RCSCCE2.
  await tab(page,'Method & coefficients');
  await page.locator('#cc-opt-loading').selectOption('polynomial');
  await page.locator('#cc-opt-s0').fill('8000');await page.locator('#cc-opt-moment_x').fill('2000000');
  await page.locator('#cc-opt-stress_source').fill('Axial membrane stress from the piping analysis (test)');
  const poly=await runCurrent(page);
  expect(poly.method).toBe('KCSCCE2');expect(poly.circumferential_solution.reference_method).toBe('RCSCCE2');
  const saved=await saveSnapshot(page,'Circumferential Example 9.5');
  expect(saved.request.circumferential.moment_x).toBe(2000000);
  await tab(page,'Assessment');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Reference Stress Solution, 9C.5.14');
  await expect(report.locator('body')).toContainText('Figure 9B.16');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await expect(report.locator('body')).not.toContainText('Acceptable');
  await testInfo.attach('circumferential-engineering-report',{body:await report.screenshot({fullPage:true}),contentType:'image/png'});
  await report.close();

  // 360°: deepest point only, Figure 9B.14.
  await tab(page,'Method & coefficients');
  await page.locator('#cc-opt-shape').selectOption('360');
  await expect(page.locator('#edge-constraint')).toHaveCount(0);
  await expect(page.locator('#cc-opt-moment_x')).toHaveCount(0);
  const ring=await runCurrent(page);
  expect(ring.method).toBe('KCSCCL2');expect(ring.points.map(p=>p.position)).toEqual(['base']);
  await tab(page,'Assessment');
  await expect(page.locator('#flaw-figure-card [data-figure-part="figure"]')).toContainText('9B.14');
  await expect(page.locator('label[for="half_length"]')).toContainText('unused');

  // SI switch converts the circumferential loads with the assessment.
  await tab(page,'Method & coefficients');
  await page.locator('#cc-opt-shape').selectOption('semi_elliptical');
  await tab(page,'Assessment');
  await page.locator('#units').selectOption('SI');
  await tab(page,'Method & coefficients');
  await expect(page.locator('#cc-opt-moment_x')).toHaveValue(/^225969658/);
  const si=await runCurrent(page);
  for(const [a,b] of si.fad.points.map((p,i)=>[p.kr,poly.fad.points[i].kr]))expect(a).toBeCloseTo(b,6);
  await testInfo.attach('circumferential-method',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});

  // The saved run reopens with its circumferential options.
  await page.reload();await expect(page.locator('#home')).toBeVisible();
  await page.locator(`[data-snapshot="${saved.id}"]`).click();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#crack-orientation')).toHaveValue('circumferential');
  await expect(page.locator('#cc-opt-loading')).toHaveValue('polynomial');
  await page.locator('#crack-orientation').selectOption('longitudinal');
  await expect(page.locator('#crack-type')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
