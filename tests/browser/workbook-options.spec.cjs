const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('workbook options: ASME XI toughness with Tref from the exemption curve and the hydrogen rule, the Charpy and temperature helpers, and a nozzle crack position in the guide',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  // the guide lists the 9B.8.3 solutions for nozzle crack B
  await page.locator('#sg-component').selectOption('nozzle');
  await page.locator('#sg-nozzle_position').selectOption('B');
  await page.locator('#sg-crack').selectOption('embedded');
  await expect(page.locator('[data-candidate="nozzle_b_kcecle"]')).toContainText('KCECLE');
  await tab(page,'Material & stress');
  // design metal temperature helper: Tlocal −5 °F → T = 10 °F
  await page.locator('#toughness-helper-details summary').click();await page.locator('#tdmt-local').fill('-5');   // 0.99.72: the helpers are folded
  await page.locator('#tdmt-apply').click();
  await tab(page,'Assessment');
  await expect(page.locator('#temperature')).toHaveValue('10');
  await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('#material-hydrogen').selectOption('unknown');
  await expect(page.locator('#material-curve')).toHaveValue('KIR');
  await page.locator('#material-tref_method').selectOption('charpy_exemption');
  await page.locator('[data-reveal-field="specified_yield"]').click();await page.locator('#property-specified_yield').fill('36000');   // 0.99.69: derived until revealed
  await page.locator('#property-material-reference_source').fill('Exemption curve A per Part 3 Table 3.2 (test)');
  await page.locator('#property-material-applicability_note').fill('Carbon steel shell (test)');
  // sub-size Charpy helper
  if(!(await page.locator('#toughness-helper-details').getAttribute('open')))await page.locator('#toughness-helper-details summary').click();
  await page.locator('#ss-cv').fill('30');await page.locator('#ss-tt').fill('60');await page.locator('#ss-t').fill('0.125');
  await page.locator('#ss-run').click();
  await expect(page.locator('#ss-result')).toContainText('Tshift 63.8907 °F');await expect(page.locator('#ss-result')).toContainText('EDR-D14');   // errata 23-879 item 16 sign (0.99.33)
  await runCurrent(page);
  const saved=await saveSnapshot(page,'Workbook ASME XI');
  expect(saved.result.material.curve).toBe('KIR');
  expect(saved.result.material.tref_derivation.exemption_curve).toBe('A');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('exemption curve A Charpy transition');
  await report.close();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
