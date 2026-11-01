const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.61: Codex's review of 0.99.59 (docs/CODEX_REVIEW_09959.md), R-85 and R-86. The update notice lists what is unsaved on the
// page and what the reload does to each item (never a blanket assurance) and follows editing; a save-and-reload is bound to the
// edit generation and the record it started from. Codex's two probes (tool-loss, late-edit-loss in the evidence) are repeated here.

async function upgradeServer(page,pattern='**/api/**'){
  await page.route(pattern,async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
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
// Holds the next PUT of the draft until release(); resolves `arrived` when the request has been sent.
async function holdDraftPut(page,id){
  let release,seen;const gate=new Promise(r=>release=r),arrived=new Promise(r=>seen=r);
  await page.route('**/api/drafts/'+id,async route=>{if(route.request().method()!=='PUT')return route.continue();seen();await gate;await route.continue();});
  return {arrived,release};
}

test('R-85: typed input in a standalone tool is named by the notice, never covered by a blanket assurance',async({page})=>{
  await page.goto('/#tools');await busy(page);await page.locator('[data-open-tool="level1"]').click();await busy(page);
  const field=page.locator('input[type=number]:visible').first();await field.fill('123');
  await upgradeServer(page,'**/api/health');await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toBeVisible();
  await expect(banner).not.toContainText('No unsaved work');                                                     // 0.99.59: "Nothing unsaved is open; reloading loses no work."
  await expect(banner).toContainText('inputs changed or selected in the Level 1');                             // 0.99.63 wording: tool forms by baseline
  await expect(banner).toContainText('not kept across a reload');
});

test('R-85: the notice follows editing: no unsaved work, then a dirty draft offers the save, then a comment being written is named',async({page,request})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Notice follows editing');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Followed draft');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('No unsaved work was found');
  await expect(page.locator('#update-save-reload')).toHaveCount(0);
  await tab(page,'Basis & revisions');await page.locator('#basis-equipment_tag').fill('V-7');                    // no new version event: the notice must refresh by itself
  await expect(banner).toContainText('unsaved edits to the saved draft');
  await expect(page.locator('#update-save-reload')).toBeVisible();
  await page.locator('#update-save-reload').click();await busy(page);await expect(page.locator('#home')).toBeVisible();  // clean save: reloads
});

test('R-86: edits typed during the save keep the page; a second save carries them; then the reload happens',async({page,request})=>{
  const draft=await draftWithEdit(page,request);
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');await expect(banner).toContainText('unsaved edits to the saved draft');
  const held=await holdDraftPut(page,draft.id);await marker(page);
  const saved=page.waitForResponse(r=>r.url().endsWith(`/api/drafts/${draft.id}`)&&r.request().method()==='PUT');
  await page.locator('#update-save-reload').click();await held.arrived;
  await page.locator('#basis-equipment_tag').fill('V-102 typed during save');held.release();
  expect((await saved).status()).toBe(200);
  await expect(page.locator('#status')).toContainText('kept here and not yet saved');                             // 0.99.59: reloaded, V-102 lost
  expect(await stillSamePage(page)).toBe(true);
  await expect(page.locator('#basis-equipment_tag')).toHaveValue('V-102 typed during save');
  let stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.revision).toBe(2);expect(stored.basis.equipment_tag).toBe('V-101 after the update');
  await expect(banner).toContainText('unsaved edits to the saved draft');await expect(page.locator('#update-save-reload')).toBeVisible();
  await page.unroute('**/api/drafts/'+draft.id);
  await page.locator('#update-save-reload').click();await busy(page);await expect(page.locator('#home')).toBeVisible();     // nothing typed this time: reloads
  stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.revision).toBe(3);expect(stored.basis.equipment_tag).toBe('V-102 typed during save');
});

test('R-86: moving away during the save keeps the page (no reload) and the save is reported',async({page,request})=>{
  const draft=await draftWithEdit(page,request);
  await upgradeServer(page);await tabVisible(page);
  await expect(page.locator('#update-save-reload')).toBeVisible();
  const held=await holdDraftPut(page,draft.id);await marker(page);
  page.once('dialog',d=>d.accept());                                                                              // "discard unsaved edits?" on leaving the dirty draft
  const saved=page.waitForResponse(r=>r.url().endsWith(`/api/drafts/${draft.id}`)&&r.request().method()==='PUT');
  await page.locator('#update-save-reload').click();await held.arrived;
  await page.locator('#go-home').click();await busy(page);await expect(page.locator('#home')).toBeVisible();
  held.release();expect((await saved).status()).toBe(200);
  await expect(page.locator('#status')).toContainText('you moved on during the save');                            // 0.99.59: reloaded regardless
  expect(await stillSamePage(page)).toBe(true);
  await expect(page.locator('#home')).toBeVisible();await expect(page.locator('#update-banner')).toBeVisible();
  const stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.revision).toBe(2);expect(stored.basis.equipment_tag).toBe('V-101 after the update');
});

test('a study reply names the newer server too (the study calls bypass the API wrapper)',async({page,request})=>{
  await openExample(page);
  await upgradeServer(page,'**/api/studies**');
  const list=page.waitForResponse(r=>/\/api\/studies\?/.test(r.url()));
  await tab(page,'Studies');await list;
  await expect(page.locator('#update-banner')).toBeVisible();
  await expect(page.locator('#update-banner')).toContainText(`updated to ${NEWER}`);
});
