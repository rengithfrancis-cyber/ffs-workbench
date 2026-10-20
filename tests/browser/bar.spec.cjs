const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/bar-crack'));
  await page.locator('#br-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('bar and bolt crack tool covers KBSCS, KBSCC, KBSCL and KBSC with figures, force/moment input, units and limits',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Bar / bolt crack');
  for(const [k,v] of [['radius','1'],['depth','0.4'],['membrane_stress','20000'],['bending_stress','5000'],['yield_strength','40000'],['toughness','80']])await page.locator(`#br-${k}`).fill(v);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KBSCS / RBSCS');
  await expect(page.locator('#br-figure')).toHaveAttribute('data-figure','9B.31');
  await expect(page.locator('#br-result svg.fad-figure')).toHaveCount(1);
  await expect(page.locator('[data-br-limit="9B.11.2.2(b)"]')).toContainText('satisfied');   // 0.98.11: the printed notes are listed
  const kr=r.body.points[0].fad.kr;

  await page.locator('#br-shape').selectOption('semi_circular');r=await calc(page);expect(r.body.solution).toBe('KBSCC / RBSCC');
  await page.locator('#br-shape').selectOption('360');r=await calc(page);expect(r.body.solution).toBe('KBSCL / RBSCL');
  await expect(page.locator('#br-figure')).toHaveAttribute('data-figure','9B.30');
  await page.locator('#br-shape').selectOption('bolt');
  await expect(page.locator('label[for="br-radius"]')).toContainText('Thread-root');
  await page.locator('#br-loading').selectOption('force_moment');
  await page.locator('#br-axial_force').fill('50000');await page.locator('#br-bending_moment').fill('8000');
  r=await calc(page);expect(r.body.solution).toBe('KBSC / RBSC');expect(r.body.membrane_stress).toBeCloseTo(50000/Math.PI,6);
  await expect(page.locator('#br-figure')).toHaveAttribute('data-figure','9B.32');
  await page.locator('#br-depth').fill('1.2');r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('0.5');

  // Back to the straight-front case; the SI switch gives the same Kr.
  await page.locator('#br-depth').fill('0.4');await page.locator('#br-shape').selectOption('straight');await page.locator('#br-loading').selectOption('stress');
  await page.locator('#br-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[0].fad.kr).toBeCloseTo(kr,8);
  await testInfo.attach('bar',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
