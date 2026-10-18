const {test,expect,openExample,tab}=require('./fixtures.cjs');
const {readFile}=require('node:fs/promises');
const {randomUUID}=require('node:crypto');
const path=require('node:path');
const pressureFactor=.006894757293168361;
const fixture=async()=>JSON.parse(await readFile(path.resolve(__dirname,'../../docs/fixtures/study-preview-request.json'),'utf8'));

async function preview(page){
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/studies/preview')&&r.request().method()==='POST');
  await page.locator('#study-preview').click();const response=await pending;expect(response.status()).toBe(200);
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','current');return response.json();
}
async function add(page,variable,values){
  await page.locator('#study-variable').selectOption(variable);await page.locator('#study-values').fill(values);await page.locator('#study-add-values').click();
}
async function archive(page,study){
  const response=await page.request.post('/api/studies/preview',{data:study});expect(response.status(),await response.text()).toBe(200);
  const result=await response.json();
  const saved=await page.request.post('/api/studies',{data:{study,expected_study_hash:result.study_hash,idempotency_key:randomUUID()}});
  expect(saved.status(),await saved.text()).toBe(201);return saved.json();
}
async function openRecord(page,record){
  await tab(page,'Studies');await page.locator(`[data-saved-open="${record.id}"]`).click();
  await expect(page.locator('#saved-record')).toHaveAttribute('data-record',record.id);
}
const markers=(page,id,series)=>page.locator(`[data-plot-case="${id}"][data-plot-series="${series}"]`);

test('study plots preserve calculated, incomplete and blocked cases and clear with edited inputs',async({page},testInfo)=>{
  await openExample(page);await tab(page,'Studies');await page.locator('#study-start').click();
  await expect(page.locator('#study-plots')).toHaveCount(0);
  await add(page,'pressure','280');await add(page,'depth','.21');const shown=await preview(page);
  await expect(page.locator('#study-plots')).toHaveAttribute('data-study-hash',shown.study_hash);
  await expect(page.locator('#study-plot-counts')).toContainText('Lr 2/3 · base Kr 1/3 · edge Kr 1/3');
  await expect(markers(page,'baseline','baseKr')).toHaveAttribute('data-plot-value',String(shown.cases[0].result.fad.points[0].kr));
  await expect(markers(page,'pressure-1','lr')).toHaveCount(1);
  await expect(markers(page,'pressure-1','baseKr')).toHaveCount(0);
  await expect(page.locator('[data-plot-case="depth-1"]')).toHaveCount(0);
  await page.locator('#study-plot-axis').selectOption('depth');await page.locator('#study-plot-case').selectOption('depth-1');
  await expect(page.locator('[data-plot-detail="depth-1"]')).toContainText('Geometry differs');
  await expect(page.locator('[data-plot-detail="depth-1"]')).toContainText('Not available');
  await page.locator('#study-plots').scrollIntoViewIfNeeded();
  await testInfo.attach('study-plots-mixed-desktop',{body:await page.locator('#study-plots').screenshot(),contentType:'image/png'});
  await page.setViewportSize({width:1600,height:1000});
  const columns=await page.locator('.study-plot-grid').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length);
  expect(columns).toBe(2);
  await testInfo.attach('study-plots-wide-columns',{body:await page.locator('#study-plots').screenshot(),contentType:'image/png'});
  await page.locator('[data-case-label="pressure-1"]').fill('New label');
  await expect(page.locator('#study-plots')).toHaveCount(0);
  await expect(page.locator('#study-results')).toHaveAttribute('data-state','stale');
});

test('plot inspection and units leave current preview, export and save identity unchanged',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await tab(page,'Studies');await page.locator('#study-start').click();await add(page,'temperature','40,60');
  const shown=await preview(page),posts=[];
  const capture=r=>{if(r.method()==='POST')posts.push(r.url());};page.on('request',capture);
  await page.locator('#study-plot-axis').selectOption('temperature');await page.locator('#study-plot-units').selectOption('SI');
  expect(Number(await markers(page,'temperature-2','baseKr').getAttribute('data-plot-x'))).toBeCloseTo((60-32)*5/9,12);
  // Select one SVG marker with the keyboard; exact values remain inspectable.
  await markers(page,'temperature-2','baseKr').focus();await page.keyboard.press('Enter');
  await expect(markers(page,'temperature-2','baseKr')).toBeFocused();
  await expect(page.locator('#study-plot-case')).toHaveValue('temperature-2');
  await expect(page.locator('[data-plot-detail="temperature-2"]')).toContainText(String(shown.cases[2].result.fad.points[0].kr));
  await expect(page.locator('#study-plots')).toHaveAttribute('data-study-hash',shown.study_hash);
  await expect(page.locator('#study-save')).toBeEnabled();
  const download=page.waitForEvent('download');await page.locator('#study-export').click();
  const file=await download,exported=JSON.parse(await readFile(await file.path(),'utf8'));
  expect(exported.preview).toEqual(shown);expect(posts).toEqual([]);page.off('request',capture);
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/studies')&&r.request().method()==='POST');
  await page.locator('#study-save').click();const record=await (await pending).json();expect(record.preview).toEqual(shown);
  await expect(page.locator('#study-save')).toBeDisabled();
  await page.locator('#study-plot-axis').selectOption('case');await expect(page.locator('#study-plot-units')).toBeDisabled();
  await expect(page.locator('#study-save')).toBeDisabled();
  await expect(page.locator('#study-state-chip')).toContainText('SAVED ·');
});

test('saved plots convert mixed input units without recalculation or archive changes',async({page})=>{
  await openExample(page);const study=await fixture();study.cases=study.cases.slice(0,2);
  const si=study.cases[1].calculation.inputs;si.unit_system='SI';
  for(const key of ['inside_radius','thickness','depth','half_length'])si[key]*=25.4;
  for(const key of ['pressure','yield_strength','residual_stress'])si[key]*=pressureFactor;
  si.primary_stress=si.primary_stress.map(v=>v*pressureFactor);si.toughness*=pressureFactor*Math.sqrt(.0254);si.temperature=(si.temperature-32)*5/9;
  const record=await archive(page,study),posts=[];page.on('request',r=>{if(r.method()==='POST')posts.push(r.url());});
  await openRecord(page,record);await expect(page.locator('#study-plots')).toHaveAttribute('data-plot-archive','true');
  await page.locator('#study-plot-axis').selectOption('pressure');await page.locator('#study-plot-case').selectOption('pressure-280');
  expect(Number(await markers(page,'pressure-280','lr').getAttribute('data-plot-x'))).toBeCloseTo(280,10);
  await expect(page.locator('[data-plot-detail="pressure-280"]')).toContainText('MPa');
  await page.locator('#study-plot-units').selectOption('SI');
  expect(Number(await markers(page,'baseline','lr').getAttribute('data-plot-x'))).toBeCloseTo(275*pressureFactor,12);
  await expect(markers(page,'pressure-280','lr')).toHaveAttribute('data-plot-x',String(si.pressure));
  await expect(page.locator('#study-plots')).toHaveAttribute('data-study-hash',record.preview.study_hash);
  expect(await (await page.request.get('/api/studies/'+record.id)).json()).toEqual(record);expect(posts).toEqual([]);
});

test('partial outside-envelope results show recorded cut-offs and no invented missing-tip values',async({page},testInfo)=>{
  await openExample(page);const study=await fixture();study.cases=study.cases.slice(0,2);
  const high=study.cases[1];high.id='high';high.label='High load · one synthetic ξ';high.calculation.inputs.pressure=800;
  high.calculation.fad.interaction_mode='manual';
  const preliminary=await (await page.request.post('/api/studies/preview',{data:study})).json();
  const fad=preliminary.cases[1].result.fad;
  high.calculation.fad.base={xi:1.15,source:'Synthetic software lookup',bound_lr:fad.lr,bound_x:fad.points[0].x};
  const record=await archive(page,study);await openRecord(page,record);
  const result=record.preview.cases[1];expect(result.status).toBe('incomplete');expect(result.result.fad.status).toBe('outside_envelope');
  await page.locator('#study-plot-case').selectOption('high');
  await expect(page.locator('[data-plot-detail="high"]')).toContainText('outside envelope');
  await expect(markers(page,'high','lrMax')).toHaveAttribute('data-plot-value',String(result.result.fad.lr_max));
  await expect(markers(page,'high','baseKr')).toHaveAttribute('data-plot-value',String(result.result.fad.points[0].kr));
  await expect(markers(page,'high','edgeKr')).toHaveCount(0);await expect(markers(page,'high','krLimit')).toHaveCount(0);
  await testInfo.attach('study-plots-partial-outside-envelope',{body:await page.locator('#study-plots').screenshot(),contentType:'image/png'});
});

test('twenty-five plotted cases remain inspectable at narrow widths with literal labels',async({page},testInfo)=>{
  await openExample(page);const input=(await fixture()).cases[0].calculation;
  const study={name:'25 explicit cases',cases:Array.from({length:25},(_,i)=>({id:'case-'+i,label:i===24?'<img src=x onerror="alert(1)"> literal case':`Condition ${i+1}`,calculation:structuredClone(input)}))};
  const record=await archive(page,study);await openRecord(page,record);
  await expect(page.locator('#study-plot-case option')).toHaveCount(25);
  await page.setViewportSize({width:390,height:1000});await page.locator('#study-plot-axis').selectOption('temperature');
  await page.locator('#study-plot-case').selectOption('case-24');
  await expect(page.locator('[data-plot-detail="case-24"]')).toContainText('<img src=x');
  await expect(page.locator('#study-plots img')).toHaveCount(0);
  const width=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
  expect(width.scroll).toBeLessThanOrEqual(width.width);
  for(const pane of await page.locator('.study-plot-scroll').all()) {
    const dimensions=await pane.evaluate(el=>({width:el.clientWidth,scroll:el.scrollWidth}));
    expect(dimensions.scroll).toBeGreaterThan(dimensions.width);
    await expect.poll(async()=>pane.evaluate(el=>{
      const p=el.getBoundingClientRect(),m=el.querySelector('[data-plot-case][aria-pressed="true"]').getBoundingClientRect();
      return m.left>=p.left && m.right<=p.right;
    })).toBe(true);
  }
  await expect(page.locator('#study-plots')).toHaveAttribute('data-plot-selected','case-24');
  await testInfo.attach('study-plots-narrow-25-cases',{body:await page.locator('#study-plots').screenshot(),contentType:'image/png'});
  expect(await (await page.request.get('/api/studies/'+record.id)).json()).toEqual(record);
});
