const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

test('Master Curve toughness with supplied and Option A T0 drives Kmat and converts units',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('master_curve');
  await page.locator('#property-reference_temperature').fill('0');
  await page.locator('#property-material-reference_source').fill('ASTM E1921 report 7');
  await page.locator('#property-material-applicability_note').fill('Ferritic plate; no service shift');
  const supplied=await runCurrent(page);
  const expected=(18.2+(9.9+70.1*Math.exp(0.0106*50))*(Math.log(1/0.95)/3.2)**0.25)*1000;
  expect(supplied.material.toughness).toBeCloseTo(expected,6);
  await tab(page,'Material & stress');
  await expect(page.locator('#master-curve-result')).toContainText('Pf = 0.05');
  await page.locator('#material-t0_method').selectOption('exemption_curve');
  await page.locator('#material-exemption_curve').selectOption('B');
  await page.locator('[data-reveal-field="specified_yield"]').click();await page.locator('#property-specified_yield').fill('38000');   // 0.99.69: derived until revealed
  const optionA=await runCurrent(page);
  expect(optionA.material.reference_temperature).toBeCloseTo(-40.2+1.1899*38,10);
  expect(optionA.material.t0_equations).toEqual(['9F.55','9F.56']);
  await tab(page,'Material & stress');
  await testInfo.attach('master-curve-option-a',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.locator('#material-t0_method').selectOption('cvn_single');
  await page.locator('#property-cv').fill('15');await page.locator('#property-cv_temperature').fill('0');
  const optionB=await runCurrent(page);
  const lower=1.84+0.738*(38/66.7)**2,c=61+38/2.83-147.6/5.86;
  const t20=-c*Math.log((15-lower)*(147.6-20)/((20-lower)*(147.6-15)));
  expect(optionB.material.reference_temperature).toBeCloseTo(t20-142+38/0.725-147.6/24.2+32.4,9);
  await tab(page,'Material & stress');
  await expect(page.locator('#master-curve-result')).toContainText('β = 1');
  await page.locator('#material-t0_method').selectOption('exemption_curve');
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  await tab(page,'Material & stress');
  expect(Number(await page.locator('#property-specified_yield').inputValue())).toBeCloseTo(38000*0.006894757293168361,9);
  const si=await runCurrent(page);
  expect(si.material.t0_equations).toEqual(['9F.54','9F.56']);
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
