const {test,expect,openExample,runCurrent,tab} = require('./fixtures.cjs');
const {readFile} = require('node:fs/promises');

const busyDone=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
async function startStudy(page){
  await tab(page,'Studies');await page.locator('#study-start').click();
  await expect(page.locator('[data-case-row="baseline"]')).toBeVisible();
}
async function addValues(page,variable,values){
  await page.locator('#study-variable').selectOption(variable);
  await page.locator('#study-values').fill(values);await page.locator('#study-add-values').click();
  await expect(page.locator('#error')).toBeHidden();
}
async function preview(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview')&&r.request().method()==='POST');
  await page.locator('#study-preview').click();
  const result=await response;expect(result.status(),await result.text()).toBe(200);
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','current');
  return result.json();
}
const row=(page,id)=>page.locator(`[data-result-case="${id}"]`);

test('complete numerical cases match standalone calculations',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await startStudy(page);
  await expect(page.locator('#study-variable-note')).toContainText('Published ξ applies only to the original loading');
  await page.locator('#study-variable').selectOption('temperature');
  await expect(page.locator('#study-variable-note')).toContainText('recalculated from the selected indexed curve');
  await addValues(page,'temperature','40, 60');
  await expect(page.locator('[data-case-row="temperature-2"]')).toContainText('Temperature: 50 → 60 °F');
  const study=await preview(page);
  expect(study.summary.counts).toEqual({calculated:3,incomplete:0,blocked:0});
  for(const id of ['baseline','temperature-1','temperature-2'])await expect(row(page,id)).toHaveAttribute('data-status','calculated');
  await expect(page.locator('#study-envelope')).toHaveAttribute('data-envelope','within_envelope');
  await expect(row(page,'temperature-2')).toContainText('0.8204');
  await expect(row(page,'temperature-1')).toContainText('0.9551');
  await expect(page.locator('#study-results')).toContainText('not a governing case');
  await expect(page.locator('#study-results')).toContainText('complete FFS assessment: not established');
  for(const [index,entry] of study.request.cases.entries()){
    const standalone=await page.request.post('/api/calculate',{data:entry.calculation});
    expect(standalone.ok()).toBeTruthy();
    expect(study.cases[index].result).toEqual(await standalone.json());
  }
});

test('changed pressure needs ξ, changed depth is blocked, blank values are refused',async({page})=>{
  await openExample(page);await startStudy(page);
  await expect(page.locator('#study-preview')).toBeDisabled();
  await expect(page.locator('#study-problems')).toContainText('Add at least 2 cases');
  for(const bad of ['', 'abc', '280, , x']){
    await page.locator('#study-values').fill(bad);await page.locator('#study-add-values').click();
    await expect(page.locator('#error')).toBeVisible();
  }
  await expect(page.locator('[data-case-row]')).toHaveCount(1);
  await addValues(page,'pressure','280');await addValues(page,'depth','0.21');
  await expect(page.locator('#study-variable-note')).toContainText('Example coefficients are fixed to their geometry');
  const study=await preview(page);
  expect(study.summary.counts).toEqual({calculated:1,incomplete:1,blocked:1});
  await expect(row(page,'pressure-1')).toHaveAttribute('data-status','incomplete');
  await expect(row(page,'pressure-1')).toContainText('Enter manual ξ');
  await expect(row(page,'pressure-1')).toContainText('X = 0.82879621');
  await expect(row(page,'depth-1')).toHaveAttribute('data-status','blocked');
  await expect(row(page,'depth-1')).toContainText('Geometry differs from the source example');
  await expect(page.locator('#study-envelope')).toHaveAttribute('data-envelope','incomplete');
  await expect(page.locator('#study-envelope')).toContainText('No overall envelope statement');
  // A schema-invalid case is a request-level 422 naming the case; no partial results appear.
  await addValues(page,'depth','-0.1');
  await page.locator('#study-preview').click();
  await expect(page.locator('.study-error')).toContainText('“Crack depth, a -0.1 in” · calculation.inputs.depth');
  await expect(page.locator('[data-result-case]')).toHaveCount(0);
  await expect(page.locator('#study-export')).toBeDisabled();
  // A blank editor value is captured as blank and blocks the preview instead of becoming zero.
  await page.locator('[data-case-remove="depth-2"]').click();
  await tab(page,'Assessment');await page.locator('#pressure').fill('');
  await tab(page,'Studies');await page.locator('#study-add-current').click();
  await expect(page.locator('#study-problems')).toContainText('blank or nonnumeric Pressure');
  await expect(page.locator('#study-preview')).toBeDisabled();
});

test('manual coefficients stay bound to their geometry in depth cases',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('manual');await page.locator('#copy-coefficients').click();
  await page.locator('#coefficient-author').fill('Browser test analyst');
  await page.locator('#coefficient-source').fill('PTB-14 Example 9.5 coefficient row');
  await startStudy(page);await addValues(page,'depth','0.21');
  await preview(page);
  await expect(row(page,'depth-1')).toHaveAttribute('data-status','blocked');
  await expect(row(page,'depth-1')).toContainText('Manual coefficients are bound to different geometry ratios');
  await expect(row(page,'baseline')).not.toHaveAttribute('data-status','blocked');
});

test('opening a case leaves it unchanged until explicit replacement keeps its ID',async({page})=>{
  await openExample(page);await startStudy(page);await addValues(page,'pressure','280');
  await preview(page);await expect(row(page,'pressure-1')).toHaveAttribute('data-status','incomplete');
  await page.locator('[data-case-open="pressure-1"]').click();await busyDone(page);
  await expect(page.locator('#pressure')).toHaveValue('280');
  await expect(page.locator('#draft-status')).toContainText('Study case editor · Pressure 280 psi');
  await expect(page.locator('.results-row')).toHaveCount(0);
  await expect(page.locator('#report')).toBeHidden();
  await page.locator('#pressure').fill('275');await runCurrent(page);
  await tab(page,'Calculation trace');await tab(page,'Studies');
  await expect(page.locator('[data-case-row]')).toHaveCount(2);
  await expect(page.locator('[data-case-row="pressure-1"]')).toContainText('OPEN IN EDITOR');
  await preview(page);
  await expect(row(page,'pressure-1')).toHaveAttribute('data-status','incomplete');
  await page.locator('[data-case-replace="pressure-1"]').click();
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','stale');
  await page.locator('[data-case-label="pressure-1"]').fill('Pressure corrected to 275 psi');
  const study=await preview(page);
  expect(study.request.cases.map(c=>c.id)).toEqual(['baseline','pressure-1']);
  expect(study.request.cases[1].calculation.inputs.pressure).toBe(275);
  await expect(row(page,'pressure-1')).toHaveAttribute('data-status','calculated');
  await expect(row(page,'pressure-1')).toContainText('Pressure corrected to 275 psi');
});

test('edits clear results, disable export and orphan a late response',async({page})=>{
  await openExample(page);await startStudy(page);await addValues(page,'temperature','60');
  await preview(page);await expect(page.locator('#study-export')).toBeEnabled();
  await page.locator('#study-name').fill('Renamed study');
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','stale');
  await expect(page.locator('#study-export')).toBeDisabled();
  let release;const held=new Promise(resolve=>{release=resolve;});
  await page.route('**/api/studies/preview',async route=>{const response=await route.fetch();await held;await route.fulfill({response});});
  const late=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview'));
  await page.locator('#study-preview').click();
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','calculating');
  await expect(page.locator('#study-export')).toBeDisabled();
  await page.locator('[data-case-label="temperature-1"]').fill('Edited during calculation');
  release();await late;
  await page.waitForTimeout(300);
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','stale');
  await expect(page.locator('[data-result-case]')).toHaveCount(0);
  await expect(page.locator('#study-export')).toBeDisabled();
  await page.unroute('**/api/studies/preview');
  await preview(page);
  await expect(row(page,'temperature-1')).toContainText('Edited during calculation');
});

test('exported JSON is the unsaved preview with snapshots and fingerprints',async({page})=>{
  await openExample(page);await startStudy(page);await addValues(page,'temperature','60');
  await page.locator('[data-case-label="temperature-1"]').fill('<img src=x onerror="window.__xss=1"> trial');
  const study=await preview(page);
  await expect(page.locator('#study-cases img, #study-results img')).toHaveCount(0);
  await expect(row(page,'temperature-1')).toContainText('<img src=x');
  const downloaded=page.waitForEvent('download');await page.locator('#study-export').click();
  const file=await downloaded;const json=JSON.parse(await readFile(await file.path(),'utf8'));
  expect(json.format).toBe('ffs-study-preview');expect(json.saved_to_workspace).toBe(false);
  expect(json.persistence_note).toContain('not archived');
  expect(json.preview).toEqual(study);
  expect(json.preview.study_hash).toMatch(/^[0-9a-f]{64}$/);
  expect(json.preview.request.cases[1].calculation.inputs.temperature).toBe(60);
  expect(json.preview.cases.every(c=>/^[0-9a-f]{64}$/.test(c.result.input_hash))).toBeTruthy();
  expect(json.preview.disposition).toBe('not_evaluated');
  const runs=await (await page.request.get('/api/assessments')).json();
  expect(runs).toEqual([]);
  expect(await page.evaluate(()=>window.__xss)).toBeUndefined();
});

test('study controls stay reachable and the case table scrolls at narrow widths',async({page})=>{
  await openExample(page);await startStudy(page);await addValues(page,'pressure','280');await addValues(page,'depth','0.21');
  await preview(page);
  for(const width of [1440,1024,390]){
    await page.setViewportSize({width,height:1000});
    await expect(page.locator('#study-preview')).toBeVisible();await expect(page.locator('#run')).toBeVisible();
    const sizes=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
    expect(sizes.scroll,`Studies at ${width}px should not overflow the viewport`).toBeLessThanOrEqual(sizes.width+2);
  }
  const table=page.locator('#study-cases .scroll-table');
  expect(await table.evaluate(el=>el.scrollWidth>el.clientWidth)).toBeTruthy();
  const remove=page.locator('[data-case-remove="depth-1"]');
  await remove.scrollIntoViewIfNeeded();await remove.click();
  await expect(page.locator('[data-case-row]')).toHaveCount(2);
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','stale');
});

test.afterEach(async({page},testInfo)=>{
  if(!page.isClosed())await testInfo.attach('final-page',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
