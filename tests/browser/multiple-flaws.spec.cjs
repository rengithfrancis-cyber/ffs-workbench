const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

async function setFlaw(page,row,values){
  for(const [key,value] of Object.entries(values)){
    const field=page.locator(`[data-flaw-row="${row}"][data-flaw-key="${key}"]`);
    await field.fill(String(value));await field.dispatchEvent('change');
  }
}

test('9.3.6.5 groups surface flaws, feeds the selected flaw to characterization and records it',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Assessment');
  await page.locator('#characterization-summary').click();                                            // 0.99.49: the derivation sits under a and c, closed until used
  await page.locator('#multiple-flaws summary').click();
  await page.locator('#flaw-add').click();await page.locator('#flaw-add').click();await page.locator('#flaw-add').click();
  await setFlaw(page,0,{label:'A',start:0,length:1,depth:0.2});
  await setFlaw(page,1,{label:'B',start:1.05,length:0.8,depth:0.15});
  await setFlaw(page,2,{label:'C',plane_offset:0.3,start:3,length:0.6,depth:0.1});
  const grouped=page.waitForResponse(r=>r.url().endsWith('/api/multiple-flaws'));
  await page.locator('#flaw-group').click();const result=await (await grouped).json();
  expect(result.groups.map(g=>g.members)).toEqual([[0,1],[2]]);
  await expect(page.locator('#multiple-flaw-result')).toContainText('Figure 9.8(b)');
  await page.locator('[data-flaw-use="0"]').click();
  await expect(page.locator('#char-measured_length')).toHaveValue(/^1\.85/);
  await page.locator('#characterization-preview').click();
  await expect(page.locator('#characterization-apply')).toBeEnabled();
  await page.locator('#characterization-apply').click();
  const run=await runCurrent(page);
  expect(run.characterization.clauses[0]).toBe('9.3.6.5');
  expect(run.characterization.multiple_flaws.groups[0].length).toBeCloseTo(1.85,12);
  expect(run.applicability.checks.find(c=>c.id==='characterization').status).toBe('satisfied');
  await tab(page,'Assessment');
  await testInfo.attach('multiple-flaws',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});

// 0.99.17 (EDR-H56): an embedded flaw in the group — near the surface it is recategorized (Eqs. 9.8/9.9); deeper it combines with a surface flaw
// by the Figure 9.8(b) depth separation and the result is a surface flaw.
test('9.3.6.5 handles embedded flaws: recategorization and the subsurface combination limits',async({page})=>{
  await openExample(page);await tab(page,'Assessment');
  await page.locator('#characterization-summary').click();                                            // 0.99.49: the derivation sits under a and c, closed until used
  await page.locator('#multiple-flaws summary').click();
  await page.locator('#flaw-add').click();await page.locator('#flaw-add').click();
  await setFlaw(page,0,{label:'S',start:0,length:1,depth:0.2});
  await page.locator('[data-flaw-row="1"][data-flaw-key="kind"]').selectOption('embedded');
  await setFlaw(page,1,{label:'E',start:0.2,length:0.5,depth:0.2,ligament:0.3});
  let grouped=page.waitForResponse(r=>r.url().endsWith('/api/multiple-flaws'));
  await page.locator('#flaw-group').click();let result=await (await grouped).json();
  expect(result.groups.length).toBe(1);expect(result.groups[0].kind).toBe('surface');expect(result.groups[0].depth).toBeCloseTo(0.5,12);
  await setFlaw(page,1,{start:5,ligament:0.03});
  grouped=page.waitForResponse(r=>r.url().endsWith('/api/multiple-flaws'));
  await page.locator('#flaw-group').click();result=await (await grouped).json();
  expect(result.recategorized[0].flaw).toBe(1);
  await expect(page.locator('#multiple-flaw-result')).toContainText('recategorized as a surface flaw');
});
