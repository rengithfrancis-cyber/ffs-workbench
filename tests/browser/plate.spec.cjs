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

  await page.locator('#pl-loading').selectOption('polynomial');
  await page.locator('#pl-stress-0').fill('20000');
  r=await calc(page);expect(r.body.solution).toBe('KPSCE2 / RPSCE2');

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
