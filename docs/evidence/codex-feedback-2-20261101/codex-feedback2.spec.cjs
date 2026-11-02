const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');
const fs=require('node:fs');
const out=require('node:path').resolve('../codex-feedback-2');
async function evidence(page,name,data){fs.writeFileSync(`${out}/${name}.json`,JSON.stringify(data,null,2));await page.screenshot({path:`${out}/${name}.png`,fullPage:true});}
async function number(page,id,v){await page.locator(id).fill(String(v));await page.locator(id).dispatchEvent('change');}
test('independent indexed curve screenshot numbers and requested UI features',async({page})=>{
 await page.goto('/');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Feedback2');await page.locator('#start-title-input').fill('Independent feedback2');await page.locator('#start-submit').click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
 for(const [id,v] of [['inside_radius',162],['thickness',0.5],['depth',0.0625],['half_length',0.0625],['pressure',5000],['residual_stress',0],['yield_strength',36000]])await number(page,'#'+id,v);
 await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('indexed_curve');await page.locator('#material-hydrogen').selectOption('no');
 await page.locator('[data-material-select="tref_method"]').selectOption('charpy_exemption');
 await expect(page.locator('#property-specified_yield')).toHaveValue('36000');
 await tab(page,'Assessment');await number(page,'#temperature',0);await tab(page,'Material & stress');
 await number(page,'#property-specified_yield',36);await expect(page.locator('#material-preview')).toContainText('below any structural steel');
 await evidence(page,'indexed-36psi',{preview:await page.locator('#material-preview').innerText(),needed:await page.locator('#properties-check').innerText()});
 await number(page,'#property-specified_yield',36000);
 await page.locator('#property-material-reference_source').fill('Independent reproduction: Curve A, synthetic carbon steel');
 await page.locator('#property-material-applicability_note').fill('Synthetic verification only');
 await expect(page.locator('#properties-check')).toContainText('Ready');
 const before={preview:await page.locator('#material-preview').innerText(),capValue:await page.locator('#property-upper_shelf_toughness').inputValue(),trefOptions:await page.locator('#material-tref_method').innerText()};
 expect(before.capValue).toBe('');expect(before.trefOptions).not.toContain('Table 9.2');
 await evidence(page,'indexed-ready',before);
 const saved=await runCurrent(page),run=saved.result||saved;fs.writeFileSync(`${out}/indexed-run.json`,JSON.stringify(saved,null,2));
 await tab(page,'Material & stress');await evidence(page,'indexed-results',run.material);
 await number(page,'#property-upper_shelf_toughness',30);
 const capSaved=await runCurrent(page),capped=capSaved.result||capSaved;expect(capped.material.cap_applied).toBe(true);
 fs.writeFileSync(`${out}/indexed-override.json`,JSON.stringify(capped.material,null,2));
});
for(const mode of ['annex_9d','polynomial','weld_9_5'])test(`independent nonuniform residual ${mode} runs`,async({page})=>{
 await openExample(page);await tab(page,'Method & coefficients');
 await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
 await page.locator('#sg-joint').selectOption('longitudinal_seam');
 await tab(page,'Material & stress');await page.locator('#residual-mode').selectOption(mode);
 if(mode==='annex_9d'){
 await page.locator('#property-residual-source').fill('Synthetic WPS');await page.locator('#property-residual-applicability_note').fill('As welded, inside datum');
 await expect(page.locator('#residual-pressure-note')).toContainText('full Eq. 9B.187');
 }else if(mode==='polynomial'){
 await number(page,'#residual-sigma-0',10000);await number(page,'#residual-sigma-1',-5000);
 await page.locator('#property-residual-source').fill('Synthetic measured polynomial');await page.locator('#property-residual-basis').selectOption('measurement');
 await tab(page,'Method & coefficients');await page.locator('#pressure-sif').selectOption('equation_9b_187');await tab(page,'Material & stress');
 }else{
 await number(page,'#property-weld_yield_strength',36000);await number(page,'#property-weld_width',1);await number(page,'#property-distance',1.5);
 await page.locator('#property-residual-source').fill('Synthetic WPS');await page.locator('#property-residual-applicability_note').fill('As welded longitudinal seam');
 }
 await evidence(page,`residual-${mode}-inputs`,{text:await page.locator('#residual-mode').locator('..').innerText()});
 const run=await runCurrent(page);fs.writeFileSync(`${out}/residual-${mode}-run.json`,JSON.stringify(run,null,2));
 await tab(page,'Material & stress');await evidence(page,`residual-${mode}-results`,run.stress_profiles.residual);
});

test('unchanged source example with Annex9D explains missing coefficient prerequisite',async({page})=>{
 await openExample(page);await tab(page,'Material & stress');await page.locator('#residual-mode').selectOption('annex_9d');
 await page.locator('#property-residual-source').fill('Synthetic WPS');await page.locator('#property-residual-applicability_note').fill('As welded');
 await evidence(page,'original-example-annex9d',{note:await page.locator('#residual-pressure-note').innerText(),check:await page.locator('#properties-check').count()?await page.locator('#properties-check').innerText():null});
 await tab(page,'Method & coefficients');const pressure=await page.locator('#pressure-sif').inputValue();
 if(pressure==='equation_9b_187'){const run=await runCurrent(page);fs.writeFileSync(`${out}/original-example-run.json`,JSON.stringify(run,null,2));}
 else {await page.locator('#run').click();await expect(page.locator('#error')).toBeVisible();await evidence(page,'original-example-blocked',{error:await page.locator('#error').innerText()});}
});

test('reference example never supplies advertised live toughness preview',async({page})=>{
 await openExample(page);await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('indexed_curve');await page.locator('#material-hydrogen').selectOption('no');
 await number(page,'#property-reference_temperature',0);
 await page.locator('#property-material-reference_source').fill('Synthetic supplied Tref');await page.locator('#property-material-applicability_note').fill('Synthetic ferritic steel');
 const run=await runCurrent(page);expect(run.material.toughness).toBeGreaterThan(0);await tab(page,'Material & stress');
 await expect(page.locator('#material-preview')).toContainText('once its inputs are entered');expect(await page.locator('#properties-check').count()).toBe(0);
 await evidence(page,'reference-preview-gap',{preview:await page.locator('#material-preview').innerText(),resolved:run.material});
});
