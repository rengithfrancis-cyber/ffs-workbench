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

test('button-applied properties during save can be lost',async({page,request})=>{
 const draft=await draftWithEdit(page,request);await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('supplied');await tab(page,'Basis & revisions');
 await upgradeServer(page);await tabVisible(page);const held=await holdDraftPut(page,draft.id);await marker(page);
 await page.locator('#update-save-reload').click();await held.arrived;
 await tab(page,'Material & stress');await page.locator('#example-properties').click();await expect(page.locator('#material-mode')).not.toHaveValue('supplied');await tab(page,'Basis & revisions');held.release();
 await expect(page.locator('#home')).toBeVisible();expect(await stillSamePage(page)).toBe(false);
 const stored=await (await request.get(`/api/drafts/${draft.id}`)).json();expect(stored.calculation.material.mode).toBe('supplied');
});
