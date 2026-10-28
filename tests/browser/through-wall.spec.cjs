const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calculate(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/through-wall'));
  await page.locator('#tw-run').click();
  const result=await response;expect(result.ok(),await result.text()).toBeTruthy();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  return result.json();
}

test('through-wall crack calculator uses a recategorized flaw, Tables 9B.6/9B.7 and Eq. 9C.47',async({page},testInfo)=>{
  await openExample(page);
  // A deep flaw (a/t = 0.9) is recategorized as through-wall with ct = c + (t − a) (Eq. 9.10).
  await page.locator('#characterization-summary').click();                                            // 0.99.49: the derivation sits under a and c, closed until used
  await page.locator('#char-measured_length').fill('4');await page.locator('#char-measured_length').dispatchEvent('change');
  await page.locator('#char-measured_depth').fill('0.9');await page.locator('#char-measured_depth').dispatchEvent('change');
  await page.locator('#char-source').fill('UT record 7');await page.locator('#char-source').dispatchEvent('change');
  const previewed=page.waitForResponse(r=>r.url().endsWith('/api/characterization'));
  await page.locator('#characterization-preview').click();
  const preview=await (await previewed).json();
  expect(preview.category).toBe('recategorize');expect(preview.through_wall_half_length).toBeCloseTo(2.1,12);
  await tab(page,'Through-wall cracks');
  await expect(page.locator('#tw-use-ct')).toContainText('2.1');
  await page.locator('#tw-use-ct').click();
  await expect(page.locator('#tw-half_length')).toHaveValue('2.1');
  const pressure=await calculate(page);
  expect(pressure.points.map(p=>p.surface)).toEqual(['inside','outside']);
  expect(pressure.points[0].equation).toBe('9B.159');expect(pressure.reference_stress.pb).toBe(137.5);
  expect(pressure.lambda).toBeCloseTo(1.818*2.1/Math.sqrt(60),12);
  await expect(page.locator('#tw-summary')).toContainText('Eq. 9C.47');
  await testInfo.attach('through-wall',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.locator('#tw-loading').selectOption('membrane_bending');
  await page.locator('#tw-membrane_stress').fill('16500');await page.locator('#tw-bending_stress').fill('137.5');await page.locator('#tw-crack_face_pressure').fill('275');
  const membrane=await calculate(page);
  expect(membrane.points[0].equation).toBe('9B.157');
  expect(membrane.points.every(p=>p.kp>0)).toBe(true);expect(membrane.reference_stress.pm).toBe(16500);
  await page.locator('#tw-half_length').fill('40');
  const refused=page.waitForResponse(r=>r.url().endsWith('/api/through-wall'));
  await page.locator('#tw-run').click();
  expect((await refused).status()).toBe(422);
  await expect(page.locator('#error')).toContainText('project limit');
  await page.locator('#tw-orientation').selectOption('circumferential');
  await page.locator('#tw-loading').selectOption('pressure');
  await page.locator('#tw-half_length').fill('10');
  await page.locator('#tw-moment').fill('5000000');await page.locator('#tw-axial_force').fill('0');
  const circumferential=await calculate(page);
  expect(circumferential.solution).toBe('KCTCC2 / RCTCC2');expect(circumferential.points[0].equation).toBe('9B.170');
  expect(circumferential.reference_stress.branch).toBe('RCTCC2');expect(circumferential.reference_stress.u).toBeCloseTo(1.3918,12);
  await expect(page.locator('#tw-summary')).toContainText('9C.61');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
