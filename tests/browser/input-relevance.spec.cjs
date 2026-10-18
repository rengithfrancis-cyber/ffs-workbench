const {test,expect,openExample,tab}=require('./fixtures.cjs');

test('input relevance: inputs the selected route cannot use are greyed out with a reason and come back when the route changes',async({page})=>{
  await openExample(page);await tab(page,'Assessment');
  // supplied toughness on the pressure template: only the temperature is unused
  await expect(page.locator('#relevance-note')).toContainText('1 input is not used');
  await expect(page.locator('#temperature')).toBeDisabled();
  await expect(page.locator('#pressure')).toBeEnabled();
  // a flat plate: radius and pressure are not used
  await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('plate');
  await tab(page,'Assessment');
  await expect(page.locator('#inside_radius')).toBeDisabled();
  await expect(page.locator('#pressure')).toBeDisabled();
  await expect(page.locator('[data-field-unused="pressure"]')).toContainText('primary stress is entered with the crack options');
  await expect(page.locator('#depth')).toBeEnabled();
  // a temperature-dependent toughness brings the temperature back and greys out the supplied toughness
  await tab(page,'Material & stress');
  await page.locator('#material-mode').selectOption('master_curve');
  await tab(page,'Assessment');
  await expect(page.locator('#temperature')).toBeEnabled();
  await expect(page.locator('#relevance-note')).toBeVisible();
  // back to a cylinder: radius and pressure are used again
  await tab(page,'Method & coefficients');
  await page.locator('#component-geometry').selectOption('cylinder');
  await tab(page,'Assessment');
  await expect(page.locator('#inside_radius')).toBeEnabled();
  await expect(page.locator('#pressure')).toBeEnabled();
});
