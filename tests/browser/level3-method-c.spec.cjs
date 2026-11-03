const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');

// 0.99.22 (EDR-H61): Level 3 Method C from entered finite element J results (Annex 9G.4.2) and Method E as documentation.
test('Level 3 Method C builds the J-based FAD from entered load steps',async({page})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  const ys=Number(await (async()=>{await tab(page,'Material & stress');const v=await page.locator('#yield_strength').inputValue();await tab(page,'Method & coefficients');return v;})());
  const E=29e6,NU=0.3,FREF=1.4,SLOPE=1.9;
  const kr=lr=>{const s=lr*ys,eps=s/E+0.002*(s/ys)**8;return (E*eps/(lr*ys)+lr**3*ys/(2*E*eps))**-0.5;};
  const lines=[];for(let i=1;i<40;i++){const s=ys/FREF*i/25,k=SLOPE*s/kr(s*FREF/ys);lines.push(`${s} ${k*k*(1-NU*NU)/E}`);}
  await page.locator('#level3-add').click();
  await page.locator('#l3-method').selectOption('C');
  await page.locator('#l3-reference').fill('Flaw depth ±20 % (test)');await page.locator('#l3-doc').fill('Note FFS-9 (test)');
  await page.locator('#mc-modulus').fill(String(E));await page.locator('#mc-operating_stress').fill(String(0.6*ys/FREF));
  await page.locator('#mc-steps_text').fill(lines.join('\n'));await page.locator('#mc-source').fill('FE model (test)');
  const result=await runCurrent(page);
  expect(Math.abs(result.method_c.f_ref-FREF)).toBeLessThan(0.003);
  await tab(page,'Method & coefficients');
  await expect(page.locator('#method-c-result')).toContainText('F_ref');
});
