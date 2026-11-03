const fs=require('node:fs'),path=require('node:path');
const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const EVIDENCE=path.join(__dirname,'../../docs/evidence/codex-review-09949-20261028');
const num=async(p,s,v)=>{await p.locator(s).fill(String(v));await p.locator(s).dispatchEvent('change');};

// 0.99.50 (EDR-H93): Codex's independent review of 0.99.49 (docs/CODEX_REVIEW_09949.md). Codex's four desired-behaviour probes
// (codex-independent-09949.spec.cjs in the evidence), which failed on 0.99.49, are repeated here and pass.

test('R-73: an explicitly entered ambient yield equal to the Assessment yield stays independent of it',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('asme_viii');
  await page.locator('[data-reveal-field="specified_yield"]').click();const initial=await page.locator('#property-specified_yield').inputValue();   // 0.99.69: derived until revealed
  await expect(page.locator('#property-specified_yield-note')).toContainText('Prefilled from the Assessment yield strength');
  await page.locator('#property-specified_yield').fill(initial);await page.locator('#property-specified_yield').dispatchEvent('input');   // the same number, entered
  await expect(page.locator('#property-specified_yield-note')).toContainText('Entered');
  await num(page,'#yield_strength',Number(initial)*0.8);                                              // 0.99.72: the yield is on this tab
  await tab(page,'Material & stress');
  await expect(page.locator('#property-specified_yield')).toHaveValue(initial);                      // 0.99.49: 30400
  // the prefilled value, never entered, still follows
  await page.locator('#material-mode').selectOption('supplied');await page.locator('#material-mode').selectOption('asme_viii');
  await expect(page.locator('#property-specified_yield')).toHaveValue(String(Number(initial)*0.8));
  await num(page,'#yield_strength',Number(initial));
  await tab(page,'Material & stress');await expect(page.locator('#property-specified_yield')).toHaveValue(initial);
});

test('R-74: the Annex 9H preview on Material & stress equals the run',async({page,request})=>{
  const b=JSON.parse(fs.readFileSync(path.join(EVIDENCE,'constraint-request.json'),'utf8'));
  const save=await request.post('/api/assessments',{data:{...b,name:'R-74 9H preview'}});expect(save.status()).toBe(201);
  await page.goto('/');await busy(page);await page.locator('#history button').filter({hasText:'R-74 9H preview'}).click();await busy(page);
  await tab(page,'Material & stress');await expect(page.locator('#material-preview')).toContainText('Kmat');
  const text=await page.locator('#material-preview').innerText();
  const run=await (await request.post('/api/calculate',{data:b})).json();
  expect(text).toContain((run.material.toughness/1000).toFixed(2));                                   // 0.99.49: 79.77 shown, 69.22 run
});

test('R-76: a declared weld the route does not take is reported as unavailable, not as followed',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#sg-component').selectOption('plate');await page.locator('#sg-crack').selectOption('embedded');await page.locator('#sg-loading').selectOption('membrane_bending');await page.locator('#sg-joint').selectOption('repair');
  const buttons=page.locator('[data-apply-candidate]');await expect(buttons.first()).toBeVisible();await buttons.first().click();await busy(page);
  await tab(page,'Material & stress');await page.locator('#residual-mode').selectOption('annex_9d');
  const note=page.locator('#residual-weld-note');
  await expect(note).toContainText('declares Repair weld');
  await expect(note).toContainText('takes no Annex 9D distribution for it');
  await expect(note).not.toContainText('was set from it');                                            // 0.99.49: claimed the repair weld was followed
  await expect(note).toHaveClass(/warn/);
});

test('R-72: Master Curve on a round bar previews and runs without a half-length',async({page,request})=>{
  const cases=JSON.parse(fs.readFileSync(path.join(EVIDENCE,'master-curve-500.json'),'utf8'));
  const b=structuredClone(cases.find(x=>x.sample==='sample-14').request);b.material={mode:'supplied'};b.inputs.toughness=50000;
  const save=await request.post('/api/assessments',{data:{...b,name:'R-72 bar Master Curve'}});expect(save.status(),await save.text()).toBe(201);
  await page.goto('/');await busy(page);await page.locator('#history button').filter({hasText:'R-72 bar Master Curve'}).click();await busy(page);
  await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('master_curve');await num(page,'#property-reference_temperature',0);
  await page.locator('#property-material-reference_source').fill('ASTM E1921 test');await page.locator('#property-material-reference_source').dispatchEvent('input');
  const resp=page.waitForResponse(r=>r.url().endsWith('/api/request-check')&&r.request().postDataJSON()?.material?.applicability_note==='Ferritic material');
  await page.locator('#property-material-applicability_note').fill('Ferritic material');await page.locator('#property-material-applicability_note').dispatchEvent('input');
  const r=await resp;expect(r.status()).toBe(200);                                                      // 0.99.49: 500
  await expect(page.locator('#material-preview')).toContainText('Kmat');
  await expect(page.locator('#material-preview')).toContainText('straight-fronted crack in a bar');
  await expect(page.locator('#error')).toBeHidden();
});
