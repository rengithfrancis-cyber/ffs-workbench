const {test,expect,openExample,tab}=require('./fixtures.cjs');
const busy=page=>expect(page.locator('body')).toHaveAttribute('aria-busy','false');
const NEWER='9.9.9';

// 0.99.59 (EDR-H96; Codex's UI coverage audit of 1 November 2026, first gap): a browser tab left open across a deployment keeps the old
// page while the server is new (the owner once saw the old interface until a refresh). Every reply now names the server's version; the
// page compares it with its own, says so, and offers a reload that keeps the work. The page shows its own version, never the server's.

// From now on every API reply claims a newer server, as after a deployment under an open tab.
async function upgradeServer(page){
  await page.route('**/api/**',async route=>{const r=await route.fetch();await route.fulfill({response:r,headers:{...r.headers(),'x-ffs-version':NEWER}});});
}
// The tab comes back to the foreground: the page asks the server its version.
const tabVisible=page=>page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
const loadedVersion=async request=>(await (await request.get('/api/health')).json()).version;

test('an open tab learns of a newer server; Reload now keeps the unsaved new assessment',async({page,request})=>{
  const own=await loadedVersion(request);
  await page.goto('/');await busy(page);
  await page.locator('#home-new-assessment').click();
  await page.locator('#start-project').selectOption('__new');await page.locator('#start-new-project').fill('Update notice project');
  await page.locator('#start-title-input').fill('Toe crack kept across the update');
  await page.locator('#ns-component').selectOption('fillet_tee_joint');await page.locator('#start-submit').click();await busy(page);
  await page.locator('#depth').fill('0.05');
  await expect(page.locator('#update-banner')).toBeHidden();
  await expect(page.locator('.status-strip .version').first()).toContainText('v'+own.split('.').slice(0,2).join('.'));
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toBeVisible();                                                                            // 0.99.58: no notice at all
  await expect(banner).toContainText(`updated to ${NEWER}`);await expect(banner).toContainText(`still running ${own}`);
  await expect(banner).toContainText('the unsaved new assessment');await expect(banner).toContainText('kept in this browser');   // 0.99.61 wording: an itemised list
  await expect(page.locator('.status-strip .version').first()).toContainText('update available');
  await expect(page.locator('.status-strip .version').first()).not.toContainText('v9.9');                      // the page never claims the server's version
  await page.locator('#update-reload').click();await busy(page);
  await expect(page.locator('#pending-card')).toContainText('Toe crack kept across the update');
  await page.locator('#resume-pending').click();await busy(page);
  await expect(page.locator('#depth')).toHaveValue('0.05');
});

test('a draft with unsaved edits is saved as a revision before the reload',async({page,request})=>{
  await openExample(page);await tab(page,'Material & stress');await page.locator('#example-properties').click();
  await page.locator('#new-project').click();await page.locator('#project-name').fill('Update notice drafts');
  await page.locator('#project-form').getByRole('button',{name:'Create project',exact:true}).click();
  await page.locator('#draft-title').fill('Draft edited during the update');
  const created=page.waitForResponse(r=>r.url().endsWith('/api/drafts')&&r.request().method()==='POST');
  await page.locator('#draft-form').getByRole('button',{name:'Create draft',exact:true}).click();
  const draft=await (await created).json();
  await expect(page.locator('#draft-status')).toContainText('Draft revision 1');
  await tab(page,'Basis & revisions');await page.locator('#basis-equipment_tag').fill('V-101 after the update');
  await upgradeServer(page);await tabVisible(page);
  const banner=page.locator('#update-banner');
  await expect(banner).toBeVisible();await expect(banner).toContainText('unsaved edits');
  const saved=page.waitForResponse(r=>r.url().endsWith(`/api/drafts/${draft.id}`)&&r.request().method()==='PUT');
  await page.locator('#update-save-reload').click();
  expect((await saved).status()).toBe(200);
  await busy(page);await expect(page.locator('#home')).toBeVisible();                                           // reloaded, no "leave page" prompt
  const stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.revision).toBe(2);expect(stored.basis.equipment_tag).toBe('V-101 after the update');
});

test('with no newer server there is no notice; replies name the version and the page revalidates',async({page,request})=>{
  await openExample(page);
  await expect(page.locator('#update-banner')).toBeHidden();
  await expect(page.locator('.status-strip .version').first()).not.toContainText('update available');
  const health=await request.get('/api/health');
  expect(health.headers()['x-ffs-version']).toBe((await health.json()).version);
  for(const path of ['/','/app.js']){const r=await request.get(path);expect(r.headers()['cache-control'],path).toBe('no-cache');expect(r.headers()['x-ffs-version'],path).toBe((await health.json()).version);}
  await tabVisible(page);await page.waitForTimeout(300);
  await expect(page.locator('#update-banner')).toBeHidden();
});
