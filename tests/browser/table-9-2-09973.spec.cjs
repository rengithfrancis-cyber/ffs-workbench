const {test,expect,openExample,tab,runCurrent}=require('./fixtures.cjs');

// 0.99.73 (owner decision of 2 November 2026, EDR-H98): the indexed curve offers Part 9 Table 9.2, the Level 1 reference temperature,
// as a third Tref basis beside a supplied Tref and Eq. 9F.29. It takes the exemption curve, the steel group and σmsys (derived from the
// Assessment yield unless entered), fixes the Charpy energy as the table does, interpolates between the printed rows, refuses outside them,
// and the run records the basis with the bounding rows and weight.

test('Table 9.2 as the Tref basis: no Charpy field, the interpolated Tref in the preview, the basis and rows on the run',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('#material-hydrogen').selectOption('no');
  const basis=page.locator('[data-material-select="tref_method"]');
  await expect(basis.locator('option')).toHaveText([/Supplied Tref/,/Part 9 Table 9\.2/,/Eq\. 9F\.29/]);         // 0.99.72: two options
  await basis.selectOption('table_9_2');
  await expect(page.locator('#derived-specified_yield')).toContainText('38,000');                               // Example 9.5: σmsys from the Assessment yield
  await expect(page.locator('#property-charpy_energy')).toHaveCount(0);                                         // the table fixes Cv
  await expect(page.locator('#table-9-2-note')).toContainText('20 J / 15 ft·lb');
  for(const [sel,text] of [['#property-material-reference_source','Table 9.2, curve A (test)'],['#property-material-applicability_note','Carbon steel plate (test)']]){await page.locator(sel).fill(text);await page.locator(sel).dispatchEvent('input');}
  await expect(page.locator('#material-preview')).toContainText('Tref = 89.1');                                 // carbon, curve A, 38 ksi: the printed row
  const run=await runCurrent(page);
  expect(run.material.tref_basis).toBe('table_9_2');
  expect(run.material.reference_temperature).toBeCloseTo(89.1,9);
  expect(run.material.tref_derivation.rows).toEqual([[36,89.4],[38,89.1]]);expect(run.material.tref_derivation.weight).toBe(1);   // a printed row: the interval ending there
  expect(run.material.tref_derivation.table).toBe('9.2');
  await basis.selectOption('charpy_exemption');
  await expect(page.locator('#property-charpy_energy')).toBeVisible();                                          // Eq. 9F.29 keeps its Charpy field
  await expect(page.locator('#material-preview')).not.toContainText('Tref = 89.1');
});

test('Table 9.2 refuses a σmsys outside the printed rows, and interpolates between them',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('#material-hydrogen').selectOption('no');
  await page.locator('[data-material-select="tref_method"]').selectOption('table_9_2');
  for(const [sel,text] of [['#property-material-reference_source','Table 9.2 (test)'],['#property-material-applicability_note','Plate (test)']]){await page.locator(sel).fill(text);await page.locator(sel).dispatchEvent('input');}
  await page.locator('[data-reveal-field="specified_yield"]').click();
  await page.locator('#property-specified_yield').fill('60000');await page.locator('#property-specified_yield').dispatchEvent('input');
  await expect(page.locator('#material-preview')).toContainText('outside Table 9.2');
  await expect(page.locator('#material-preview')).toContainText('30–50 ksi');
  await page.locator('#property-specified_yield').fill('37000');await page.locator('#property-specified_yield').dispatchEvent('input');
  await expect(page.locator('#material-preview')).toContainText('Tref = 89.25');                                // halfway between the 36 and 38 ksi rows
});
