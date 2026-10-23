const {test,expect}=require('./fixtures.cjs');

// 0.99.27 (EDR-H66): the assessment finder (catalog and deterministic search, no model call).
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
async function find(page,query){
  await page.goto('/');await busy(page);
  await page.locator('#home-finder-query').fill(query);await page.locator('#home-finder-go').click();
  await expect(page.locator('#finder-dialog')).toBeVisible();
  await expect(page.locator('#finder-count')).toBeVisible();
}

test('words only suggest facts; one question at a time; an unconfirmed fact never makes a match',async({page})=>{
  await find(page,'Crack near a vessel nozzle; I need remaining life');
  const s=page.locator('#finder-suggestions');
  await expect(s).toContainText('Component: Nozzle · confirm');await expect(s).toContainText('Objective: Remaining life · confirm');
  await expect(page.locator('#finder-component')).toHaveValue('');
  await expect(page.locator('.finder-result[data-label="match"]')).toHaveCount(0);
  await expect(page.locator('#finder-question')).toHaveAttribute('data-facet','component');
  await s.locator('[data-finder-confirm="component:nozzle"]').click();
  await expect(page.locator('#finder-component')).toHaveValue('nozzle');
  await expect(page.locator('#finder-question')).toHaveAttribute('data-facet','crack');
  // "I don't know" leaves the crack unknown and moves to the next question
  await page.locator('[data-finder-skip="crack"]').click();
  await expect(page.locator('#finder-question')).not.toHaveAttribute('data-facet','crack');
  await expect(page.locator('#finder-crack')).toHaveValue('');
  await expect(page.locator('.finder-result[data-label="match"]')).toHaveCount(0);
});

test('a through-wall crack with a remaining-life objective is an unsupported combination with its alternatives',async({page})=>{
  await find(page,'remaining life');
  await page.locator('#finder-crack').selectOption('through_wall');
  await expect(page.locator('#finder-crack')).toHaveValue('through_wall');
  await page.locator('#finder-objective').selectOption('remaining_life');
  const first=page.locator('.finder-result').first();
  await expect(first).toHaveAttribute('data-finder-result','restriction:through-wall-growth');
  await expect(first.locator('.chip')).toHaveText('Unsupported combination');
  await expect(first.locator('.finder-alternatives')).toContainText('Leak-before-break · 9.5.2');
  await expect(page.locator('[data-finder-result="tool:remaining"]')).toHaveCount(0);
  await expect(page.locator('[data-finder-result="tool:growth"]')).toHaveCount(0);
});

test('a route opens the start dialog; facts the finder did not establish are checked before Start; provenance is recorded',async({page})=>{
  await find(page,'KCSCLE1');
  await expect(page.locator('#finder-count')).toContainText('exact identifier');
  const card=page.locator('[data-finder-result="route:cyl_long_surface:cylinder-longitudinal-surface-crack-semi-elliptical"]');
  await expect(card.locator('.chip')).toHaveText('Needs information');
  await expect(card).toContainText('KCSCLE1');
  await card.locator('[data-finder-start]').click();
  await expect(page.locator('#start-dialog')).toBeVisible();
  const note=page.locator('#start-finder-note');
  await expect(note).toContainText('From the assessment finder');await expect(note).toContainText('surface');await expect(note).toContainText('weld joint');
  await expect(note).toContainText('No numbers carry over');
  await expect(page.locator('#ns-surface')).toHaveClass(/finder-confirm/);
  await expect(page.locator('#start-dialog input[name="start-route"]:checked')).toHaveValue('cyl_long_surface');
  if(await page.locator('#start-new-project').count())await page.locator('#start-new-project').fill('Finder project');
  await page.locator('#start-title-input').fill('Finder start');
  await expect(page.locator('#start-submit')).toBeDisabled();
  await page.locator('#start-finder-confirm').check();
  await expect(page.locator('#start-submit')).toBeEnabled();
  await page.locator('#start-submit').click();await busy(page);
  await expect(page.locator('#workspace-view')).toBeVisible();
  const pending=await page.evaluate(()=>JSON.parse(localStorage.getItem('ffs-new-assessment')));
  expect(JSON.stringify(pending)).toContain('Found with the assessment finder (catalog 1.0.0, route:cyl_long_surface:');
  // no example values carried: the geometry starts blank
  await expect(page.locator('#inside_radius')).toHaveValue('');
});

test('a calculator tool opens blank from Home, with nothing saved',async({page})=>{
  await find(page,'charpy');
  const card=page.locator('[data-finder-result="tool:charpy"]');
  await expect(card.locator('.chip')).toHaveText('Tool only');
  await card.locator('[data-finder-tool="charpy"]').click();await busy(page);
  await expect(page.locator('#workspace-view')).toBeVisible();
  await expect(page.locator('[data-tab="charpy"]')).toHaveAttribute('aria-selected','true');
  await expect(page.locator('#assessment-title')).toHaveText('Calculator tools');
  expect(await page.evaluate(()=>fetch('/api/drafts').then(r=>r.json()).then(d=>(d.items||d).length))).toBe(0);
});

test('a late search answer never overwrites a newer description',async({page})=>{
  let first=true;
  await page.route('**/api/finder/search',async route=>{
    const body=route.request().postDataJSON();
    if(first&&body.query==='plate'){first=false;await new Promise(r=>setTimeout(r,1500));}
    await route.continue();
  });
  await page.goto('/');await busy(page);
  await page.locator('#home-finder-query').fill('plate');await page.locator('#home-finder-go').click();
  await page.locator('#finder-query').fill('bolt');
  await expect(page.locator('.finder-result').first()).toContainText('Bolt');
  await page.waitForTimeout(1800);
  await expect(page.locator('.finder-result').first()).toContainText('Bolt');
  await expect(page.locator('#finder-query')).toHaveValue('bolt');
});
