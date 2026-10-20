const {test,expect,openExample,tab}=require('./fixtures.cjs');

async function calculate(page){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/infinite-crack'));
  await page.locator('#inf-run').click();
  const result=await response;expect(result.ok(),await result.text()).toBeTruthy();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  return result.json();
}

test('infinite-length crack calculator uses Table 9B.10, the paired reference stress and a FAD point',async({page},testInfo)=>{
  await openExample(page);
  await tab(page,'Infinite crack · KCSCLL1');
  await expect(page.locator('#inf-inside_radius')).toHaveValue('60');
  const shell=await calculate(page);
  expect(shell.g).toEqual([1.353978,0.771359,0.574252,0.473441,0.403767]);
  expect(shell.reference_stress.branch).toBe('shell_9c64');
  await expect(page.locator('#inf-summary')).toContainText('Eq. 9B.176');
  await testInfo.attach('infinite-crack',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.locator('#inf-inside_radius').fill('10');await page.locator('#inf-thickness').fill('15');await page.locator('#inf-depth').fill('6');
  await page.locator('#inf-residual_stress').fill('0');
  const heavy=await calculate(page);
  expect(heavy.reference_stress.branch).toBe('heavy_wall_9c124');expect(heavy.reference_stress.f_ref).toBe(1.425);
  await expect(page.locator('#inf-result')).toContainText('read as a/t');
  await expect(page.locator('[data-inf-limit="9B.5.4.2(c)(1)"]')).toContainText('satisfied');   // 0.98.7: the printed limits are listed
  await page.locator('#inf-surface').selectOption('outside');
  const outside=await calculate(page);
  expect(outside.k_equation).toBe('9B.177');
  await page.locator('#inf-loading').selectOption('polynomial');
  await expect(page.locator('#inf-basis')).toContainText('Eq. 9B.178');
  await page.locator('#inf-surface').selectOption('inside');
  await page.locator('#inf-inside_radius').fill('60');await page.locator('#inf-thickness').fill('1');await page.locator('#inf-depth').fill('0.2');
  for(const [i,v] of ['16500','-200','0','0','0'].entries())await page.locator(`#inf-stress-${i}`).fill(v);
  await page.locator('#inf-crack_face_pressure').fill('275');
  await page.locator('#inf-residual_mode').selectOption('profile');
  for(const [i,v] of ['20000','-10000','0','0','0'].entries())await page.locator(`#inf-residual_profile-${i}`).fill(v);
  const poly=await calculate(page);
  expect(poly.solution).toBe('KCSCLL2 / RCSCLL2');expect(poly.k_equation).toBe('9B.178');
  expect(poly.reference_stress.pm).toBeCloseTo(16400,9);expect(poly.reference_stress.pb).toBeCloseTo(100,9);
  expect(poly.residual_profile).toEqual([20000,-10000,0,0,0]);
  await expect(page.locator('#inf-summary')).toContainText('Pm = 16,400');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
