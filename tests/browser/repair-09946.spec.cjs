const fs=require('node:fs'),path=require('node:path');
const {test,expect,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const EVIDENCE=path.join(__dirname,'../../docs/evidence');

// 0.99.46 (EDR-H87): Codex's closure review of 0.99.45 (docs/CODEX_REVIEW_09945.md), R-70.

async function startTemplate(page,id,title){
  await page.goto('/');await busy(page);
  await page.locator(`[data-template-start="${id}"]`).click();
  await page.waitForLoadState('networkidle');
  await expect(page.locator('[name="start-route"]:checked')).toHaveValue('cyl_circ_surface');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill(title);await page.locator('#start-title-input').fill(title);
  await page.locator('#start-submit').click();await busy(page);
}

test('R-70: Codex\'s four unusable templates are refused and never listed',async({page})=>{
  const rows=JSON.parse(fs.readFileSync(path.join(EVIDENCE,'codex-review-09945-20261025/partial-probe.json'),'utf8'));
  await page.goto('/');await busy(page);
  for(const name of ['null_load_case','missing_cases','null_cases','null_declarations']){
    const r=await page.request.post('/api/templates',{data:rows.find(x=>x.name===name).request});
    expect(r.status(),name).toBe(422);                                                 // 0.99.45: 201, consistent, Start failed
    expect((await r.json()).detail).toMatch(/is (missing|empty)/);
  }
  await page.reload();await busy(page);
  await expect(page.locator('[data-template-start]')).toHaveCount(0);
});

test('R-70: every null or omitted member the server accepts gives a template that starts and opens',async({page})=>{
  test.setTimeout(900000);
  const base=JSON.parse(fs.readFileSync(path.join(EVIDENCE,'codex-review-09941-09944-20261025/correct-empty-circ-template.json'),'utf8'));
  const paths=[];
  const walk=(node,at)=>{if(at.length>=4||node===null||typeof node!=='object')return;
    for(const k of Array.isArray(node)?node.keys():Object.keys(node)){paths.push([...at,k]);walk(node[k],[...at,k]);}};
  walk(base.calculation,[]);
  await page.goto('/');await busy(page);
  const accepted=[];let refused=0;
  for(const p of paths){
    if(p[0]==='example_id')continue;
    for(const how of ['null','omit']){
      const body=JSON.parse(JSON.stringify(base));let node=body.calculation;for(const k of p.slice(0,-1))node=node[k];
      const k=p[p.length-1];if(how==='null'){if(node[k]===null)continue;node[k]=null;}else{if(Array.isArray(node))continue;delete node[k];}
      body.name=`${how} ${p.join('.')}`;
      const r=await page.request.post('/api/templates',{data:body});
      expect([201,422],body.name).toContain(r.status());
      if(r.status()===201)accepted.push([(await r.json()).id,body.name]);else refused++;
    }
  }
  expect(accepted.length).toBeGreaterThan(20);expect(refused).toBeGreaterThan(5);
  for(const [id,name] of accepted){
    await startTemplate(page,id,name);
    await expect(page.locator('#error'),name).toBeHidden();
    await tab(page,'Method & coefficients');await busy(page);
    await expect(page.locator('#error'),name).toBeHidden();
  }
});
