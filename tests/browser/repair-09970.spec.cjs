const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.70: Codex's review of 0.99.69 (docs/CODEX_REVIEW_09969.md). R-87 (P2): applying a library material set the Assessment yield directly,
// so the linked 9F and 9D yields stayed at the old value, were shown as "Entered" with no relink button, and still followed the next typed
// edit. Every change of the Assessment yield now passes through one transition (linked consumers follow, entered ones stay) and the
// displays read the link flags alone. R-88 (P3): the SI default-cap display said 110 MPa√m while the engine uses the converted 100 ksi√in
// (109.88 MPa√m); the display now comes from the same conversion. F2-3d (Codex's reproduction): the live toughness preview and the
// completeness strip now run for Reference examples too. Codex's probes, inverted.

const LIBRARY={name:'Synthetic 45 ksi plate',specification:'SA-TEST 45',product_form:'plate',material_group:null,material_class:'c_mn',unit_system:'US',yield_rt:45000,tensile_rt:70000,modulus:null,modulus_note:'',provenance:{source:'Review fixture',edition:'',reference:'',note:''},notes:''};
const derived=(page,key)=>page.locator(`#derived-${key}`);
async function linkedConsumers(page){
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('asme_viii');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(derived(page,'specified_yield')).toBeVisible();await expect(derived(page,'residual-yield_strength')).toBeVisible();
}
async function createLibrary(request){const created=await request.post('/api/library/materials',{data:LIBRARY});expect(created.status()).toBe(201);return (await created.json()).id;}   // before the page loads its library list
async function applyLibrary(page,id){
  await page.locator('#library-material').selectOption(id);await page.locator('#library-apply').click();await busy(page);
  await expect(page.locator('#material-reference')).toContainText('Synthetic 45 ksi plate');
}

test('R-87: applying a library material moves the linked 9F and 9D yields with the Assessment yield; a later typed edit still follows',async({page,request})=>{
  const id=await createLibrary(request);
  await linkedConsumers(page);
  await applyLibrary(page,id);
  await expect(derived(page,'specified_yield')).toBeVisible();                                                   // 0.99.69: an input labelled "Entered" at the stale 38000
  await expect(derived(page,'residual-yield_strength')).toBeVisible();
  await expect(derived(page,'specified_yield')).toContainText('45,000');
  await expect(derived(page,'residual-yield_strength')).toContainText('45,000');
  await expect(page.locator('#property-specified_yield')).toHaveValue('45000');
  await expect(page.locator('#property-yield_strength')).toHaveValue('45000');
  await expect(page.locator('#yield_strength')).toHaveValue('45000');                                            // 0.99.72: the yield is on this tab
  await page.locator('#yield_strength').fill('46000');await page.locator('#yield_strength').dispatchEvent('input');
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(derived(page,'specified_yield')).toContainText('46,000');await expect(derived(page,'residual-yield_strength')).toContainText('46,000');
});

test('R-87 control: entered 9F and 9D yields survive a library application and a later Assessment edit, and offer the way back',async({page,request})=>{
  const id=await createLibrary(request);
  await linkedConsumers(page);
  await page.locator('[data-reveal-field="specified_yield"]').click();
  await page.locator('#property-specified_yield').fill('36000');await page.locator('#property-specified_yield').dispatchEvent('input');
  await page.locator('[data-reveal-field="residual-yield_strength"]').click();
  await page.locator('#property-yield_strength').fill('38500');await page.locator('#property-yield_strength').dispatchEvent('input');
  await applyLibrary(page,id);
  await expect(page.locator('#property-specified_yield')).toHaveValue('36000');await expect(page.locator('#property-yield_strength')).toHaveValue('38500');
  await expect(page.locator('#property-specified_yield-note')).toContainText('Entered');
  await expect(page.locator('[data-relink-field="specified_yield"]')).toContainText('45,000');                  // the way back names the shared value
  await page.locator('#yield_strength').fill('46000');await page.locator('#yield_strength').dispatchEvent('input');
  await tab(page,'Assessment');await tab(page,'Material & stress');
  await expect(page.locator('#property-specified_yield')).toHaveValue('36000');await expect(page.locator('#property-yield_strength')).toHaveValue('38500');
});

test('R-88: the SI default cap shown is the converted 100 ksi√in the engine uses, not a rounded 110 MPa√m',async({page})=>{
  await openExample(page);await page.locator('#units').selectOption('SI');await busy(page);
  await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('indexed_curve');
  await expect(derived(page,'upper_shelf_toughness')).toContainText('109.88 MPa√m');                           // 0.99.69: "110 MPa√m"
  await expect(derived(page,'upper_shelf_toughness')).toContainText('100 ksi√in converted');
  await expect(derived(page,'upper_shelf_toughness')).not.toContainText('110 MPa√m');
});

test('F2-3d: a Reference example shows the live toughness preview and the completeness strip once its inputs are complete',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await expect(page.locator('#properties-check')).toBeVisible();                                                 // 0.99.69: absent for Reference examples
  await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('#material-hydrogen').selectOption('no');
  await page.locator('#property-reference_temperature').fill('0');await page.locator('#property-reference_temperature').dispatchEvent('input');
  await page.locator('#property-material-reference_source').fill('Supplied Tref (test)');await page.locator('#property-material-reference_source').dispatchEvent('input');
  await page.locator('#property-material-applicability_note').fill('Ferritic plate (test)');await page.locator('#property-material-applicability_note').dispatchEvent('input');
  await expect(page.locator('#material-preview')).toContainText(/Kmat = \d/);                                    // 0.99.69: "Kmat appears here once its inputs are entered"
  await expect(page.locator('#material-preview')).toContainText('Tref');
  await tab(page,'Assessment');await expect(page.locator('#toughness-line')).toContainText(/Kmat = \d/);
});
