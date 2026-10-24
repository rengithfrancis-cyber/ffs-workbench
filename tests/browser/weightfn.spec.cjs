const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/weight-function'));
  await page.locator('#wf-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

async function setRow(page,i,x,s){
  await page.locator(`[data-wf-row="${i}"][data-wf-col="0"]`).fill(String(x));
  await page.locator(`[data-wf-row="${i}"][data-wf-col="1"]`).fill(String(s));
}

test('weight-function tool: the …3 solutions with stress points, identities, families, units, limits and stale results',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Arbitrary stress · 9B.14');
  for(const [k,v] of [['thickness','1'],['depth','0.25'],['half_length','0.8'],['yield_strength','40000'],['toughness','80']])await page.locator(`#wf-${k}`).fill(v);
  // A uniform 10 ksi entry: K must equal σ0·G0·√(πa/Q) at both points (the 9B.14.2 identity).
  await setRow(page,0,0,10000);await setRow(page,1,0.25,10000);await setRow(page,2,0.5,10000);await setRow(page,3,0.75,10000);await setRow(page,4,1,10000);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KPSCE3 / RPSCE3');expect(r.body.points.map(p=>p.position)).toEqual(['deepest','surface']);
  for(const p of r.body.points)expect(p.kp/(10000*p.g0*Math.sqrt(Math.PI*0.25/r.body.q))).toBeCloseTo(1,10);
  await expect(page.locator('#wf-figure')).toHaveAttribute('data-figure','9B.2(a)');
  await expect(page.locator('#wf-result svg.fad-figure')).toHaveCount(1);
  const kr=r.body.points[0].fad.kr;

  // 0.98.5: the 9B.3.6 closed-form weight function (Eqs. 9B.49–9B.70) as an alternative to the table route.
  await page.locator('#wf-plate_coefficients').selectOption('closed_form');
  const closed=await calc(page);expect(closed.status,JSON.stringify(closed.body)).toBe(200);
  expect(closed.body.notes.some(n=>n.includes('9B.3.6 weight function'))).toBe(true);
  expect(closed.body.points[0].kp/r.body.points[0].kp).toBeCloseTo(1,0);
  await page.locator('#wf-plate_coefficients').selectOption('table_9b_12');
  // 0.98.12 / 0.99.35: K at φ = 45° by the adopted 9B.14.4 kernel (EDR-H74); this tool's FAD keeps the endpoints, the printed forms are shown beside it.
  await page.locator('#wf-crack_front_angle').fill('45');
  const cf=await calc(page);expect(cf.status,JSON.stringify(cf.body)).toBe(200);
  expect(cf.body.crack_front.status).toBe('evaluated');expect(cf.body.crack_front.kernel_form).toBe('adopted');expect(cf.body.points.length).toBe(2);
  expect(cf.body.crack_front.identity.uniform_ratio).toBeCloseTo(1,9);expect(cf.body.crack_front.identity.linear_ratio).toBeCloseTo(1,9);
  await expect(page.locator('#wf-crack-front')).toContainText('adopted kernel, EDR-H74');await expect(page.locator('#wf-crack-front')).toContainText('2021 printed forms');
  await page.locator('#wf-crack_front_angle').fill('');
  // Editing a stress point withdraws the result.
  await page.locator('[data-wf-row="2"][data-wf-col="1"]').fill('9000');
  await expect(page.locator('#wf-result .chip')).toHaveText('INPUTS CHANGED');
  await expect(page.locator('#wf-figure-card')).toHaveCount(0);

  // A sphere 360° family with the same points.
  await page.locator('#wf-family').selectOption('sphere_360');
  await page.locator('#wf-inside_radius').fill('60');
  r=await calc(page);expect(r.body.solution).toBe('KSSCCL3 / RSSCCL3');expect(r.body.points.map(p=>p.position)).toEqual(['deepest']);
  await expect(page.locator('#wf-figure')).toHaveAttribute('data-figure','9B.22');

  // Points that do not span the wall are refused.
  await page.locator('[data-wf-row="0"][data-wf-col="0"]').fill('0.1');
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('span the full wall');
  await page.locator('[data-wf-row="0"][data-wf-col="0"]').fill('0');

  // Back to the plate; the SI switch converts the stress points and keeps Kr.
  await page.locator('#wf-family').selectOption('plate_semi');
  await page.locator('[data-wf-row="2"][data-wf-col="1"]').fill('10000');
  await page.locator('#wf-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[0].fad.kr).toBeCloseTo(kr,8);
  // The sleeve (9B.10) and clad (9B.13) pointer-clause guide.
  await expect(page.locator('#wf-general')).toContainText('9B.10');
  await expect(page.locator('#wf-general')).toContainText('clad');
  await testInfo.attach('weightfn',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
