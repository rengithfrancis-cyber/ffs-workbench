const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.64: Codex's closure review of 0.99.63 (docs/CODEX_REVIEW_09963.md), R-85 again. Staged helper work that the draft does not save
// (measured-flaw entries not yet applied, multiple-flaw rows not yet grouped, policy edits, a library entry) was absent from the update
// notice when a draft was dirty, because a touched tab was taken as covered by the draft save. Codex's probe is repeated inverted.

async function upgradeServer(page){
  await page.route('**/api/**',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
}
const tabVisible=page=>page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
async function draftWithEdit(page){
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Helper notice drafts');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Draft with staged helper entries');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Basis & revisions');await page.locator('#basis-equipment_tag').fill('V-101 after the update');
}
const items=page=>page.locator('#update-banner .update-unsaved li');

test('R-85: measured-flaw entries not yet applied are listed beside the dirty draft, with their fate',async({page})=>{
  await draftWithEdit(page);await tab(page,'Assessment');
  await page.locator('#characterization-summary').click();
  await page.locator('#char-measured_length').fill('12.345');await page.locator('#char-source').fill('UNAPPLIED INSPECTION MEASUREMENTS');await page.locator('#char-source').blur();
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('unsaved edits to the saved draft');
  await expect(banner).toContainText('measured-flaw entries (9.3.6) not yet applied');                              // 0.99.63: absent
  await expect(banner).toContainText('not part of the draft; lost on reload unless applied first');
  await expect(items(page)).toHaveCount(2);
});

test('R-85: the same helper with a pending new assessment is listed beside the kept assessment',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Helper notice pending');
  await page.locator('#start-title-input').fill('Pending with helper');await page.locator('#start-submit').click();await busy(page);
  await page.locator('#characterization-summary').click();
  await page.locator('#char-measured_length').fill('2.5');await page.locator('#char-source').fill('Field report 12');await page.locator('#char-source').blur();
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('the unsaved new assessment');await expect(banner).toContainText('kept in this browser');
  await expect(banner).toContainText('measured-flaw entries (9.3.6) not yet applied');
});

test('R-85: a multiple-flaw row added and not grouped is listed',async({page})=>{
  await draftWithEdit(page);await tab(page,'Assessment');
  await page.locator('#characterization-summary').click();await page.locator('#multiple-flaws summary').click();
  await page.locator('#flaw-add').click();await page.locator('[data-flaw-row="0"][data-flaw-key="length"]').fill('3');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('multiple-flaw rows (9.3.6.5) not yet grouped and used');
  await expect(banner).toContainText('unsaved edits to the saved draft');
});

test('R-85: policy edits on the verification pages are listed, and saving them clears the item',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#open-development').click();await page.locator('[data-devtab="policy"]').click();
  await page.locator('#policy-name').fill('Company procedure, edited');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('policy edits not yet saved as a revision');
  await expect(banner).not.toContainText('inputs typed or selected in the verification pages');                  // the named item covers the typed one
  await page.locator('#policy-save').click();await busy(page);
  await expect(banner).not.toContainText('policy edits not yet saved');
});
