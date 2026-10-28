const {test,expect,openExample,tab}=require('./fixtures.cjs');

// Codex review 0.53.0, F2: editing a tool input must withdraw the displayed result, status, FAD and result figure at once,
// keep focus in the edited field, and a failed calculation must not bring an old result back.
const TOOLS=[
  {tab:'Bar / bolt crack',p:'br',api:'/api/bar-crack',fill:[['radius','1'],['depth','0.4'],['membrane_stress','20000'],['bending_stress','5000'],['yield_strength','40000'],['toughness','80']],edit:['depth','0.5'],bad:['depth','5']},
  {tab:'Nozzle crack',p:'nz',api:'/api/nozzle-crack',fill:[['thickness','1'],['nozzle_thickness','0.8'],['nozzle_diameter','12'],['depth','0.2'],['nominal_stress','15000'],['scf','2.5'],['yield_strength','40000'],['toughness','80']],edit:['nominal_stress','16000'],bad:['depth','0.9']},
  {tab:'Embedded crack',p:'em',api:'/api/embedded-crack',fill:[['thickness','1'],['depth','0.1'],['d1','0.35'],['half_length','0.4'],['membrane_stress','10000'],['bending_stress','2000'],['yield_strength','40000'],['toughness','80']],edit:['d1','0.4'],bad:['d1','0.95']},
  {tab:'Plate crack',p:'pl',api:'/api/plate-crack',fill:[['thickness','1'],['depth','0.3'],['half_length','1.2'],['membrane_stress','20000'],['yield_strength','40000'],['toughness','80']],edit:['depth','0.35'],bad:['depth','2']},
  {tab:'Sphere crack',p:'sp',api:'/api/sphere-crack',fill:[['inside_radius','100'],['thickness','2'],['depth','0.5'],['half_length','2'],['pressure','300'],['yield_strength','40000'],['toughness','100']],edit:['pressure','320'],bad:['depth','3']},
];

test('tool results are withdrawn as soon as an input changes and do not return after a failed calculation',async({page})=>{
  await openExample(page);
  for(const t of TOOLS){
    await tab(page,t.tab);
    for(const [k,v] of t.fill)await page.locator(`#${t.p}-${k}`).fill(v);
    const ok=page.waitForResponse(r=>r.url().endsWith(t.api));await page.locator(`#${t.p}-run`).click();expect((await ok).status(),t.tab).toBe(200);
    const result=page.locator(`#${t.p}-result`);
    await expect(result.locator('svg.fad-figure'),t.tab).toHaveCount(1);
    await expect(page.locator(`#${t.p}-figure-card`),t.tab).toHaveCount(1);
    const field=page.locator(`#${t.p}-${t.edit[0]}`);
    await field.fill(t.edit[1]);
    await expect(result.locator('.chip'),t.tab).toHaveText('INPUTS CHANGED');
    await expect(result.locator('[data-stale-note]'),t.tab).toHaveCount(1);
    await expect(result.locator('svg.fad-figure'),t.tab).toHaveCount(0);
    await expect(result,t.tab).not.toContainText('WITHIN ENVELOPE');
    await expect(page.locator(`#${t.p}-figure-card`),t.tab).toHaveCount(0);
    await expect(field,t.tab).toBeFocused();
    // A failed calculation leaves no result on screen.
    await page.locator(`#${t.p}-${t.bad[0]}`).fill(t.bad[1]);
    const bad=page.waitForResponse(r=>r.url().endsWith(t.api));await page.locator(`#${t.p}-run`).click();expect((await bad).status(),t.tab).toBe(422);
    await expect(result.locator('svg.fad-figure'),t.tab).toHaveCount(0);
    await expect(page.locator(`#${t.p}-figure-card`),t.tab).toHaveCount(0);
  }
});

// Codex review 0.54.1, R1: fatigue-growth scalar fields and multiple-flaw rows invalidate while typing, before the field loses focus.
test('fatigue-growth and multiple-flaw results are withdrawn while typing, before blur',async({page})=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Fatigue growth · 9F.5');
  await page.locator('#growth-target_cycles').fill('1000');
  const grown=page.waitForResponse(r=>r.url().endsWith('/api/crack-growth'));await page.locator('#growth-run').click();expect((await grown).ok()).toBeTruthy();
  await expect(page.locator('#growth-result .chip')).not.toHaveText('INPUTS CHANGED');
  const cycles=page.locator('#growth-target_cycles');
  await cycles.selectText();await cycles.pressSequentially('10000');                       // typing only: no change event, no blur
  await expect(page.locator('#growth-result .chip')).toHaveText('INPUTS CHANGED');
  await expect(page.locator('#growth-result [data-stale-note]')).toHaveCount(1);
  await expect(cycles).toBeFocused();
  await expect(cycles).toHaveValue('10000');

  await tab(page,'Assessment');
  await page.locator('#characterization-summary').click();await page.locator('#multiple-flaws summary').click();   // 0.99.49: the derivation sits under a and c, closed until used
  await page.locator('#flaw-add').click();await page.locator('#flaw-add').click();
  const set=async(row,values)=>{for(const [k,v] of Object.entries(values))await page.locator(`[data-flaw-row="${row}"][data-flaw-key="${k}"]`).fill(String(v));};
  await set(0,{label:'A',start:0,length:1,depth:0.2});await set(1,{label:'B',start:1.05,length:0.8,depth:0.15});
  const grouped=page.waitForResponse(r=>r.url().endsWith('/api/multiple-flaws'));await page.locator('#flaw-group').click();expect((await grouped).ok()).toBeTruthy();
  await expect(page.locator('#multiple-flaw-result')).toContainText('Figure 9.8');
  const depth=page.locator('[data-flaw-row="1"][data-flaw-key="depth"]');
  await depth.selectText();await depth.pressSequentially('0.25');
  await expect(page.locator('#multiple-flaw-result [data-stale-note]')).toHaveCount(1);
  await expect(page.locator('#multiple-flaw-result')).not.toContainText('Figure 9.8');
  await expect(depth).toBeFocused();
  await expect(depth).toHaveValue('0.25');
});
