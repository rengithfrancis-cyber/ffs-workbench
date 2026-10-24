const {test,expect}=require('./fixtures.cjs');
const {request}=require('@playwright/test');

// 0.99.32 (firm-access design §3): a project's lead manages its members and visibility from the project menu; a restricted project
// shows a RESTRICTED chip to its members and does not exist for anyone else.
const PASSWORD='browser-admin-password-1';
test.use({serverOptions:{access:'accounts',admin:'admin.one',password:PASSWORD,adminRole:'approver,administrator'}});

test('project lead adds a member and restricts the project; an outsider no longer sees it',async({page,baseURL})=>{
  expect((await page.request.post('/api/auth/login',{data:{username:'admin.one',password:PASSWORD}})).status()).toBe(200);
  for(const [username,display] of [['r.reader','R. Reader'],['o.outsider','O. Outsider']]){
    const made=await page.request.post('/api/users',{data:{username,display_name:display,role:'author',password:`${username}-pass-2026!`}});
    expect(made.status()).toBe(201);
  }
  const project=await (await page.request.post('/api/projects',{data:{name:'Client project under NDA'}})).json();
  expect(project.project_role).toBe('lead');
  await page.goto('/');
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  const card=page.locator(`[data-project-card="${project.id}"]`);
  await expect(card).toContainText('LEAD');
  await expect(card).not.toContainText('RESTRICTED');

  await card.locator('.project-menu summary').click();
  await card.locator('[data-project-action="members"]').click();
  const dialog=page.locator('#members-dialog');
  await expect(dialog).toBeVisible();
  await expect(dialog.locator('#members-title')).toHaveText('Client project under NDA');
  await expect(dialog.locator('.members-table')).toContainText('Test administrator');
  await expect(dialog).toContainText('Visible to the firm');

  await dialog.locator('#member-add-user').selectOption({label:'R. Reader (r.reader)'});
  await dialog.locator('[name="member-add-role"]').selectOption('reader');
  await dialog.locator('#members-reason').fill('client confidentiality agreement');
  await dialog.locator('#member-add').click();
  await expect(dialog.locator('.members-table')).toContainText('R. Reader');
  await dialog.locator('input[name="visibility"][value="restricted"]').check();
  await expect(dialog).toContainText('Only the members below see this project');
  await dialog.locator('.members-history summary').click();
  await expect(dialog.locator('.members-history')).toContainText('Visibility set to restricted');
  await expect(dialog.locator('.members-history')).toContainText('client confidentiality agreement');
  await dialog.locator('#members-close').click();
  await expect(dialog).toBeHidden();
  await expect(card).toContainText('RESTRICTED');

  // The outsider's lists leave the project out and its routes answer 404; the reader sees it.
  for(const [username,sees] of [['o.outsider',false],['r.reader',true]]){
    const other=await request.newContext({baseURL});
    expect((await other.post('/api/auth/login',{data:{username,password:`${username}-pass-2026!`}})).status()).toBe(200);
    const names=(await (await other.get('/api/projects')).json()).map(p=>p.name);
    expect(names.includes('Client project under NDA')).toBe(sees);
    expect((await other.get(`/api/projects/${project.id}/events`)).status()).toBe(sees?200:404);
    await other.dispose();
  }
});
