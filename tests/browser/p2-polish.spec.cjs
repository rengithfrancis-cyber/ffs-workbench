const {test,expect,openExample,tab}=require('./fixtures.cjs');

test('tool summary sentence, typical modulus default, theme control, About dialog, shortcuts and the getting-started card',async({page})=>{
  await page.goto('/');
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  // Getting started card on first launch, dismissed per browser.
  await expect(page.locator('#getting-started')).toBeVisible();
  await page.locator('#tour-dismiss').click();
  await expect(page.locator('#getting-started')).toHaveCount(0);
  expect(await page.evaluate(()=>localStorage.getItem('ffs-tour-dismissed'))).toBe('1');
  // Theme: system by default; dark sets data-theme and persists across a reload.
  expect(await page.evaluate(()=>document.documentElement.getAttribute('data-theme'))).toBeNull();
  await page.locator('#theme-mode').selectOption('dark');
  expect(await page.evaluate(()=>document.documentElement.getAttribute('data-theme'))).toBe('dark');
  const paper=await page.evaluate(()=>getComputedStyle(document.documentElement).getPropertyValue('--paper').trim());
  expect(paper).toBe('#1c1c1e');
  await page.reload();await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  expect(await page.evaluate(()=>document.documentElement.getAttribute('data-theme'))).toBe('dark');
  await expect(page.locator('#theme-mode')).toHaveValue('dark');
  await page.locator('#theme-mode').selectOption('system');
  expect(await page.evaluate(()=>document.documentElement.getAttribute('data-theme'))).toBeNull();
  // About dialog shows the versions.
  await page.locator('#about-open').click();
  await expect(page.locator('#about-dialog')).toBeVisible();
  await expect(page.locator('#about-versions')).toContainText('Application');
  await page.locator('#about-dialog button[value="close"]').click();
  await expect(page.locator('#about-dialog')).toBeHidden();
  // ⌘/Ctrl+Enter runs the current inputs on an example.
  await openExample(page);
  const run=page.waitForResponse(r=>r.request().method()==='POST'&&/\/api\/calculate$/.test(r.url()));
  await page.keyboard.press('ControlOrMeta+Enter');
  expect((await run).ok()).toBe(true);
  // COA tool: typical modulus pre-filled and a summary sentence above the tables.
  await tab(page,'Crack opening · 9E');
  await expect(page.locator('#coa-modulus')).toHaveValue('29000000');
  await expect(page.locator('label[for="coa-modulus"]')).toContainText('typical carbon steel');
  const coa=page.waitForResponse(r=>r.url().endsWith('/api/crack-opening-area'));
  await page.locator('#coa-run').click();expect((await coa).ok()).toBe(true);
  await expect(page.locator('#coa-result [data-tool-summary="coa"]')).toContainText('Crack opening area');
  await expect(page.locator('#coa-result [data-tool-summary="coa"]')).toContainText('disposition not evaluated');
  // Verification & administration: release checks list the verified releases.
  await page.locator('#open-development').click();
  await page.locator('[data-devtab="verification"]').click();
  await expect(page.locator('#dev-releases')).toContainText('0.78.0');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
