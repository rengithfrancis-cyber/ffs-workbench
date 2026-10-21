const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// 0.99.16 (EDR-H55): the Table 9.1 datasheet on the Basis tab is saved with the draft, checked by level and carried by the run.
test('the Table 9.1 datasheet is recorded with the basis, checked and saved with the run',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Datasheet project');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Datasheet draft');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Basis & revisions');
  await page.locator('#datasheet-card summary').click();
  await page.locator('#ds-equipment_type').selectOption('pressure_vessel');
  await page.locator('#ds-design_code').fill('ASME VIII-1');
  await page.locator('#ds-joint_efficiency').selectOption('other');
  const checked=page.waitForResponse(r=>r.url().endsWith('/api/datasheet'));
  await page.locator('#datasheet-check').click();
  const chk=await (await checked).json();
  expect(chk.recorded).toBe(true);expect(chk.complete).toBe(false);
  await expect(page.locator('#datasheet-result')).toContainText('missing for Level 2');
  await expect(page.locator('#datasheet-result')).toContainText('weld joint efficiency of 1.0');
  const run=await runCurrent(page);
  expect(run.context.basis.datasheet).toEqual({equipment_type:'pressure_vessel',design_code:'ASME VIII-1',joint_efficiency:'other'});
});
