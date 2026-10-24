// Read-only UI control probes against the frozen 0.99.31 source.
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
const snapshot = path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../snapshot');
const options = await import(pathToFileURL(path.join(snapshot,'web/property-options.mjs')));
const source = fs.readFileSync(path.join(snapshot,'web/app.js'),'utf8');
const bindForm = source.slice(source.indexOf('function bindForm() {'), source.indexOf('\nasync function run() {'));
const baseInputs = {unit_system:'US',inside_radius:50,thickness:1,depth:.2,half_length:1,pressure:100,residual_stress:1000,yield_strength:40000,temperature:100,toughness:80000,primary_stress:[0,0,0,0,0]};
function convert(material, extra={}) {
  const nodes={};
  const state={inputs:structuredClone(baseInputs),material:structuredClone(material),profiles:{residual:{mode:'uniform'},secondary:{mode:'none'}},applicability:{declarations:{}},...structuredClone(extra)};
  const context={state,$:id=>nodes[id]??={value:''},...options,bindCharacterization:()=>{},invalidate:()=>{},render:()=>{},convertRemainingLife:()=>{},status:()=>{},savePending:()=>{},loadFlawFigure:()=>{}};
  vm.createContext(context);vm.runInContext(bindForm+'\nbindForm();',context);
  nodes['#units'].onchange({target:{value:'SI'}});
  return state;
}
const cases={
 upper_shelf:{mode:'upper_shelf_charpy',cv_upper_shelf:30,modulus:29000000,poisson:.3,reference_source:'probe',applicability_note:'probe'},
 austenitic:{mode:'austenitic_table',condition:'wrought',bound:'lower_bound',modulus:28000000,poisson:.3,reference_source:'probe',applicability_note:'probe'},
 test_j:{mode:'test_data',test_input:'j',test_j:1000,modulus:29000000,poisson:.3,reference_source:'probe',applicability_note:'probe'},
 test_ctod:{mode:'test_data',test_input:'ctod',test_ctod:.01,test_yield:40000,test_tensile:70000,test_m:1.4,modulus:29000000,poisson:.3,reference_source:'probe',applicability_note:'probe'},
 asme_viii:{mode:'asme_viii',specified_yield:40000,exemption_curve:'A',rate:'static',reference_source:'probe',applicability_note:'probe'},
 indexed_charpy:{mode:'indexed_curve',curve:'KIC',tref_method:'charpy_exemption',specified_yield:40000,charpy_energy:30,exemption_curve:'A',steel_type:'carbon',reference_source:'probe',applicability_note:'probe'}
};
const conversions=Object.fromEntries(Object.entries(cases).map(([key,material])=>[key,{before:material,after:convert(material).material}]));
const extras=convert({mode:'supplied'},{fad:{lr_max_basis:'flow_stress',tensile_strength:70000,cutoff_source:'probe'},loadCases:{basis:'probe',cases:[{label:'case',pressure:100,temperature:100,residual_stress:1000,primary_stress:'2000, 0, 0, 0, 0',secondary_coefficients:'1000, 0, 0, 0, 0'}]},materialReference:{unit_system:'US',temperature:100,yield_strength:40000,modulus:29000000},profiles:{residual:{mode:'annex_9d',yield_strength:40000,mean_radius:50,heat_input_rate:10,travel_speed:5},secondary:{mode:'none'}}});
const componentChange=source.slice(source.indexOf("  if($('#component-geometry'))$('#component-geometry').onchange=e=>{"),source.indexOf("  document.querySelectorAll('[data-fwj-select]')"));
const componentNode={};
const transitionState={inputs:structuredClone(baseInputs),applicability:{declarations:{}},coefficients:{mode:'table_9b'},pressureSif:'equation_9b_187',pressureReference:'automatic',example:{id:'new-pressure',method:'KCSCLE1',surface:'inside'},crackType:'surface',crackLength:'finite',annex9i:{material_note:'carbon steel',linearity_note:'linear',primary_membrane:20000,primary_bending:0,primary_basis:'probe'}};
const tx={state:transitionState,$:()=>componentNode,plateDeclarations:()=>({component:'plate'}),invalidate:()=>{},render:()=>{},loadFlawFigure:()=>{}};
vm.createContext(tx);vm.runInContext(componentChange,tx);componentNode.onchange({target:{value:'plate'}});
const sync=source.slice(source.indexOf('function syncControls() {'),source.indexOf('\nconst navToggle='));
const disabledControl={disabled:true};const controlNodes={};
const sx={state:{busy:false,mode:'workspace',selectedRuns:[]},$:id=>controlNodes[id]??={disabled:false},altCrack:()=>false,syncStudyControls:()=>{},document:{querySelectorAll:s=>s==='button, input, select, textarea'?[disabledControl]:[],body:{setAttribute:()=>{}}}};
vm.createContext(sx);vm.runInContext(sync+'\nsyncControls();',sx);
const rlPayload=source.slice(source.indexOf('function rlPayload() {'),source.indexOf('\nfunction convertRemainingLife('));
const rx={state:{remainingLife:{mechanism:'fatigue',preset:'custom',law:'walker',walker_m:.5,c:1e-10,n:3,threshold_mode:'none',min_load_factor:.1,target_cycles:1000,data_basis:'probe',environment:'air'}},isAnnexLaw:()=>false};
vm.createContext(rx);vm.runInContext(rlPayload+'\nthis.walkerPayload=rlPayload();',rx);
const defaultFad=source.slice(source.indexOf('function defaultFad() {'),source.indexOf('\nfunction loadOptions('));
const fx={state:{example:{id:'new-pressure',generic:true}}};vm.createContext(fx);vm.runInContext(defaultFad+'\nthis.fadAfterReenable=defaultFad();',fx);
const libraryBind=source.slice(source.indexOf('function bindLibraryCard(){'),source.indexOf('\nfunction defaultDeclaration(){'));
const libraryNodes={},libraryState={inputs:structuredClone(baseInputs),material:structuredClone(cases.test_j)};
const lx={state:libraryState,$:id=>libraryNodes[id]??={value:'material-1'},api:async()=>({library_id:'material-1',revision:1,name:'Probe library steel',unit_system:'US',temperature:100,yield_strength:42000,tensile_strength:71000,modulus:25000000,provenance:'probe'}),status:()=>{},invalidate:()=>{},render:()=>{},fmt:String,units:()=>({stress:'psi'}),defaultFad:()=>({interaction_mode:'table_9_3'})};
vm.createContext(lx);vm.runInContext(libraryBind+'\nbindLibraryCard();',lx);await libraryNodes['#library-apply'].onclick();
let propertyPresetError;
try {options.examplePropertyOptions('generic-cylinder-pressure','US');} catch(e){propertyPresetError=e.message;}
const result={baseline:'e374af9154a0f992927b7959a21456dc32836af6',conversions,extra_after:extras,propertyPresetError,
 route_transition:{to:'plate',annex9i_retained:transitionState.annex9i,plate:transitionState.plate},disabled_control_after_sync:disabledControl,walker_remaining_life_payload:rx.walkerPayload,generic_fad_after_reenable:fx.fadAfterReenable,library_apply:libraryState};
console.log(JSON.stringify(result,null,2));
