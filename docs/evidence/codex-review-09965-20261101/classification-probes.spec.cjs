const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.65: Codex's closure review of 0.99.64 (docs/CODEX_REVIEW_09964.md), R-85 again. The notice still took a touched workspace tab
// as covered by a dirty draft unless the control carried a narrow helper flag, so staged primary-profile points and source, Charpy
// helper entries and the DOM-only first-order stress entries were omitted (and the profile was lost by Save-and-reload), while an
// untouched library form raised a warning. Every edited control is now classified by what its edit changed (carried by the draft
// save, held by a staging owner's state, or held only by the control); nothing is inferred from the tab. Codex's probes, inverted.

async function upgradeServer(page){
  await page.route('**/api/**',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
}
const tabVisible=page=>page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
const items=page=>page.locator('#update-banner .update-unsaved li');
async function draftWithEdit(page,example='sample-9-5'){
  await openExample(page,example);
  if(example==='sample-9-5'){await tab(page,'Material & stress');await page.locator('#example-properties').click();}
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Staged work notice drafts');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Draft with staged work');
  const created=page.waitForResponse(r=>r.url().endsWith('/api/drafts')&&r.request().method()==='POST');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  const draft=await (await created).json();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Basis & revisions');await page.locator('#basis-equipment_tag').fill('V-101 after the update');
  return draft;
}

const fs=require('node:fs'),path=require('node:path');
const BODY=JSON.parse(fs.readFileSync(path.join(__dirname,'../../docs/evidence/codex-review-09952-20261028/constraint-request.json'),'utf8'));
for(const which of ['name','state'])test('independent review '+which+' edit silently classified as staged',async({page,request})=>{
 const a=await request.post('/api/assessments',{data:{...BODY,name:'Unsubmitted review choice'}});expect(a.status()).toBe(201);const record=await a.json();
 await page.goto('/');await busy(page);
 await page.locator(`#history [data-snapshot="${record.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
 await expect(page.locator('#review-card')).toHaveAttribute('data-id',record.id);
 if(which==='name')await page.locator('#review-name').fill('UNSAVED REVIEWER');
 else await page.locator('#review-state').selectOption('accepted');
 await upgradeServer(page);await tabVisible(page);
 await expect(page.locator('#update-banner')).toContainText('No unsaved work was found');
 await page.screenshot({path:`review-${which}-banner.png`,fullPage:true});
 await page.locator('#update-reload').click();await busy(page);await expect(page.locator('#home')).toBeVisible();
 await page.locator(`#history [data-snapshot="${record.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
 if(which==='name')await expect(page.locator('#review-name')).toHaveValue('');
 else await expect(page.locator('#review-state')).not.toHaveValue('accepted');
});
test('independent profile choice omitted when only x basis changes',async({page})=>{
 await draftWithEdit(page,'demethanizer-cd1-1');await tab(page,'Assessment');await page.locator('#profile-open').click();
 await page.locator('#profile-x-basis').selectOption('distance');
 await upgradeServer(page);await tabVisible(page);
 await expect(items(page)).toHaveCount(1);
 await expect(page.locator('#update-banner')).toContainText('unsaved edits to the saved draft');
 await expect(page.locator('#update-save-reload')).toHaveText('Save the draft and reload');
});
test('independent control: mixed DOM-only and calculator-state edits remain separately warned',async({page})=>{
 await page.goto('/#tools');await busy(page);await page.locator('[data-open-tool="throughwall"]').click();await busy(page);
 await page.locator('#tw-loading').selectOption('membrane_bending');
 await page.locator('[data-linear="tw"][data-linear-i="0"]').fill('24680');
 await page.locator('#tw-inside_radius').fill('123');
 await upgradeServer(page);await tabVisible(page);
 await expect(page.locator('#update-banner')).toContainText('first-order stress entries');
 await expect(page.locator('#update-banner')).toContainText('inputs changed or selected in the Through-wall');
 await page.locator('[data-linear-apply="tw"]').click();
 await expect(page.locator('#tw-membrane_stress')).toHaveValue('24680');
 await expect(page.locator('#update-banner')).not.toContainText('first-order stress entries');
 await expect(page.locator('#update-banner')).toContainText('inputs changed or selected in the Through-wall');
});
