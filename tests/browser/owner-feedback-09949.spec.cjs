const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.49 (EDR-H90–H92): the owner's feedback document (docs/evidence/owner-feedback-20261028/). One place for each input, Kmat shown
// before a run, the loadings a flaw can take, and the Annex 9D profile following the declared weld.

async function newCylinder(page,title){
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill(title);await page.locator('#start-title-input').fill(title);
  await expect(page.locator('[name="start-route"]:checked')).toHaveValue('cyl_long_surface');
  await page.locator('#start-submit').click();await busy(page);
}
async function setNumber(page,id,value){const el=page.locator(id);await el.fill(String(value));await el.dispatchEvent('change');}

test('material in one place: the 9F yield is prefilled from the Assessment, Kmat is shown before a run and a wrong-unit yield is refused where it is typed',async({page})=>{
  await newCylinder(page,'Feedback material');
  for(const [k,v] of [['#inside_radius',162],['#thickness',0.5],['#depth',0.0625],['#half_length',0.0625],['#pressure',5000]])await setNumber(page,k,v);
  await tab(page,'Material & stress');for(const [k,v] of [['#residual_stress',0],['#yield_strength',36000]])await setNumber(page,k,v);await tab(page,'Assessment');   // 0.99.72: entered in Material & stress
  await expect(page.locator('#toughness-line')).toContainText('Supplied');
  await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('indexed_curve');
  await page.locator('[data-material-select="tref_method"]').selectOption('charpy_exemption');
  await expect(page.locator('#derived-specified_yield')).toContainText('36,000');                     // Figure 2: typed again, as 36; 0.99.69: shown as derived, not asked
  await expect(page.locator('#property-specified_yield')).toHaveValue('36000');
  await page.locator('[data-reveal-field="specified_yield"]').click();await expect(page.locator('#property-specified_yield-note')).toContainText('from the Assessment');
  await expect(page.locator('#material-preview')).toContainText('once its inputs are entered');      // the assessment temperature is still blank
  await tab(page,'Assessment');await setNumber(page,'#temperature',0);                                 // shown once the toughness method uses it (Figure 1)
  await expect(page.locator('#toughness-line')).toContainText('Kmat');
  await tab(page,'Material & stress');
  await expect(page.locator('#material-preview')).toContainText('Kmat');
  await expect(page.locator('#material-preview')).toContainText('Tref');
  await expect(page.locator('#properties-check')).toContainText('Source of Tref');                   // the two evidence texts are still required
  await expect(page.locator('label[for="property-material-reference_source"]')).toContainText('required');
  await setNumber(page,'#property-specified_yield',36);
  await expect(page.locator('#material-preview')).toContainText('below any structural steel');
  await expect(page.locator('#properties-check')).toContainText('below any structural steel');
  await setNumber(page,'#property-specified_yield',36000);
  await page.locator('#property-material-reference_source').fill('Curve A plate');await page.locator('#property-material-reference_source').dispatchEvent('input');
  await page.locator('#property-material-applicability_note').fill('Ferritic');await page.locator('#property-material-applicability_note').dispatchEvent('input');
  await expect(page.locator('#properties-check')).toContainText('Ready');
  await tab(page,'Assessment');
  await expect(page.locator('#toughness-line')).toContainText('Kmat');
  await expect(page.locator('#toughness-line')).toContainText('KIC');
});

test('flaw size in one place: the 9.3.6 derivation sits under a and c, closed until it is used, and records what it applied',async({page})=>{
  await openExample(page);
  await expect(page.locator('#characterization-details')).not.toHaveAttribute('open','');
  await expect(page.locator('#characterization-summary')).toContainText('Derive a and c');
  await expect(page.locator('#char-measured_length')).toBeHidden();
  await page.locator('#characterization-summary').click();
  await setNumber(page,'#char-measured_length',4);await setNumber(page,'#char-measured_depth',0.25);
  await page.locator('#char-source').fill('UT record 9');await page.locator('#char-source').dispatchEvent('change');
  await page.locator('#characterization-preview').click();
  await page.locator('#characterization-apply').click();
  await expect(page.locator('#half_length')).toHaveValue('2');
  await expect(page.locator('#characterization-derived')).toContainText('2cm = 4');
  await tab(page,'Method & coefficients');await tab(page,'Assessment');                               // re-rendered: a recorded derivation stays open
  await expect(page.locator('#characterization-details')).toHaveAttribute('open','');
  await expect(page.locator('#characterization-state')).toHaveText('RECORDED');
});

test('loading: the guide marks the loadings the flaw cannot take and offers the ones it can',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await expect(page.locator('#sg-loading option[value="force_moment"]')).toHaveText(/not offered for this flaw/);   // no route takes it
  await expect(page.locator('#sg-loading option[value="membrane_bending"]')).not.toHaveText(/not offered/);         // the weight-function route does
  await page.locator('#sg-loading').selectOption('membrane_bending');                                   // Figure 5
  await expect(page.locator('#sg-loading-note')).toContainText('taken by Cylinder, longitudinal surface crack, arbitrary stress (weight function) only');
  await expect(page.locator('#sg-loading-note')).toContainText('takes stress polynomial or pressure');
  await expect(page.locator('[data-candidate="cyl_long_surface"]')).toContainText('LOADING NOT OFFERED');
  await page.locator('#sg-loading').selectOption('force_moment');
  await expect(page.locator('#sg-loading-note')).toContainText('not offered for this flaw');
  await page.locator('[data-sg-loading="pressure"]').click();
  await expect(page.locator('#sg-loading')).toHaveValue('pressure');
  await expect(page.locator('[data-candidate="cyl_long_surface"]')).toContainText('AVAILABLE');
  await expect(page.locator('#sg-loading-note')).toContainText('taken by Cylinder, longitudinal surface crack, semi-elliptical only');   // informative, not a warning
  await expect(page.locator('#sg-loading-note')).not.toHaveClass(/warn/);
  // the start dialog marks them the same way
  await page.goto('/');await busy(page);await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');
  await expect(page.locator('#ns-loading option[value="force_moment"]')).toHaveText(/not offered for this flaw/);
});

test('residual stress: Annex 9D follows the declared weld, the pressure method follows the profile, and the optional inputs are folded away',async({page})=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await expect(page.locator('#pressure-sif')).toHaveValue('example_g0');
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(page.locator('#residual-weld-note')).toContainText('no weld at the flaw');              // the declaration says none (Figure 5)
  await expect(page.locator('#residual-pressure-note')).toContainText('full Eq. 9B.187');             // Figures 7–8: set, not refused at Run
  await expect(page.locator('#residual-optional')).not.toHaveAttribute('open','');
  await expect(page.locator('#property-residual-weld_width')).toBeHidden();
  await expect(page.locator('#property-yield_strength')).toHaveValue(/^\d/);                  // from the Assessment yield
  await tab(page,'Method & coefficients');
  await expect(page.locator('#pressure-sif')).toHaveValue('equation_9b_187');
  // declare a girth weld in the guide: the 9D form follows it
  await page.locator('#sg-orientation').selectOption('circumferential');await page.locator('#sg-joint').selectOption('circumferential_girth');
  await page.locator('[data-apply-candidate="cyl_circ_surface"]').click();await busy(page);
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('uniform');await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(page.locator('#property-residual-weld')).toHaveValue('circumferential_girth');
  await expect(page.locator('#residual-weld-note')).toContainText('Circumferential girth');
  await page.locator('#property-residual-source').fill('WPS-12');await page.locator('#property-residual-applicability_note').fill('As-welded girth');
  const run=await runCurrent(page);
  expect(run.stress_profiles.residual.annex_9d.clause).toMatch(/^9D\.5/);
});
