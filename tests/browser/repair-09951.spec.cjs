const {test,expect,openExample,tab}=require('./fixtures.cjs');
const num=async(p,s,v)=>{await p.locator(s).fill(String(v));await p.locator(s).dispatchEvent('change');};

// 0.99.51 (EDR-H94): Codex's closure review of 0.99.50 (docs/CODEX_REVIEW_09950.md). Its two closure probes
// (codex-closure-09950.spec.cjs in the evidence) are repeated here; the cleared-yield one failed on 0.99.50.

test('R-78: a cleared ambient yield stays blank when the Assessment yield changes',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('asme_viii');
  await page.locator('[data-reveal-field="specified_yield"]').click();await expect(page.locator('#property-specified_yield-note')).toContainText('Prefilled');   // 0.99.69: derived until revealed
  await page.locator('#property-specified_yield').fill('');await page.locator('#property-specified_yield').dispatchEvent('input');
  await expect(page.locator('#property-specified_yield-note')).toContainText('Entered');
  await num(page,'#yield_strength',30400);                                                             // 0.99.72: the yield is on this tab
  await tab(page,'Material & stress');
  await expect(page.locator('#property-specified_yield')).toHaveValue('');                            // 0.99.50: 30400, labelled "Entered"
  await expect(page.locator('#properties-check, #material-preview').first()).toBeVisible();
});

test('R-78: an explicitly entered ambient yield survives a unit round trip and an Assessment edit',async({page})=>{
  await openExample(page);await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('asme_viii');
  await page.locator('[data-reveal-field="specified_yield"]').click();await page.locator('#property-specified_yield').fill('38000');await page.locator('#property-specified_yield').dispatchEvent('input');
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  await page.locator('#units').selectOption('US');await tab(page,'Material & stress');await num(page,'#yield_strength',30400);
  await tab(page,'Material & stress');
  expect(Number(await page.locator('#property-specified_yield').inputValue())).toBeCloseTo(38000,5);
});

test('R-77: Master Curve on a bolt is refused with the reason where the method is chosen',async({page,request})=>{
  const fs=require('node:fs'),path=require('node:path');
  const rows=JSON.parse(fs.readFileSync(path.join(__dirname,'../../docs/evidence/codex-review-09950-20261028/bolt-length.json'),'utf8'));
  const b=structuredClone(rows[0].request);b.material={mode:'supplied'};
  const save=await request.post('/api/assessments',{data:{...b,name:'R-77 bolt Master Curve'}});expect(save.status(),await save.text()).toBe(201);
  await page.goto('/');await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await page.locator('#history button').filter({hasText:'R-77 bolt Master Curve'}).click();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await tab(page,'Material & stress');await page.locator('#material-mode').selectOption('master_curve');await num(page,'#property-reference_temperature',0);
  await expect(page.locator('#material-preview')).toContainText('bolt');                              // 0.99.50: a circumference that vanished at a/D = 0.5
  await expect(page.locator('#material-preview')).toContainText('Eq. 9F.83');
  await expect(page.locator('#properties-check')).toContainText('cannot be calculated');
});
