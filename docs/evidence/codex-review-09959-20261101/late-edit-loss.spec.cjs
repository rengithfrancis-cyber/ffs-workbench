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

test('late edit during save and reload is lost',async({page,request})=>{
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
  let release;const gate=new Promise(r=>release=r);let seen;const arrived=new Promise(r=>seen=r);await page.route('**/api/drafts/'+draft.id,async route=>{if(route.request().method()!=='PUT')return route.continue();seen();await gate;await route.continue();});
  await page.locator('#update-save-reload').click();await arrived;await page.locator('#basis-equipment_tag').fill('V-102 typed during save');release();
  expect((await saved).status()).toBe(200);
  await busy(page);await expect(page.locator('#home')).toBeVisible();                                           // reloaded, no "leave page" prompt
  const stored=await (await request.get(`/api/drafts/${draft.id}`)).json();
  expect(stored.revision).toBe(2);expect(stored.basis.equipment_tag).toBe('V-101 after the update');
});

