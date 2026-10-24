const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.40 (UI review U6 / IA-01, IA-02, EDR-H81): Home is the production workflow; Learn, Reference and Tools are destinations.
for(const width of [1440,390]){
  test(`Home leads to new work and templates; Learn, Reference and Tools hold the rest (${width} px)`,async({page})=>{
    await page.setViewportSize({width,height:900});
    await page.goto('/');await busy(page);
    await expect(page.locator('#home-new-assessment')).toBeVisible();
    await expect(page.locator('#templates-card')).toBeVisible();
    await expect(page.locator('#home [data-sample]')).toHaveCount(0);            // no 55-card gallery on Home
    await expect(page.locator('#home [data-example]')).toHaveCount(0);           // no source-example launchers on Home
    await expect(page.locator('#home-example')).toHaveCount(0);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
    await page.locator('#home [data-home-view="learn"]').click();
    await expect(page).toHaveURL(/#learn$/);await expect(page.locator('#home [data-sample]')).toHaveCount(55);
    await page.locator('#home-view-search').fill('nozzle');
    expect(await page.locator('#home [data-sample]:visible').count()).toBeLessThan(55);
    await page.goBack();await expect(page.locator('#home-new-assessment')).toBeVisible();
    await page.locator('#home [data-home-view="reference"]').click();
    await expect(page.locator('#reference-view [data-example]')).toHaveCount(9);
    await page.locator('#home-back').click();await expect(page.locator('#home-new-assessment')).toBeVisible();
    await page.locator('#home [data-home-view="tools"]').click();
    await expect(page.locator('#tools-view [data-open-tool]')).toHaveCount(21);
  });
}

test('deep links open a destination, and an assessment folds the calculators behind Tools',async({page})=>{
  await page.goto('/#reference');await busy(page);
  await expect(page.locator('#reference-view')).toBeVisible();
  await page.locator('#reference-view [data-example="sample-9-5"]').click();await busy(page);
  await expect(page.locator('#tool-tabs')).toBeHidden();
  await expect(page.getByRole('tab',{name:'Assessment',exact:true})).toBeVisible();
  await page.locator('#tools-toggle').click();
  await expect(page.locator('#tool-tabs')).toBeVisible();await expect(page.locator('#tools-toggle')).toHaveAttribute('aria-expanded','true');
  await page.locator('#tools-toggle').click();await expect(page.locator('#tool-tabs')).toBeHidden();
  // a tool opened from Tools shows its row
  await page.locator('#go-home').click();await busy(page);
  await page.locator('#home [data-home-view="tools"]').click();await page.locator('[data-open-tool="charpy"]').click();await busy(page);
  await expect(page.locator('#tool-tabs')).toBeVisible();
});

test('templates show their units, revision and author (IA-02)',async({page})=>{
  await page.goto('/');await busy(page);
  const made=await page.request.post('/api/templates',{data:{name:'Seam crack, Unit 7',declaration:{component:'cylinder',crack:'surface',orientation:'longitudinal',extent:'finite',surface:'inside',loading:'pressure',joint:'none'},
    calculation:{example_id:'new-pressure',inputs:{unit_system:'SI',inside_radius:1500,thickness:25,depth:5,half_length:40,pressure:2,primary_stress:[0,0,0,0,0],residual_stress:0,yield_strength:260,toughness:60,temperature:20},coefficients:{mode:'table_9b'},fad:{interaction_mode:'table_9_3'}},keep_steps:['geometry']}});
  expect(made.status(),await made.text()).toBe(201);
  await page.reload();await busy(page);
  await expect(page.locator('#templates-card .template-meta').first()).toContainText('SI units · revision 1');
});
