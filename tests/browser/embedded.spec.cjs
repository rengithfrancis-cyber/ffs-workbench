const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/embedded-crack'));
  await page.locator('#em-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('embedded crack tool covers plates, cylinders and spheres with points A, B and C, units and refusals',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Embedded crack');
  for(const [k,v] of [['thickness','1'],['depth','0.1'],['d1','0.35'],['half_length','0.4'],['membrane_stress','10000'],['bending_stress','2000'],['yield_strength','40000'],['toughness','80']])await page.locator(`#em-${k}`).fill(v);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KPECE1 / RPECE1');expect(r.body.points.map(p=>p.position)).toEqual(['A','B','C']);
  await expect(page.locator('#em-figure')).toHaveAttribute('data-figure','9B.3(a)');
  await expect(page.locator('#em-result svg.fad-figure')).toHaveCount(1);
  const kr=r.body.points[0].fad.kr;
  // 0.98.5: the KPECE1 figure carries the Figure 9B.5 stress definition and 9B.6 sign inset; d1/t > 0.5 switches to Figure 9B.4 (reversed field).
  await expect(page.locator('#em-figure')).toContainText('Figures 9B.5/9B.6: positive σb');
  await page.locator('#em-d1').fill('0.65');
  r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);expect(r.body.reversed_field).toBe(true);
  await expect(page.locator('#em-figure')).toHaveAttribute('data-figure','9B.4');
  expect(r.body.limits.some(l=>l.clause.startsWith('9B.3.8.2(d)(1)'))).toBe(true);
  await page.locator('#em-d1').fill('0.35');
  r=await calc(page);expect(r.body.points[0].fad.kr).toBeCloseTo(kr,10);

  await page.locator('#em-loading').selectOption('polynomial');
  await page.locator('#em-stress-0').fill('8000');await page.locator('#em-stress-1').fill('4000');
  r=await calc(page);expect(r.body.solution).toBe('KPECE2 / RPECE2');

  await page.locator('#em-component').selectOption('cylinder');await page.locator('#em-inside_radius').fill('20');
  await page.locator('#em-orientation').selectOption('circumferential');
  r=await calc(page);expect(r.body.solution).toBe('KCECCE / RCECCE');

  await page.locator('#em-shape').selectOption('infinite');
  r=await calc(page);expect(r.body.solution).toBe('KCECCL / RCECCL');expect(r.body.points.map(p=>p.position)).toEqual(['A','B']);
  await expect(page.locator('#em-figure')).toHaveAttribute('data-figure','9B.18');   // 0.98.9: Figures 9B.17–9B.20 for cylinders
  await page.locator('#em-inside_radius').fill('3');
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('Ri/t');

  // Back to the first plate case; the SI switch gives the same Kr.
  await page.locator('#em-component').selectOption('plate');await page.locator('#em-shape').selectOption('elliptical');await page.locator('#em-loading').selectOption('membrane_bending');
  await page.locator('#em-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[0].fad.kr).toBeCloseTo(kr,8);
  await testInfo.attach('embedded',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
