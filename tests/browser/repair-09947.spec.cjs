const fs=require('node:fs'),path=require('node:path');
const {test,expect,runCurrent,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const EVIDENCE=path.join(__dirname,'../../docs/evidence/codex-review-09946-20261025');

// 0.99.47 (EDR-H88): Codex's closure review of 0.99.46 (docs/CODEX_REVIEW_09946.md), R-71.

const vector=values=>{const body=JSON.parse(fs.readFileSync(path.join(EVIDENCE,'empty-vector-template.json'),'utf8'));
  body.calculation.inputs.primary_stress=values;body.name=`vector ${values.length}`;return body;};

test('R-71: an empty, short or long coefficient row is refused and never listed',async({page})=>{
  await page.goto('/');await busy(page);
  for(const values of [[],[1,2,3,4],[1,2,3,4,5,6]]){
    const r=await page.request.post('/api/templates',{data:vector(values)});
    expect(r.status(),JSON.stringify(values)).toBe(422);                                 // 0.99.46: 201, consistent, zero fields
    expect((await r.json()).detail).toContain(`inputs.primary_stress has ${values.length} members but must have exactly 5`);
  }
  await page.reload();await busy(page);
  await expect(page.locator('[data-template-start]')).toHaveCount(0);
});

test('R-71: a row of five blank coefficients starts with every position editable and runs once they are entered',async({page})=>{
  await page.goto('/');await busy(page);
  const r=await page.request.post('/api/templates',{data:vector([null,null,null,null,null])});expect(r.status()).toBe(201);const id=(await r.json()).id;
  await page.reload();await busy(page);
  await page.locator(`[data-template-start="${id}"]`).click();await page.waitForLoadState('networkidle');
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Vector repair');await page.locator('#start-title-input').fill('Blank vector');
  await page.locator('#start-submit').click();await busy(page);
  const fields=page.locator('[name^="stress_"]');
  await expect(fields).toHaveCount(5);                                                   // 0.99.46 with []: 0
  for(let i=0;i<5;i++){const f=page.locator(`[name="stress_${i}"]`);await expect(f).toBeEditable();await f.fill(String([12000,-1500,300,0,0][i]));}
  await tab(page,'Assessment');await busy(page);
  const result=await runCurrent(page);
  expect(result.method||result.result?.method).toBe('KCSCLE2');
});
