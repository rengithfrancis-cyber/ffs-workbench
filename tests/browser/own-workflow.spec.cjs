const {test,expect}=require('./fixtures.cjs');
const samples=require('../../backend/ffs/data/samples.json').samples;
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const FW1=samples.find(s=>s.code==='FW-1');

async function completeSample(page,id){
  await page.locator('#go-home').click().catch(()=>{});await busy(page);
  await page.locator('#nav-learn').click();await page.locator(`[data-sample="${id}"]`).click();await page.locator('#start-submit').click();await busy(page);   // 0.99.40 (U6): samples are in Learn
  for(let guard=0;guard<12;guard++){
    if(await page.locator('#sample-fill').count()){await page.locator('#sample-fill').click();await busy(page);}
    await page.waitForLoadState('networkidle');await busy(page);
    const next=page.locator('#journey .journey-help [data-step]');
    const target=await next.count()?await next.getAttribute('data-step'):null;
    if(!target||target==='company'||target==='run')break;
    await next.click();await busy(page);
  }
}

// 0.95.0 (EDR-H32): a company checklist set in the policy gates the run until confirmed; an assessment saved as a template starts a
// new assessment with the route, methods and kept values, and asks only for the values that were not kept.
test('own workflow: company checklist gates the run, and an assessment becomes a template for the next one',async({page})=>{
  test.setTimeout(120000);
  await page.goto('/');await busy(page);
  // The company checklist: one confirmation before saving, one before acceptance.
  await page.locator('#open-development').click();await page.locator('[data-devtab="policy"]').click();
  await page.locator('#proc-title').fill('Material certificate checked');await page.locator('#proc-add').click();
  await page.locator('#proc-title').fill('Checked by a second engineer');await page.locator('#proc-gate').selectOption('accept');await page.locator('#proc-add').click();
  await page.locator('#policy-name').fill('Company procedure');await page.locator('#policy-save').click();await busy(page);
  await expect(page.locator('#dev-policy')).toContainText('Material certificate checked');
  await page.locator('#dev-back').click().catch(()=>{});

  // A sample with every value entered: the run is refused until the confirmation is given.
  await completeSample(page,FW1.id);
  await expect(page.locator('#journey')).toContainText('Company checklist');
  const refused=page.waitForResponse(r=>/\/api\/drafts\/[^/]+\/runs$/.test(r.url()));
  await page.locator('#run').click();
  expect((await refused).status()).toBe(422);await busy(page);
  await expect(page.locator('#error')).toContainText('Material certificate checked');
  await page.locator('#journey ol [data-step="company"]').click();await busy(page);
  await expect(page.locator('#procedure-card')).toContainText('0 OF 2 DONE');
  await page.locator('[data-confirm-note="material-certificate-checked"]').fill('Cert 4471 reviewed');
  await page.locator('[data-confirm="material-certificate-checked"]').click();await busy(page);
  await expect(page.locator('#procedure-card')).toContainText('Confirmed by');
  const ran=page.waitForResponse(r=>/\/api\/drafts\/[^/]+\/runs$/.test(r.url()));
  await page.locator('#run').click();
  const record=await (await ran).json();await busy(page);
  expect(record.context.basis.procedure['material-certificate-checked'].note).toBe('Cert 4471 reviewed');
  await expect(page.locator('#sample-verdict')).toContainText('Your result matches the sample');

  // Save it as a template keeping material, residual stress and basis wording.
  await page.getByRole('tab',{name:'Basis & revisions',exact:true}).click();
  await page.locator('#save-template').click();
  await page.locator('#tpl-name').fill('Support clip toe crack (company)');await page.locator('#tpl-description').fill('KFWSCE1, KIC curve, Annex 9D.11.1');
  const saved=page.waitForResponse(r=>r.url().endsWith('/api/templates')&&r.request().method()==='POST');
  await page.locator('#tpl-submit').click();
  const template=await (await saved).json();
  expect(template.route).toBe('fillet_kfwsce1');expect(template.calculation.material.curve).toBe('KIC');expect(template.calculation.inputs.depth).toBeNull();

  // Start the next assessment from the template: only geometry and loads are asked for.
  await page.locator('#go-home').click();await busy(page);
  await expect(page.locator('#templates-card')).toContainText('Support clip toe crack (company)');
  await page.locator(`[data-template-start="${template.id}"]`).click();
  await expect(page.locator('#start-from')).toHaveValue(template.id);
  await expect(page.locator(`input[name="start-route"][value="fillet_kfwsce1"]`)).toBeChecked();
  await page.locator('#start-title-input').fill('Clip 12 toe crack');await page.locator('#start-submit').click();await busy(page);
  await page.waitForLoadState('networkidle');
  const check=page.locator('#input-check');
  await expect(check).toContainText('Crack depth, a');await expect(check).toContainText('Fillet weld: Weld-toe radius, rw');
  await expect(check).not.toContainText('Toughness');await expect(check).not.toContainText('Residual');
  await page.getByRole('tab',{name:'Material & stress',exact:true}).click();
  await expect(page.locator('#material-mode')).toHaveValue('indexed_curve');await expect(page.locator('#residual-mode')).toHaveValue('annex_9d');
  // The template can be retired; it stays in its history. (Leaving the unsaved assessment asks first.)
  page.once('dialog',d=>{expect(d.message()).toContain('not been saved yet');d.accept();});
  await page.locator('#go-home').click();await busy(page);
  page.once('dialog',d=>d.accept());await page.locator(`[data-template-retire="${template.id}"]`).click();await busy(page);
  await expect(page.locator('#templates-card')).not.toContainText('Support clip toe crack (company)');
});
