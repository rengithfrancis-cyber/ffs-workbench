// Isolated execution of actual frozen .40 handlers, without browser/server.
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url)),snapshot=path.resolve(here,'../snapshot');
const options=await import(pathToFileURL(path.join(snapshot,'web/property-options.mjs')));
const source=fs.readFileSync(path.join(snapshot,'web/app.js'),'utf8');
const extract=(a,b)=>source.slice(source.indexOf(a),source.indexOf(b,source.indexOf(a)));
const bindForm=extract('function bindForm() {','\nasync function run() {');
const convertRemainingLife=extract('function convertRemainingLife(toSI) {','\nfunction remainingLifeView()');
const base={unit_system:'US',inside_radius:100,thickness:1,depth:.3,half_length:1.2,pressure:100,residual_stress:0,yield_strength:40000,temperature:100,toughness:80000,primary_stress:[0,0,0,0,0]};
function convert(material,extra={}){
  const nodes={},state={inputs:structuredClone(base),material:structuredClone(material),profiles:{residual:{mode:'uniform'},secondary:{mode:'none'}},applicability:{declarations:{}},...structuredClone(extra)};
  const cx={state,$:id=>nodes[id]??={value:''},...options,bindCharacterization:()=>{},invalidate:()=>{},render:()=>{},status:()=>{},savePending:()=>{},loadFlawFigure:()=>{},sampleById:()=>({request:{inputs:{unit_system:'US'}}})};
  vm.createContext(cx);vm.runInContext(convertRemainingLife+'\n'+bindForm+'\nbindForm();',cx);nodes['#units'].onchange({target:{value:'SI'}});return state;
}
const testJ={mode:'test_data',test_input:'j',test_j:1000,modulus:29e6,poisson:.3,reference_source:'probe',applicability_note:'probe'};
const extras={fad:{lr_max_basis:'flow_stress',tensile_strength:70000},loadCases:{basis:'probe',cases:[{label:'case',pressure:'100',temperature:'100',primary_stress:'2000, 0, 0, 0, 0'}]}};
const annex={law:'paris_temperature',c:1e-10,n:3,threshold:5,modulus_ratio:1};
const growth={enabled:true,mechanism:'fatigue',preset:'custom',law:annex.law,annex:{...annex},target_cycles:10000,data_basis:'probe',environment:'air'};delete growth.annex.law;
const converted=convert({mode:'supplied'},{remainingLife:growth,growthForm:structuredClone(growth),sphere:{shape:'through_wall',loading:'membrane_bending',membrane_stress:19000,bending_stress:1000,linear_stress:[20000,-2000],stress_source:'probe'}});
const scx={state:converted,clone:structuredClone};vm.createContext(scx);vm.runInContext(extract('function sphPayload() {','\n// Only the fields of the selected circumferential')+'\nthis.payload=sphPayload();',scx);
const sync=extract('function syncControls() {','\nconst navToggle=');
const loadCx={state:{loadCases:{basis:'Probe of a malformed nonblank load',cases:[{label:'5x intended',primary_stress:'100000,0,0,0,typo',pressure:'',temperature:'',residual_stress:''}]}}};
vm.createContext(loadCx);vm.runInContext(extract('function loadCasesPayload(){','\n// 0.99.18')+'\nthis.payload=loadCasesPayload();',loadCx);
const sampleCx={state:{sample:'sample-01',inputs:{unit_system:'SI',depth:7}},sampleById:()=>({request:{inputs:{unit_system:'US',depth:.2}}}),render:()=>{},status:()=>{}};
vm.createContext(sampleCx);vm.runInContext(extract('function fillSampleStep(step){','\nfunction bindSamplePanel()')+'\nfillSampleStep("geometry");',sampleCx);
function disabledProbe(asyncLock){
 const node={disabled:!asyncLock,dataset:{}},nodes={},state={busy:false,mode:'workspace',selectedRuns:[]};
 const cx={state,$:id=>nodes[id]??={disabled:false,dataset:{}},altCrack:()=>false,syncStudyControls:()=>{},document:{querySelectorAll:s=>s==='button, input, select, textarea'?[node]:[],body:{setAttribute:()=>{}}}};
 vm.createContext(cx);vm.runInContext(sync,cx);vm.runInContext('syncControls()',cx);
 const initial=node.disabled;state.busy=true;vm.runInContext('syncControls()',cx);
 if(asyncLock){node.disabled=true;node.dataset.locked='unused';} // same mutation as applyCaseFieldSupport
 state.busy=false;vm.runInContext('syncControls()',cx);return {initial,final:node.disabled,dataset:node.dataset};
}
const libraryBind=extract('function bindLibraryCard(){','\nfunction defaultDeclaration(){');
async function libraryApply(mode){
 const nodes={},state={inputs:structuredClone(base),material:{mode,modulus:29e6,option:'A'}};
 const cx={state,$:id=>nodes[id]??={value:'mat'},api:async()=>({library_id:'mat',revision:1,name:'Probe',unit_system:'US',temperature:100,yield_strength:42000,tensile_strength:71000,modulus:25e6,provenance:'probe'}),status:()=>{},invalidate:()=>{},render:()=>{},fmt:String,units:()=>({stress:'psi'}),defaultFad:()=>({interaction_mode:'table_9_3'})};
 vm.createContext(cx);vm.runInContext(libraryBind+'\nbindLibraryCard();',cx);await nodes['#library-apply'].onclick();return state;
}
const output={baseline:'d65bd9e',test_j:{before:testJ,after:convert(testJ).material},extras_after:convert({mode:'supplied'},extras),annex_growth:{before:growth,after:converted.remainingLife,standalone_after:converted.growthForm},sphere_after:scx.payload,invalid_load_case:{entered:loadCx.state.loadCases,payload:loadCx.payload},disabled_preserved:disabledProbe(false),disabled_during_busy:disabledProbe(true),library:{test_data:await libraryApply('test_data'),upper_shelf_charpy:await libraryApply('upper_shelf_charpy')},sample_detached:convert({mode:'supplied'},{sample:'sample-01'}).sample,sample_wrong_unit_fill:sampleCx.state};
console.log(JSON.stringify(output,null,2));
