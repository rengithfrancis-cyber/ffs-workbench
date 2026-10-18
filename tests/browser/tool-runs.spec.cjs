const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// P1-4: immutable tool-run records — save a previewed tool result to a project, reopen it from the
// stored record (no recalculation) and keep the save bar away from stale results.
test('tool results save to a project as immutable records and reopen without recalculation',async({page},testInfo)=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-project').click();
  await page.locator('#project-name').fill('Tool records');await page.locator('#project-submit').click();await busy(page);
  await expect(page.locator('.project-card',{hasText:'Tool records'})).toBeVisible();

  await openExample(page);await tab(page,'Ring-stiffened crack');
  for(const [k,v] of [['inside_radius','50'],['thickness','1'],['depth','0.4'],['ring_area','4'],['pressure','100'],['stress_id','3000'],['stress_od','1500'],['yield_strength','40000'],['toughness','80']])await page.locator(`#rg-${k}`).fill(v);
  const response=page.waitForResponse(r=>r.url().endsWith('/api/ring-crack'));
  await page.locator('#rg-run').click();
  const calculated=await (await response).json();
  expect(calculated.fingerprint).toMatch(/^[0-9a-f]{64}$/);

  // Save to the project through the result card's save bar.
  const bar=page.locator('#rg-result .tool-save');
  await bar.locator('summary').click();
  await bar.locator('[data-save-title]').fill('Ring at nozzle N2');
  const save=page.waitForResponse(r=>r.url().endsWith('/api/tool-runs'));
  await bar.locator('[data-save-tool]').click();
  const saved=await save;expect(saved.status()).toBe(201);
  const record=await saved.json();
  expect(record.fingerprint).toBe(calculated.fingerprint);
  expect(record.project_name).toBe('Tool records');
  await expect(page.locator('#status')).toContainText('Saved tool run');

  // Editing an input withdraws the stale result and its save bar together.
  await page.locator('#rg-depth').fill('0.5');
  await expect(page.locator('#rg-result .tool-save')).toHaveCount(0);
  await expect(page.locator('#rg-result .chip')).toHaveText('INPUTS CHANGED');

  // The Records › Tool runs tab lists the record and opens it from the stored payload.
  await tab(page,'Tool runs');await busy(page);
  const row=page.locator('#toolruns-table tr',{hasText:'Ring at nozzle N2'});
  await expect(row).toContainText('Ring-stiffened crack');
  const reopen=page.waitForResponse(r=>r.url().includes('/api/tool-runs/'));
  await row.locator('[data-open-tool-run]').click();
  expect((await reopen).status()).toBe(200);
  await expect(page.locator('#toolrun-record')).toContainText('SAVED TOOL RUN · IMMUTABLE');
  await expect(page.locator('#toolrun-record')).toContainText(record.fingerprint);
  await expect(page.locator('#toolrun-record svg.fad-figure')).toHaveCount(1);
  await expect(page.locator('#toolrun-record')).toContainText('nothing is recalculated');
  await expect(page.locator('#toolrun-record a[href^="/api/tool-runs/"][href$="/report"]')).toBeVisible();
  await testInfo.attach('tool-run-record',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});

  // The printable report serves from the stored record.
  const report=await page.request.get(`/api/tool-runs/${record.id}/report`);
  expect(report.status()).toBe(200);
  expect(await report.text()).toContain(record.fingerprint);

  // Back to the list; narrow width keeps the layout usable.
  await page.locator('#toolrun-back').click();
  await expect(page.locator('#toolruns-table')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
