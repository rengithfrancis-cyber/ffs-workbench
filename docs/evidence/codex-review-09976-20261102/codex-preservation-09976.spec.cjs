const {test,expect,tab,fillInputs,runCurrent}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const PSI_TO_MPA=0.006894757293168361;

// 0.99.76: Codex's review of 0.99.74 (docs/CODEX_REVIEW_09974.md), R-89 (P1). A unit switch converted the applied σ0–σ4 but neither the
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

test.beforeEach(async({request},info)=>{const h=await request.get('/api/health');expect(h.headers()['x-ffs-version']).toBe('0.99.76');const js=await request.get('/app.js');expect(await js.text()).toContain("FRONTEND_VERSION='0.99.76'");await info.attach('served-version',{body:JSON.stringify({health:await h.json(),header:h.headers()['x-ffs-version']}),contentType:'application/json'});});

const fs=require('node:fs'),path=require('node:path');const out=path.resolve(__dirname,'../../../codex-review-09976-evidence');
test('independent SI draft reload and both unit legs retain basis and Lr',async({page})=>{
 await newMembraneBending(page);await buildApply(page,20000,5000);await page.locator('#units').selectOption('SI');await busy(page);
 const create=page.waitForResponse(r=>r.request().method()==='POST'&&/\/api\/drafts$/.test(r.url()));const a=await runCurrent(page);const draft=await (await create).json();
 await page.reload();await busy(page);await page.locator(`[data-draft="${draft.id}"]`).first().click();await busy(page);await tab(page,'Assessment');
 expect(await coefficient(page,0)).toBeCloseTo(25000*PSI_TO_MPA,6);await expect(page.locator('#profile-basis')).toContainText('137.8951');
 const b=await runCurrent(page);await page.locator('#units').selectOption('US');await busy(page);await expect(page.locator('#profile-basis')).toContainText('20,000');expect(await coefficient(page,0)).toBeCloseTo(25000,6);
 const c=await runCurrent(page);await page.locator('#units').selectOption('SI');await busy(page);const d=await runCurrent(page);
 const runs=[a,b,c,d].map(x=>x.result||x);for(const r of runs){expect(r.primary_profile.matches_inputs).toBe(true);expect(r.lr).toBeCloseTo(0.5996875551,6);}
 fs.writeFileSync(path.join(out,'draft-roundtrip.json'),JSON.stringify({draft,runs},null,2));await page.screenshot({path:path.join(out,'roundtrip.png'),fullPage:true});
});
for(const mode of ['distance','x_over_t'])test('independent point builder conversion '+mode,async({page})=>{
 await newMembraneBending(page);await page.locator('#profile-open').click();await page.locator('#profile-x-basis').selectOption(mode);
 await page.locator('#profile-points').fill('# engineer note\n0 25000\n0.25 22500\n0.5 20000\n0.75 17500\n1 15000');
 await page.locator('#profile-build').click();await busy(page);await expect(page.locator('#profile-apply')).toBeVisible();await page.locator('#units').selectOption('SI');await busy(page);await expect(page.locator('#profile-apply')).toHaveCount(0);
 const text=await page.locator('#profile-points').inputValue(),rows=text.split('\n').slice(1).map(l=>l.split(/\s+/).map(Number));
 expect(rows[4][0]).toBeCloseTo(mode==='distance'?25.4:1,9);expect(rows[0][1]).toBeCloseTo(25000*PSI_TO_MPA,8);
 await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
 const run=await runCurrent(page),r=run.result||run;expect(r.primary_profile.matches_inputs).toBe(true);expect(r.lr).toBeCloseTo(.5996875551,6);
 fs.writeFileSync(path.join(out,'points-'+mode+'.json'),JSON.stringify({text,r},null,2));
});
test('a delayed old-unit fit cannot restore Apply after switching units',async({page})=>{
 await newMembraneBending(page);await page.locator('#profile-open').click();await page.locator('#profile-method').selectOption('membrane_bending');await page.locator('#profile-membrane').fill('20000');await page.locator('#profile-bending').fill('5000');
 let release,ready;const held=new Promise(r=>release=r),started=new Promise(r=>ready=r);await page.route('**/api/primary-profile',async route=>{const response=await route.fetch();ready();await held;await route.fulfill({response});});
 await page.locator('#profile-build').click();await started;await page.locator('#units').selectOption('SI');release();await busy(page);
 await expect(page.locator('#profile-membrane')).toHaveValue(/^137.895/);await expect(page.locator('#profile-apply')).toHaveCount(0);
 await page.unroute('**/api/primary-profile');await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);expect(await coefficient(page,0)).toBeCloseTo(25000*PSI_TO_MPA,6);
});
