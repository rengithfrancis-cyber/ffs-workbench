// Exact frozen functions with minimal DOM/API stubs; not browser evidence.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const snap=path.resolve(__dirname,'../snapshot'),js=fs.readFileSync(path.join(snap,'web/app.js'),'utf8');
const clone=x=>structuredClone(x);
function part(start,end){const a=js.indexOf(start),b=js.indexOf(end,a+start.length);assert(a>=0&&b>a,start);return js.slice(a,b);}
function setup(state={}){
  const elements=new Map(), get=id=>{if(!elements.has(id))elements.set(id,{open:false,disabled:false,dataset:{},innerHTML:'',showModal(){this.open=true;},close(){this.open=false;},querySelectorAll(){return [];},querySelector(){return null;}});return elements.get(id);};
  const c={state,clone,JSON,Math,Map,Set,Array,Object,String,Boolean,Number,console,esc:String,units:()=>({}),elements,
    $:get,render(){c.renderCount++;},renderCount:0,renderNav(){},renderWorkspaceNav(){},renderStart(){},savePending(){},clearError(){},status(){},
    invalidate(){c.invalidated=true;},templateById:id=>c.templates?.find(t=>t.id===id),sampleById:id=>({id,name:'sample'}),
    exampleById:id=>({id,generic:id.startsWith('new-'),surface:'inside',method:'KCSCLE1',name:id,inputs:{unit_system:'US',depth:.2,half_length:1.6}}),
    mayLeave:()=>true,run:async()=>{},document:{querySelectorAll:()=>[]}};
  vm.createContext(c);
  return c;
}
function load(c,s,e){vm.runInContext(part(s,e),c);}
(async()=>{
const out={baseline:'d65bd9e',scope:'Exact extracted JavaScript functions with DOM/API stubs'};
const c=setup({generation:0,hole:{shape:'tc1'},arbitrary:{family:'cyl_long_semi'},teeJunction:{},fadCurve:{points:[]}});
c.altCrack=()=>['circumferential','sphere','plate','hole','arbitrary','embedded','nozzle','bar','ring','fillet'].some(k=>!!c.state[k]);
load(c,'function publishedXiAvailable()','function loadOptions(');
load(c,'async function selectExample(id)','function units()');
await c.selectExample('sample-9-5');
out.example_after_hole={cleared:['hole','arbitrary','teeJunction','fadCurve','growthForm','relevance','inputCheck'].every(k=>c.state[k]===null),fad:c.state.fad};
assert.equal(out.example_after_hole.cleared,true);assert.equal(c.state.fad.interaction_mode,'table_9_3');
await c.selectExample('sample-9-5');out.example_after_same_example={fad:c.state.fad};assert.equal(c.state.fad.interaction_mode,'published_example');

const d=setup({dirty:true,draft:{project_id:'p'},pending:null,projects:[],inputs:{unit_system:'US'}});let asked=0;
d.mayLeave=()=>{asked++;return false;};d.NEW_DECLARATION={};d.fetchStartGuide=()=>{};
load(d,'function openStartDialog(projectId,templateId)','async function fetchStartGuide()');d.openStartDialog();
out.dirty_guard={asked,startCreated:!!d.state.start,dialogOpen:d.$('#start-dialog').open};assert.equal(asked,1);assert.equal(out.dirty_guard.startCreated,false);

const e=setup({start:{template:'t',sample:'s'}});e.templates=[{id:'t',name:'Template'}];
load(e,'function detachStartSource(s,what)','function startReady()');e.detachStartSource(e.state.start,'the flaw description');out.detach=e.state.start;assert.equal(e.state.start.template,null);assert.equal(e.state.start.sample,null);

const f=setup({fad:{lr_max:1,curve:'eq_9_22'},fadCurve:null});load(f,'function eq923Block(f)','// 0.99.39 (UI-015');
f.$('#eq923-option').disabled=!!f.eq923Block(f.state.fad);
vm.runInContext(js.split('\n').find(line=>line.trim().startsWith("$('#lr-max').oninput=")),f);
f.$('#lr-max').oninput({target:{value:'.9'}});
out.cutoff_edit={current:f.state.fad.lr_max,shouldBlock:f.eq923Block(f.state.fad),optionStillEnabled:!f.$('#eq923-option').disabled,renderCount:f.renderCount};
assert(out.cutoff_edit.shouldBlock);assert.equal(f.renderCount,0);

const g=setup({plate:{},annex9i:{},example:{method:'KCSCLE1'}});g.altCrack=()=>true;
load(g,'function annex9iCard()','function bindLimitingFlaw()');
out.annex_conflict={shown:g.annex9iCard().includes('annex-9i-conflict'),removal:g.annex9iCard().includes('annex-9i-remove')};
g.bindAnnex9i();g.$('#annex-9i-remove').onclick();out.annex_conflict.removed=g.state.annex9i===null;
assert(out.annex_conflict.shown&&out.annex_conflict.removed);

const h=setup({});h.isAnnexLaw=()=>false;
load(h,'function rlDefault()','function convertRemainingLife(');load(h,'function rlFromPayload(p)','// ---------------------------------------------------------------- sphere');
h.state.remainingLife={...h.rlDefault(),enabled:true,preset:'custom',law:'walker',c:3.6e-10,n:3,walker_m:.5};
const sent=h.rlPayload();h.state.remainingLife=h.rlFromPayload(sent);out.walker={sent:sent.growth.walker_m,restored:h.state.remainingLife.walker_m,resent:h.rlPayload().growth.walker_m};assert.deepEqual(Object.values(out.walker),[.5,.5,.5]);

const j=setup({templates:[{id:'t',name:'Retained',calculation:{inputs:{unit_system:'SI'}}}],templatesLoaded:true});
j.$=()=>null;j.api=async()=>{throw new Error('test fetch error');};j.bindTemplatesCard=()=>{};
load(j,'async function loadTemplates()','function templateById(');load(j,'function templatesCard()','function bindTemplatesCard(');
await j.loadTemplates();out.templatesFailure={kept:j.state.templates.length,error:j.state.templatesError,markup:j.templatesCard()};assert(out.templatesFailure.markup.includes('not refreshed'));assert(!out.templatesFailure.markup.includes('0 saved'));

const generic=setup({example:{id:'new-pressure',generic:true}});generic.altCrack=()=>false;load(generic,'function publishedXiAvailable()','function loadOptions(');out.genericFad=generic.defaultFad();assert.equal(out.genericFad.interaction_mode,'table_9_3');

const k=setup({sample:'sample-01',inputs:{},example:{id:'new-pressure',generic:true,surface:'inside'},applicability:{declarations:{}},coefficients:{mode:'table_9b'},fad:{interaction_mode:'table_9_3'}});
k.plateDeclarations=()=>({crack_shape:'semi_elliptical'});k.loadFlawFigure=()=>{};
load(k,"  if($('#component-geometry'))$('#component-geometry').onchange=", "  document.querySelectorAll('[data-fwj-select]')");
k.$('#component-geometry').onchange({target:{value:'plate'}});out.startedSampleRouteChange={sample:k.state.sample,plate:k.state.plate};assert.equal(k.state.sample,'sample-01');

const py=JSON.parse(fs.readFileSync(path.join(__dirname,'probe-python.json'),'utf8')),tmpl={id:'t',...py.incomplete_template.template};
const candidate={id:'cyl_long_surface',geometry:'cylinder',title:'Longitudinal cylinder, semi-elliptical surface crack',status:'available',route:{orientation:'longitudinal',surface:'inside',crack_type:'surface',crack_length:'finite',template_method:'KCSCLE1'}};
const m=setup({generation:0,session:{},start:{project_id:'p',title:'Declared cylinder',units:'US',decl:clone(tmpl.declaration),chosen:candidate.id,guide:{candidates:[candidate]},template:'t'}});
m.templates=[tmpl];m.altCrack=()=>false;m.startable=x=>x.status==='available';m.familyFor=()=> 'new-pressure';m.blankRouteDefaults=()=>{};m.applyCandidate=()=>{};m.routeDeclarations=()=>({component:m.state.plate?'plate':'cylinder'});
load(m,'function normalizeDeclaration(d)','function declarationFields(');load(m,'function publishedXiAvailable()','function loadOptions(');load(m,'function loadOptions(calculation)','function ratios()');load(m,'function routeKeyFromState()','function familyFor(');load(m,'function applyTemplate(t)','function templatesCard()');load(m,'async function startNewAssessment()','async function createPendingDraft()');
await m.startNewAssessment();out.incompleteTemplateStart={displayedRoute:candidate.id,templateRoute:tmpl.route,actualPlate:m.state.plate,routeTitle:m.state.routeTitle,selection:m.state.solutionSelection};assert(m.state.plate);assert.equal(m.state.solutionSelection,null);
fs.writeFileSync(path.join(__dirname,'probe-node.json'),JSON.stringify(out,null,2)+'\n');console.log(JSON.stringify(out,null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
