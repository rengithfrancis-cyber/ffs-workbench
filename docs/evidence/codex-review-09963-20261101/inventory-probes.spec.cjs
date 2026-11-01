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

test('independent: measured helper entries are lost by save and reload but omitted from warning',async({page,request})=>{
 const draft=await draftWithEdit(page,request);
 await tab(page,'Assessment');
 await page.locator('#characterization-summary').click();
 await page.locator('#char-measured_length').fill('12.345');
 await page.locator('#char-source').fill('UNAPPLIED INSPECTION MEASUREMENTS');
 await page.locator('#char-source').blur();
 await upgradeServer(page);await tabVisible(page);
 const banner=page.locator('#update-banner');
 await expect(banner).toContainText('unsaved edits to the saved draft');
 await expect(banner.locator('.update-unsaved li')).toHaveCount(1);
 await page.screenshot({path:'helper-banner.png',fullPage:true});
 const saved=page.waitForResponse(r=>r.url().endsWith(`/api/drafts/${draft.id}`)&&r.request().method()==='PUT');
 await page.locator('#update-save-reload').click();
 expect((await saved).status()).toBe(200);
 await expect(page.locator('#home')).toBeVisible();
 const stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
 expect(JSON.stringify(stored)).not.toContain('UNAPPLIED INSPECTION MEASUREMENTS');
 expect(stored.calculation.characterization?.measured_length).not.toBe(12.345);
});
const tools=['level1','growth','charpy','estimation','laws','coa','lbb','infinite','longitudinal','throughwall','circumferential','ring','plate','hole','embedded','sphere','nozzle','bar','fillet','weightfn','stressanalysis'];
for(const tool of tools)test('independent form inventory '+tool,async({page})=>{
 await page.goto('/#tools');await busy(page);
 await page.locator(`[data-open-tool="${tool}"]`).click();await busy(page);
 await page.locator('#view input[type=number]:visible').first().fill('123.456');
 await upgradeServer(page);await tabVisible(page);
 await expect(page.locator('#update-banner')).toContainText('inputs changed or selected in the');
 await expect(page.locator('#update-banner')).not.toContainText('No unsaved work');
 const label=await page.locator(`[data-tab="${tool}"]`).textContent();
 await tab(page,tool==='level1'?'Circumferential crack':'Level 1 screening · 9.4.2');
 await expect(page.locator('#update-banner')).toContainText(label.trim()+' calculator');
});
