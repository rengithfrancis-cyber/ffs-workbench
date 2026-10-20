const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/fillet-crack'));
  await page.locator('#fw-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('fillet weld crack tool: KFWSCE1 with Figure 9B.33, Mk floors, units, limits and stale results',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Fillet weld crack');
  for(const [k,v] of [['thickness','1'],['depth','0.03'],['half_length','0.3'],['weld_toe_radius','0.03'],['weld_angle_degrees','45'],['attachment_length','1'],['membrane_stress','15000'],['bending_stress','5000'],['yield_strength','40000'],['toughness','80']])await page.locator(`#fw-${k}`).fill(v);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KFWSCE1 / RFWSCE1');expect(r.body.points.map(p=>p.position)).toEqual(['deepest','surface']);
  expect(r.body.points[1].mkm.mk).toBeGreaterThan(1.5);                       // shallow toe crack: amplified surface point
  await expect(page.locator('#fw-figure')).toHaveAttribute('data-figure','9B.33');
  await expect(page.locator('#fw-result svg.fad-figure')).toHaveCount(1);
  await expect(page.locator('[data-fw-limit="9B.12.1.2(b)(3)"]')).toContainText('satisfied');   // 0.98.11: the printed notes are listed
  const kr=r.body.points[1].fad.kr;

  // Editing an input withdraws the result (shared staleTool behaviour).
  await page.locator('#fw-depth').fill('0.05');
  await expect(page.locator('#fw-result .chip')).toHaveText('INPUTS CHANGED');
  await expect(page.locator('#fw-figure-card')).toHaveCount(0);

  // A weld angle outside 30-60 degrees is refused.
  await page.locator('#fw-weld_angle_degrees').fill('20');
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('α');

  // Back to the first case; the SI switch gives the same Kr.
  await page.locator('#fw-weld_angle_degrees').fill('45');await page.locator('#fw-depth').fill('0.03');
  await page.locator('#fw-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[1].fad.kr).toBeCloseTo(kr,8);
  // The 9B.12.2 general tee-junction guide maps the pointer solutions to the workbench tabs.
  await expect(page.locator('#fw-general')).toContainText('9B.12.2');
  await expect(page.locator('#fw-general')).toContainText('Arbitrary stress tab');
  await testInfo.attach('fillet',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
