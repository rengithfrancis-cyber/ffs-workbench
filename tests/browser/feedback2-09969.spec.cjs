const {test,expect,openExample,tab,walkToRun}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
// A general (generic) saved draft: a Learn sample completed and run, as own-workflow.spec does (0.99.58 shared walk).
const SAMPLES=require('../../backend/ffs/data/samples.json').samples;
async function genericDraft(page,code='FW-1'){
  const id=SAMPLES.find(s=>s.code===code).id;
  await page.goto('/');await busy(page);
  await page.locator('#nav-learn').click();await page.locator(`[data-sample="${id}"]`).click();await page.locator('#start-submit').click();await busy(page);
  await walkToRun(page,`feedback2 ${id}`);await busy(page);
  await expect(page.locator('#draft-status')).toContainText('Draft revision');
}

// 0.99.69: owner feedback round 2 (docs/USER_FEEDBACK_2_ACTION_PLAN.md, F2-1 and F2-3c). Users saw the Assessment tab ask for the
// material and the Material & stress tab ask again. A value the workbench already holds is now shown as derived, not asked a second
// time: the Annex 9F specified minimum yield (every method that reads it), the Annex 9D base-material yield and the upper-shelf cap.
// Each has a one-click override; the input keeps its id underneath, so the 0.99.49–0.99.51 follow-until-entered contracts still hold.

const derived=(page,key)=>page.locator(`#derived-${key}`);

test('F2-1: the 9F specified minimum yield is shown as the Assessment yield, not asked again; the override reveals the input and entering unlinks it',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('[data-material-select="tref_method"]').selectOption('charpy_exemption');
  await expect(derived(page,'specified_yield')).toContainText('the Assessment yield strength');                   // 0.99.68: a second yield input
  await expect(derived(page,'specified_yield')).toContainText('enter it only if it differs');
  await expect(page.locator('#property-specified_yield')).toBeHidden();
  await page.locator('#property-material-reference_source').fill('Curve A plate (test)');await page.locator('#property-material-reference_source').dispatchEvent('input');
  await page.locator('#property-material-applicability_note').fill('Ferritic (test)');await page.locator('#property-material-applicability_note').dispatchEvent('input');
  await expect(page.locator('#material-preview')).toContainText(/Kmat = \d/);                                    // 0.99.70: the toughness resolves from the derived value (Codex: a numeric assertion)
  await page.locator('[data-reveal-field="specified_yield"]').click();
  await expect(page.locator('#property-specified_yield')).toBeVisible();
  await expect(page.locator('#property-specified_yield-note')).toContainText('Prefilled from the Assessment yield strength');
  await page.locator('#property-specified_yield').fill('38000');await page.locator('#property-specified_yield').dispatchEvent('input');
  await expect(page.locator('#property-specified_yield-note')).toContainText('Entered');
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(page.locator('#property-specified_yield')).toBeVisible();                                         // entered: stays an input
  await expect(page.locator('#property-specified_yield')).toHaveValue('38000');
});

test('F2-1: the ASME VIII and Master Curve methods derive the same yield; a new method starts derived again',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('asme_viii');
  await expect(derived(page,'specified_yield')).toBeVisible();
  await page.locator('#material-mode').selectOption('master_curve');
  await page.locator('#material-t0_method').selectOption('exemption_curve');
  await expect(derived(page,'specified_yield')).toBeVisible();
  await expect(page.locator('#property-specified_yield')).toBeHidden();
});

test('F2-1: the Annex 9D base-material yield is shown as the Assessment yield, with an override',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(derived(page,'residual-yield_strength')).toContainText('Base-material yield');
  await expect(derived(page,'residual-yield_strength')).toContainText('the Assessment yield strength');
  await expect(page.locator('#property-yield_strength')).toBeHidden();
  await page.locator('[data-reveal-field="residual-yield_strength"]').click();
  await expect(page.locator('#property-yield_strength')).toBeVisible();
});

test('F2-3c: the upper-shelf cap that applies is shown, not a blank field; the override reveals the input',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('indexed_curve');
  await expect(derived(page,'upper_shelf_toughness')).toContainText('100 ksi√in');                              // 0.99.68: a blank "override" field
  await expect(derived(page,'upper_shelf_toughness')).toContainText('9F.4.2.1(e)(1)');
  await expect(page.locator('#property-upper_shelf_toughness')).toBeHidden();
  await page.locator('[data-reveal-field="upper_shelf_toughness"]').click();
  await expect(page.locator('#property-upper_shelf_toughness')).toBeVisible();
  await page.locator('#property-upper_shelf_toughness').fill('150');await page.locator('#property-upper_shelf_toughness').dispatchEvent('input');
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(page.locator('#property-upper_shelf_toughness')).toHaveValue('150');                             // entered: stays an input
});

test('F2-1: "Use the Assessment yield strength" relinks an entered σmsys; entering the same number keeps it independent',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('asme_viii');
  await page.locator('[data-reveal-field="specified_yield"]').click();
  const initial=await page.locator('#property-specified_yield').inputValue();
  await page.locator('#property-specified_yield').fill(initial);await page.locator('#property-specified_yield').dispatchEvent('input');   // the same number, entered
  await expect(page.locator('#property-specified_yield-note')).toContainText('Entered');                        // 0.99.50 R-73: no link inferred from equality
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(page.locator('#property-specified_yield')).toBeVisible();await expect(derived(page,'specified_yield')).toHaveCount(0);
  await page.locator('[data-relink-field="specified_yield"]').click();
  await expect(derived(page,'specified_yield')).toBeVisible();                                                   // shared again, shown as derived
  await expect(page.locator('#property-specified_yield')).toHaveValue(initial);
});

test('F2-1: the 9D yield link is explicit: entering the same number keeps it independent; "Use the Assessment yield strength" relinks',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await page.locator('[data-reveal-field="residual-yield_strength"]').click();
  const initial=await page.locator('#property-yield_strength').inputValue();
  await page.locator('#property-yield_strength').fill(initial);await page.locator('#property-yield_strength').dispatchEvent('input');
  await page.locator('#yield_strength').fill(String(Number(initial)*0.8));await page.locator('#yield_strength').dispatchEvent('input');   // 0.99.72: the yield is on this tab
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(page.locator('#property-yield_strength')).toHaveValue(initial);                                   // independent: did not follow
  await page.locator('[data-relink-field="residual-yield_strength"]').click();
  await expect(derived(page,'residual-yield_strength')).toBeVisible();
  await expect(page.locator('#property-yield_strength')).toHaveValue(String(Number(initial)*0.8));              // linked: the Assessment value
});

test('F2-3c: "Use the default cap" is distinct from clearing the override',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('[data-reveal-field="upper_shelf_toughness"]').click();
  await page.locator('#property-upper_shelf_toughness').fill('150');await page.locator('#property-upper_shelf_toughness').dispatchEvent('input');
  await page.locator('#property-upper_shelf_toughness').fill('');await page.locator('#property-upper_shelf_toughness').dispatchEvent('input');   // cleared: stays an input, blank
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(page.locator('#property-upper_shelf_toughness')).toBeVisible();await expect(page.locator('#property-upper_shelf_toughness')).toHaveValue('');
  await page.locator('[data-relink-field="upper_shelf_toughness"]').click();                                      // reset: the default is shown again
  await expect(derived(page,'upper_shelf_toughness')).toContainText('100 ksi√in');
});

test('F2-1 (Codex audit): Basis & revisions refers to the designation entered on the Assessment tab instead of asking for it again',async({page})=>{
  test.setTimeout(120000);
  await genericDraft(page);
  await tab(page,'Material & stress');await page.locator('#material-designation').fill('SA-516 Grade 70, plate');   // 0.99.72: entered in Material & stressawait page.locator('#material-designation').dispatchEvent('input');
  await tab(page,'Basis & revisions');
  await expect(page.locator('#derived-basis-material')).toContainText('SA-516 Grade 70, plate');                 // 0.99.68: a second designation input
  await expect(page.locator('#derived-basis-material')).toContainText('entered in Material & stress');
  await expect(page.locator('#basis-material')).toHaveCount(0);
  await expect(page.locator('#basis-equipment_tag')).toBeVisible();                                              // the other basis fields are unchanged
  await page.locator('#basis-material-edit').click();await busy(page);
  await expect(page.locator('.tabs [role="tab"][aria-selected="true"]')).toHaveText(/Material & stress/);
  await expect(page.locator('#material-designation')).toBeFocused();
});

test('F2-1 (Codex audit): an assessment yield, an entered ambient minimum and an entered 9D base yield stay distinct through save and reopen',async({page,request})=>{
  test.setTimeout(120000);
  await genericDraft(page);
  await tab(page,'Material & stress');await page.locator('#yield_strength').fill('30000');await page.locator('#yield_strength').dispatchEvent('input');   // 0.99.72
  await page.locator('#material-mode').selectOption('asme_viii');
  await page.locator('[data-reveal-field="specified_yield"]').click();
  await page.locator('#property-specified_yield').fill('36000');await page.locator('#property-specified_yield').dispatchEvent('input');
  await page.locator('#residual-mode').selectOption('annex_9d');
  if(await page.locator('[data-reveal-field="residual-yield_strength"]').count())await page.locator('[data-reveal-field="residual-yield_strength"]').click();
  await page.locator('#property-yield_strength').fill('38000');await page.locator('#property-yield_strength').dispatchEvent('input');
  for(const [sel,text] of [['#property-material-reference_source','Exemption curve A, mill certificate'],['#property-material-applicability_note','Carbon steel plate'],['#property-residual-source','WPS-12'],['#property-residual-applicability_note','As-welded, no PWHT']])
    if(await page.locator(sel).count()){await page.locator(sel).fill(text);await page.locator(sel).dispatchEvent('input');}   // the evidence texts the methods require
  const saved=page.waitForResponse(r=>/\/api\/drafts\//.test(r.url())&&r.request().method()==='PUT');
  await page.locator('#save-draft').click();const put=await saved;expect(put.status(),await put.text()).toBe(200);await busy(page);
  const id=(await (await saved).json()).id;
  await page.reload();await busy(page);
  await page.locator(`[data-draft="${id}"]`).first().click();await busy(page);
  await tab(page,'Material & stress');await expect(page.locator('#yield_strength')).toHaveValue('30000');
  await expect(page.locator('#property-specified_yield')).toBeVisible();await expect(page.locator('#property-specified_yield')).toHaveValue('36000');   // independent snapshots, shown as inputs
  await expect(page.locator('#property-yield_strength')).toBeVisible();await expect(page.locator('#property-yield_strength')).toHaveValue('38000');
  await expect(derived(page,'specified_yield')).toHaveCount(0);await expect(derived(page,'residual-yield_strength')).toHaveCount(0);
  const stored=await (await request.get(`/api/drafts/${id}`)).json();
  expect(stored.calculation.inputs.yield_strength).toBe(30000);expect(stored.calculation.material.specified_yield).toBe(36000);expect(stored.calculation.stress_profiles.residual.yield_strength).toBe(38000);
});

test('F2-1: the Material card says which values follow its yield strength',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await expect(page.locator('#material-form')).toContainText('The Annex 9F specified minimum yield and the Annex 9D base-material yield take this value');   // 0.99.72: the sentence moved with the field
});
