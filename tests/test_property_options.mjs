import test from 'node:test';
import assert from 'node:assert/strict';
import {convertAssessmentUnits, examplePropertyOptions, pressureFactor, sifFactor} from '../web/property-options.mjs';

const inputs={unit_system:'US',inside_radius:60,thickness:1,depth:.2,half_length:1.6,pressure:275,
  primary_stress:[16500,-1000,2000,-3000,1000],residual_stress:29520,yield_strength:38000,toughness:53523.1,temperature:50};
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,`${a} != ${b}`);

test('round trip converts every quantity in active material and weld providers without mutation',()=>{
  const {material,profiles}=examplePropertyOptions('sample-9-5','US');
  material.upper_shelf_toughness=50000;
  const before=structuredClone({inputs,material,profiles});
  const si=convertAssessmentUnits(inputs,material,profiles,'SI');
  close(si.inputs.temperature,10);close(si.material.reference_temperature,10.5555555555556);
  close(si.material.upper_shelf_toughness,50000*sifFactor);
  close(si.profiles.residual.weld_width,25.4);close(si.profiles.residual.weld_yield_strength,38000*pressureFactor);
  const us=convertAssessmentUnits(si.inputs,si.material,si.profiles,'US');
  for(const key of Object.keys(inputs)) {
    if(typeof inputs[key]==='number')close(us.inputs[key],inputs[key]);
    if(Array.isArray(inputs[key]))inputs[key].forEach((v,i)=>close(us.inputs[key][i],v));
  }
  close(us.material.reference_temperature,51);close(us.material.upper_shelf_toughness,50000);
  close(us.profiles.residual.distance,1.5);close(us.profiles.residual.weld_yield_strength,38000);
  assert.deepEqual({inputs,material,profiles},before);
});

test('polynomial coefficients convert in both stress categories, including negative terms',()=>{
  const profiles={residual:{mode:'polynomial',coefficients:[1000,-2000,3000,-4000,5000],source:'R'},secondary:{mode:'polynomial',coefficients:[10,20,30,40,50],source:'S'}};
  const si=convertAssessmentUnits(inputs,{mode:'supplied'},profiles,'SI');
  for(const key of ['residual','secondary'])profiles[key].coefficients.forEach((v,i)=>close(si.profiles[key].coefficients[i],v*pressureFactor));
  const us=convertAssessmentUnits(si.inputs,si.material,si.profiles,'US');
  for(const key of ['residual','secondary'])profiles[key].coefficients.forEach((v,i)=>close(us.profiles[key].coefficients[i],v));
});

test('blank required values and optional cap remain blank during unit conversion',()=>{
  const profiles={residual:{mode:'weld_9_5',weld_width:null,distance:null,weld_yield_strength:null},secondary:{mode:'polynomial',coefficients:[null,0,0,0,0]}};
  const result=convertAssessmentUnits({...inputs,temperature:null},{mode:'indexed_curve',reference_temperature:null,upper_shelf_toughness:null},profiles,'SI');
  assert.equal(result.material.reference_temperature,null);assert.equal(result.inputs.temperature,null);
  assert.equal(result.profiles.residual.weld_width,null);assert.equal(result.profiles.secondary.coefficients[0],null);
  assert.equal(result.material.upper_shelf_toughness,null);
});

test('example method presets preserve source curve selection and unit basis',()=>{
  for(const [id,curve,tref,page] of [['sample-9-5','KIC',51,'9-17'],['demethanizer-cd1-1','KIR',-13.3,'17'],['demethanizer-ab1-1','KIR',-12.82,'63'],['demethanizer-cd2-1','KIR',-13.3,'39'],['demethanizer-ab2-1','KIR',-12.82,'83'],['demethanizer-cd1-2','KIR',-13.3,'28'],['demethanizer-cd2-2','KIR',-13.3,'50'],['demethanizer-ab1-2','KIR',-12.82,'73'],['demethanizer-ab2-2','KIR',-12.82,'92']]) {
    const us=examplePropertyOptions(id,'US'),si=examplePropertyOptions(id,'SI');
    assert.equal(us.material.curve,curve);assert.equal(us.material.reference_temperature,tref);
    close(si.material.reference_temperature,(tref-32)*5/9);
    assert.equal(us.material.upper_shelf_toughness,null);
    assert.ok(us.material.reference_source.includes(`printed p. ${page},`));
    assert.equal(us.profiles.residual.mode,id==='sample-9-5'?'weld_9_5':'uniform');
  }
});

test('unavailable examples cannot silently inherit nozzle property methods',()=>{
  assert.throws(()=>examplePropertyOptions('unregistered-example','US'),/No property-method preset/);
});

test('conversion to the same unit system is idempotent and returns separate state',()=>{
  const {material,profiles}=examplePropertyOptions('sample-9-5','US');
  const result=convertAssessmentUnits(inputs,material,profiles,'US');
  assert.deepEqual(result,{inputs,material,profiles});assert.notEqual(result.inputs,inputs);
});

test('Annex 9D profile converts yield, weld width and distance; ratios and text are unchanged',()=>{
  const profiles={residual:{mode:'annex_9d',weld:'circumferential_girth',condition:'as_welded',yield_basis:'specified_minimum',
    yield_strength:38000,reference_surface:'outside',weld_width:1,distance:1.25,source:'WPS',applicability_note:'note'},secondary:{mode:'none'}};
  const si=convertAssessmentUnits(inputs,{mode:'supplied'},profiles,'SI');
  close(si.profiles.residual.yield_strength,38000*pressureFactor);close(si.profiles.residual.weld_width,25.4);
  close(si.profiles.residual.distance,31.75);assert.equal(si.profiles.residual.weld,'circumferential_girth');
  assert.equal(si.profiles.residual.reference_surface,'outside');
  const back=convertAssessmentUnits(si.inputs,{mode:'supplied'},si.profiles,'US');
  close(back.profiles.residual.yield_strength,38000);close(back.profiles.residual.distance,1.25);
  const blank=convertAssessmentUnits(inputs,{mode:'supplied'},{residual:{...profiles.residual,weld_width:null,distance:null},secondary:{mode:'none'}},'SI');
  assert.equal(blank.profiles.residual.weld_width,null);
});

test('Master Curve material converts T0, specified yield and cap; probability is unchanged',()=>{
  const material={mode:'master_curve',t0_method:'exemption_curve',reference_temperature:32,exemption_curve:'B',sulfur:'low',
    specified_yield:38000,probability:0.05,upper_shelf_toughness:100000,reference_source:'x',applicability_note:'y'};
  const si=convertAssessmentUnits(inputs,material,{residual:{mode:'uniform'},secondary:{mode:'none'}},'SI');
  close(si.material.reference_temperature,0);close(si.material.specified_yield,38000*pressureFactor);
  close(si.material.upper_shelf_toughness,100000*sifFactor);assert.equal(si.material.probability,0.05);
  const back=convertAssessmentUnits(si.inputs,si.material,si.profiles,'US');
  close(back.material.reference_temperature,32);close(back.material.specified_yield,38000);
});

test('Master Curve Options B–D convert temperatures, temperature differences, energies, J, CTOD and K',()=>{
  const material={mode:'master_curve',t0_method:'cvn_single',cv:20,cv_temperature:32,cv_lower_shelf:2,cv_upper_shelf:147.6,tanh_c:45,
    t_reference:50,test_input:'j',test_temperature:212,test_j:1000,test_toughness:80,test_ctod:0.01,test_thickness:1,test_modulus:29e6,
    specified_yield:38000,probability:0.05,reference_source:'x',applicability_note:'y'};
  const si=convertAssessmentUnits(inputs,material,{residual:{mode:'uniform'},secondary:{mode:'none'}},'SI').material;
  close(si.cv,20*1.3558179483314004);close(si.cv_temperature,0);close(si.tanh_c,25);close(si.t_reference,10);close(si.test_temperature,100);
  close(si.test_j,175.12683524647636);close(si.test_toughness,80*sifFactor*1000);close(si.test_ctod,0.254);close(si.test_thickness,25.4);
  close(si.test_modulus,29e6*pressureFactor);
  const back=convertAssessmentUnits({...inputs,unit_system:'SI'},si,{residual:{mode:'uniform'},secondary:{mode:'none'}},'US').material;
  for(const k of ['cv','cv_temperature','tanh_c','t_reference','test_temperature','test_j','test_toughness','test_ctod','test_modulus'])close(back[k],material[k]);
});
