const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/sphere-crack'));
  await page.locator('#sp-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('sphere crack tool covers KSTC, KSSCCL and KSSCCE with the matching code figure, units and refusals',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Sphere crack');
  for(const [k,v] of [['inside_radius','100'],['thickness','2'],['depth','0.5'],['half_length','2'],['pressure','300'],['yield_strength','40000'],['toughness','100']])await page.locator(`#sp-${k}`).fill(v);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KSSCCE1 / RSSCCE1');expect(r.body.points.map(p=>p.position)).toEqual(['deepest','surface']);
  await expect(page.locator('#sp-figure')).toHaveAttribute('data-figure','9B.23');
  await expect(page.locator('#sp-summary')).toContainText('RSSCCE1');
  await expect(page.locator('#sp-result svg.fad-figure')).toHaveCount(1);
  await expect(page.locator('[data-sp-limit="9B.6.5.2(d)(1)"]')).toContainText('satisfied');   // 0.98.10: the printed limits are listed
  const semi=r.body.points[0].fad.kr;

  await page.locator('#sp-shape').selectOption('360');
  r=await calc(page);expect(r.body.solution).toBe('KSSCCL1 / RSSCCL1');
  await expect(page.locator('#sp-figure')).toHaveAttribute('data-figure','9B.22');
  await expect(page.locator('#sp-half_length')).toHaveCount(0);

  await page.locator('#sp-shape').selectOption('through_wall');
  await page.locator('#sp-half_length').fill('3');
  r=await calc(page);expect(r.body.solution).toBe('KSTC / RSTC');expect(r.body.points.map(p=>p.position)).toEqual(['inside_surface','outside_surface']);
  await expect(page.locator('#sp-figure')).toHaveAttribute('data-figure','9B.21');
  await page.locator('#sp-half_length').fill('60');
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('project limit');

  // SI switch: the same semi-elliptical case gives the same Kr.
  await page.locator('#sp-shape').selectOption('semi_elliptical');await page.locator('#sp-half_length').fill('2');
  await page.locator('#sp-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[0].fad.kr).toBeCloseTo(semi,8);
  await testInfo.attach('sphere',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
