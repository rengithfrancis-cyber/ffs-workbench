const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// 0.99.20 (EDR-H59): leak-before-break for a semi-elliptical circumferential surface flaw with the 9.5.2.2 declarations and the leak rate.
test('leak-before-break runs for a circumferential surface flaw with declared limitations and a leak rate',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#crack-orientation').selectOption('circumferential');
  await page.locator('#lbb-enabled').check();
  await page.locator('#lbb-lim-detectable').selectOption('met');
  await page.locator('#lbb-opt-leak_rate').fill('2');await page.locator('#lbb-opt-detectable_leak_rate').fill('0.5');
  await page.locator('#lbb-opt-leak_rate_unit').fill('L/min');await page.locator('#lbb-opt-leak_rate_basis').fill('Annex 9A ref [32] (test)');
  const result=await runCurrent(page);
  expect(result.lbb.lbb_flaw.equation).toBe('9.21');
  expect(result.lbb.steps.step_4_leak_rate.status).toBe('detectable');
  expect(result.lbb.limitations.find(l=>l.id==='detectable').status).toBe('declared_met');
});
