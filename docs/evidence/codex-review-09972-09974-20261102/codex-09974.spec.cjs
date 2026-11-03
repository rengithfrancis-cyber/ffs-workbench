const {test,expect,tab,fillInputs,runCurrent}=require('./fixtures.cjs');
const fs=require('node:fs'),path=require('node:path');
const out=path.resolve(__dirname,'../../../codex-review-09974-evidence');
const busy=p=>expect(p.locator('body')).toHaveAttribute('aria-busy','false');
async function setup(p){
 await p.goto('/');await busy(p);await p.locator('#home-new-assessment').click();await p.waitForLoadState('networkidle');
 await p.locator('#start-project').selectOption('__new');await p.locator('#start-new-project').fill('Independent units');await p.locator('#start-title-input').fill('Membrane units');await p.locator('#ns-loading').selectOption('membrane_bending');await p.locator('#start-submit').click();await busy(p);
 await fillInputs(p,[['inside_radius','60'],['thickness','1'],['depth','0.2'],['half_length','1.6'],['pressure','0'],['yield_strength','38000'],['residual_stress','0'],['toughness','80']]);
 await p.locator('#profile-open').click();await p.locator('#profile-method').selectOption('membrane_bending');
 await p.locator('#profile-membrane').fill('20000');await p.locator('#profile-bending').fill('5000');
}
test('R89 applied membrane basis fails to convert with coefficients',async({page})=>{
 await setup(page);await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
 await page.locator('#units').selectOption('SI');await busy(page);
 const basis=await page.locator('#profile-basis').innerText();const c0=await page.locator('#stress_0').inputValue();
 await page.screenshot({path:path.join(out,'applied-basis-si.png'),fullPage:true});
 const run=await runCurrent(page),r=run.result||run;
 fs.writeFileSync(path.join(out,'applied-basis-si.json'),JSON.stringify({basis,c0,result:r},null,2));
 expect(Number(c0)).toBeCloseTo(172.368932329209,5);
 expect(basis).toContain('20,000');expect(basis).toContain('MPa');expect(r.primary_profile.matches_inputs).toBe(false);
});
test('R89 staged membrane inputs survive unit change without conversion',async({page})=>{
 await setup(page);await page.locator('#units').selectOption('SI');await busy(page);
 const m=await page.locator('#profile-membrane').inputValue(),label=await page.locator('label[for="profile-membrane"]').innerText();
 await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
 const c0=await page.locator('#stress_0').inputValue();
 await page.screenshot({path:path.join(out,'staged-units-si.png'),fullPage:true});
 fs.writeFileSync(path.join(out,'staged-units-si.json'),JSON.stringify({m,label,c0,expected_c0:172.368932329209},null,2));
 expect(m).toBe('20000');expect(label).toContain('MPa');expect(Number(c0)).toBe(25000);
});

test('R89 SI to US understates staged primary loading in completed run',async({page,request})=>{
 await setup(page);await page.locator('#units').selectOption('SI');await busy(page);
 await page.locator('#profile-membrane').fill('137.89514586336722');await page.locator('#profile-bending').fill('34.473786465841805');
 await page.locator('#units').selectOption('US');await busy(page);await page.locator('#profile-build').click();await busy(page);await page.locator('#profile-apply').click();await busy(page);
 const sent=page.waitForRequest(r=>r.method()==='POST'&&/\/api\/drafts$/.test(r.url()));const run=await runCurrent(page),r=run.result||run;
 const body=(await sent).postDataJSON(),calc=body.calculation||body;
 const correct=structuredClone(calc);correct.inputs.primary_stress=[25000,-10000,0,0,0];correct.primary_profile.membrane_stress=20000;correct.primary_profile.bending_stress=5000;
 const response=await request.post('/api/calculate',{data:correct});expect(response.status()).toBe(200);const expected=await response.json();
 fs.writeFileSync(path.join(out,'si-to-us-run.json'),JSON.stringify({actualRequest:calc,actual:r,corrected:expected},null,2));
 expect(calc.inputs.primary_stress[0]).toBeCloseTo(172.368932329209,5);expect(r.primary_profile.matches_inputs).toBe(true);
});
