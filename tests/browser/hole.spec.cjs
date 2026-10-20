const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calc(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/hole-crack'));
  await page.locator('#ph-run').click();
  const res=await response;return {status:res.status(),body:await res.json()};
}

test('plate-with-hole tool: the four 9B.4 solutions with their figures, units, limits and stale results',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Plate with hole');

  // D3: the long method intro sits behind a keyboard-accessible "Method notes & limitations"
  // disclosure; the one-line summary and the applicability caveat stay visible.
  const notes=page.locator('#ph-basis details.method-notes');
  await expect(page.locator('#ph-basis .method-line')).toContainText('Applicability is not established');
  await expect(notes).toHaveJSProperty('open',false);
  await notes.locator('summary').focus();await page.keyboard.press('Enter');
  await expect(notes).toHaveJSProperty('open',true);
  await expect(notes).toContainText('Reference stress: 9C.4');
  await notes.locator('summary').click();await expect(notes).toHaveJSProperty('open',false);

  // Default configuration is the corner crack (KPHSC2).
  for(const [k,v] of [['thickness','1'],['hole_radius','1'],['half_length','0.4'],['depth','0.3'],['membrane_stress','15000'],['bending_stress','3000'],['yield_strength','40000'],['toughness','80']])await page.locator(`#ph-${k}`).fill(v);
  let r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KPHSC2 / RPHSC2');expect(r.body.points.map(p=>p.position)).toEqual(['deepest','surface']);
  await expect(page.locator('#ph-figure')).toHaveAttribute('data-figure','9B.10');
  await expect(page.locator('[data-ph-limit="9B.4.4.2(b)(4)"]')).toContainText('satisfied');   // 0.98.6: the printed limits are listed
  await expect(page.locator('#ph-result svg.fad-figure')).toHaveCount(1);
  const kr=r.body.points[0].fad.kr;

  // Editing an input withdraws the result without stealing focus (shared staleTool behaviour).
  await page.locator('#ph-depth').fill('0.35');
  await expect(page.locator('#ph-result .chip')).toHaveText('INPUTS CHANGED');
  await expect(page.locator('#ph-figure-card')).toHaveCount(0);

  // Rh/t outside 0.5-2 is refused with the clause message.
  await page.locator('#ph-hole_radius').fill('3');
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('Rh/t');
  await page.locator('#ph-hole_radius').fill('1');await page.locator('#ph-depth').fill('0.3');

  // A fully cracked reference section (alpha = 1 by Eq. 9C.46) refuses clearly instead of HTTP 500 (EDR-C81).
  await page.locator('#ph-depth').fill('0.5');await page.locator('#ph-half_length').fill('2');await page.locator('#ph-bending_stress').fill('0');
  r=await calc(page);expect(r.status).toBe(422);await expect(page.locator('#error')).toContainText('no remaining ligament');
  await page.locator('#ph-depth').fill('0.3');await page.locator('#ph-half_length').fill('0.4');await page.locator('#ph-bending_stress').fill('3000');

  // The SI switch converts every field and reproduces Kr.
  await page.locator('#ph-unit_system').selectOption('SI');
  r=await calc(page);expect(r.status).toBe(200);expect(r.body.points[0].fad.kr).toBeCloseTo(kr,8);
  await page.locator('#ph-unit_system').selectOption('US');

  // The through-wall single crack: KPHTC1, Figure 9B.7, one tip point, biaxiality field in place of depth.
  await page.locator('#ph-kind').selectOption('tc1');
  await expect(page.locator('#ph-depth')).toHaveCount(0);
  await page.locator('#ph-half_length').fill('0.5');await page.locator('#ph-biaxiality').fill('0.5');
  r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KPHTC1 / RPHTC1');expect(r.body.points.map(p=>p.position)).toEqual(['tip']);
  await expect(page.locator('#ph-figure')).toHaveAttribute('data-figure','9B.7');
  await expect(page.locator('#ph-summary')).toContainText('9B.97');

  // The bore surface crack: the bending field is hidden (KPHSC1 is membrane-only) and Figure 9B.9 is shown.
  await page.locator('#ph-kind').selectOption('sc1');
  await expect(page.locator('#ph-bending_stress')).toHaveCount(0);
  r=await calc(page);expect(r.status,JSON.stringify(r.body)).toBe(200);
  expect(r.body.solution).toBe('KPHSC1 / RPHSC1');
  await expect(page.locator('#ph-figure')).toHaveAttribute('data-figure','9B.9');

  await testInfo.attach('hole',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
