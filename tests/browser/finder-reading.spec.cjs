const {test,expect}=require('./fixtures.cjs');

// 0.99.29 (EDR-H68): "Read my description" in the assessment finder. The browser server runs without a model, so the catalog's
// interpretation status and the model's answers are supplied here; the server side is tested in tests/test_finder_interpretation.py.
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const QUERY='Crack near a vessel nozzle; I need remaining life';
async function enable(page){
  await page.route('**/api/finder',async route=>{const r=await route.fetch();const body=await r.json();
    await route.fulfill({response:r,json:{...body,interpretation:{enabled:true,model:'test.model-v1',prompt_version:'finder-interpret-1.0.0'}}});});
}
const reading=(over={})=>({version:'1.0.0',prompt_version:'finder-interpret-1.0.0',model:'test.model-v1',available:true,dropped:0,
  proposals:[{facet:'component',value:'nozzle',label:'Nozzle',evidence:'vessel nozzle'},{facet:'objective',value:'remaining_life',label:'Remaining life',evidence:'remaining life'}],
  conflicts:[],question:{facet:'crack',question:'Does the crack break one surface, go through the wall, sit below the surface, or start at a nozzle corner?'},
  usage:{input_tokens:400,output_tokens:60,latency_ms:900},note:'Proposed from your words by a language model and not yet confirmed.',...over});
async function open(page){
  await page.goto('/');await busy(page);
  await page.locator('#home-finder-query').fill(QUERY);await page.locator('#home-finder-go').click();
  await expect(page.locator('#finder-count')).toBeVisible();
}

test('without a model there is no reading button and search works',async({page})=>{
  await open(page);
  await expect(page.locator('#finder-read')).toHaveCount(0);
  await expect(page.locator('#finder-suggestions')).toContainText('Component: Nozzle');
});

test('model proposals show the user\'s words and count only when confirmed',async({page})=>{
  await enable(page);
  let body=null;
  await page.route('**/api/finder/interpret',async route=>{body=route.request().postDataJSON();await route.fulfill({json:reading()});});
  await open(page);
  await page.locator('#finder-read').click();
  const box=page.locator('#finder-reading');
  await expect(box).toContainText('Proposed from your words by a language model (test.model-v1), not yet confirmed');
  await expect(box.locator('[data-finder-model-confirm="component:nozzle"]')).toContainText('“vessel nozzle”');
  expect(body).toEqual({query:QUERY,facts:{}});
  await expect(page.locator('#finder-component')).toHaveValue('');
  await expect(page.locator('.finder-result[data-label="match"]')).toHaveCount(0);
  await expect(page.locator('#finder-question')).toHaveAttribute('data-facet','crack');   // the model's question, in the catalog's words
  await box.locator('[data-finder-model-confirm="component:nozzle"]').click();
  await expect(page.locator('#finder-component')).toHaveValue('nozzle');
  await expect(page.locator('[data-finder-model-confirm="component:nozzle"]')).toHaveCount(0);
  await expect(page.locator('[data-finder-model-confirm="objective:remaining_life"]')).toBeVisible();
});

test('conflicts are questions, and a refusal keeps search working',async({page})=>{
  await enable(page);
  let answer=reading({proposals:[],conflicts:[{facet:'surface',values:['inside','outside'],question:'Is the crack on the inside or the outside surface?'}],question:null});
  await page.route('**/api/finder/interpret',route=>route.fulfill({json:answer}));
  await open(page);
  await page.locator('#finder-read').click();
  await expect(page.locator('#finder-reading [data-finder-conflict="surface"]')).toContainText('Inside surface or Outside surface');
  answer={version:'1.0.0',prompt_version:'finder-interpret-1.0.0',model:'test.model-v1',available:false,reason:'budget',message:"This month's limit for description reading has been reached; search, filters and questions work as usual."};
  await page.locator('#finder-read').click();
  await expect(page.locator('#finder-reading')).toHaveAttribute('data-reason','budget');
  await expect(page.locator('.finder-result').first()).toBeVisible();
  await expect(page.locator('#finder-suggestions')).toContainText('Component: Nozzle');
});

test('a reading that arrives after the description changed is discarded',async({page})=>{
  await enable(page);
  let release,done;const held=new Promise(r=>release=r),fulfilled=new Promise(r=>done=r);
  await page.route('**/api/finder/interpret',async route=>{await held;await route.fulfill({json:reading()});done();});
  await open(page);
  await page.locator('#finder-read').click();
  await expect(page.locator('#finder-reading')).toContainText('Reading your description');
  await page.locator('#finder-query').fill('circumferential crack in a pipe');
  await expect(page.locator('#finder-reading')).toHaveCount(0);
  release();await fulfilled;
  await expect(page.locator('#finder-count')).toBeVisible();
  await page.waitForTimeout(300);   // the late answer has been delivered; it must not appear
  await expect(page.locator('#finder-reading')).toHaveCount(0);
  await expect(page.locator('[data-finder-model-confirm]')).toHaveCount(0);
});

test('a start from confirmed model proposals records the model and prompt in the selection reason',async({page})=>{
  await enable(page);
  await page.route('**/api/finder/interpret',route=>route.fulfill({json:reading({proposals:[{facet:'component',value:'cylinder',label:'Cylinder or pipe',evidence:'pipe'}],question:null})}));
  await page.goto('/');await busy(page);
  await page.locator('#home-finder-query').fill('longitudinal crack in a pipe');await page.locator('#home-finder-go').click();
  await expect(page.locator('#finder-count')).toBeVisible();
  await page.locator('#finder-read').click();
  await page.locator('[data-finder-model-confirm="component:cylinder"]').click();
  await expect(page.locator('#finder-component')).toHaveValue('cylinder');
  await page.locator('#finder-query').fill('KCSCLE1');
  const card=page.locator('[data-finder-result="route:cyl_long_surface:cylinder-longitudinal-surface-crack-semi-elliptical"]');
  await card.locator('[data-finder-start]').click();
  await expect(page.locator('#start-dialog')).toBeVisible();
  if(await page.locator('#start-new-project').count())await page.locator('#start-new-project').fill('Finder project');
  await page.locator('#start-title-input').fill('Finder model start');
  await page.locator('#start-finder-confirm').check();
  await page.locator('#start-submit').click();await busy(page);
  const pending=await page.evaluate(()=>JSON.parse(localStorage.getItem('ffs-new-assessment')));
  expect(JSON.stringify(pending)).toContain('proposed from the description by test.model-v1 (prompt finder-interpret-1.0.0) and confirmed by the user');
});
