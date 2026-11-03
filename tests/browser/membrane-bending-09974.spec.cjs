const {test,expect,tab,fillInputs,runCurrent}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.74 (owner decision of 2 November 2026, EDR-H99): a flaw declared under membrane and bending on the longitudinal cylinder route is no
// longer "not offered": the Table 9B.12 polynomial solution takes it as the first-order profile σ0 = σm + σb, σ1 = −2σb (x from the
// cracked surface). The start dialog accepts the loading, the profile builder offers "Membrane and bending stresses", applies the
// coefficients and records σm and σb as the basis the run re-derives.

test('a new assessment declared under membrane and bending starts on the polynomial route; σm and σb build σ0 and σ1; the run records the basis',async({page})=>{
  test.setTimeout(120000);
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Membrane and bending');await page.locator('#start-title-input').fill('Shell section under σm and σb');
  await page.locator('#ns-loading').selectOption('membrane_bending');
  await expect(page.locator('#ns-loading option[value="membrane_bending"]')).not.toHaveText(/not offered/);         // 0.99.73: offered by the weight-function route only
  await expect(page.locator('[name="start-route"]:checked')).toHaveValue('cyl_long_surface');
  await page.locator('#start-submit').click();await busy(page);
  await expect(page.locator('#subtitle')).toContainText('KCSCLE2');                                                 // the polynomial solution of the Table 9B.12 route
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','0'],['yield_strength','38000'],['residual_stress','0'],['toughness','80']]);
  await page.locator('#profile-open').click();
  await page.locator('#profile-method').selectOption('membrane_bending');
  await expect(page.locator('#profile-mb-note')).toContainText('σ0 = σm + σb, σ1 = −2σb');
  await page.locator('#profile-membrane').fill('20000');await page.locator('#profile-bending').fill('5000');
  await page.locator('#profile-build').click();await busy(page);
  await expect(page.locator('#profile-result')).toContainText('25,000 · -10,000 · 0 · 0 · 0');
  await page.locator('#profile-apply').click();await busy(page);
  await expect(page.locator('#stress_0')).toHaveValue('25000');await expect(page.locator('#stress_1')).toHaveValue('-10000');
  await expect(page.locator('#profile-basis')).toContainText('σ0 = σm + σb, σ1 = −2σb');
  const sent=page.waitForRequest(r=>r.method()==='POST'&&/\/api\/drafts$/.test(r.url()));                        // a new assessment is saved as a draft first; the run reads it
  const run=await runCurrent(page);
  const body=(await sent).postDataJSON(),calc=body.calculation||body,res=run.result||run;
  expect(calc.primary_profile).toEqual({method:'membrane_bending',membrane_stress:20000,bending_stress:5000,source:''});
  expect(res.primary_profile.matches_inputs).toBe(true);
  expect(res.primary_profile.coefficients).toEqual([25000,-10000,0,0,0]);
});

test('the Method & coefficients guide no longer marks membrane and bending as not offered on the cylinder route',async({page})=>{
  await page.goto('/');await busy(page);
  await page.locator('#nav-reference').click();await page.locator('#reference-view [data-example="sample-9-5"]').click();await busy(page);
  await tab(page,'Method & coefficients');
  await page.locator('#sg-loading').selectOption('membrane_bending');
  await expect(page.locator('[data-candidate="cyl_long_surface"]')).not.toContainText('LOADING NOT OFFERED');
  await expect(page.locator('[data-candidate="cyl_long_surface"]')).toContainText('first-order profile');
  await expect(page.locator('#sg-loading-note:has-text("not offered for this flaw")')).toHaveCount(0);                 // the note is absent or positive
});
