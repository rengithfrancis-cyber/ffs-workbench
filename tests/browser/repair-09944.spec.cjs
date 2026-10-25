const {test,expect,fillInputs,runCurrent,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.44 (EDR-H85): findings of the multi-agent code review of 0.99.43 (docs/REVIEW_REPAIR_09944_INCREMENT.md).

async function startCylinder(page,title){
  await page.goto('/');await busy(page);await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill(title);
  await page.locator('#start-title-input').fill(title);await page.locator('#ns-component').selectOption('cylinder');
}

test('F2: a template saved after a route edit carries the earlier declaration and is marked derived',async({page})=>{
  await startCylinder(page,'Cylinder then plate');
  await page.locator('#start-submit').click();await busy(page);
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','275'],['yield_strength','38000'],['residual_stress','0'],['toughness','53.5231']]);
  await runCurrent(page);await busy(page);
  await tab(page,'Method & coefficients');await page.locator('#component-geometry').selectOption('plate');
  await tab(page,'Basis & revisions');await page.locator('#save-template').click();await page.locator('#tpl-name').fill('Plate template');
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&/\/api\/templates$/.test(r.url()));
  await page.locator('#tpl-submit').click();const r=await response,sent=r.request().postDataJSON();
  expect(sent.declaration).toBeNull();
  expect(sent.prior_declaration.component).toBe('cylinder');expect(sent.prior_declaration.orientation).toBe('longitudinal');   // 0.99.43: not sent
  expect(r.status()).toBe(201);const t=await r.json();
  expect(t.route).toBe('plt_surface');expect(t.declaration_derived).toBe(true);expect(t.declaration.orientation).toBe('longitudinal');
});

test('F10: a late solution-guide response keeps the focus and caret in the reason field inside the card',async({page})=>{
  await startCylinder(page,'Reason focus');
  let release,held=0;const gate=new Promise(resolve=>{release=resolve;});
  await page.route('**/api/solution-guide',async route=>{
    if(!page.isClosed()&&await page.locator('#sg-reason').count()&&!held){const response=await route.fetch();held=1;await gate;await route.fulfill({response});}
    else await route.continue();
  });
  try{
    await page.locator('#start-submit').click();await busy(page);
    await tab(page,'Method & coefficients');
    const open=async()=>{if(await page.locator('#guide-details').count()&&!await page.locator('#guide-details').evaluate(d=>d.open))await page.locator('#guide-details > summary').click();};
    await open();await expect(page.locator('#sg-reason')).toBeVisible();
    // a declaration change re-asks the guide while a selection (and so the reason field) exists
    await page.locator('#sg-surface').selectOption('outside');
    await expect.poll(()=>held).toBe(1);
    await open();
    await page.locator('#sg-reason').fill('Typed while the guide was loading');
    await page.locator('#sg-reason').press('ArrowLeft');
    const response=page.waitForResponse(r=>/\/api\/solution-guide$/.test(r.url()));release();await response;
    await expect(page.locator('#solution-guide-card')).not.toContainText('Loading candidates');
    await expect(page.locator('#sg-reason')).toBeFocused();                                             // 0.99.43: focus lost
    await expect(page.locator('#sg-reason')).toHaveValue('Typed while the guide was loading');
    expect(await page.locator('#sg-reason').evaluate(el=>el.selectionStart)).toBe('Typed while the guide was loading'.length-1);
  }finally{release();}
});
