const {test,expect,openExample,runCurrent,tab,saveSnapshot,fillInputs}=require('./fixtures.cjs');

test('Annex 9D seam and girth profiles calculate in full pressure mode, convert units and are refused in G0 mode',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(page.locator('#residual-pressure-note')).toContainText('set when this profile was chosen');   // 0.99.49: full Eq. 9B.187 adopted with the profile
  await (async()=>{const b=page.locator('[data-reveal-field="residual-yield_strength"]');if(await b.count())await b.click();})();await page.locator('#property-yield_strength').fill('38000');
  await page.locator('#property-residual-source').fill('WPS-12');
  await page.locator('#property-residual-applicability_note').fill('As-welded longitudinal seam; last pass outside');
  await tab(page,'Method & coefficients');await expect(page.locator('#pressure-sif')).toHaveValue('equation_9b_187');
  await page.locator('#pressure-sif').selectOption('example_g0');                                            // the G0 approximation still refuses the profile at Run
  await tab(page,'Material & stress');await expect(page.locator('#residual-pressure-note')).toContainText('run is refused');
  await page.locator('#run').click();
  await expect(page.locator('#error')).toContainText('Applicability check not satisfied');
  await expect(page.locator('[data-check="property_inputs"]')).toContainText('Nonuniform secondary/residual profiles');
  await tab(page,'Material & stress');await page.locator('#residual-use-full').click();
  const seam=await runCurrent(page);
  const record=seam.stress_profiles.residual;
  expect(record.annex_9d.clause).toBe('9D.6.1');
  expect(record.coefficients[0]).toBeCloseTo(1.230*48000,9);
  expect(seam.applicability.checks.find(c=>c.id==='residual_profile_basis').status).toBe('requires_review');
  // 0.98.13: a polynomial residual profile records its Annex 9D route (9D.2.7 alternative solutions / 9D.2.8 welding simulation).
  await tab(page,'Material & stress');await page.locator('#residual-mode').selectOption('polynomial');
  await page.locator('#property-residual-source').fill('Weld simulation report WS-7, conservatively enveloped');
  await page.locator('#property-residual-basis').selectOption('welding_simulation');
  const poly=await runCurrent(page);
  expect(poly.stress_profiles.residual.basis).toBe('welding_simulation');expect(poly.stress_profiles.residual.basis_clause).toBe('9D.2.8');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await (async()=>{const b=page.locator('[data-reveal-field="residual-yield_strength"]');if(await b.count())await b.click();})();await page.locator('#property-yield_strength').fill('38000');await page.locator('#property-residual-source').fill('WPS-12');
  await page.locator('#property-residual-applicability_note').fill('As-welded longitudinal seam; last pass outside');
  await tab(page,'Material & stress');
  await page.locator('#property-residual-weld').selectOption('circumferential_girth');
  const girth=await runCurrent(page);
  expect(girth.stress_profiles.residual.annex_9d.clause).toBe('9D.5.2');
  expect(girth.stress_profiles.residual.coefficients[0]).toBeCloseTo(48000*(1-0.0143*10.4),9);
  await testInfo.attach('annex-9d-girth',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await tab(page,'Assessment');await page.locator('#units').selectOption('SI');
  await tab(page,'Material & stress');
  expect(Number(await page.locator('#property-yield_strength').inputValue())).toBeCloseTo(38000*0.006894757293168361,9);
  await page.locator('#property-residual-yield_basis').selectOption('actual');
  const si=await runCurrent(page);
  expect(si.stress_profiles.residual.annex_9d.yield_basis).toBe('actual');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});

test('Annex 9D.12 repair weld profile: uniform within the repair, fitted beyond it, refused opposite the repair',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await page.locator('#property-residual-weld').selectOption('repair');
  await expect(page.locator('#property-residual-condition')).toHaveCount(0);
  await expect(page.locator('#repair-note')).toContainText('Eq. 9D.64');
  await (async()=>{const b=page.locator('[data-reveal-field="residual-yield_strength"]');if(await b.count())await b.click();})();await page.locator('#property-yield_strength').fill('38000');
  await page.locator('#property-repair_depth').fill('0.3');
  await page.locator('#property-residual-source').fill('Repair WPS-7');
  await page.locator('#property-residual-applicability_note').fill('Repair from inside; last pass inside');
  const deep=await runCurrent(page);
  const record=deep.stress_profiles.residual;
  expect(record.annex_9d.clause).toBe('9D.12.1');expect(record.coefficients).toEqual([48000,0,0,0,0]);
  expect(deep.applicability.checks.find(c=>c.id==='residual_profile_basis').reason).toContain('9D.12.1');
  await page.locator('#property-repair_depth').fill('0.05');
  const shallow=await runCurrent(page);
  expect(shallow.stress_profiles.residual.annex_9d.fit_max_error).toBeGreaterThan(0);
  expect(shallow.points[0].k_residual).toBeLessThan(deep.points[0].k_residual);
  await expect(page.locator('svg[aria-label^="Resolved residual"]')).toBeVisible();
  await testInfo.attach('annex-9d-repair',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.locator('#property-residual-reference_surface').selectOption('outside');
  await page.locator('#run').click();
  await expect(page.locator('#error')).toContainText('Applicability check not satisfied');
  await expect(page.locator('[data-check="property_inputs"]')).toContainText('last repair pass');
  await tab(page,'Material & stress');
  await page.locator('#property-residual-repair_basis').selectOption('original_modified');
  await expect(page.locator('#repair-note')).toContainText('modified by yield');
  await expect(page.locator('#property-residual-original_weld')).toHaveValue('longitudinal_seam');
  const opposite=await runCurrent(page);
  expect(opposite.stress_profiles.residual.annex_9d.repair_basis).toBe('original_modified');
  expect(opposite.stress_profiles.residual.annex_9d.original_clause).toBe('9D.6.1');
  await page.locator('#property-residual-repair_basis').selectOption('repair_dominant');
  await page.locator('#property-residual-reference_surface').selectOption('inside');
  await page.locator('#property-residual-weld').selectOption('longitudinal_seam');
  const seam=await runCurrent(page);
  expect(seam.stress_profiles.residual.annex_9d.clause).toBe('9D.6.1');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});

test('Annex 9D.10 corner-joint profile: Eq. 9D.28 shape, attenuation with Ls, branch connection and refusals',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await page.locator('#pressure-sif').selectOption('equation_9b_187');
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await page.locator('#property-residual-weld').selectOption('corner_joint');
  await (async()=>{const b=page.locator('[data-reveal-field="residual-yield_strength"]');if(await b.count())await b.click();})();await page.locator('#property-yield_strength').fill('38000');
  await page.locator('#property-residual-source').fill('Nozzle N3 corner weld');
  await page.locator('#property-residual-applicability_note').fill('Set-in corner joint; flaw in the shell at the weld');
  const corner=await runCurrent(page);
  const record=corner.stress_profiles.residual;
  expect(record.annex_9d.clause).toBe('9D.10.1.1');
  expect(record.coefficients).toEqual([48000,0,-16*48000,32*48000,-16*48000]);          // Eq. 9D.28
  // With a distance past the nozzle, Ls comes from rs/ts (Eq. 9D.32).
  await page.locator('#property-corner_shell_radius').fill('50');
  await page.locator('#residual-optional summary').click();                                       // 0.99.49: the optional distance is folded until used
  await page.locator('#property-distance').fill('2');
  const attenuated=await runCurrent(page);
  const ls=6.237-0.0474*50;
  expect(attenuated.stress_profiles.residual.annex_9d.attenuation).toBeCloseTo((ls-2)/(ls-1),9);
  // The branch connection swaps in the ferritic Eq. 9D.45 (printed from the outside surface).
  await page.locator('#property-residual-weld').selectOption('branch_connection');
  await page.locator('#property-distance').fill('');
  const branch=await runCurrent(page);
  const c=branch.stress_profiles.residual.coefficients;
  expect(c.reduce((sum,v,i)=>sum+v,0)/48000).toBeCloseTo(0.97,6);                      // f(1) = printed x' = 0 value
  expect(branch.stress_profiles.residual.annex_9d.clause).toBe('9D.10.4.1');
  await testInfo.attach('annex-9d-corner',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});

test('Annex 9D.11 tee-joint profile at a fillet-weld toe crack: main-plate distribution through membrane and bending, refusals and the report basis',async({page,context},testInfo)=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('fillet');
  await tab(page,'Assessment');
  await fillInputs(page,[['inside_radius','60'],['thickness','1'],['depth','0.05'],['half_length','0.3'],['residual_stress','0']]);
  await tab(page,'Method & coefficients');
  for(const [k,v] of [['weld_toe_radius','0.03'],['weld_angle_degrees','45'],['attachment_length','1'],['membrane_stress','12000'],['bending_stress','4000']])await page.locator(`#fwj-opt-${k}`).fill(v);
  await page.locator('#fwj-opt-stress_source').fill('Joint stresses from a hand calculation (test)');
  const plain=await runCurrent(page);
  await tab(page,'Material & stress');
  await page.locator('#residual-mode').selectOption('annex_9d');
  await expect(page.locator('#property-residual-weld')).toHaveValue('tee_joint');            // geometry default: the tee joint
  await expect(page.locator('#property-residual-tee_member')).toHaveValue('main_plate');
  await expect(page.locator('#property-residual-profile_fit')).toHaveValue('full_thickness');
  await expect(page.locator('#property-weld_width')).toHaveCount(0);
  await (async()=>{const b=page.locator('[data-reveal-field="residual-yield_strength"]');if(await b.count())await b.click();})();await page.locator('#property-yield_strength').fill('38000');
  await page.locator('#property-residual-source').fill('Annex 9D.11.1 for the 1 in main plate');
  await page.locator('#property-residual-applicability_note').fill('As-welded attachment; no PWHT');
  const tee=await runCurrent(page);
  const record=tee.stress_profiles.residual;
  expect(record.annex_9d.clause).toBe('9D.11.1.1');expect(record.annex_9d.sigma_i).toBe(48000);expect(record.annex_9d.sigma_m).toBe(0);expect(record.annex_9d.sigma_o).toBe(24000);
  expect(record.annex_9d.fit_range_x_over_t).toBe(1);expect(record.coordinate).toContain('weld-toe');
  expect(tee.fillet_solution.residual).toBeCloseTo(record.annex_9d.equivalent_membrane,3);
  expect(tee.fillet_solution.residual_bending).toBeCloseTo(record.annex_9d.equivalent_bending,3);
  expect(tee.points[0].k_residual).toBeGreaterThan(0);expect(tee.fad.points[0].kr).toBeGreaterThan(plain.fad.points[0].kr);
  await expect(page.locator('svg[aria-label^="Resolved residual"]')).toBeVisible();
  await testInfo.attach('annex-9d-tee',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  // A crack-face fit cannot feed the membrane-and-bending solution; a seam profile is not a tee joint. Since 0.99.38 (UI-014) the form does not
  // offer them on a fillet toe (the server still refuses them: tests/test_capability_09938.py, tests/test_residual_9d*.py).
  await expect(page.locator('#property-residual-profile_fit option[value="crack_face"]')).toBeDisabled();
  await expect(page.locator('#property-residual-weld option[value="longitudinal_seam"]')).toBeDisabled();
  await expect(page.locator('#property-residual-weld option[value="tee_joint"]')).toBeEnabled();
  await runCurrent(page);
  // Saved and reported: STEP 2 states the clause and STEP 9 shows the Eq. 9B.4/9B.5 reduction.
  const saved=await saveSnapshot(page,'Fillet toe crack with 9D.11.1 residual');
  expect(saved.request.stress_profiles.residual.weld).toBe('tee_joint');
  const [report]=await Promise.all([context.waitForEvent('page'),page.locator('#engineering-report').click()]);
  await expect(report.locator('body')).toContainText('Clause 9D.11.1.1');
  await expect(report.locator('body')).toContainText('Equivalent membrane, bending');
  await expect(report.locator('body')).toContainText('the Eq. 9B.250 operators applied to the residual stress');
  await expect(report.locator('body')).toContainText('No toughness evidence recorded');
  await expect(report.locator('body')).toContainText('worked equations reproduced from the record');
  await report.close();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
