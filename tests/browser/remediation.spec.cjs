const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// 0.99.21 (EDR-H60): remediation methods with reasons and the monitoring plan are recorded with the basis and saved with the run.
test('remediation and monitoring are recorded on the Basis tab and saved with the run',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Remediation project');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Remediation draft');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Basis & revisions');
  await page.locator('[data-rem="weld_overlay"]').check();
  await page.locator('[data-rem-reason="weld_overlay"]').fill('Compressive residual stress at the crack');
  await page.locator('#mon-nde_method').fill('TOFD each shutdown');
  const run=await runCurrent(page);
  expect(run.context.basis.remediation_plan.methods).toEqual([{method:'weld_overlay',reason:'Compressive residual stress at the crack'}]);
  expect(run.context.basis.monitoring_plan.nde_method).toBe('TOFD each shutdown');
});
