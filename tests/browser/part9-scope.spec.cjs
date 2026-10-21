const {test,expect,openExample,tab}=require('./fixtures.cjs');

// 0.99.15 (EDR-H54): the Part 9 scope card (9.1.3–9.1.6, 9.2.1, 9.2.3(c), 9.2.4); a notch in a groove-like flaw is sent to Part 12.
test('the Part 9 scope declarations are checked and a Part 12 notch blocks the run',async({page})=>{
  await openExample(page);await tab(page,'Applicability');
  await expect(page.locator('#part9-scope')).toContainText('Part 9 scope');
  await page.locator('#declare-flaw_type').selectOption('planar_crack');
  await page.locator('#declare-damage_mechanism').selectOption('fatigue');
  const resp=page.waitForResponse(r=>r.url().endsWith('/api/applicability'));
  await page.locator('#check-applicability').click();
  const screened=await (await resp).json();
  const ids=Object.fromEntries(screened.checks.map(c=>[c.id,c.status]));
  expect(ids.part9_scope_flaw_type).toBe('satisfied');expect(ids.part9_scope_damage_mechanism).toBe('satisfied');
  await page.locator('#declare-flaw_type').selectOption('groove_notch');
  await page.locator('#run').click();
  await expect(page.locator('#error')).toContainText('Applicability check not satisfied');
  await expect(page.locator('body')).toContainText('A notch at the base of a groove-like flaw is assessed with Part 12 (9.2.4)');
});
