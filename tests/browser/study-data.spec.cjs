const {test,expect,openExample,tab} = require('./fixtures.cjs');

// Deliberately synthetic software inputs: these are not verified engineering rows/lookups.
const source='Synthetic browser fixture — not engineering coefficients';
async function start(page,variable='depth',value='0.21') {
  await tab(page,'Studies');await page.locator('#study-start').click();
  await page.locator('#study-variable').selectOption(variable);
  await page.locator('#study-values').fill(value);await page.locator('#study-add-values').click();
}
async function preview(page) {
  const response=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview')&&r.request().method()==='POST');
  await page.locator('#study-preview').click();const result=await response;
  expect(result.status(),await result.text()).toBe(200);
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','current');return result.json();
}
async function openData(page,id) {
  await page.locator(`[data-case-data="${id}"]`).click();await expect(page.locator('#study-data-dialog')).toBeVisible();
}
async function coefficients(page,a0='.4 1 0 0 0 0 0',a1=null) {
  await page.locator('#study-data-a0').fill(a0);
  if(a1!==null)await page.locator('#study-data-a1').fill(a1);
  await page.locator('#study-data-source').fill(source);
  await page.locator('#study-data-author').fill('Browser test analyst');
}
async function xi(page,base='1.15',edge='1.10') {
  for(const [position,value] of [['base',base],['edge',edge]]) {
    await page.locator(`#study-data-${position}-xi`).fill(value);
    await page.locator(`#study-data-${position}-source`).fill(value?'Synthetic software lookup':'');
  }
}
async function save(page) {
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/studies')&&r.request().method()==='POST');
  await page.locator('#study-save').click();const response=await pending;
  expect(response.status()).toBe(201);await expect(page.locator('#study-state-chip')).toContainText('SAVED ·');
  return response.json();
}
const row=(page,id)=>page.locator(`[data-result-case="${id}"]`);
const caseResult=(preview,id)=>preview.cases.find(c=>c.id===id);
const caseRequest=(preview,id)=>preview.request.cases.find(c=>c.id===id);

async function visibleDialogError(page,message) {
  const note=page.locator('#study-data-dialog .dialog-error');
  await expect(note).toContainText(message);
  // Read bounds without scrolling/focusing the banner from the test. Visibility
  // alone would pass when the element is clipped below the modal's viewport.
  await expect.poll(()=>note.evaluate(el=>{
    const rect=el.getBoundingClientRect(),dialog=el.closest('dialog'),box=dialog.getBoundingClientRect();
    const top=Math.max(0,box.top+dialog.clientTop),bottom=Math.min(innerHeight,box.top+dialog.clientTop+dialog.clientHeight);
    return rect.top>=top-1&&rect.bottom<=bottom+1&&rect.left>=Math.max(0,box.left)-1&&rect.right<=Math.min(innerWidth,box.right)+1;
  }),{message:'Entire error banner is visible inside the dialog without user scrolling'}).toBe(true);
}

test('manual study data completes a depth case and archives exact rows and ξ bindings',async({page,context},testInfo)=>{
  await openExample(page);await start(page);const before=await preview(page);
  await expect(row(page,'depth-1')).toHaveAttribute('data-status','blocked');
  await openData(page,'depth-1');await expect(page.locator('#study-data-xi')).toBeDisabled();
  await page.locator('#study-data-dialog').evaluate(el=>{el.scrollTop=0;});
  await expect(page.locator('#study-data-title')).toBeInViewport({ratio:1});
  await expect(page.locator('#study-data-form > p').filter({hasText:'Case ID depth-1'})).toBeInViewport({ratio:1});
  await expect(page.locator('#study-data-form > p').filter({hasText:'Ri = 60'})).toBeInViewport({ratio:1});
  await testInfo.attach('study-data-desktop-top',{body:await page.screenshot(),contentType:'image/png'});
  await coefficients(page);await page.locator('#study-data-coefficients').click();
  await expect(page.locator('#study-data-dialog')).not.toBeVisible();
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','stale');
  await expect(page.locator('#study-save')).toHaveCount(0);
  await openData(page,'depth-1');await expect(page.locator('#study-data-xi')).toBeDisabled();
  await page.locator('#study-data-cancel').click();
  const intermediate=await preview(page);
  await expect(row(page,'depth-1')).toHaveAttribute('data-status','incomplete');
  await openData(page,'depth-1');await xi(page);
  await testInfo.attach('study-data-desktop-xi',{body:await page.screenshot(),contentType:'image/png'});
  await page.locator('#study-data-xi').click();const complete=await preview(page);
  // 0.99.41 (EDR-H82, R-51): manual rows take the whole crack front; the endpoint-bound manual ξ binds both endpoints but not the interior
  await expect(row(page,'depth-1')).toHaveAttribute('data-status','incomplete');
  expect(caseResult(complete,'depth-1').result.fad.points.every(p=>p.missing===null)).toBe(true);
  expect(caseRequest(complete,'baseline')).toEqual(caseRequest(before,'baseline'));
  const changed=caseRequest(complete,'depth-1'),fad=caseResult(intermediate,'depth-1').result.fad;
  expect(changed.label).toBe(caseRequest(before,'depth-1').label);
  expect(changed.calculation.coefficients.geometry).toEqual({t_over_ri:1/60,a_over_c:.21/1.6,a_over_t:.21});
  for(const point of fad.points){
    expect(changed.calculation.fad[point.position].bound_lr).toBe(fad.lr);
    expect(changed.calculation.fad[point.position].bound_x).toBe(point.x);
  }
  const standalone=await page.request.post('/api/calculate',{data:changed.calculation});expect(standalone.status()).toBe(200);
  expect(caseResult(complete,'depth-1').result).toEqual(await standalone.json());
  const record=await save(page);expect(record.preview).toEqual(complete);
  await page.locator(`[data-saved-open="${record.id}"]`).click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',record.id);
  await expect(page.locator('[data-case-data]')).toHaveCount(0);
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#saved-report').click()]);
  await expect(report.locator('[data-case-id="depth-1"]')).toContainText(source);
  await expect(report.locator('[data-case-id="depth-1"]')).toContainText('Synthetic software lookup');
  await report.emulateMedia({media:'print'});
  const pdf=await report.pdf({path:testInfo.outputPath('manual-study-report.pdf'),format:'A4',printBackground:true});
  await testInfo.attach('printed-manual-study-report',{body:pdf,contentType:'application/pdf'});
  await tab(page,'Assessment');await expect(page.locator('#depth')).toHaveValue('0.2');
});

test('manual ξ on an editable copy preserves its archive and the assessment editor',async({page})=>{
  await openExample(page);await start(page,'pressure','280');await preview(page);const original=await save(page);
  await page.locator(`[data-saved-open="${original.id}"]`).click();await page.locator('#saved-copy').click();
  const before=await preview(page);await openData(page,'pressure-1');await xi(page);
  await page.locator('#study-data-xi').click();const next=await preview(page);
  expect(caseResult(next,'pressure-1').status).toBe('calculated');
  expect(caseRequest(next,'baseline')).toEqual(caseRequest(before,'baseline'));
  expect(caseRequest(next,'pressure-1').calculation.coefficients).toEqual(caseRequest(before,'pressure-1').calculation.coefficients);
  const saved=await save(page);expect(saved.source_study_id).toBe(original.id);expect(saved.id).not.toBe(original.id);
  expect(await (await page.request.get('/api/studies/'+original.id)).json()).toEqual(original);
  await tab(page,'Assessment');await expect(page.locator('#pressure')).toHaveValue('275');
  await tab(page,'Studies');await page.locator('[data-case-open="pressure-1"]').click();
  await page.locator('#pressure').fill('281');await tab(page,'Studies');
  await page.locator('[data-case-replace="pressure-1"]').click();await preview(page);
  await openData(page,'pressure-1');
  for(const position of ['base','edge']) {
    await expect(page.locator(`#study-data-${position}-xi`)).toHaveValue('');
    await expect(page.locator(`#study-data-${position}-source`)).toHaveValue('');
  }
  await expect(page.locator('#study-data-dialog')).toContainText('It is not prefilled');
});

test('invalid or cancelled case data leaves inputs intact and partial ξ stays incomplete',async({page},testInfo)=>{
  await openExample(page);await start(page,'pressure','280');const before=await preview(page);
  // Both desktop and narrow errors must appear without a test-induced scroll.
  for(const width of [1440,390]) {
    await page.setViewportSize({width,height:1000});await openData(page,'pressure-1');
    await coefficients(page,'1 2 3');await page.locator('#study-data-coefficients').click();
    await visibleDialogError(page,'exactly 7');
    await testInfo.attach(`study-data-coefficient-error-${width}`,{body:await page.screenshot(),contentType:'image/png'});
    if(width===1440)await page.locator('#study-data-cancel').click();
  }
  await xi(page,'1.15','');await page.locator('#study-data-xi').click();
  await visibleDialogError(page,'unapplied edits');
  const width=await page.locator('#study-data-dialog').evaluate(el=>({scroll:el.scrollWidth,width:el.clientWidth}));
  expect(width.scroll).toBeLessThanOrEqual(width.width);
  await testInfo.attach('study-data-narrow-error',{body:await page.screenshot(),contentType:'image/png'});
  await page.locator('#study-data-cancel').click();expect(await preview(page)).toEqual(before);
  await openData(page,'pressure-1');await xi(page,'-1','');await page.locator('#study-data-xi').click();
  await visibleDialogError(page,'nonnegative');
  await xi(page,'1.15','');await page.locator('#study-data-xi').click();const partial=await preview(page);
  expect(caseResult(partial,'pressure-1').status).toBe('incomplete');
  expect(caseRequest(partial,'pressure-1').calculation.fad.edge).toBeNull();
  expect(caseResult(partial,'pressure-1').result.fad.points.find(p=>p.position==='base').kr).not.toBeNull();
});

test('outside study coefficients retain their own surface and cannot unlock changed geometry',async({page})=>{
  await openExample(page,'demethanizer-cd1-2');await start(page,'depth','.085');
  // The main editor can show a different method; the dialog must use the captured case.
  await page.locator('#nav-reference').click();await page.locator('#reference-view [data-example="sample-9-5"]').click();   // 0.99.40 (U6)await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Studies');await preview(page);await openData(page,'depth-1');
  await expect(page.locator('#study-data-dialog')).toContainText('KCSCLE2 · outside surface · Table 9B.13');
  await expect(page.locator('#study-data-dialog')).toContainText('blocked even with manual rows');
  const catalog=await (await page.request.get('/api/catalog')).json(),outside=catalog.examples.find(e=>e.id==='demethanizer-cd1-2');
  await coefficients(page,outside.a0.join(' '));await page.locator('#study-data-coefficients').click();
  await expect(page.locator('#study-data-dialog .dialog-error')).toContainText('A1 needs exactly 7');
  await page.locator('#study-data-a1').fill(outside.a1.join(' '));await page.locator('#study-data-coefficients').click();
  const blocked=await preview(page);
  expect(caseRequest(blocked,'depth-1').calculation.coefficients.surface).toBe('outside');
  expect(caseResult(blocked,'depth-1').status).toBe('blocked');
  expect(caseResult(blocked,'baseline').result.primary_loading.crack_face_pressure).toBe(0);
  await openData(page,'depth-1');await expect(page.locator('#study-data-xi')).toBeDisabled();
  await expect(page.locator('#study-data-xi-note')).not.toContainText('[object Object]');
});

test('applying case rows during a delayed preview discards the obsolete response',async({page})=>{
  await openExample(page);await start(page);
  let release;const held=new Promise(resolve=>{release=resolve;});
  await page.route('**/api/studies/preview',async route=>{const response=await route.fetch();await held;await route.fulfill({response});});
  try {
    const pending=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview'));
    await page.locator('#study-preview').click();await expect(page.locator('#study-results')).toHaveAttribute('data-state','calculating');
    await openData(page,'depth-1');await expect(page.locator('#study-data-xi')).toBeDisabled();
    await coefficients(page);await page.locator('#study-data-coefficients').click();release();await pending;
    await expect(page.locator('#study-results')).toHaveAttribute('data-state','stale');
    await expect(page.locator('[data-result-case]')).toHaveCount(0);
  } finally {release();await page.unroute('**/api/studies/preview');}
  const current=await preview(page);expect(caseResult(current,'depth-1').status).toBe('incomplete');
  expect(caseRequest(current,'depth-1').calculation.coefficients.source).toBe(source);
});

test('a delayed save cannot mark newer manual data as saved',async({page})=>{
  await openExample(page);await start(page,'pressure','280');const before=await preview(page);
  let release;const held=new Promise(resolve=>{release=resolve;});
  await page.route('**/api/studies',async route=>{
    if(route.request().method()!=='POST')return route.continue();
    const response=await route.fetch();await held;await route.fulfill({response});
  });
  try {
    const pending=page.waitForResponse(r=>r.url().endsWith('/api/studies')&&r.request().method()==='POST');
    await page.locator('#study-save').click();await openData(page,'pressure-1');await xi(page);
    await page.locator('#study-data-xi').click();release();const response=await pending;const saved=await response.json();
    expect(saved.preview).toEqual(before);
    await expect(page.locator('#study-state-chip')).toHaveText('UNSAVED WORKING STUDY');
    await expect(page.locator('#study-results')).toHaveAttribute('data-state','stale');
    const next=await preview(page);expect(caseResult(next,'pressure-1').status).toBe('calculated');
    await expect(page.locator('#study-save')).toBeEnabled();
  } finally {release();await page.unroute('**/api/studies');}
});
