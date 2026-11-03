const {test,expect,openExample,tab,fillInputs}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.39 (UI review U4, EDR-H79): context transitions are atomic and guarded.
test('a template is detached when its flaw description changes (UI-007)',async({page})=>{
  await page.goto('/');await busy(page);
  const calc=await (await page.request.get('/api/catalog')).json();
  const ex=calc.examples.find(e=>e.id==='new-pressure')||calc.examples[0];
  const made=await page.request.post('/api/templates',{data:{name:'Seam crack template',declaration:{component:'cylinder',crack:'surface',orientation:'longitudinal',extent:'finite',surface:'inside',loading:'pressure',joint:'none'},
    calculation:{example_id:'new-pressure',inputs:{unit_system:'US',inside_radius:60,thickness:1,depth:0.2,half_length:1.6,pressure:275,primary_stress:[0,0,0,0,0],residual_stress:0,yield_strength:38000,toughness:53523.1,temperature:50},
      coefficients:{mode:'table_9b'},fad:{interaction_mode:'table_9_3'}},keep_steps:['geometry']}});
  expect(made.status(),await made.text()).toBe(201);
  await page.reload();await busy(page);
  await page.locator('[data-template-start]').first().click();
  await expect(page.locator('#start-from')).not.toHaveValue('');
  await page.locator('#ns-component').selectOption('plate');
  await expect(page.locator('#start-detached')).toContainText('Seam crack template');
  await expect(page.locator('#start-from')).toHaveValue('');
  await expect(page.locator('#start-units')).toBeEnabled();
});

test('New assessment asks before discarding unsaved edits of a saved draft (UI-009)',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Guard');
  await page.locator('#start-title-input').fill('Draft with edits');
  await page.locator('#ns-component').selectOption('cylinder');
  await page.locator('#start-submit').click();await busy(page);
  await page.getByRole('tab',{name:'Assessment',exact:true}).click();await busy(page);
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','275'],['yield_strength','38000'],['residual_stress','0'],['toughness','53.5231']]);   // 0.99.72: the material inputs are on Material & stress; the fixture goes there and back
  const run=page.waitForResponse(r=>/\/api\/drafts\/[^/]+\/runs$/.test(r.url()));
  if(await page.locator('#journey [data-journey-run]').count())await page.locator('#journey [data-journey-run]').click();else await page.locator('#run').click();
  await run;await busy(page);
  await page.locator('#depth').fill('0.25');                              // unsaved edit of the saved draft
  let asked=false;page.once('dialog',d=>{asked=true;d.dismiss();});
  await page.locator('#new-draft').click();
  await expect.poll(()=>asked).toBe(true);
  await expect(page.locator('#start-dialog')).not.toBeVisible();
  await expect(page.locator('#depth')).toHaveValue('0.25');
});

test('Annex 9I left from another route is shown with its removal, never hidden (UI-016)',async({page})=>{
  await openExample(page);await tab(page,'Assessment');
  await page.locator('#c9i-on').check();
  await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('plate');
  await tab(page,'Assessment');
  await expect(page.locator('#annex-9i-conflict')).toContainText('applies only to the longitudinal');
  await page.locator('#annex-9i-remove').click();
  await expect(page.locator('#annex-9i-card')).toHaveCount(0);
});

test('opening an example after a hole route clears the hole state (UI-008)',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('hole');
  await expect(page.locator('#hole-options')).toBeVisible();
  page.on('dialog',d=>d.accept());
  const calc=page.waitForResponse(r=>/\/api\/calculate$/.test(r.url()));
  await page.locator('#nav-reference').click();await page.locator('#reference-view [data-example="sample-9-5"]').click();   // 0.99.40 (U6)
  const result=await (await calc).json();await busy(page);
  expect(result.method).toBe('KCSCLE1');
  await expect(page.locator('#subtitle')).not.toContainText('KPHSC');
  await tab(page,'Method & coefficients');await expect(page.locator('#hole-options')).toHaveCount(0);
});
