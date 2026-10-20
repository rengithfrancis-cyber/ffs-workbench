const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/nozzle-crack'));
  await page.locator('#nz-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('nozzle corner crack tool covers KNCC1 and KNCC2 with Figure 9B.27, units, refusals and the 9B.8.3 guide',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Nozzle crack');
  for(const [k,v] of [['thickness','1'],['nozzle_thickness','0.8'],['nozzle_diameter','12'],['depth','0.2'],['nominal_stress','15000'],['scf','2.5'],['residual_stress','5000'],['yield_strength','40000'],['toughness','80']])await page.locator(`#nz-${k}`).fill(v);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KNCC1 / RNCC1');expect(r.body.points.map(p=>p.position)).toEqual(['bisector','surface']);
  await expect(page.locator('#nz-figure')).toHaveAttribute('data-figure','9B.27');
  await expect(page.locator('#nz-result svg.fad-figure')).toHaveCount(1);
  await expect(page.locator('[data-nz-limit="9B.8.1.2(b)"]')).toContainText('satisfied');   // 0.98.11: the printed notes are listed
  await expect(page.locator('#nz-general')).toContainText('KPECE2');
  const kr=r.body.points[1].fad.kr;

  await page.locator('#nz-loading').selectOption('cubic');
  await expect(page.locator('label[for="nz-stress-1"]')).toContainText('psi/in');
  await page.locator('#nz-stress-0').fill('30000');await page.locator('#nz-stress-1').fill('-20000');
  r=await calc(page);expect(r.body.solution).toBe('KNCC2 / RNCC2');expect(r.body.points.map(p=>p.position)).toEqual(['bisector']);
  expect(r.body.reference_stress.pm_basis).toContain('9C.4');
  await page.locator('#nz-depth').fill('0.45');
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('0.5');

  // Back to KNCC1; the SI switch gives the same Kr.
  await page.locator('#nz-depth').fill('0.2');await page.locator('#nz-loading').selectOption('membrane');
  await page.locator('#nz-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[1].fad.kr).toBeCloseTo(kr,8);
  await testInfo.attach('nozzle',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
