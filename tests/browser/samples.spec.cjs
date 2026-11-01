const {test,expect,walkToRun}=require('./fixtures.cjs');
const samples=require('../../backend/ffs/data/samples.json').samples;
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.94.0 (EDR-H31): every sample project is completed from a blank start by following the step guide and the sample panel, and the
// run matches the sample (the demo workspace record). Several samples share one browser session, as a user working through them would.
const groups=[];for(let i=0;i<samples.length;i+=6)groups.push(samples.slice(i,i+6));
for(const [n,group] of groups.entries()){
  test(`sample projects ${n*6+1}–${n*6+group.length} are completed from a blank start and match their samples`,async({page})=>{
    test.setTimeout(240000);
    await page.goto('/');await busy(page);
    for(const s of group){
      await page.locator('#go-home').click().catch(()=>{});await busy(page);
      await page.locator('#nav-learn').click();await page.locator(`[data-sample="${s.id}"]`).click();   // 0.99.40 (U6): samples are in Learn
      await expect(page.locator('#start-dialog')).toHaveJSProperty('open',true);
      await expect(page.locator(`input[name="start-route"][value="${s.route}"]`)).toBeChecked();
      await expect(page.locator('#start-title-input')).toHaveValue(s.name);
      await page.locator('#start-submit').click();await busy(page);
      await expect(page.locator('#journey')).toBeVisible();
      await expect(page.locator('#sample-panel')).toContainText(s.name);
      // 0.99.56–0.99.58 (Codex R-84 and its follow-ups): the bounded, recorded walk to Run lives in fixtures.cjs (walkToRun) and is
      // shared with own-workflow.spec.cjs; a caught click is annotated and carried into every failure message of this sample.
      const walk=await walkToRun(page,s.name);
      await busy(page);
      await expect(page.locator('#sample-verdict'),s.name+walk.history()).toContainText('Your result matches the sample');
      await expect(page.locator('#draft-status')).toContainText('Draft revision');
    }
  });
}
