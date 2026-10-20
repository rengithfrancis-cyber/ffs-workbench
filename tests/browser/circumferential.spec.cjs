const {test,expect,openExample,tab}=require('./fixtures.cjs');

test('circumferential surface crack tool reproduces PTB-14 Examples 9.6 and 9.7 with the matching code figure',async({page})=>{
  await openExample(page);
  await tab(page,'Circumferential crack');
  await page.locator('[data-cc-example="9.7"]').click();
  let response=page.waitForResponse(r=>r.url().endsWith('/api/circumferential-crack'));
  await page.locator('#cc-run').click();
  let res=await response;let r=await res.json();expect(res.status(),JSON.stringify(r)).toBe(200);
  expect(r.solution).toBe('KCSCCE2 / RCSCCE2');expect(r.points[0].fad.kr).toBeCloseTo(0.3217,4);expect(r.points[1].fad.kr).toBeCloseTo(0.2154,4);
  await expect(page.locator('#cc-figure')).toHaveAttribute('data-figure','9B.16');
  await expect(page.locator('#cc-result')).toContainText('σref = 121.9 MPa');
  await expect(page.locator('#cc-result svg.fad-figure')).toHaveCount(1);
  await expect(page.locator('[data-cc-limit="9B.5.14.2(d)(1)"]')).toContainText('satisfied');   // 0.98.8: the printed limits are listed
  await page.locator('[data-cc-example="9.6"]').click();
  response=page.waitForResponse(r=>r.url().endsWith('/api/circumferential-crack'));
  await page.locator('#cc-run').click();
  r=await (await response).json();
  expect(r.solution).toBe('KCSCCL1 / RCSCCL1');expect(r.points[0].fad.kr).toBeCloseTo(0.40246,4);
  await expect(page.locator('#cc-figure')).toHaveAttribute('data-figure','9B.14');
  await page.locator('#cc-unit_system').selectOption('US');
  response=page.waitForResponse(r=>r.url().endsWith('/api/circumferential-crack'));
  await page.locator('#cc-run').click();
  const us=await (await response).json();expect(us.points[0].fad.kr).toBeCloseTo(0.40246,4);
  await page.locator('#cc-depth').fill('0.4');
  response=page.waitForResponse(r=>r.url().endsWith('/api/circumferential-crack'));
  await page.locator('#cc-run').click();
  expect((await response).status()).toBe(422);
  await expect(page.locator('#error')).toContainText('a/t');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
