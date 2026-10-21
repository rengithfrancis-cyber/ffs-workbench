const {test,expect,openExample,tab}=require('./fixtures.cjs');

// 0.99.24 (Codex R-35, R-36): Method C, Annex 9I and the monitoring sizing allowance follow the unit system both ways; removing a load case
// keeps the other optional blocks and the Level 3 method.
test('unit changes convert Method C, Annex 9I and the sizing allowance; load-case removal keeps other inputs',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await page.locator('#new-project').click();await page.locator('#project-name').fill('R-35 project');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('R-35 draft');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Basis & revisions');await page.locator('#mon-sizing_allowance').fill('0.01');
  await tab(page,'Assessment');
  await page.locator('#c9i-on').check();await page.locator('#c9i-primary_membrane').fill('27000');
  await tab(page,'Method & coefficients');
  await page.locator('#level3-add').click();await page.locator('#l3-method').selectOption('C');
  await page.locator('#mc-modulus').fill('29000000');await page.locator('#mc-operating_stress').fill('10000');await page.locator('#mc-k_sr').fill('1000');
  await page.locator('#mc-steps_text').fill('1000 1\n2000 4');
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  await tab(page,'Method & coefficients');
  expect(Number(await page.locator('#mc-modulus').inputValue())).toBeCloseTo(199947.961502,3);
  expect(Number(await page.locator('#mc-operating_stress').inputValue())).toBeCloseTo(68.94757293168361,6);
  expect(Number(await page.locator('#mc-k_sr').inputValue())).toBeCloseTo(1.098843,5);
  const [s1,j1]=(await page.locator('#mc-steps_text').inputValue()).split('\n')[0].trim().split(/\s+/).map(Number);
  expect(s1).toBeCloseTo(6.894757293168361,9);expect(j1).toBeCloseTo(0.17512683535,9);
  await tab(page,'Assessment');
  expect(Number(await page.locator('#c9i-primary_membrane').inputValue())).toBeCloseTo(186.158446916,6);
  await tab(page,'Basis & revisions');expect(Number(await page.locator('#mon-sizing_allowance').inputValue())).toBeCloseTo(0.254,9);
  await tab(page,'Assessment');await page.locator('#units').selectOption('US');
  await tab(page,'Method & coefficients');expect(Number(await page.locator('#mc-modulus').inputValue())).toBeCloseTo(29000000,3);
  await tab(page,'Assessment');expect(Number(await page.locator('#c9i-primary_membrane').inputValue())).toBeCloseTo(27000,6);
  // R-36: add a load case, remove it — Annex 9I, Method C and the Level 3 method stay.
  await page.locator('#load-case-add').click();
  await page.locator('[data-case-remove="0"]').click();
  await expect(page.locator('#c9i-on')).toBeChecked();
  await tab(page,'Method & coefficients');
  await expect(page.locator('#l3-method')).toHaveValue('C');
  expect(Number(await page.locator('#mc-modulus').inputValue())).toBeCloseTo(29000000,3);
});
