const fs=require('node:fs'),path=require('node:path');
const {test,expect}=require('./fixtures.cjs');
const samples=require('../../backend/ffs/data/samples.json').samples;
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

// 0.94.0 (EDR-H31): every sample project is completed from a blank start by following the step guide and the sample panel, and the
// run matches the sample (the demo workspace record). Several samples share one browser session, as a user working through them would.
const groups=[];for(let i=0;i<samples.length;i+=6)groups.push(samples.slice(i,i+6));
for(const [n,group] of groups.entries()){
  test(`sample projects ${n*6+1}–${n*6+group.length} are completed from a blank start and match their samples`,async({page})=>{
    test.setTimeout(40000);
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
      let passes=0,misses=0,injected=false;
      for(let guard=0;guard<12;guard++){passes++;
        if(await page.locator('#sample-fill').count()){await page.locator('#sample-fill').click();await busy(page);}
        await page.waitForLoadState('networkidle');await busy(page);
        // Wait for the step's own control (the run button or the next-step link) before choosing, so a slow render cannot be read as
        // "no run button" and leave the loop waiting for a next-step link that the run step does not have.
        const runButton=page.locator('#journey [data-journey-run]'),nextStep=page.locator('#journey .journey-help [data-step]');
        await expect(runButton.or(nextStep).first()).toBeVisible();
        const actualRunCount=await runButton.count();
        const forceStale=s.id===samples[38].id&&actualRunCount>0&&!injected;
        if(forceStale){injected=true;fs.writeFileSync(path.resolve('../evidence/recovery-injection.json'),JSON.stringify({sample:s.id,passes,actualRunCount,forcedRunCount:0}));}
        if(actualRunCount&&!forceStale){await runButton.click();break;}
        // 0.99.56 (Codex R-84): the journey can re-render between the count and the click (a late render of the previous step's effect
        // took the page to Run while the test waited on a detached Next). A bounded click that fails re-evaluates the available action
        // on the next pass instead of spending the test's whole budget on a control that no longer exists.
        await nextStep.click({timeout:10000}).catch(()=>{misses++;});await busy(page);
      }
      await busy(page);
      fs.appendFileSync(path.resolve('../evidence/recovery-walks.jsonl'),JSON.stringify({sample:s.id,passes,misses,injected})+'\n');
      await expect(page.locator('#sample-verdict'),s.name).toContainText('Your result matches the sample');
      await expect(page.locator('#draft-status')).toContainText('Draft revision');
    }
  });
}
