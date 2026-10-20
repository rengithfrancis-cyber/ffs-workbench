const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/stress-analysis'));
  await page.locator('#sa-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('stress analysis tool (0.98.4): through-wall distribution, surface correction factors and the Figure 9C.1 zone',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Stress analysis · 9B.2/9C.2');
  await expect(page.locator('#sa-basis .method-line')).toContainText('Applicability is not established');
  await expect(page.locator('#sa-result')).toContainText('NOT CALCULATED');
  // Points: a linear profile 100 → 0 over the wall gives σm = 50 and σb = 50 exactly (Eqs. 9B.1/9B.2).
  await page.locator('#sa-thickness').fill('1');
  await page.locator('#sa-points').fill('0, 100\n0.25, 75\n0.5, 50\n0.75, 25\n1, 0');
  await page.locator('#sa-inside_radius').fill('60');await page.locator('#sa-half_length').fill('2');await page.locator('#sa-depth').fill('0.5');
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.profile.membrane).toBeCloseTo(50,9);expect(r.body.profile.bending).toBeCloseTo(50,9);
  expect(r.body.profile.fit.membrane).toBeCloseTo(50,6);
  expect(r.body.shell.through_wall.fit.equation).toBe('9C.8');expect(r.body.shell.surface.recommended).toBe('net_section');
  await expect(page.locator('#sa-profile')).toContainText('σm = 50');
  await expect(page.locator('#sa-shell')).toContainText('9C.18, recommended');
  await expect(page.locator('#sa-guidance')).toContainText('9B.1.4');
  await testInfo.attach('stress-analysis',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  // Editing withdraws the result (shared stale behaviour).
  await page.locator('#sa-half_length').fill('2.5');
  await expect(page.locator('#sa-result .chip')).toHaveText('INPUTS CHANGED');
  // Collapse block: Lr from a reference stress and the zone of the point.
  await page.locator('#sa-use_collapse').check();
  await page.locator('#sa-yield_strength').fill('38000');await page.locator('#sa-sigma_ref').fill('19000');await page.locator('#sa-kr').fill('0.5');
  await page.locator('#sa-solution').fill('RCSCLE1');
  r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.collapse.lr).toBeCloseTo(0.5,12);expect(r.body.collapse.zone.zone).toBe(2);expect(r.body.collapse.collapse_type.type).toBe('depends_on_ms');
  await expect(page.locator('#sa-collapse')).toContainText('Zone 2');
  // Polynomial form and the sphere.
  await page.locator('#sa-profile_kind').selectOption('polynomial');
  await page.locator('#sa-c0').fill('100');await page.locator('#sa-c1').fill('-90');
  await page.locator('#sa-component').selectOption('sphere');await page.locator('#sa-half_length').fill('3');
  r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.profile.membrane).toBeCloseTo(55,12);expect(r.body.profile.bending).toBeCloseTo(45,12);
  expect(r.body.shell.through_wall.fit.equation).toBe('9C.15');
  // Nothing ticked is refused with the clause message.
  await page.locator('#sa-use_profile').uncheck();await page.locator('#sa-use_shell').uncheck();await page.locator('#sa-use_collapse').uncheck();
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('Enter a stress distribution');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
