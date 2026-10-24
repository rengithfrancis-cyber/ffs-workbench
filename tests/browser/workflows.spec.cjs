const {test,expect,openExample,runCurrent,tab,saveSnapshot,reloadToExample} = require('./fixtures.cjs');
const {readFile} = require('node:fs/promises');

// CD2-1 edge displays the computed 0.3713; the report rounds it to 0.3714.
// The source-precision difference is recorded in DEMETHANIZER_INCREMENT.md.
const cases=[['sample-9-5',15.613,5.426,'0.8894','0.2963'],['demethanizer-cd1-1',17.033,7.910,'0.8414','0.3884'],['demethanizer-ab1-1',21.616,10.260,'0.7824','0.3714'],['demethanizer-cd2-1',17.846,7.943,'0.8394','0.3713'],['demethanizer-ab2-1',20.728,10.217,'0.7503','0.3698'],['demethanizer-cd1-2',16.806,7.797,'0.8336','0.3844'],['demethanizer-cd2-2',17.091,7.262,'0.8323','0.3515'],['demethanizer-ab1-2',17.543,5.978,'0.7854','0.2657'],['demethanizer-ab2-2',17.491,5.963,'0.8073','0.2732']];
for(const [id,base,edge,krBase,krEdge] of cases){
  test(`published example ${id} renders calculated points`,async({page})=>{
    await openExample(page,id);
    // P1-1: the metric shows four significant figures; its title carries the exact value and unit.
    const shown=await page.locator('.results-row .metric strong').allTextContents();
    expect(Number(shown[0].replaceAll(',',''))).toBeCloseTo(base,1);
    const titles=await page.locator('.results-row .metric strong').evaluateAll(els=>els.map(e=>e.title));
    expect(titles[0]).toContain('ksi√in');
    expect(Number(titles[0].split(' ')[0])).toBeCloseTo(base,3);
    expect(Number(titles[1].split(' ')[0])).toBeCloseTo(edge,3);
    await expect(page.locator('#current-fad')).toContainText(krBase);
    await expect(page.locator('#current-fad')).toContainText(krEdge);
    await expect(page.locator('#applicability-summary')).toContainText('not established');
    await expect(page.locator('#applicability-summary')).toContainText('require review');
  });
}

for(const [id,tref,printedPage] of [['demethanizer-cd2-1',-13.3,39],['demethanizer-ab2-1',-12.82,83],['demethanizer-cd1-2',-13.3,28],['demethanizer-cd2-2',-13.3,50],['demethanizer-ab1-2',-12.82,73],['demethanizer-ab2-2',-12.82,92]]) {
  test(`${id} property preset uses its source and preserves US/SI results`,async({page})=>{
    await openExample(page,id);await tab(page,'Material & stress');
    await page.locator('#example-properties').click();
    const us=await runCurrent(page);
    expect(us.material.curve).toBe('KIR');
    expect(us.material.reference_temperature).toBe(tref);
    expect(us.material.source).toContain(`printed p. ${printedPage},`);
    expect(us.fad.complete).toBe(true);
    await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
    await expect(page.locator('#current-fad svg')).toHaveCount(0);
    const si=await runCurrent(page);
    for(let i=0;i<2;i++)expect(si.fad.points[i].kr).toBeCloseTo(us.fad.points[i].kr,12);
    expect(si.disposition).toBe('not_evaluated');
  });
}

test('Demethanizer coverage lists eight cases with bounded outside reproductions',async({page})=>{
  await openExample(page,'demethanizer-cd2-1');
  await page.locator('#nav-reference').click();                          // 0.99.40 (U6): the reproductions are in Reference
  await expect(page.locator('#reference-view [data-example]')).toHaveCount(9);
  await expect(page.locator('#reference-view')).toContainText('outside-surface cases use bounded report reproduction');
  await page.locator('#reference-view [data-example="demethanizer-cd2-1"]').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Reference library');
  await expect(page.locator('#demethanizer-coverage')).toContainText('8 / 8 NUMERICAL CASES');
  await expect(page.locator('[data-coverage-case]')).toHaveCount(8);
  for(const id of ['cd1-2','cd2-2','ab1-2','ab2-2']) {
    await expect(page.locator(`[data-coverage-case="demethanizer-${id}"]`)).toContainText('Bounded report reproduction');
    await expect(page.locator(`[data-example="demethanizer-${id}"]`)).toHaveCount(1);
  }
});

test('Example 9.5 derived properties and US/SI preserve the physics and clear stale results',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  const us=await runCurrent(page);
  expect(us.material.toughness).toBeCloseTo(53523.136816,4);
  expect(us.stress_profiles.residual.coefficients[0]).toBe(29520);
  await expect(page.locator('#property-results')).toContainText('53.52');
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  await expect(page.locator('#current-fad svg')).toHaveCount(0);
  await expect(page.locator('.results-row')).toHaveCount(0);
  const si=await runCurrent(page);
  expect(si.fad.points[0].kr).toBeCloseTo(us.fad.points[0].kr,12);
  await page.locator('#units').selectOption('US');
  const again=await runCurrent(page);expect(again.material.toughness).toBeCloseTo(us.material.toughness,8);
  await page.locator('#temperature').fill('60');
  await expect(page.locator('#property-results')).toContainText('Run current inputs');
  const warm=await runCurrent(page);expect(warm.material.toughness).toBeGreaterThan(us.material.toughness);
});

test('applicability evidence is bound, becomes stale, and cannot close the source requirement',async({page})=>{
  await openExample(page);await tab(page,'Applicability');
  await page.locator('#example-declarations').click();
  await page.locator('[data-review-card="inspection"] summary').click();   // P1-2: evidence forms are collapsed by default
  await page.locator('#review-status-inspection').selectOption('satisfied');
  await page.locator('#reviewer-inspection').fill('Independent test reviewer');
  await page.locator('#evidence-inspection').fill('UT record TEST-01, flaw dimensions and thickness reviewed.');
  await page.locator('[data-bind-review="inspection"]').click();
  await expect(page.locator('[data-check="inspection"]')).toHaveAttribute('data-status','satisfied');
  await expect(page.locator('[data-check="governing_source"]')).toHaveAttribute('data-status','requires_review');
  await tab(page,'Assessment');await page.locator('#pressure').fill('280');
  await tab(page,'Applicability');await page.locator('#check-applicability').click();
  await expect(page.locator('[data-check="inspection"]')).toHaveAttribute('data-status','requires_review');
  await expect(page.locator('[data-check="inspection"]')).toContainText('stale');
  await page.locator('#declare-crack_surface').selectOption('outside');
  await page.locator('#run').click();
  await expect(page.locator('#error')).toContainText('Applicability check not satisfied');
  await expect(page.locator('[data-check="scope_crack_surface"]')).toHaveAttribute('data-status','not_satisfied');
  await expect(page.locator('#save')).toBeDisabled();
});

test('manual coefficients and interaction bindings work and reject changed geometry',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('manual');
  await page.locator('#run').click();
  await expect(page.locator('#error')).toBeVisible();
  await expect(page.locator('#save')).toBeDisabled();
  // Schema-invalid inputs retain their editor; choose it again after the attempted run.
  await tab(page,'Method & coefficients');
  await page.locator('#copy-coefficients').click();
  await page.locator('#coefficient-author').fill('Browser test analyst');
  await page.locator('#coefficient-source').fill('PTB-14 Example 9.5 coefficient row');
  await page.locator('#interaction-mode').selectOption('manual');
  const pending=await runCurrent(page);expect(pending.fad.complete).toBe(false);
  for(const [position,xi] of [['base','1.101218'],['edge','1.098344']]){
    await page.locator(`#xi-${position}`).fill(xi);
    await page.locator(`#xi-source-${position}`).fill('Example 9.5 Table 9.3 lookup');
    await page.locator(`[data-bind-xi="${position}"]`).click();
  }
  const result=await runCurrent(page);expect(result.fad.points[0].kr).toBeCloseTo(.8894,4);
  await tab(page,'Assessment');await page.locator('#depth').fill('0.21');await page.locator('#run').click();
  await expect(page.locator('#error')).toContainText('Applicability check not satisfied');
  await expect(page.locator('[data-check="coefficient_binding"]')).toHaveAttribute('data-status','not_satisfied');
});

test('project revisions, immutable runs, reports, JSON export and comparison',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Browser qualification');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await expect(page.locator('#draft-dialog')).toBeVisible();await page.locator('#draft-title').fill('Example 9.5 qualification');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  // P1-3: the save-state chip and the export hint track the draft/run state, and the subtitle names the template.
  await expect(page.locator('#save-state')).toHaveText('DRAFT SAVED');
  await expect(page.locator('#export')).toHaveAttribute('title',/Run the calculation first/);
  await expect(page.locator('#subtitle')).toContainText('Published example: Example 9.5');
  await page.locator('#basis-author').fill('Browser analyst');
  const first=await runCurrent(page);expect(first.context.draft_revision).toBe(2);
  await expect(page.locator('#save-state')).toHaveText('SAVED RUN');
  await expect(page.locator('#export')).toHaveAttribute('title',/Download the current result/);
  await tab(page,'Assessment');await page.locator('#temperature').fill('60');
  const second=await runCurrent(page);expect(second.context.draft_revision).toBe(3);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#report').click()]);
  await expect(report.getByRole('heading',{name:'Applicability screening',exact:true})).toBeVisible();
  await expect(report.locator('body')).toContainText('53523'); // absent from active Kmat, retained in stored scalar
  await expect(report.locator('body')).toContainText('Governing clauses and complete method domain');
  await report.emulateMedia({media:'print'});await expect(report.locator('.toolbar')).toBeHidden();
  const pdf=await report.pdf({path:testInfo.outputPath('calculation-report.pdf'),format:'A4',printBackground:true});
  expect(pdf.length).toBeGreaterThan(1000);await testInfo.attach('printed-report',{body:pdf,contentType:'application/pdf'});
  const downloaded=page.waitForEvent('download');await page.locator('#export').click();
  const file=await downloaded;const json=JSON.parse(await readFile(await file.path(),'utf8'));
  expect(json.id).toBe(second.id);expect(json.result.applicability.assessment_complete).toBe(false);
  await tab(page,'Compare runs');await page.locator(`[data-compare="${first.id}"]`).check();await page.locator(`[data-compare="${second.id}"]`).check();
  await page.locator('#compare-go').click();await expect(page.locator('.comparison-table').first()).toContainText('Resolved fracture toughness Kmat');
  await reloadToExample(page);
  await page.locator(`[data-snapshot="${first.id}"]`).click();
  await expect(page.locator('#temperature')).toHaveValue('50');
  await expect(page.locator('#draft-status')).toContainText('Saved run');
});

test('saved snapshots survive an actual server process restart',async({page,appServer})=>{
  await openExample(page);const saved=await saveSnapshot(page,'Restart persistence');
  await appServer.restart();await page.goto(appServer.url);
  await expect(page.locator('#home')).toBeVisible();await expect(page.locator('[data-home-run]').first()).toContainText('Restart persistence');
  await page.locator(`#history [data-snapshot="${saved.id}"]`).click();
  await expect(page.locator('#assessment-title')).toHaveText('Restart persistence');
  await expect(page.locator('#current-fad')).toContainText('0.8894');
  const response=await page.request.get(appServer.url+'/api/assessments/'+saved.id);
  expect(await response.json()).toEqual(saved);
});

test('desktop and narrow layouts keep controls reachable and tables scrollable',async({page})=>{
  await openExample(page);
  // P1-7: the 17 tool tabs (16 plus Stress analysis · 9B.2/9C.2 since 0.98.4) are grouped under category labels (hidden on narrow widths, where the row scrolls).
  await expect(page.locator('.tab-row.tools .tab-group-label')).toHaveText(['Screening & life','Cylinders','Plates & spheres','Attachments & general']);
  await expect(page.locator('.tab-row.tools button')).toHaveCount(21);
  for(const width of [1440,1024,768,390]){
    await page.setViewportSize({width,height:1000});
    for(const name of ['Assessment','Applicability','Material & stress','Calculation trace']){
      await tab(page,name);
      await expect(page.locator('#run')).toBeVisible();
      const sizes=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
      expect(sizes.scroll,`${name} at ${width}px should not overflow the viewport`).toBeLessThanOrEqual(sizes.width+2);
    }
  }
  // P1-6: on a phone the sidebar is a drawer behind the menu button; choosing a sidebar item closes it.
  await expect(page.locator('#nav-toggle')).toBeVisible();
  await expect(page.locator('#sidebar')).toBeHidden();
  await page.locator('#nav-toggle').click();
  await expect(page.locator('#sidebar')).toBeVisible();
  await page.locator('#project-nav .case-button').first().click();
  await expect(page.locator('#sidebar')).toBeHidden();
  await page.setViewportSize({width:1440,height:1000});
  await expect(page.locator('#nav-toggle')).toBeHidden();
  await expect(page.locator('#sidebar')).toBeVisible();
});

test.afterEach(async({page},testInfo)=>{
  if(!page.isClosed())await testInfo.attach('final-page',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
