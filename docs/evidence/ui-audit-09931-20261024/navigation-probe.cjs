// Read-only transition probes. Runs exact functions extracted from the frozen app.
// DOM rendering/API writes are stubbed; this is not a browser or end-to-end run.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const snapshot=path.resolve(__dirname,'../snapshot');
const js=fs.readFileSync(path.join(snapshot,'web/app.js'),'utf8');
const samples=JSON.parse(fs.readFileSync(path.join(snapshot,'backend/ffs/data/samples.json'),'utf8')).samples;
const clone=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x));
function extract(start,end){const a=js.indexOf(start),b=js.indexOf(end,a+start.length);assert(a>=0&&b>a);return js.slice(a,b);}
function setup(state={}){
 const messages=[];
 const ctx={state,clone,console,JSON,Math,Map,Set,Array,Object,String,Boolean,
  $:()=>({open:true,close(){},showModal(){}}),
  render(){},renderNav(){},renderWorkspaceNav(){},renderStart(){},savePending(){},clearError(){},
  blankRouteDefaults(){},status:x=>messages.push(x),templateById:id=>ctx.template?.id===id?ctx.template:null,
  defaultFad:()=>({interaction_mode:'published_example'}),
  holePayload:()=>clone(state.hole),arbPayload:()=>clone(state.arbitrary),fadCurvePayload:()=>clone(state.fadCurve),
  routeUnchanged:()=>true,
  exampleById:id=>({id,generic:id.startsWith('new-'),surface:'inside',method:'KCSCLE1',name:id,inputs:{unit_system:'US',depth:.2,half_length:1.6}}),
  messages};
 vm.createContext(ctx);return ctx;
}
(async()=>{
 const out={baseline:'e374af9154a0f992927b7959a21456dc32836af6',scope:'Exact extracted JavaScript functions with DOM/API stubs, no server or database'};
 const s={generation:1,hole:{shape:'tc1',hole_radius:1},arbitrary:{family:'cyl_long_semi'},teeJunction:{attachment:'sphere'},fadCurve:{points:[[0,1],[1,.5]]}};
 const c=setup(s);c.mayLeave=()=>true;c.run=async()=>{c.request=c.requestPayload();};
 vm.runInContext(extract('function requestPayload()','function outsideExample()')+extract('async function selectExample(id)','function units()'),c);
 await c.selectExample('sample-9-5');
 out.select_example={id:s.example.id,request:c.request,unexpected_retained_keys:['hole','arbitrary','tee_junction','fad_curve'].filter(k=>c.request[k])};
 assert.deepEqual(out.select_example.unexpected_retained_keys,['hole','arbitrary','tee_junction','fad_curve']);

 const old=samples.find(x=>x.id==='sample-01');
 const plate={id:'plt_surface',title:'Flat plate surface crack',geometry:'plate',status:'available',route:{shape:'semi_elliptical',loading:'membrane_bending'}};
 const t={id:'tpl-a',name:'Cylinder template',declaration:clone(old.declaration),route:old.route,route_title:old.route_title,calculation:clone(old.request),basis:{}};
 const state={generation:1,session:{},start:{project_id:'test-project',title:'Plate chosen in start dialog',units:'US',decl:{...clone(old.declaration),component:'plate',loading:'membrane_bending'},chosen:'plt_surface',guide:{candidates:[plate]},template:'tpl-a'}};
 const d=setup(state);d.template=t;d.startable=x=>x.status==='available';d.familyFor=()=> 'new-pressure';
 d.applyCandidate=x=>{d.appliedCandidate=x.id;state.plate={...x.route};};
 d.routeDeclarations=()=>({component:state.plate?'plate':'cylinder'});
 vm.runInContext(extract('function normalizeDeclaration(d)','function declarationFields(')+extract('function routeKeyFromState()','function routeUnchanged()')+extract('function loadOptions(calculation)','function ratios()')+extract('function applyTemplate(t)','function templatesCard()')+extract('async function startNewAssessment()','async function createPendingDraft()'),d);
 await d.startNewAssessment();
 out.template_changed_route={chosen_in_dialog:'plt_surface',applied_first:d.appliedCandidate,actual_plate:state.plate,actual_example:state.example.id,actual_chosen:state.solutionSelection.chosen,actual_declaration:state.solutionSelection.declaration,actual_title:state.title,status_message:d.messages.at(-1)};
 assert.equal(d.appliedCandidate,'plt_surface');assert.equal(state.plate,null);assert.equal(state.solutionSelection.chosen,'cyl_long_surface');

 const e=setup({dirty:true,pending:null,draft:{project_id:'p'},projects:[],inputs:{unit_system:'US'}});let calls=0;
 e.NEW_DECLARATION=clone(old.declaration);e.mayLeave=()=>{calls++;return false;};e.fetchStartGuide=()=>{};
 vm.runInContext(extract('function openStartDialog(projectId,templateId)','async function fetchStartGuide()'),e);
 e.openStartDialog();out.dirty_draft_start={dirty:true,pending:false,mayLeave_calls:calls,new_start_created:!!e.state.start};
 assert.equal(calls,0);assert(e.state.start);

 const u=setup({sample:'sample-01',inputs:{unit_system:'SI'},example:{id:'new-pressure'},fad:{}});
 u.sampleById=()=>old;u.sampleValues=step=>old.values.filter(v=>v.step===step);u.invalidate=()=>{};u.journeySteps=()=>[{id:'geometry',title:'Geometry'}];
 vm.runInContext(extract('function setPath(obj,path,value)','function bindSamplePanel()'),u);
 u.fillSampleStep('geometry');
 out.sample_units={sample_units:old.units,selected_units:u.state.inputs.unit_system,actual_inputs:u.state.inputs,
                   expected_inside_radius_mm:old.request.inputs.inside_radius*25.4,expected_depth_mm:old.request.inputs.depth*25.4};
 assert.equal(u.state.inputs.unit_system,'SI');assert.equal(u.state.inputs.inside_radius,60);assert.equal(u.state.inputs.depth,.2);
 fs.writeFileSync(path.join(__dirname,'probe-results.json'),JSON.stringify(out,null,2)+'\n');
 console.log(JSON.stringify({checks:4,confirmed:['retained incompatible route state after selecting example','template overrides user-chosen route','dirty draft bypasses mayLeave on New assessment','sample autofill does not convert to selected units']},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
