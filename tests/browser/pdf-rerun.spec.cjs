const {test,expect,openExample,runCurrent,tab,saveSnapshot}=require('./fixtures.cjs');

test('server-side PDF and re-run: a saved run offers its engineering report as a PDF and a re-run page that finds no difference',async({page,context})=>{
  await openExample(page);await tab(page,'Method & coefficients');
  await page.locator('#coefficient-mode').selectOption('table_9b');await page.locator('#interaction-mode').selectOption('table_9_3');
  await runCurrent(page);
  const saved=await saveSnapshot(page,'PDF run');
  await expect(page.locator('#engineering-report-pdf')).toBeVisible();
  await expect(page.locator('#engineering-report-pdf')).toHaveAttribute('href',`/api/assessments/${saved.id}/engineering-report.pdf`);
  const status=await (await page.request.get('/api/pdf/status')).json();
  if(status.available){
    const pdf=await page.request.get(`/api/assessments/${saved.id}/engineering-report.pdf`);
    expect(pdf.status()).toBe(200);expect(pdf.headers()['content-type']).toBe('application/pdf');
    expect((await pdf.body()).subarray(0,4).toString()).toBe('%PDF');
  }
  const [rerun]=await Promise.all([context.waitForEvent('page'),page.locator('#rerun').click()]);
  await expect(rerun.locator('body')).toContainText('No difference');
  await expect(rerun.locator('body')).toContainText('The stored record is unchanged');
  await rerun.close();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
