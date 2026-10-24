const {test,expect}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');

async function projectAction(page,name,action){
  const card=page.locator('.project-card',{hasText:name});
  await card.locator('.project-menu summary').click();
  await card.locator(`[data-project-action="${action}"]`).click();
}

test('home dashboard: create, rename, delete-if-empty, archive and restore projects; development area',async({page},testInfo)=>{
  await page.goto('/');await busy(page);
  await expect(page.locator('#home')).toBeVisible();await expect(page.locator('#workspace-view')).toBeHidden();
  await expect(page.locator('#home-empty')).toContainText('Start with a project');
  // Create and rename
  await page.locator('#home-new-project').click();
  await page.locator('#project-name').fill('Scratch');await page.locator('#project-description').fill('Temporary');
  await page.locator('#project-submit').click();await busy(page);
  await expect(page.locator('.project-card')).toContainText('Scratch');
  await projectAction(page,'Scratch','rename');
  await expect(page.locator('#project-dialog-title')).toHaveText('Rename project');
  await page.locator('#project-name').fill('Scratch renamed');await page.locator('#project-submit').click();await busy(page);
  await expect(page.locator('.project-card')).toContainText('Scratch renamed');
  // Delete an empty project with typed confirmation
  await projectAction(page,'Scratch renamed','delete');
  await expect(page.locator('#confirm-title')).toContainText('Delete');
  await page.locator('#confirm-input').fill('wrong');await page.locator('#confirm-submit').click();
  await expect(page.locator('#confirm-dialog')).toBeVisible();
  await page.locator('#confirm-input').fill('Scratch renamed');await page.locator('#confirm-submit').click();await busy(page);
  await expect(page.locator('.project-card')).toHaveCount(0);
  // A project with a saved run is archived, not deleted
  await page.locator('#home-new-project').click();await page.locator('#project-name').fill('Unit 7');await page.locator('#project-submit').click();await busy(page);
  await page.locator('#nav-reference').click();await page.locator('#reference-view [data-example="sample-9-5"]').click();await busy(page);
  await expect(page.locator('.results-row')).toBeVisible();
  // 0.94.0: the sidebar starts a new assessment from scratch; copying a template's inputs is on its Basis & revisions tab.
  await page.getByRole('tab',{name:'Basis & revisions',exact:true}).click();await page.locator('#basis-create').click();await page.locator('#draft-title').fill('Example 9.5 in Unit 7');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();await busy(page);
  await page.locator('#run').click();await busy(page);
  await page.locator('#go-home').click();await busy(page);
  const card=page.locator('.project-card',{hasText:'Unit 7'});
  await expect(card).toContainText('1 saved runs');await expect(card.locator('[data-home-draft]')).toContainText('Example 9.5 in Unit 7');
  await testInfo.attach('home',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await projectAction(page,'Unit 7','delete');
  await expect(page.locator('#confirm-title')).toContainText('saved engineering records');
  await page.locator('#confirm-submit').click();await busy(page);
  await expect(page.locator('.project-card')).toHaveCount(0);
  await page.locator('#show-archived').check();
  await expect(page.locator('.project-card.archived')).toContainText('ARCHIVED');
  await projectAction(page,'Unit 7','restore');await busy(page);
  await expect(page.locator('#show-archived')).toHaveCount(0);
  await expect(page.locator('.project-card')).toContainText('Unit 7');
  // Development area
  await page.locator('#open-development').click();await busy(page);
  await expect(page.locator('#development')).toContainText('Verification & administration');
  await expect(page.locator('#dev-latest')).toContainText('Calculation & server tests');
  for(const [key,id] of [['verification','#dev-releases'],['decisions','#dev-decisions']]){
    await page.locator(`[data-devtab="${key}"]`).click();await expect(page.locator(id)).toBeVisible();
  }
  await page.locator('[data-devtab="library"]').click();await expect(page.locator('#coverage-inventory')).toBeVisible();
  await testInfo.attach('development',{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
  await page.locator('#dev-back').click();await expect(page.locator('#workspace-view')).toBeVisible();
  await page.locator('#go-home').click();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
