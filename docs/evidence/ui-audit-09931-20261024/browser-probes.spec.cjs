const {test:base,expect,openExample,tab}=require('../snapshot/tests/browser/fixtures.cjs');
const samples=require('../snapshot/backend/ffs/data/samples.json').samples;
// These probes assert observed anomalies to document the review; passing means
// a reproduction succeeded, not that the product behavior is correct.
const test=base.extend({browserErrors:[async({context},use,testInfo)=>{
 const errors=[];context.on('page',p=>{p.on('pageerror',e=>errors.push(e.message));p.on('response',r=>{if(r.status()>=500)errors.push(`${r.status()} ${r.url()}`);});});
 await use();await testInfo.attach('observed-errors',{body:JSON.stringify(errors,null,2),contentType:'application/json'});
 if(testInfo.title.includes('generic property preset'))expect(errors).toEqual([expect.stringContaining('No property-method preset')]);else expect(errors).toEqual([]);
},{auto:true}]});
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
async function evidence(page,testInfo,name,record){
 await testInfo.attach(name,{body:JSON.stringify(record,null,2),contentType:'application/json'});
 await testInfo.attach(name+'-screen',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
}
async function freshStart(page,component='cylinder'){
 await page.goto('/');await busy(page);await page.locator('#home-new-assessment').click();
 await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Isolated UI audit');
 await page.locator('#start-title-input').fill('Audit assessment');
 if(component!=='cylinder')await page.locator('#ns-component').selectOption(component);
 await page.locator('#start-submit').click();await busy(page);
}

test('UI surface inventory and desktop/narrow navigation',async({page},testInfo)=>{
 await page.goto('/');await busy(page);
 const home=await page.locator('body').innerText();
 await evidence(page,testInfo,'home-desktop',{text:home,examples:await page.locator('[data-example]').count(),samples:await page.locator('[data-sample]').count()});
 await page.setViewportSize({width:390,height:844});
 await evidence(page,testInfo,'home-narrow',{scrollWidth:await page.evaluate(()=>document.documentElement.scrollWidth),viewport:390});
 await page.setViewportSize({width:1440,height:1000});await openExample(page);
 const tabs=await page.locator('.tabs [data-tab]').evaluateAll(es=>es.map(e=>({id:e.dataset.tab,text:e.textContent,visible:!!e.getClientRects().length})));
 const surfaces=[];
 for(const t of tabs){
  const button=page.locator(`.tabs [data-tab="${t.id}"]`);
  if(!await button.isVisible()){surfaces.push({...t,skipped:'not visible in assessment context'});continue;}
  await button.click();await busy(page);
  surfaces.push({...t,selects:await page.locator('#workspace-view select').evaluateAll(es=>es.filter(e=>e.getClientRects().length).map(e=>({id:e.id,disabled:e.disabled,value:e.value,options:[...e.options].map(o=>({value:o.value,label:o.textContent,disabled:o.disabled}))}))),buttons:await page.locator('#workspace-view button').evaluateAll(es=>es.filter(e=>e.getClientRects().length).map(e=>({id:e.id,text:e.textContent,disabled:e.disabled})))});
 }
 await testInfo.attach('all-visible-assessment-surfaces',{body:JSON.stringify(surfaces,null,2),contentType:'application/json'});
});

test('hole route leaks into subsequently selected published example',async({page},testInfo)=>{
 await openExample(page);await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('hole');
 for(const [id,val] of [['hole_radius','1'],['half_width','10'],['membrane_stress','20000'],['bending_stress','3000']])await page.locator('#hol-opt-'+id).fill(val);
 await page.locator('#hol-opt-stress_source').fill('Review reproduction');
 const requests=[];page.on('request',r=>{if(r.method()==='POST'&&r.url().includes('/api/'))requests.push({url:r.url(),body:r.postDataJSON()});});
 await page.locator('#project-nav [data-example="sample-9-5"]').click();
 await busy(page);await expect(page.locator('#assessment-title')).toHaveText('Example 9.5');await expect(page.locator('#subtitle')).toContainText('KPHSC2');
 await expect(page.locator('#error')).toContainText('Applicability check not satisfied');
 await evidence(page,testInfo,'hole-leak',{requests,error:await page.locator('#error').innerText(),title:await page.locator('#assessment-title').innerText()});
});

test('generic property preset exposes a button that throws',async({page},testInfo)=>{
 await freshStart(page,'plate');await tab(page,'Material & stress');
 await expect(page.locator('#example-properties')).toBeVisible();
 const failed=page.waitForEvent('pageerror');await page.locator('#example-properties').click();
 const error=await failed;expect(error.message).toContain('No property-method preset');
 await evidence(page,testInfo,'generic-preset',{error:error.message,title:await page.locator('#assessment-title').innerText()});
});

test('US to SI leaves material modulus and Charpy energy numerically unchanged',async({page},testInfo)=>{
 await openExample(page);await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('upper_shelf_charpy');
 await page.locator('#property-cv_upper_shelf').fill('60');await page.locator('#property-modulus').fill('29000000');
 await tab(page,'Assessment');await page.locator('#units').selectOption('SI');await busy(page);await tab(page,'Material & stress');
 await expect(page.locator('#property-cv_upper_shelf')).toHaveValue('60');await expect(page.locator('#property-modulus')).toHaveValue('29000000');
 await evidence(page,testInfo,'material-units',{energy:await page.locator('#property-cv_upper_shelf').inputValue(),modulus:await page.locator('#property-modulus').inputValue(),text:await page.locator('#workspace-view').innerText()});
});

test('US to SI leaves extra load-case pressures and flow-stress tensile strength unchanged',async({page},testInfo)=>{
 await openExample(page);await tab(page,'Method & coefficients');await page.locator('#lr-max-basis').selectOption('flow_stress');await page.locator('#tensile-strength').fill('70000');
 await tab(page,'Assessment');await page.locator('#load-case-add').click();await page.locator('[data-case-field="pressure"][data-case-index="0"]').fill('100');
 await page.locator('#units').selectOption('SI');await busy(page);
 await expect(page.locator('[data-case-field="pressure"][data-case-index="0"]')).toHaveValue('100');
 await evidence(page,testInfo,'load-case-units',{pressure:await page.locator('[data-case-field="pressure"][data-case-index="0"]').inputValue()});
 await tab(page,'Method & coefficients');await expect(page.locator('#tensile-strength')).toHaveValue('70000');
 await evidence(page,testInfo,'cutoff-units',{tensile:await page.locator('#tensile-strength').inputValue()});
});

test('incompatible FAD cutoff and Eq9.23 remain selectable until run rejection',async({page},testInfo)=>{
 await openExample(page);await tab(page,'Method & coefficients');
 await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
 await page.locator('#fad-curve-choice').selectOption('eq_9_23');await page.locator('#lr-max-basis').selectOption('c_mn');
 await page.locator('#cutoff-source').fill('Audit C-Mn material');
 await expect(page.locator('#run')).toBeEnabled();
 const response=page.waitForResponse(r=>r.url().endsWith('/api/calculate')&&r.request().method()==='POST');await page.locator('#run').click();
 const res=await response;expect(res.status()).toBe(422);await busy(page);
 await evidence(page,testInfo,'incompatible-fad',{status:res.status(),body:await res.json(),message:await page.locator('#error').innerText()});
});

test('template reapplication overrides the revised description and chosen plate route',async({page},testInfo)=>{
 await page.goto('/');await busy(page);
 const sample=samples.find(s=>s.route==='cyl_long_surface');expect(sample).toBeTruthy();
 const created=await page.request.post('/api/templates',{data:{name:'Audit cylinder template',description:'Review only',declaration:sample.declaration,route:sample.route,route_title:sample.name,calculation:sample.request,keep_steps:['geometry','loads','material','residual']}});
 expect(created.status(),await created.text()).toBe(201);const tpl=await created.json();
 await page.reload();await busy(page);await page.locator(`[data-template-start="${tpl.id}"]`).click();
 await page.locator('#start-title-input').fill('Plate from cylinder template');if(await page.locator('#start-new-project').count())await page.locator('#start-new-project').fill('Audit template project');
 await page.locator('#ns-component').selectOption('plate');
 await expect(page.locator('input[name="start-route"]:checked')).toHaveValue('plt_surface');
 await page.locator('#start-submit').click();await busy(page);
 const stored=await page.evaluate(()=>JSON.parse(localStorage.getItem('ffs-new-assessment')));
 await evidence(page,testInfo,'template-override',{stored,title:await page.locator('#subtitle').innerText()});
 expect(await page.locator('#subtitle').innerText()).toContain('KCSCLE');
});

test('outside reproduction still offers save as template although server refuses it',async({page},testInfo)=>{
 await page.goto('/');await busy(page);const p=await page.request.post('/api/projects',{data:{name:'Outside audit',description:''}});expect(p.status()).toBe(201);const project=await p.json();
 await openExample(page,'demethanizer-cd1-2');await tab(page,'Basis & revisions');
 await page.locator('#basis-create').click();await page.locator('#draft-project').selectOption(project.id);await page.locator('#draft-title').fill('Copied outside reproduction');
 await page.locator('#draft-form button[type="submit"]').click();await busy(page);await tab(page,'Basis & revisions');
 await expect(page.locator('#save-template')).toBeVisible();await page.locator('#save-template').click();await page.locator('#tpl-name').fill('Unsupported outside template');
 const response=page.waitForResponse(r=>r.url().endsWith('/api/templates')&&r.request().method()==='POST');await page.locator('#tpl-submit').click();
 const res=await response;expect(res.status()).toBe(422);await busy(page);
 await evidence(page,testInfo,'outside-template',{status:res.status(),body:await res.json()});
});

test('sample geometry autofill copies US dimensions into a user-selected SI assessment',async({page},testInfo)=>{
 await page.goto('/');await busy(page);await page.locator('[data-sample="sample-01"]').click();
 await page.locator('#start-units').selectOption('SI');await page.locator('#start-submit').click();await busy(page);
 await page.locator('#journey [data-step="geometry"]').first().click();await busy(page);await page.locator('#sample-fill').click();await busy(page);
 await expect(page.locator('#units')).toHaveValue('SI');await expect(page.locator('#inside_radius')).toHaveValue('60');await expect(page.locator('#depth')).toHaveValue('0.2');
 await evidence(page,testInfo,'sample-unit-mismatch',{units:await page.locator('#units').inputValue(),radius:await page.locator('#inside_radius').inputValue(),depth:await page.locator('#depth').inputValue()});
});

test('generic FAD re-enable shows automatic interaction but stores published example mode',async({page},testInfo)=>{
 await freshStart(page);await tab(page,'Method & coefficients');await page.locator('#fad-enabled').uncheck();await page.locator('#fad-enabled').check();
 await expect(page.locator('#interaction-mode')).toHaveValue('table_9_3');
 const pending=await page.evaluate(()=>JSON.parse(localStorage.getItem('ffs-new-assessment')));
 await evidence(page,testInfo,'generic-fad-toggle',{visibleInteraction:await page.locator('#interaction-mode').inputValue(),pending});
 expect(JSON.stringify(pending)).toContain('published_example');
});

test('plate assessment exposes a cylinder-only component add-on and generic load-case inputs',async({page},testInfo)=>{
 await openExample(page);await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('plate');await tab(page,'Assessment');
 await expect(page.locator('#inside_radius')).toBeDisabled();
 await page.locator('#load-case-add').click();
 const loadCases=await page.locator('#load-cases-card').innerText();await tab(page,'Material & stress');
 await expect(page.locator('#component-enabled')).toBeVisible();await page.locator('#component-enabled').check();
 await evidence(page,testInfo,'plate-unsupported-addons',{component:await page.locator('#component-options').innerText(),loadCases});
 await expect(page.locator('#component-options')).toContainText('2C.3.3.1');
});

test('template retrieval failure is displayed as zero saved despite existing server record',async({page},testInfo)=>{
 await page.goto('/');await busy(page);const s=samples.find(s=>s.route==='cyl_long_surface');
 const response=await page.request.post('/api/templates',{data:{name:'Template exists',declaration:s.declaration,route:s.route,calculation:s.request}});expect(response.status()).toBe(201);
 await page.route('**/api/templates',r=>r.abort('failed'));await page.reload();await busy(page);
 await expect(page.locator('#templates-card')).toContainText('0 saved');
 const records=await(await page.request.get('/api/templates')).json();expect(records).toHaveLength(1);
 await evidence(page,testInfo,'template-fetch-failure',{serverTemplateCount:records.length,card:await page.locator('#templates-card').innerText()});
});

test('finder advertises remaining life for ring route whose engine refuses growth',async({page},testInfo)=>{
 await page.goto('/');await busy(page);await page.locator('#home-finder-query').fill('KRCSCCL1');await page.locator('#home-finder-go').click();
 await expect(page.locator('#finder-dialog')).toBeVisible();await page.locator('#finder-component').selectOption('ring_stiffened_cylinder');await page.locator('#finder-objective').selectOption('remaining_life');
 const ring=page.locator('[data-finder-result^="route:ring_"]').first();await expect(ring).toBeVisible();await expect(ring.locator('[data-finder-start]')).toBeVisible();
 await evidence(page,testInfo,'finder-ring-life',{objective:await page.locator('#finder-objective').inputValue(),card:await ring.innerText()});
 await page.locator('#finder-query').fill('ring');await expect(page.locator('#finder-count')).toContainText('0 found');
 await evidence(page,testInfo,'finder-ordinary-word-collision',{query:'ring',count:await page.locator('#finder-count').innerText(),objective:await page.locator('#finder-objective').inputValue()});
});

test('disabled semantics are erased on read-only example datasheet selectors',async({page},testInfo)=>{
 await page.goto('/');await busy(page);const p=await page.request.post('/api/projects',{data:{name:'Readonly controls',description:''}});const project=await p.json();
 await openExample(page);await tab(page,'Basis & revisions');await page.locator('#basis-create').click();await page.locator('#draft-project').selectOption(project.id);await page.locator('#draft-title').fill('Snapshot context');await page.locator('#draft-form button[type="submit"]').click();await busy(page);
 const response=page.waitForResponse(r=>/\/api\/drafts\/[^/]+\/runs$/.test(r.url()));await page.locator('#run').click();const record=await(await response).json();await busy(page);
 await page.locator(`#history [data-snapshot="${record.id}"]`).click();await busy(page);await tab(page,'Basis & revisions');
 const select=page.locator('[data-ds]').filter({has:page.locator('option')}).first();
 if(await select.count()){
  const rows=await page.locator('select[data-ds]').evaluateAll(es=>es.map(e=>({id:e.id,disabled:e.disabled,value:e.value})));
  expect(rows.length).toBeGreaterThan(0);expect(rows.every(e=>!e.disabled)).toBe(true);
  await evidence(page,testInfo,'readonly-enabled-selects',{rows,recordId:record.id});
 }else throw new Error('No datasheet select in saved context');
});

test('ring guide permits longitudinal outside finite flaw and does not offer tee-fillet joint',async({page},testInfo)=>{
 await page.goto('/');await busy(page);await page.locator('#home-new-assessment').click();
 await page.locator('#ns-component').selectOption('ring_stiffened_cylinder');
 const options=await page.locator('#ns-joint option').evaluateAll(es=>es.map(e=>e.value));expect(options).not.toContain('tee_fillet');
 await page.locator('#ns-orientation').selectOption('longitudinal');await page.locator('#ns-surface').selectOption('outside');
 await expect(page.locator('input[name="start-route"]:checked')).toHaveCount(1);
 await evidence(page,testInfo,'ring-invalid-choice',{jointOptions:options,dialog:await page.locator('#start-dialog').innerText(),chosen:await page.locator('input[name="start-route"]:checked').inputValue()});
});
