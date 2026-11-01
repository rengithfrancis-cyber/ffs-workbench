const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.62: Codex's repair review of 0.99.61 (docs/CODEX_REVIEW_09961.md), R-86 again. A button-driven change (applying the example's
// property methods) during "Save the draft and reload" was not counted by the input-event generation, and leaving a tab and returning
// left the navigation stamp equal, so the reload discarded the change. Every assessment change now advances the edit generation
// (invalidate) and every render advances a monotonic navigation epoch. Codex's probe is repeated here with inverted assertions.

async function upgradeServer(page){
  await page.route('**/api/**',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
}
const tabVisible=page=>page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
const marker=page=>page.evaluate(()=>{window.__notReloaded=true;});
const stillSamePage=page=>page.evaluate(()=>window.__notReloaded===true);
async function draftWithEdit(page,request){
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Update notice drafts');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Draft edited during the update');
  const created=page.waitForResponse(r=>r.url().endsWith('/api/drafts')&&r.request().method()==='POST');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  const draft=await (await created).json();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Basis & revisions');await page.locator('#basis-equipment_tag').fill('V-101 after the update');
  return draft;
}
async function holdDraftPut(page,id){
  let release,seen;const gate=new Promise(r=>release=r),arrived=new Promise(r=>seen=r);
  await page.route('**/api/drafts/'+id,async route=>{if(route.request().method()!=='PUT')return route.continue();seen();await gate;await route.continue();});
  return {arrived,release};
}

test('R-86: a button-applied change during the save keeps the page; the second save carries it; then the reload happens',async({page,request})=>{
  const draft=await draftWithEdit(page,request);
  await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('supplied');await tab(page,'Basis & revisions');
  await upgradeServer(page);await tabVisible(page);
  const held=await holdDraftPut(page,draft.id);await marker(page);
  const saved=page.waitForResponse(r=>r.url().endsWith(`/api/drafts/${draft.id}`)&&r.request().method()==='PUT');
  await page.locator('#update-save-reload').click();await held.arrived;
  await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await expect(page.locator('#material-mode')).not.toHaveValue('supplied');
  await tab(page,'Basis & revisions');held.release();
  expect((await saved).status()).toBe(200);
  await expect(page.locator('#status')).toContainText('kept here and not yet saved');                             // 0.99.61: reloaded, the applied method lost
  expect(await stillSamePage(page)).toBe(true);
  let stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.revision).toBe(2);expect(stored.calculation.material.mode).toBe('supplied');
  await expect(page.locator('#update-save-reload')).toBeVisible();
  await page.unroute('**/api/drafts/'+draft.id);
  await page.locator('#update-save-reload').click();await busy(page);await expect(page.locator('#home')).toBeVisible();     // nothing changed this time: reloads
  stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.revision).toBe(3);expect(stored.calculation.material.mode).not.toBe('supplied');
});

test('R-86: leaving a tab and returning during the save, with no change, still keeps the page',async({page,request})=>{
  const draft=await draftWithEdit(page,request);
  await upgradeServer(page);await tabVisible(page);
  const held=await holdDraftPut(page,draft.id);await marker(page);
  const saved=page.waitForResponse(r=>r.url().endsWith(`/api/drafts/${draft.id}`)&&r.request().method()==='PUT');
  await page.locator('#update-save-reload').click();await held.arrived;
  await tab(page,'Material & stress');await tab(page,'Basis & revisions');held.release();
  expect((await saved).status()).toBe(200);
  await expect(page.locator('#status')).toContainText('you moved on during the save');                            // 0.99.61: the equal stamp reloaded
  expect(await stillSamePage(page)).toBe(true);
  const stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.revision).toBe(2);expect(stored.basis.equipment_tag).toBe('V-101 after the update');
  await expect(page.locator('#update-reload')).toBeVisible();                                                     // the user reloads when ready
});
