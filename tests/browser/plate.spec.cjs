const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/plate-crack'));
  await page.locator('#pl-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('plate crack tool covers KPTC, KPSCL1, KPSCE1 and KPSCE2 with the matching code figure, units and refusals',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Plate crack');
  for(const [k,v] of [['thickness','1'],['depth','0.3'],['half_length','1.2'],['membrane_stress','20000'],['yield_strength','40000'],['toughness','80']])await page.locator(`#pl-${k}`).fill(v);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KPSCE1 / RPSCE1');expect(r.body.points.map(p=>p.position)).toEqual(['deepest','surface']);
  expect(r.body.reference_stress.restraint).toBe('pin_jointed');
  await expect(page.locator('#pl-figure')).toHaveAttribute('data-figure','9B.2(a)');
  await expect(page.locator('#pl-result svg.fad-figure')).toHaveCount(1);
  const kr=r.body.points[0].fad.kr;

  await page.locator('#pl-restraint').selectOption('bending_restraint');
  r=await calc(page);expect(r.body.reference_stress.restraint).toBe('bending_restraint');
  // 0.98.5: the printed limits are listed with every result; the shell modification (9B.3.4.2(d)) applies Ms and fw = 1.
  await expect(page.locator('#pl-limits')).toContainText('9B.3.4.2(b)(3)');
  await expect(page.locator('[data-pl-limit="9C.3.4.2(c)-(e)"]')).toContainText('satisfied');
  await page.locator('#pl-shell').selectOption('sphere');await page.locator('#pl-inside_radius').fill('40');
  r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);expect(r.body.shell).toBe('sphere');expect(r.body.points[0].g.Ms).toBeGreaterThan(1);
  await page.locator('#pl-shell').selectOption('none');
  // The Eq. 9B.41/9B.42 finite-width factor for the membrane term of a finite plate.
  await page.locator('#pl-half_width').fill('4');await page.locator('#pl-width_correction').selectOption('eq_9b_41');
  r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);expect(r.body.points[0].g.fwm).toBeGreaterThan(1);expect(r.body.width_correction).toBe('eq_9b_41');
  await page.locator('#pl-width_correction').selectOption('eq_9b_19');await page.locator('#pl-half_width').fill('');

  await page.locator('#pl-loading').selectOption('polynomial');
  await page.locator('#pl-stress-0').fill('20000');
  r=await calc(page);expect(r.body.solution).toBe('KPSCE2 / RPSCE2');
  // Table 9B.3 route for the polynomial solution (9B.3.5.2(c)).
  await page.locator('#pl-coefficients').selectOption('table_9b_3');
  const r3=await calc(page);expect(r3.status,JSON.stringify(r3.body)).toBe(200);expect(r3.body.coefficient_source).toBe('table_9b_3');
  expect(r3.body.points[0].kp/r.body.points[0].kp).toBeCloseTo(1,0);
  await page.locator('#pl-coefficients').selectOption('note_h_table_9b_12');

  await page.locator('#pl-shape').selectOption('infinite');
  await expect(page.locator('#pl-half_width')).toHaveCount(0);
  r=await calc(page);expect(r.body.solution).toBe('KPSCL1 / RPSCL1');
  await expect(page.locator('#pl-figure')).toHaveAttribute('data-figure','9B.2(b)');

  await page.locator('#pl-shape').selectOption('through_wall');
  await page.locator('#pl-membrane_stress').fill('20000');await page.locator('#pl-half_width').fill('5');
  r=await calc(page);expect(r.body.solution).toBe('KPTC / RPTC');expect(r.body.points.map(p=>p.position)).toEqual(['tip']);
  await expect(page.locator('#pl-figure')).toHaveAttribute('data-figure','9B.1');
  await page.locator('#pl-half_width').fill('1');
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('c/W');

  // SI switch on the first case gives the same Kr.
  await page.locator('#pl-shape').selectOption('semi_elliptical');await page.locator('#pl-loading').selectOption('membrane_bending');
  await page.locator('#pl-restraint').selectOption('pin_jointed');await page.locator('#pl-half_width').fill('');
  await page.locator('#pl-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[0].fad.kr).toBeCloseTo(kr,8);
  await testInfo.attach('plate',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
