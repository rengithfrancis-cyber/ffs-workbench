const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/ring-crack'));
  await page.locator('#rg-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('ring-stiffened cylinder tool covers one and two cracks with Table 9B.21, Figure 9B.28, units, limits and stale results',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Ring-stiffened crack');
  for(const [k,v] of [['inside_radius','50'],['thickness','1'],['depth','0.4'],['ring_area','4'],['pressure','100'],['stress_id','3000'],['stress_od','1500'],['yield_strength','40000'],['toughness','80']])await page.locator(`#rg-${k}`).fill(v);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KRCSCCL1 / RRCSCCL1');
  await expect(page.locator('#rg-figure')).toHaveAttribute('data-figure','9B.28(a)');
  await expect(page.locator('#rg-result svg.fad-figure')).toHaveCount(1);
  await expect(page.locator('[data-rg-limit="9B.9.1.2(c)(1)"]')).toContainText('satisfied');   // 0.98.11: the printed notes are listed
  const one=r.body.points[0];

  await page.locator('#rg-cracks').selectOption('both');
  r=await calc(page);expect(r.body.solution).toBe('KRCSCCL2 / RRCSCCL2');expect(r.body.points[0].mp).toBeLessThan(one.mp);
  await page.locator('#rg-depth').fill('0.1');
  await expect(page.locator('#rg-result .chip')).toHaveText('INPUTS CHANGED');await expect(page.locator('#rg-figure-card')).toHaveCount(0);
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('0.2');

  // Back to one crack; the SI switch (Ar in mm²) gives the same Kr.
  await page.locator('#rg-depth').fill('0.4');await page.locator('#rg-cracks').selectOption('one');
  await page.locator('#rg-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[0].fad.kr).toBeCloseTo(one.fad.kr,8);
  await page.locator('#rg-unit_system').selectOption('US');

  // External ring under vacuum (9B.9.1.2(f)): same Mp, Figure 9B.28(b), the conservatism note, |Δp| label.
  await page.locator('#rg-configuration').selectOption('external_vacuum');
  await expect(page.locator('label[for="rg-pressure"]')).toContainText('|Δp|');
  await page.locator('#rg-pressure').fill('14.7');
  r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.configuration).toBe('external_vacuum');expect(r.body.points[0].mp).toBeCloseTo(one.mp,10);
  // The reference stress takes the Eq. 9C.83 "otherwise" branch under vacuum: no pRi/t hoop term (EDR-C77).
  expect(r.body.reference_stress.sigma_mc).toBe(0);
  expect(r.body.reference_stress.equations).toContain('9C.83');
  await expect(page.locator('#rg-figure')).toHaveAttribute('data-figure','9B.28(b)');
  await expect(page.locator('#rg-result')).toContainText('conservative');
  await expect(page.locator('#rg-basis')).toContainText('9C.83');
  await testInfo.attach('ring',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
