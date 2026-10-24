// Independent defect reproductions for frozen d65bd9e; root runs the browser/server.
// Assertions deliberately record observed .40 defects, not passing-fix criteria.
const {test,expect,openExample,runCurrent,tab,saveSnapshot,fillInputs}=require('../snapshot/tests/browser/fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const attach=(info,name,body)=>info.attach(name,{body:JSON.stringify(body,null,2),contentType:'application/json'});

test('independent UI001: unit switch increases saved Annex-law remaining life',async({page},info)=>{
  await openExample(page);await tab(page,'Remaining life · 9.5.1');
  await page.locator('#rl-enabled').check();await page.locator('#rl-preset').selectOption('custom');
  await page.locator('#rl-law').selectOption('paris_temperature');
  for(const [k,v] of Object.entries({c:'1e-10',n:'3',threshold:'5',modulus_ratio:'1'}))await page.locator('#rl-ax-'+k).fill(v);
  await page.locator('#rl-target_cycles').fill('100000000');await page.locator('#rl-data_basis').fill('Independent review: custom Annex 9F law');await page.locator('#rl-environment').fill('Air');
  const us=await runCurrent(page);const savedUS=await saveSnapshot(page,'Independent UI001 US remaining life');
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');await busy(page);
  await tab(page,'Remaining life · 9.5.1');
  // These numbers should instead become 1.914371380335531e-9 and 5.494217470543774.
  await expect(page.locator('#rl-ax-c')).toHaveValue('1e-10');await expect(page.locator('#rl-ax-threshold')).toHaveValue('5');
  const sent=page.waitForRequest(r=>/\/api\/calculate$/.test(r.url())&&r.method()==='POST');
  const si=await runCurrent(page);const request=JSON.parse((await sent).postData());const savedSI=await saveSnapshot(page,'Independent UI001 SI remaining life');
  const ratio=si.remaining_life.steps.step_6.life/us.remaining_life.steps.step_6.life;
  expect(us.remaining_life.stop).toBe('fad_outside_envelope');expect(si.remaining_life.stop).toBe('fad_outside_envelope');
  expect(ratio).toBeGreaterThan(19);expect(ratio).toBeLessThan(20);
  expect(request.remaining_life.growth.annex_law.c).toBe(1e-10);
  expect(savedSI.request.remaining_life.growth.annex_law.c).toBe(1e-10);
  await attach(info,'unit-growth-reproduction',{us,savedUS,si,savedSI,request,lifeRatio:ratio,expected_SI_C:1.914371380335531e-9,expected_SI_threshold:5.494217470543774});
});

test('independent UI004: spherical shell still offers and runs cylinder component equations',async({page},info)=>{
  await openExample(page);await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('sphere');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');await fillInputs(page,[['inside_radius','100'],['thickness','2'],['depth','0.5'],['half_length','2'],['pressure','300'],['yield_strength','40000'],['residual_stress','0'],['toughness','100']]);
  await tab(page,'Material & stress');await expect(page.locator('#component-enabled')).toBeEnabled();
  await page.locator('#component-enabled').check();await page.locator('#cmp-bf-enabled').uncheck();
  await page.locator('#cmp-shell-thickness_nominal').fill('2');await page.locator('#cmp-shell-allowable_stress').fill('20000');
  const sent=page.waitForRequest(r=>/\/api\/calculate$/.test(r.url())&&r.method()==='POST');const result=await runCurrent(page);const request=JSON.parse((await sent).postData());
  expect(result.method).toBe('KSSCCE1');expect(result.component_geometry).toBe('sphere');
  expect(result.component.us.shell.circumferential.equations).toEqual(['2C.9','2C.10','2C.11']);expect(result.component.display.mawp).toBeCloseTo(395.25691699604744,7);
  await attach(info,'sphere-component-reproduction',{request,result});
});

test('independent UI003: capped toughness hides a real temperature load-case input',async({page},info)=>{
  await openExample(page);await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('plate');
  await page.locator('#plt-opt-loading').selectOption('polynomial');await page.locator('#plt-opt-s0').fill('20000');
  for(let n=1;n<5;n++)await page.locator('#plt-opt-s'+n).fill('0');
  await page.locator('#plt-opt-half_width').fill('8');await page.locator('#plt-opt-stress_source').fill('Independent review');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('#material-curve').selectOption('KIC');await page.locator('#property-reference_temperature').fill('0');
  await page.locator('#property-upper_shelf_toughness').fill('100');await page.locator('#property-material-reference_source').fill('Independent review');await page.locator('#property-material-applicability_note').fill('Temperature-indexed curve');
  await tab(page,'Assessment');await fillInputs(page,[['thickness','1'],['depth','0.3'],['half_length','1.2'],['yield_strength','40000'],['residual_stress','0'],['temperature','300']]);
  const sent=page.waitForRequest(r=>/\/api\/calculate$/.test(r.url())&&r.method()==='POST');await runCurrent(page);const request=JSON.parse((await sent).postData());
  await page.locator('#load-case-add').click();await expect(page.locator('[data-case-field="temperature"][data-case-index="0"]')).toBeDisabled();
  // Browser proves disabled control; isolated API calls prove this is saturation, not an unused parameter.
  const cases=await page.request.post('/api/calculate',{data:{...request,load_cases:{basis:'Independent review',cases:[{label:'hot350',temperature:350},{label:'cold-100',temperature:-100}]}}});
  expect(cases.status()).toBe(200);const result=await cases.json();
  expect(result.load_cases.cases[1].blocked).toContain('does not use the load-case temperature');
  expect(result.load_cases.cases[2].blocked).toBeNull();expect(result.load_cases.cases[2].kr).toBeGreaterThan(result.load_cases.cases[0].kr);
  await attach(info,'temperature-saturation-reproduction',{request,result});
});
