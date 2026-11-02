const {test,expect,openExample,tab}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.66: Codex's closure review of 0.99.65 (docs/CODEX_REVIEW_09965.md), R-85 again. An edit classified as "staged" was skipped by the
// ledger on the assumption that the owner's notice predicate covered every field; the review predicate checked notes and dispositions
// only, the profile predicate text, source and result only, so a reviewer name, a review outcome or the profile x-column choice got
// "No unsaved work was found" and was lost on reload. Each in-place owner now compares its complete editable state with the baseline
// taken when its object was first seen, and a staged record is listed whenever its owner still differs. Codex's probes, inverted.

async function upgradeServer(page){
  await page.route('**/api/**',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
}
const tabVisible=page=>page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
const items=page=>page.locator('#update-banner .update-unsaved li');
const BODY=JSON.parse(fs.readFileSync(path.join(__dirname,'../../docs/evidence/codex-review-09952-20261028/constraint-request.json'),'utf8'));
async function savedRecordReviewCard(page,request,name){
  const a=await request.post('/api/assessments',{data:{...BODY,name}});expect(a.status()).toBe(201);const record=await a.json();
  await page.goto('/');await busy(page);
  await page.locator(`#history [data-snapshot="${record.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
  await expect(page.locator('#review-card')).toHaveAttribute('data-id',record.id);
  return record;
}

test('R-85: a reviewer name typed on a saved record is listed; clearing it back reports no unsaved work again',async({page,request})=>{
  await savedRecordReviewCard(page,request,'Reviewer name notice');
  await page.locator('#review-name').fill('UNSAVED REVIEWER');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).not.toContainText('No unsaved work');                                                     // 0.99.65: "No unsaved work was found"
  await expect(banner).toContainText('a review event being entered');
  await expect(banner).toContainText('lost on reload unless it is recorded first');
  await expect(items(page)).toHaveCount(1);
  await page.locator('#review-name').fill('');                                                                   // back to the baseline: nothing to lose
  await expect(banner).toContainText('No unsaved work was found');
});

test('R-85: a review outcome chosen and not recorded is listed; recording it clears the item; an issuance choice is then listed',async({page,request})=>{
  await savedRecordReviewCard(page,request,'Review outcome notice');
  await page.locator('#review-state').selectOption('accepted');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('a review event being entered');                                           // 0.99.65: "No unsaved work was found"
  await expect(banner).not.toContainText('No unsaved work');
  await page.locator('#review-name').fill('Closure reviewer');await page.locator('#review-role').selectOption('approver');
  for(const sel of await page.locator('[data-dispo]').all())await sel.selectOption('justified');                 // acceptance needs every open flag dispositioned
  for(const el of await page.locator('[data-dispo-note]').all())await el.fill('Fixture evidence for the notice test');
  await page.locator('#review-submit').click();
  await expect(page.locator('#status')).toContainText('Review recorded');
  await expect(banner).not.toContainText('a review event being entered');                                        // recorded: the draft is back at its baseline
  const conclusion=page.locator('#issuance-conclusion');await expect(conclusion).toBeVisible();
  const values=await conclusion.locator('option').evaluateAll(o=>o.map(x=>x.value));
  await conclusion.selectOption(values.find(v=>v!=='fit_with_conditions'));                                      // a choice only, no text typed
  await expect(banner).toContainText('an issuance being entered');
  await expect(banner).toContainText('lost on reload unless it is issued first');
});

test('R-85: the profile x-column choice alone is listed beside the dirty draft, and the save button names the loss',async({page})=>{
  await openExample(page,'demethanizer-cd1-1');
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Profile choice notice');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Draft with a profile choice');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Basis & revisions');await page.locator('#basis-equipment_tag').fill('V-101 after the update');
  await tab(page,'Assessment');await page.locator('#profile-open').click();
  await page.locator('#profile-x-basis').selectOption('distance');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('unsaved edits to the saved draft');
  await expect(banner).toContainText('primary-stress profile points, source or choices (9B.2.2.3) not yet applied');   // 0.99.65: the draft item only
  await expect(items(page)).toHaveCount(2);
  await expect(page.locator('#update-save-reload')).toHaveText('Save the draft and reload (the other listed work is lost)');
  await page.locator('#profile-x-basis').selectOption('x_over_t');                                               // back to the baseline
  await expect(items(page)).toHaveCount(1);
  await expect(page.locator('#update-save-reload')).toHaveText('Save the draft and reload');
});
