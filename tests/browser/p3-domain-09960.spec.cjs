const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.60 (EDR-H97, plan P3): the longitudinal cylinder route takes the printed a/c domain in the assessment: a deep, short crack
// (1 < a/c ≤ 2) and a very long crack (a/c < 0.03125, the note (e) blend) run, save and report; beyond 2.0 the limits note refuses.
test('a deep short crack and a very long crack run in the assessment; beyond a/c = 2 the limits note refuses',async({page})=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await page.locator('#interaction-mode').selectOption('table_9_3');await tab(page,'Assessment');await busy(page);
  await page.locator('#depth').fill('0.3');await page.locator('#half_length').fill('0.2');
  const note=page.locator('#cyl-limits');
  await expect(note).toContainText('a/c = 1.5 ✓');await expect(note).toContainText('0 < a/c ≤ 2.0');await expect(note).toContainText('Q by Eq. 9B.16');
  await expect(note).toHaveAttribute('role','status');
  const deep=await runCurrent(page);
  expect(deep.trace.find(r=>r.symbol==='Q').reference).toBe('Eq. 9B.16 (a > c)');
  await expect(page.locator('#error')).toBeHidden();
  await page.locator('#depth').fill('0.2');await page.locator('#half_length').fill('10');
  await expect(note).toContainText('a/c = 0.02 ✓');await expect(note).toContainText('long-crack blend');
  const long=await runCurrent(page);
  expect(long.coefficient_provenance.long_crack.a_over_c).toBeCloseTo(0.02,12);
  await expect(page.locator('#error')).toBeHidden();
  await page.locator('#depth').fill('0.5');await page.locator('#half_length').fill('0.2');
  await expect(note).toContainText('Outside the limits: a/c');await expect(note).toHaveAttribute('role','alert');
});
