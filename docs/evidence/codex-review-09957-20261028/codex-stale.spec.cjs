const {test,expect}=require('./fixtures.cjs');
const allSamples=require('../../backend/ffs/data/samples.json').samples;const samples=allSamples.slice(38,39);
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
      // 0.99.57 (Codex's R-84 follow-up): every caught Next click is recorded as a test annotation, so a navigation defect is diagnosed
      // at the click that failed rather than only at the final assertion, and a walk that never reaches Run fails with that history.
      const caught=[];let ran=false;let usedPass=0;let injected=false;
      for(let guard=0;guard<12;guard++){usedPass=guard+1;
        if(await page.locator('#sample-fill').count()){await page.locator('#sample-fill').click();await busy(page);}
        await page.waitForLoadState('networkidle');await busy(page);
        // Wait for the step's own control (the run button or the next-step link) before choosing, so a slow render cannot be read as
        // "no run button" and leave the loop waiting for a next-step link that the run step does not have.
        const runButton=page.locator('#journey [data-journey-run]'),nextStep=page.locator('#journey .journey-help [data-step]');
        await expect(runButton.or(nextStep).first()).toBeVisible();
        const realCount=await runButton.count();const forceStale=s.id===allSamples[38].id && realCount && !injected;if(forceStale)injected=true;
        if(realCount && !forceStale){await runButton.click();ran=true;break;}
        // 0.99.56 (Codex R-84): the journey can re-render between the count and the click (a late render of the previous step's effect
        // took the page to Run while the test waited on a detached Next). A bounded click that fails re-evaluates the available action
        // on the next pass instead of spending the test's whole budget on a control that no longer exists.
        await nextStep.click({timeout:10000}).catch(e=>{
          const line=`${s.name}: pass ${guard+1}: Next click failed: ${String(e.message||e).split('\n')[0]}`;
          caught.push(line);test.info().annotations.push({type:'caught-next-click',description:line});
        });
        await busy(page);
      }
      expect(ran,`${s.name}: Run was not reached in 12 passes${caught.length?`; caught Next clicks: ${caught.join(' | ')}`:''}`).toBe(true);
      await busy(page);
      await expect(page.locator('#sample-verdict'),`${s.name}${caught.length?` (caught Next clicks: ${caught.join(' | ')})`:''}`).toContainText('Your result matches the sample');
      await expect(page.locator('#draft-status')).toContainText('Draft revision');
      test.info().annotations.push({type:'walk-passes',description:JSON.stringify({sample:s.id,passes:usedPass,caught:caught.length})});
      expect(caught.length).toBe(s.id===allSamples[38].id?1:0);
    }
  });
}
