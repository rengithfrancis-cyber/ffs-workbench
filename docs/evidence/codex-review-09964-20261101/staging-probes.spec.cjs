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
  await openExample(page,'demethanizer-cd1-1');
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

test('independent: primary-profile staging is omitted and lost by save-reload',async({page,request})=>{
 const draft=await draftWithEdit(page,request);
 await tab(page,'Assessment');await page.locator('#profile-open').click();
 await page.locator('#profile-points').fill('0 33000\n0.2 31800\n0.4 30700\n0.6 29700\n0.8 28800\n1 28000');
 await page.locator('#profile-source').fill('UNAPPLIED FEA PROFILE');
 await upgradeServer(page);await tabVisible(page);
 await expect(page.locator('#update-banner .update-unsaved li')).toHaveCount(1);
 await expect(page.locator('#update-banner')).toContainText('unsaved edits to the saved draft');
 await page.screenshot({path:'profile-banner.png',fullPage:true});
 const saved=page.waitForResponse(r=>r.url().endsWith(`/api/drafts/${draft.id}`)&&r.request().method()==='PUT');
 await page.locator('#update-save-reload').click();expect((await saved).status()).toBe(200);
 await expect(page.locator('#home')).toBeVisible();
 const stored=await(await request.get(`/api/drafts/${draft.id}`)).json();
 expect(JSON.stringify(stored)).not.toContain('UNAPPLIED FEA PROFILE');
 await page.locator(`[data-draft="${draft.id}"]`).click();await busy(page);
 await tab(page,'Assessment');await page.locator('#profile-open').click();
 await expect(page.locator('#profile-points')).toHaveValue('');
 await expect(page.locator('#profile-source')).toHaveValue('');
});
test('independent: untouched library form triggers staged-entry warning',async({page})=>{
 await page.goto('/');await busy(page);
 await page.locator('#open-development').click();await page.locator('[data-devtab="materials"]').click();
 await expect(page.locator('#mat-name')).toHaveValue('');
 await upgradeServer(page);await tabVisible(page);
 await expect(page.locator('#update-banner')).toContainText('a reference-library entry being entered');
});
test('independent: Charpy helper inputs omitted beside a dirty draft',async({page})=>{
 await draftWithEdit(page);
 await tab(page,'Material & stress');await page.locator('#ss-cv').fill('23.456');
 await upgradeServer(page);await tabVisible(page);
 await expect(page.locator('#update-banner .update-unsaved li')).toHaveCount(1);
 await expect(page.locator('#update-banner')).toContainText('unsaved edits to the saved draft');
 await page.screenshot({path:'charpy-banner.png',fullPage:true});
});
