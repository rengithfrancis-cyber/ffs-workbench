const {test,expect,tab,fillInputs,runCurrent}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const PSI_TO_MPA=0.006894757293168361;

// 0.99.75: Codex's review of 0.99.74 (docs/CODEX_REVIEW_09974.md), R-89 (P1). A unit switch converted the applied σ0–σ4 but neither the
// recorded membrane-and-bending basis nor the builder's staged σm and σb, so the basis read 20000/5000 "MPa" after an applied US entry
// (a run then reported the basis as not matching), and entries typed before the switch were built in the new units unconverted: SI values
// switched to US and built gave coefficients about 145 times too small and Lr 0.0041 instead of 0.5997. The shared unit transition now
// converts the basis and the staged entries and drops a result fitted in the old units. Codex's three reproductions, inverted.

async function newMembraneBending(page){
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();await page.waitForLoadState('networkidle');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('R-89 units');await page.locator('#start-title-input').fill('σm and σb across a unit switch');
  await page.locator('#ns-loading').selectOption('membrane_bending');
  await page.locator('#start-submit').click();await busy(page);
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','0'],['yield_strength','38000'],['residual_stress','0'],['toughness','80']]);
}
async function buildApply(page,sm,sb){
  if(!(await page.locator('#profile-builder').count()))await page.locator('#profile-open').click();
  await page.locator('#profile-method').selectOption('membrane_bending');
  await page.locator('#profile-membrane').fill(String(sm));await page.locator('#profile-bending').fill(String(sb));
  await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
}
const coefficient=async(page,i)=>Number(await page.locator(`#stress_${i}`).inputValue());

test('R-89 (1): an applied basis converts with the unit switch; the run still reproduces it',async({page})=>{
  test.setTimeout(120000);
  await newMembraneBending(page);
  await buildApply(page,20000,5000);
  await page.locator('#units').selectOption('SI');await busy(page);
  expect(await coefficient(page,0)).toBeCloseTo(25000*PSI_TO_MPA,6);expect(await coefficient(page,1)).toBeCloseTo(-10000*PSI_TO_MPA,6);
  await expect(page.locator('#profile-basis')).toContainText('137.8951');                                        // 0.99.74: "σm = 20000 … MPa"
  await expect(page.locator('#profile-basis')).toContainText('34.47379');
  const run=await runCurrent(page);const res=run.result||run;
  expect(res.primary_profile.matches_inputs).toBe(true);                                                         // 0.99.74: false
  expect(res.primary_profile.membrane_stress).toBeCloseTo(20000*PSI_TO_MPA,6);
});

test('R-89 (2): entries staged in the builder convert before they are built; a fit made in the old units is dropped',async({page})=>{
  test.setTimeout(120000);
  await newMembraneBending(page);
  await page.locator('#profile-open').click();await page.locator('#profile-method').selectOption('membrane_bending');
  await page.locator('#profile-membrane').fill('20000');await page.locator('#profile-bending').fill('5000');
  await page.locator('#profile-build').click();await busy(page);await expect(page.locator('#profile-apply')).toBeVisible();
  await page.locator('#units').selectOption('SI');await busy(page);
  await expect(page.locator('#profile-membrane')).toHaveValue(/^137\.895/);                                      // 0.99.74: 20000 under an MPa label
  await expect(page.locator('#profile-bending')).toHaveValue(/^34\.4737/);
  await expect(page.locator('#profile-apply')).toHaveCount(0);                                                   // the old-unit fit cannot be applied
  await expect(page.locator('#profile-converted-note')).toContainText('fit the profile again');
  await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
  expect(await coefficient(page,0)).toBeCloseTo(25000*PSI_TO_MPA,6);expect(await coefficient(page,1)).toBeCloseTo(-10000*PSI_TO_MPA,6);   // 0.99.74: 25000, −10000 "MPa"
});

test('R-89 (3): SI entries switched to US before building give the physical loading, Lr 0.5997 not 0.0041',async({page})=>{
  test.setTimeout(120000);
  await newMembraneBending(page);
  await page.locator('#units').selectOption('SI');await busy(page);
  await page.locator('#profile-open').click();await page.locator('#profile-method').selectOption('membrane_bending');
  await page.locator('#profile-membrane').fill('137.89514586336722');await page.locator('#profile-bending').fill('34.473786465841805');
  await page.locator('#units').selectOption('US');await busy(page);
  await expect(page.locator('#profile-membrane')).toHaveValue(/^20000/);await expect(page.locator('#profile-bending')).toHaveValue(/^5000/);
  await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
  expect(await coefficient(page,0)).toBeCloseTo(25000,6);expect(await coefficient(page,1)).toBeCloseTo(-10000,6);   // 0.99.74: 172.37, −68.95 "psi"
  const run=await runCurrent(page);const res=run.result||run;
  expect(res.lr).toBeCloseTo(0.5996875551,6);                                                                    // Codex's correct physical loading; 0.99.74 gave 0.0041347
  expect(res.primary_profile.matches_inputs).toBe(true);
});

test.beforeEach(async({request},info)=>{const h=await request.get('/api/health');expect(h.headers()['x-ffs-version']).toBe('0.99.75');const js=await request.get('/app.js');expect(await js.text()).toContain("FRONTEND_VERSION='0.99.75'");await info.attach('served-version',{body:JSON.stringify({health:await h.json(),header:h.headers()['x-ffs-version']}),contentType:'application/json'});});
