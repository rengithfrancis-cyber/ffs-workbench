const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// 0.99.25 (Codex R-39): when Level 3 Method C or E governs, the Part 9 diagram is labelled a comparison and the governing verdict is shown.
async function methodC(page,ratio){
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Material & stress');const ys=Number(await page.locator('#yield_strength').inputValue());await tab(page,'Method & coefficients');   // 0.99.72: the yield is read on Material & stress
  const E=29e6,NU=0.3,FREF=1.4,SLOPE=1.9;
  const kr=lr=>{const s=lr*ys,eps=s/E+0.002*(s/ys)**8;return (E*eps/(lr*ys)+lr**3*ys/(2*E*eps))**-0.5;};
  const lines=[];for(let i=1;i<40;i++){const s=ys/FREF*i/25,k=SLOPE*s/kr(s*FREF/ys);lines.push(`${s} ${k*k*(1-NU*NU)/E}`);}
  await page.locator('#level3-add').click();await page.locator('#l3-method').selectOption('C');
  await page.locator('#l3-reference').fill('Flaw depth ±20 % (test)');await page.locator('#l3-doc').fill('Note FFS-9 (test)');
  await page.locator('#mc-modulus').fill(String(E));await page.locator('#mc-operating_stress').fill(String(ratio*ys/FREF));
  await page.locator('#mc-steps_text').fill(lines.join('\n'));await page.locator('#mc-source').fill('FE model (test)');
  return runCurrent(page);
}

test('a failing Method C governs the diagram heading; the Part 9 FAD is comparison only',async({page})=>{
  const result=await methodC(page,0.97);
  expect(result.method_c.status).toBe('outside_envelope');
  expect(result.level_outcome.criterion).toBe('not_met');
  await tab(page,'Assessment');
  const fad=page.locator('#current-fad');
  await expect(fad).toHaveAttribute('data-comparison','true');
  await expect(fad.locator('h2')).toContainText('comparison only');await expect(fad.locator('h2')).not.toContainText('Current failure assessment diagram');
  await expect(page.locator('#governing-verdict')).toHaveText('METHOD C · CRITERION NOT MET');
  await expect(fad).toContainText(`COMPARISON: ${result.fad.status.replaceAll('_',' ').toUpperCase()}`);
  await expect(fad).toHaveAttribute('aria-label',/Level 3 Method C, criterion not met/);
});

test('Method E is shown as governing and not evaluated; without Level 3 the heading is unchanged',async({page})=>{
  await openExample(page);
  let result=await runCurrent(page);
  expect(result.level_outcome?.comparison).toBeFalsy();
  await tab(page,'Assessment');
  await expect(page.locator('#current-fad h2')).toHaveText('Current failure assessment diagram');
  await tab(page,'Method & coefficients');
  await page.locator('#level3-add').click();await page.locator('#l3-method').selectOption('E');
  await page.locator('#l3-reference').fill('Flaw depth ±20 % (test)');await page.locator('#l3-doc').fill('Note FFS-9 (test)');
  await page.locator('#l3-method-e').fill('BS 7910 (test)');
  result=await runCurrent(page);
  expect(result.level_outcome.criterion).toBe('not_evaluated');
  await tab(page,'Assessment');
  await expect(page.locator('#current-fad h2')).toContainText('Level 3 Method E governs');
  await expect(page.locator('#governing-verdict')).toHaveText('METHOD E · NOT EVALUATED');
});
