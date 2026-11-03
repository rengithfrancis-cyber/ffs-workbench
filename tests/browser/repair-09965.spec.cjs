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

test('R-85: primary-profile points and source not yet applied are listed beside the dirty draft; the save button says they are lost',async({page,request})=>{
  const draft=await draftWithEdit(page,'demethanizer-cd1-1');
  await tab(page,'Assessment');await page.locator('#profile-open').click();
  await page.locator('#profile-points').fill('0 33000\n0.2 31800\n0.4 30700\n0.6 29700\n0.8 28800\n1 28000');
  await page.locator('#profile-source').fill('UNAPPLIED FEA PROFILE');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('unsaved edits to the saved draft');
  await expect(banner).toContainText('primary-stress profile points, source or choices (9B.2.2.3) not yet applied');    // 0.99.64: only the draft item (0.99.66 wording)
  await expect(banner).toContainText('not part of the draft; lost on reload unless fitted and applied first');
  await expect(items(page)).toHaveCount(2);
  await expect(page.locator('#update-save-reload')).toHaveText('Save the draft and reload (the other listed work is lost)');  // the consequence is on the button
  const saved=page.waitForResponse(r=>r.url().endsWith(`/api/drafts/${draft.id}`)&&r.request().method()==='PUT');
  await page.locator('#update-save-reload').click();expect((await saved).status()).toBe(200);
  await busy(page);await expect(page.locator('#home')).toBeVisible();
  const stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.basis.equipment_tag).toBe('V-101 after the update');expect(JSON.stringify(stored)).not.toContain('UNAPPLIED FEA PROFILE');   // as warned: the draft, not the staging
});

test('R-85: Charpy helper entries beside a dirty draft are listed, with their fate',async({page})=>{
  await draftWithEdit(page);
  await tab(page,'Material & stress');await page.locator('#toughness-helper-details summary').click();await page.locator('#ss-cv').fill('23.456');   // 0.99.72: the helpers are folded
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('unsaved edits to the saved draft');
  await expect(banner).toContainText('Charpy and temperature helper entries (9F.1–9F.4, T_local) not in the assessment');     // 0.99.64: absent
  await expect(banner).toContainText('not part of the draft');
  await expect(items(page)).toHaveCount(2);
});

test('R-85: an untouched library form is not a warning; an entry typed into it is',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#open-development').click();await page.locator('[data-devtab="materials"]').click();
  await expect(page.locator('#mat-name')).toHaveValue('');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('No unsaved work was found');                                                          // 0.99.64: "a reference-library entry being entered"
  await page.locator('#mat-name').fill('SA-516 Grade 70, typed');
  await expect(banner).toContainText('a reference-library entry being entered');
  await expect(items(page)).toHaveCount(1);
});

test('R-85: first-order stress entries held only by their controls are listed until the button uses them',async({page})=>{
  await page.goto('/#tools');await busy(page);
  await page.locator('[data-open-tool="throughwall"]').click();await busy(page);
  await page.locator('#tw-loading').selectOption('membrane_bending');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toContainText('inputs changed or selected in the Through-wall');                                     // the loading choice, by baseline
  await expect(items(page)).toHaveCount(1);
  await page.locator('[data-linear="tw"][data-linear-i="0"]').fill('25000');
  await expect(banner).toContainText('first-order stress entries (σ0, σ1) not yet used');                                   // 0.99.64: covered by the tab
  await expect(banner).toContainText('lost on reload unless “Use σ0 + σ1·x/t” is clicked first');
  await expect(items(page)).toHaveCount(2);
  await page.locator('[data-linear-apply="tw"]').click();
  await expect(page.locator('#tw-membrane_stress')).toHaveValue('25000');
  await expect(banner).not.toContainText('first-order stress entries');                                                     // used: the form carries them now
  await expect(items(page)).toHaveCount(1);
});

test('R-85 control: a clean draft with helpers opened and left untouched reports no unsaved work',async({page})=>{
  await openExample(page,'demethanizer-cd1-1');
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Untouched helpers');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Clean draft');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Assessment');await page.locator('#profile-open').click();await expect(page.locator('#profile-points')).toBeVisible();
  await tab(page,'Material & stress');await page.locator('#toughness-helper-details summary').click();await expect(page.locator('#ss-cv')).toBeVisible();   // 0.99.72: opened, left untouched
  await upgradeServer(page);await tabVisible(page);
  await expect(page.locator('#update-banner')).toContainText('No unsaved work was found');
});
