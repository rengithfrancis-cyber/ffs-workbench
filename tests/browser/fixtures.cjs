const {test: base, expect} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {mkdtemp, rm} = require('node:fs/promises');
const {tmpdir} = require('node:os');
const path = require('node:path');

const root=path.resolve(__dirname,'../..');

function expectedResourceError(message, location, allowed=[]) {
  if(!/^Failed to load resource/.test(message))return false;
  if(/status of 422\b/.test(message))return true;
  let pathname;
  try {pathname=new URL(location).pathname;} catch {return false;}
  const code=message.match(/status of (401|403|404|409)\b/)?.[1]||(/net::ERR_FAILED\b/.test(message)?'ERR_FAILED':null);
  // a rule names an exact pathname or, for paths carrying a record id, a pattern string (0.98.0; options must be plain data)
  return code!==null&&allowed.some(rule=>(rule.pattern?new RegExp(rule.pattern).test(pathname):rule.pathname===pathname)&&rule.code===code);
}

// One actual FastAPI process and temporary SQLite database per test. No running
// development instance is reused, and no source PDFs or engineering records are copied.
class AppServer {
  constructor(directory,options={}){this.directory=directory;this.options=options;this.log='';this.child=null;}
  async start(){
    const python=process.env.FFS_PYTHON||'python3';
    // serverOptions {access:'accounts', admin, password} starts the accounts mode with a provisioned administrator (0.97.0, E-01);
    // adminRole sets its role set (0.99.32; default approver).
    const {access,admin,password,adminRole}=this.options;
    const extra=[...(access?['--access',access]:[]),...(admin?['--admin',admin]:[]),...(adminRole?['--admin-role',adminRole]:[])];
    this.child=spawn(python,['scripts/browser_test_server.py','--database',path.join(this.directory,'browser.sqlite'),...extra],{
      cwd:root,env:{...process.env,PYTHONUNBUFFERED:'1',...(password?{FFS_ADMIN_PASSWORD:password}:{})},stdio:['ignore','pipe','pipe']
    });
    const child=this.child;
    child.stderr.on('data',data=>{this.log+=data.toString();});
    const url=await new Promise((resolve,reject)=>{
      let output='',settled=false;
      const finish=(error,value)=>{if(settled)return;settled=true;clearTimeout(timer);error?reject(error):resolve(value);};
      const timer=setTimeout(()=>finish(new Error('Test server startup timed out. '+this.log)),15000);
      child.once('error',error=>finish(error));
      child.once('exit',code=>finish(new Error(`Test server exited (${code}). ${this.log}`)));
      child.stdout.on('data',data=>{
        output+=data.toString();
        const match=output.match(/^FFS_BROWSER_SERVER=(.+)$/m);
        if(match){try{finish(null,JSON.parse(match[1]).url);}catch(error){finish(error);}}
      });
    });
    this.url=url;
    await expect.poll(async()=>{
      if(child.exitCode!==null)throw new Error('Test server stopped. '+this.log);
      try {return (await fetch(url+'/api/health',{signal:AbortSignal.timeout(1000)})).status;}catch{return 0;}
    },{timeout:15000,message:'Isolated FastAPI process is ready'}).toBe(200);
  }
  async stop(){
    const child=this.child;if(!child||!child.pid||child.exitCode!==null||child.signalCode!==null)return;
    await new Promise(resolve=>{
      const timer=setTimeout(()=>child.kill('SIGKILL'),5000);
      child.once('exit',()=>{clearTimeout(timer);resolve();});
      child.kill('SIGTERM');
    });
    this.child=null;
  }
  async restart(){await this.stop();await this.start();}
}

const test=base.extend({
  expectedResourceErrors:[[],{option:true}],
  serverOptions:[{},{option:true}],
  appServer:async({serverOptions},use,testInfo)=>{
    const directory=await mkdtemp(path.join(tmpdir(),'ffs-browser-test-'));
    const server=new AppServer(directory,serverOptions);
    try {await server.start();await use(server);}
    finally {
      await server.stop();
      await testInfo.attach('server-log',{body:server.log,contentType:'text/plain'});
      await rm(directory,{recursive:true,force:true});
    }
  },
  baseURL:async({appServer},use)=>use(appServer.url),
  browserErrors:[async({context,expectedResourceErrors},use,testInfo)=>{
    const errors=[];
    context.on('page',page=>{
      page.on('pageerror',error=>errors.push(error.message));
      page.on('console',message=>{
        if(message.type()==='error'&&!expectedResourceError(message.text(),message.location()?.url||'',expectedResourceErrors))errors.push(message.text());
      });
      page.on('response',response=>{if(response.status()>=500)errors.push(`${response.status()} ${response.url()}`);});
    });
    await use();
    await testInfo.attach('browser-errors',{body:JSON.stringify(errors,null,2),contentType:'application/json'});
    expect(errors,'No browser JavaScript, unexpected console or server errors').toEqual([]);
  },{auto:true}],
});

async function openExample(page,id='sample-9-5') {
  // The app opens on Home; since 0.99.40 (U6) the source reproductions are opened from Reference.
  await page.goto('/');
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#home')).toBeVisible();
  await page.locator('#nav-reference').click();
  await page.locator(`#reference-view [data-example="${id}"]`).click();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#error')).toBeHidden();
  await expect(page.locator('.results-row')).toBeVisible();
}
async function reloadToExample(page,id='sample-9-5') {
  await page.reload();
  await expect(page.locator('#home')).toBeVisible();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await page.locator('#nav-reference').click();
  await page.locator(`#reference-view [data-example="${id}"]`).click();
  await expect(page.locator('.results-row')).toBeVisible();
}
async function runCurrent(page) {
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&(/\/api\/calculate$/.test(r.url())||/\/api\/drafts\/[^/]+\/runs$/.test(r.url())));
  await page.locator('#run').click();
  const result=await response;
  expect(result.ok(),await result.text()).toBeTruthy();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#error')).toBeHidden();
  return result.json();
}
async function tab(page,name){
  if(name==='Reference library'){await page.locator('#open-development').click();await page.locator('[data-devtab="library"]').click();return;}
  if(await page.locator('#workspace-view').isHidden()&&await page.locator('#dev-back').count())await page.locator('#dev-back').click();
  const target=page.getByRole('tab',{name,exact:true,includeHidden:true});
  if(await target.isHidden()&&await page.locator('#tools-toggle').isVisible())await page.locator('#tools-toggle').click();   // 0.99.40 (U6): calculators fold behind Tools
  await page.getByRole('tab',{name,exact:true}).click();
}
async function saveSnapshot(page,name) {
  await page.locator('#save').click();await page.locator('#snapshot-name').fill(name);
  const response=page.waitForResponse(r=>r.url().endsWith('/api/assessments')&&r.request().method()==='POST');
  await page.locator('#save-form').getByRole('button',{name:'Save run',exact:true}).click();
  const saved=await response;expect(saved.status(),await saved.text()).toBe(201);
  await expect(page.locator('#save-dialog')).not.toBeVisible();
  await expect(page.locator('body')).toHaveAttribute('aria-busy','false');
  return saved.json();
}

// 0.92.1: fill Assessment inputs; an input the selected route does not use is greyed out (proven not to affect the result), so it is
// checked to be greyed out with its reason and skipped rather than typed into.
async function fillInputs(page,pairs){
  for(const [k,v] of pairs){
    const el=page.locator(`#${k}`);
    if(await el.isDisabled()&&await el.getAttribute('data-not-used')){await expect(page.locator(`#${k}-unused`)).toBeVisible();continue;}
    await el.fill(v);
  }
}
module.exports={test,expect,openExample,reloadToExample,runCurrent,tab,saveSnapshot,expectedResourceError,fillInputs};
