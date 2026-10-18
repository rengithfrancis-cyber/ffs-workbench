const {test,expect,openExample,tab}=require('./fixtures.cjs');

test('Level 1 screening reproduces PTB-14 Example 9.2 in SI and plots the selected figure',async({page})=>{
  await openExample(page);
  await tab(page,'Level 1 screening · 9.4.2');
  await page.locator('#l1-unit_system').selectOption('SI');
  await page.locator('#l1-component').selectOption('sphere');
  await page.locator('#l1-orientation').selectOption('perpendicular');
  await page.locator('#l1-pwht').selectOption('yes');
  const fill=async(k,v)=>page.locator('#l1-'+k).fill(String(v));
  await fill('thickness',27.5);await fill('inside_radius',1200);await fill('depth',10);await fill('length',30);await fill('temperature',30);
  await fill('smys',260);await fill('lmsd',1500);await fill('allowable_stress',138);await fill('smys_base',260);await fill('smts_base',485);
  const response=page.waitForResponse(r=>r.url().endsWith('/api/level1'));
  await page.locator('#l1-run').click();
  const res=await response;const r=await res.json();expect(res.status(),JSON.stringify(r)).toBe(200);
  expect(r.figure).toBe('9.18M');expect(r.depth_curve).toBe('one_t');expect(r.allowable_length).toBeCloseTo(33.0,0);
  await expect(page.locator('#l1-result .chip')).toHaveText('WITHIN SCREENING CURVE');
  await expect(page.locator('svg.l1-figure polyline')).toHaveCount(6);
  await expect(page.locator('#l1-result')).toContainText('Table 9.2M');
  await fill('length',40);await page.locator('#l1-run').click();
  await expect(page.locator('#l1-result .chip')).toHaveText('EXCEEDS SCREENING CURVE');
  await page.locator('#l1-from-assessment').click();
  await expect(page.locator('#l1-unit_system')).toHaveValue('US');await expect(page.locator('#l1-thickness')).toHaveValue('1');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
