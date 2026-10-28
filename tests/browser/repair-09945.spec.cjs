const fs=require('node:fs'),path=require('node:path');
const {test,expect,runCurrent,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const EVIDENCE=path.join(__dirname,'../../docs/evidence/codex-review-09941-09944-20261025');

// 0.99.45 (EDR-H86): Codex's closure review of 0.99.41–0.99.44 (docs/CODEX_REVIEW_09941_09944.md).

test('R-67: a correctly declared template with an empty route block starts, opens every step and runs',async({page})=>{
  const body=JSON.parse(fs.readFileSync(path.join(EVIDENCE,'correct-empty-circ-template.json'),'utf8'));
  await page.goto('/');await busy(page);
  const r=await page.request.post('/api/templates',{data:body});expect(r.status()).toBe(201);const t=await r.json();
  await page.reload();await busy(page);
  await page.locator(`[data-template-start="${t.id}"]`).click();
  await page.waitForLoadState('networkidle');await page.locator('#start-project').selectOption('__new');   // 0.99.48 (Codex review of 0.99.47): the dialog has loaded before it is filled
  await page.locator('#start-new-project').fill('Defaulted block');await page.locator('#start-title-input').fill('Correct circ declaration');
  await page.locator('#start-submit').click();await busy(page);
  for(const name of ['Assessment','Method & coefficients','Material & stress','Applicability','Basis & revisions'])
    {await tab(page,name);await busy(page);}                                                   // 0.99.44: Method threw on surface.toUpperCase()
  await tab(page,'Method & coefficients');
  await expect(page.locator('#workspace-view')).toContainText('INSIDE');
  const result=await runCurrent(page);
  expect(result.method||result.result?.method).toBe('KCSCCE1');
});

test('R-68: a malformed template is refused with its reason and the library still lists',async({page})=>{
  await page.goto('/');await busy(page);
  const r=await page.request.post('/api/templates',{data:{name:'Bad',declaration:null,calculation:{example_id:'sample-9-5',inputs:{unit_system:'US',primary_stress:[null,null,null,null,null]},coefficients:5}}});   // 0.99.46 (R-70): inputs states its unit system; 0.99.47 (R-71): its row has its five positions
  expect(r.status()).toBe(422);expect((await r.json()).detail).toContain('coefficients is not a set of options');
  const list=await page.request.get('/api/templates');expect(list.status()).toBe(200);expect(await list.json()).toEqual([]);
});
