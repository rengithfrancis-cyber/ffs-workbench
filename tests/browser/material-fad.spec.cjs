const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// Level 3 Method B material-specific FAD (EDR-C85): selected per calculation on the Method tab,
// archived with the result and plotted from the archived ordinates; the general curve stays default.
const E=29e6,YS=38000,UTS=66500;
const ratios=[0.7,0.8,0.9,0.98,1.0,1.02,1.1,1.2,1.3,1.4,1.5,1.6,1.7,1.75];
const points=ratios.map(r=>`${r*YS/E+0.002*r**5}  ${r*YS}`).join('\n');

test('Method B curve drives the envelope, survives unit switching and refuses bad data',async({page},testInfo)=>{
  await openExample(page);
  const general=await runCurrent(page);
  expect(general.fad.material_curve).toBeUndefined();
  await expect(page.locator('#current-fad')).toHaveAttribute('data-fad-curve','general_9_22');

  // Select the material curve and enter the synthetic Ramberg–Osgood data (yield = assessment yield).
  await tab(page,'Method & coefficients');
  await page.locator('#fad-curve-mode').selectOption('material');
  await page.locator('#fad-curve-modulus').fill(String(E));
  await page.locator('#fad-curve-tensile').fill(String(UTS));
  await page.locator('#fad-curve-points').fill(points);
  await page.locator('#fad-curve-source').fill('Synthetic benchmark stress–strain data at the assessment temperature (browser test).');
  const material=await runCurrent(page);
  const block=material.fad.material_curve;
  expect(block.mode).toBe('material_9_19');
  expect(block.fingerprint).toMatch(/^[0-9a-f]{64}$/);
  expect(material.fad.kr_limit).not.toBe(general.fad.kr_limit);
  expect(material.fad.curve_reference).toContain('9.19');
  expect(material.fad.scope).toContain('no Level 3 acceptance is claimed');
  // The interaction route is unchanged: the point Kr values match the general run exactly.
  for(let i=0;i<general.fad.points.length;i++)expect(material.fad.points[i].kr).toBe(general.fad.points[i].kr);

  await tab(page,'Assessment');
  await expect(page.locator('#current-fad')).toHaveAttribute('data-fad-curve','material_9_19');
  await expect(page.locator('#current-fad')).toContainText('METHOD B CURVE');
  await expect(page.locator('#current-fad')).toContainText('Eqs. 9.19/9.20');
  await tab(page,'Method & coefficients');
  await expect(page.locator('#fad-curve-result')).toContainText('Eqs. 2E.37/2E.38');
  await expect(page.locator('#fad-curve-result')).toContainText(block.fingerprint.slice(0,16));
  await testInfo.attach('method-b-card',{body:await page.locator('#fad-curve-card').screenshot(),contentType:'image/png'});

  // US -> SI converts the entered curve with the rest of the workspace; the envelope agrees.
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  const si=await runCurrent(page);
  expect(si.fad.material_curve.mode).toBe('material_9_19');
  expect(si.fad.kr_limit).toBeCloseTo(material.fad.kr_limit,9);
  await page.locator('#units').selectOption('US');

  // Too few points is refused by the server with the sampling guidance; the general default still runs.
  await tab(page,'Method & coefficients');
  await page.locator('#fad-curve-points').fill(points.split('\n').slice(0,3).join('\n'));
  await tab(page,'Assessment');
  await page.locator('#run').click();
  await expect(page.locator('#error')).toContainText('at least seven');
  await tab(page,'Method & coefficients');
  await page.locator('#fad-curve-mode').selectOption('general');
  const restored=await runCurrent(page);
  expect(restored.fad.kr_limit).toBeCloseTo(general.fad.kr_limit,12);
});
