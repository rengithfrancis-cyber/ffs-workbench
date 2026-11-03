const {test,expect,openExample,runCurrent,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.99.77 (owner feedback round 2, F2-5b and F2-5c; docs/USER_FEEDBACK_2_ACTION_PLAN.md). F2-5b: under the Annex 9D method the form shows
// the selected equation and clause, the figures the clause cites (named, not reproduced) and the computed through-thickness curve before
// any run. F2-5c: the residual editor says which route the assessment is on and what carries the profile, and the switch to automatic
// Table 9B.12 coefficients with full Eq. 9B.187 is offered where the refusal appears (the editor and the Applicability check), keeping
// manual rows for restoring. Example 9.5 (KCSCLE1, example coefficients without the A1 row) is the reviewer's case.

async function chooseAnnex9D(page){
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  const reveal=page.locator('[data-reveal-field="residual-yield_strength"]');if(await reveal.count())await reveal.click();
}
const yieldField=page=>page.locator('#property-yield_strength');

test('F2-5b: the 9D distribution, its equation, clause and figures are shown before any run and follow the weld and the units',async({page})=>{
  await openExample(page);await chooseAnnex9D(page);
  const dist=page.locator('#residual-distribution');await expect(dist).toBeVisible();
  await yieldField(page).fill('38000');                                                             // the 9D yield is linked to the Assessment yield (0.99.69); entered explicitly here
  const line=page.locator('#residual-distribution-line');
  await expect(line).toContainText('Eq. 9D.22 (clause 9D.6.1)');await expect(line).toContainText('Figure 9D.1, Figure 9D.4, Figure 9D.5');
  await expect(line).toContainText('59,040');await expect(line).not.toContainText('(x/t)4');          // 1.230 × (38,000 + 10,000) psi at x = 0; the zero quartic term is not printed
  await expect(line).toContainText('x = 0 at the cracked surface');
  await expect(page.locator('#residual-distribution-figures')).toContainText('Through-Wall Distributions for Full Penetration Longitudinal Welds');
  await expect(page.locator('#residual-distribution-figures')).toContainText('not reproduced');
  await expect(dist.locator('svg')).toHaveCount(1);
  await expect(page.locator('#property-results')).toHaveClass(/empty-result/);                      // no run has happened
  await page.locator('#property-residual-weld').selectOption('circumferential_girth');
  await expect(line).toContainText('clause 9D.5.2');await expect(line).toContainText('Figure 9D.1, Figure 9D.3');await expect(line).not.toContainText('Figure 9D.4');
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');await busy(page);await tab(page,'Material & stress');
  await expect(page.locator('#residual-distribution-line')).toContainText('MPa');
  await expect(page.locator('#residual-distribution-line')).toContainText('clause 9D.5.2');
});

test('F2-5c: the editor names the route and carrier and switches to Table 9B.12 with full Eq. 9B.187 in one click; the run then carries the profile',async({page})=>{
  await openExample(page);await chooseAnnex9D(page);await yieldField(page).fill('38000');
  const note=page.locator('#residual-pressure-note');
  await expect(note).toContainText('Route KCSCLE1 with the G0 approximation');await expect(note).toContainText('run is refused');
  await expect(page.locator('#residual-use-full')).toHaveCount(0);                                  // the example coefficients carry no A1 row
  await page.locator('#residual-use-table').click();await busy(page);
  await expect(page.locator('#residual-pressure-note')).toContainText('full Eq. 9B.187 carries the through-wall profile with G0–G4 from automatic Table 9B.12 coefficients');
  await tab(page,'Method & coefficients');
  await expect(page.locator('#coefficient-mode')).toHaveValue('table_9b');await expect(page.locator('#pressure-sif')).toHaveValue('equation_9b_187');
  await expect(page.locator('#coefficients-kept')).toHaveCount(0);                                   // nothing manual was kept
  await tab(page,'Material & stress');
  await page.locator('#property-residual-source').fill('WPS-12');await page.locator('#property-residual-applicability_note').fill('As-welded seam; last pass outside');
  const result=await runCurrent(page);
  expect(result.stress_profiles.residual.annex_9d.clause).toBe('9D.6.1');
  expect(result.stress_profiles.residual.annex_9d.figures.map(f=>f.id)).toEqual(['9D.1','9D.4','9D.5']);
  expect(result.stress_profiles.residual.coefficients[0]).toBeCloseTo(1.230*48000,6);
});

test('F2-5c: the switch is offered on the refused Applicability check itself',async({page})=>{
  await openExample(page);
  await chooseAnnex9D(page);await yieldField(page).fill('38000');
  await page.locator('#property-residual-source').fill('WPS-12');await page.locator('#property-residual-applicability_note').fill('As-welded seam; last pass outside');
  await expect(page.locator('#residual-pressure-note')).toContainText('the switch keeps any manual rows');
  await page.locator('#run').click();
  await expect(page.locator('#error')).toContainText('Applicability check not satisfied');
  const check=page.locator('[data-check="property_inputs"]');await expect(check).toContainText('Nonuniform secondary/residual profiles');
  await expect(check.locator('#property-inputs-fix')).toContainText('Route KCSCLE1 with the G0 approximation');
  await check.locator('#residual-use-table').click();await busy(page);
  await tab(page,'Method & coefficients');
  await expect(page.locator('#coefficient-mode')).toHaveValue('table_9b');await expect(page.locator('#pressure-sif')).toHaveValue('equation_9b_187');
  await expect(page.locator('#coefficients-kept')).toHaveCount(0);
  const result=await runCurrent(page);                                                                // the run is no longer refused
  expect(result.stress_profiles.residual.annex_9d.clause).toBe('9D.6.1');
});

test('F2-5c: manual rows entered before the switch are kept and come back on restore or on choosing Manual again',async({page})=>{
  await openExample(page);
  await tab(page,'Method & coefficients');await page.locator('#coefficient-mode').selectOption('manual');await busy(page);
  await page.locator('#paste-values').fill('1.1 1.2 1.3 1.4 1.5 1.6 1.7');await page.locator('#paste-coefficients').click();await busy(page);
  await chooseAnnex9D(page);await yieldField(page).fill('38000');
  await page.locator('#residual-use-table').click();await busy(page);
  await tab(page,'Method & coefficients');
  await expect(page.locator('#coefficient-mode')).toHaveValue('table_9b');await expect(page.locator('#pressure-sif')).toHaveValue('equation_9b_187');
  await expect(page.locator('#coefficients-kept')).toContainText('Manual A0/A1 rows entered before the switch');
  await page.locator('#coefficients-restore').click();await busy(page);
  await expect(page.locator('#coefficient-mode')).toHaveValue('manual');await expect(page.locator('#coefficients-kept')).toHaveCount(0);
  await expect(page.locator('[data-vector="a0"][data-index="2"]')).toHaveValue('1.3');              // the rows came back intact
  await tab(page,'Material & stress');await expect(page.locator('#residual-pressure-note')).toContainText('Route KCSCLE1');
  await page.locator('#residual-use-table').click();await busy(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('manual');await busy(page);                    // choosing Manual again also restores them
  await expect(page.locator('[data-vector="a0"][data-index="6"]')).toHaveValue('1.7');await expect(page.locator('#coefficients-kept')).toHaveCount(0);
});
