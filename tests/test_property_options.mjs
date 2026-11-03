import test from 'node:test';
import assert from 'node:assert/strict';
import {convertAssessmentExtras, convertAssessmentUnits, convertGrowthLaw, examplePropertyOptions, parseCasePolynomial, pressureFactor, sifFactor, UNIT} from '../web/property-options.mjs';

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

// 0.99.37 (UI-001, EDR-H76): every dimensional field of every material provider and of the blocks outside inputs/material/profiles.
const MODES = {
  test_data: {mode:'test_data',test_input:'j',test_j:1000,test_ctod:0.01,modulus:29e6,test_yield:40000,test_tensile:70000,poisson:0.3},
  upper_shelf_charpy: {mode:'upper_shelf_charpy',cv_upper_shelf:30,modulus:29e6,option:'A'},
  austenitic_table: {mode:'austenitic_table',condition:'wrought',modulus:28e6},
  asme_viii: {mode:'asme_viii',exemption_curve:'B',specified_yield:38000},
  indexed_curve: {mode:'indexed_curve',curve:'KIC',reference_temperature:50,tref_method:'charpy_exemption',specified_yield:38000,charpy_energy:15},
  master_curve: {mode:'master_curve',t0_method:'toughness_tests',test_temperature:-20,test_j:500,test_modulus:29e6,test_yield:50000,
    t0_adjustments:{loading_rate:'dynamic',k_rate_dynamic:910,hydrogen:{concentration_ppm:2,material:'2.25cr_1mo',alternative_shift:18}},
    constraint_9h:{primary_membrane:10000,primary_bending:2000}},
};
const leaves=(o,p='')=>Object.entries(o).flatMap(([k,v])=>v&&typeof v==='object'&&!Array.isArray(v)?leaves(v,p+k+'.'):[[p+k,v]]);

test('the review J-test case: J 1000 in·lb/in² → 175.1268 kJ/m², E 29e6 psi → 199948 MPa, so K is unchanged',()=>{
  const si=convertAssessmentUnits(inputs,MODES.test_data,{residual:{mode:'uniform'},secondary:{mode:'none'}},'SI').material;
  close(si.test_j,175.12683524647636);close(si.modulus,29e6*pressureFactor);close(si.test_ctod,0.254);
  close(si.test_yield,40000*pressureFactor);close(si.test_tensile,70000*pressureFactor);
  // K = sqrt(J·E/(1 − ν²)): the same physical value in both systems (psi√in → MPa√m)
  const kUS=Math.sqrt(1000*29e6/(1-0.09)), kSI=Math.sqrt(si.test_j*1000*si.modulus*1e6/(1-0.09))/1e6;
  close(kSI, kUS*sifFactor);
});

test('every material provider round-trips US → SI → US and every numeric field changes in SI unless dimensionless',()=>{
  const dimensionless=new Set(['poisson','test_m','probability','t0_adjustments.hydrogen.concentration_ppm']);
  for(const [name,material] of Object.entries(MODES)) {
    const profiles={residual:{mode:'uniform'},secondary:{mode:'none'}};
    const si=convertAssessmentUnits(inputs,material,profiles,'SI'), us=convertAssessmentUnits(si.inputs,si.material,si.profiles,'US');
    const before=Object.fromEntries(leaves(material)), mid=Object.fromEntries(leaves(si.material)), after=Object.fromEntries(leaves(us.material));
    for(const [k,v] of Object.entries(before)) {
      if(typeof v!=='number')continue;
      close(after[k],v);
      if(!dimensionless.has(k))assert.notEqual(mid[k],v,`${name}.${k} was not converted`);
    }
  }
});

test('Annex 9D girth radius, heat input and travel speed convert; arc current and voltage keep their units',()=>{
  const profiles={residual:{mode:'annex_9d',weld:'circumferential_girth',yield_strength:38000,mean_radius:30,heat_input_rate:40,travel_speed:12,arc_current:200,arc_voltage:25},secondary:{mode:'none'}};
  const r=convertAssessmentUnits(inputs,{mode:'supplied'},profiles,'SI').profiles.residual;
  close(r.mean_radius,762);close(r.heat_input_rate,40*1000/25.4);close(r.travel_speed,12*25.4/60);
  assert.equal(r.arc_current,200);assert.equal(r.arc_voltage,25);
});

test('the review flow cut-off and load-case case: tensile 70 ksi, case 100 psi at 100 °F',()=>{
  const blocks={fad:{lr_max_basis:'flow_stress',tensile_strength:70000},materialReference:{unit_system:'US',temperature:100,yield_strength:40000,tensile_strength:70000,modulus:29e6},
    loadCases:{basis:'B',cases:[{label:'Upset',pressure:'100',temperature:'100',residual_stress:'',primary_stress:'1000, 2000, 0, 0, 0',secondary_coefficients:''}]},
    tearing:{modulus:29e6,jr_c:5000,jr_n:0.5,jr_initiation:600,max_extension:0.1},lbbOptions:{modulus:29e6,detectable_area:0.01,leak_rate:1,leak_rate_unit:'gpm'},
    primaryProfile:{method:'points',points:[[0,10000],[1,5000]]}};
  const si=convertAssessmentExtras(blocks,'US','SI');
  close(si.fad.tensile_strength,70000*pressureFactor);                         // flow cut-off (40 + 70)/(2·40) = 1.375 stays 1.375
  close(si.fad.tensile_strength/(40000*pressureFactor),1.75);
  assert.equal(si.materialReference.unit_system,'SI');close(si.materialReference.temperature,37.77777777777778);
  close(Number(si.loadCases.cases[0].pressure),0.6894757293168361);close(Number(si.loadCases.cases[0].temperature),37.77777777777778);
  assert.equal(si.loadCases.cases[0].residual_stress,'');
  close(Number(si.loadCases.cases[0].primary_stress.split(',')[1]),2000*pressureFactor);
  close(si.tearing.jr_c,5000*UNIT.jIntegral/25.4**0.5);close(si.tearing.max_extension,2.54);
  close(si.lbbOptions.detectable_area,6.4516);assert.equal(si.lbbOptions.leak_rate,1);
  close(si.primaryProfile.points[0][1],10000*pressureFactor);assert.equal(si.primaryProfile.points[1][0],1);
  const back=convertAssessmentExtras(si,'SI','US');
  close(back.fad.tensile_strength,70000);close(Number(back.loadCases.cases[0].pressure),100);close(Number(back.loadCases.cases[0].temperature),100);
  close(back.tearing.jr_c,5000);close(back.materialReference.yield_strength,40000);
  assert.deepEqual(convertAssessmentExtras(blocks,'US','US'),blocks);
});

// 0.99.41 (R-56, EDR-H82): Codex's Example 9.5 paris_temperature law — C 1e-10 in/cycle·(ksi√in)^-3, ΔK_th 5 ksi√in.
test('a nested 9F.5 law converts with its own exponents and K quantities',()=>{
  const si=convertGrowthLaw({c:1e-10,n:3,threshold:5,modulus_ratio:1},'US','SI');
  close(si.c,1.914371380335531e-9);close(si.threshold,5.494217470543774);assert.equal(si.modulus_ratio,1);
  const tri={c1:1e-11,n1:4,c2:2e-10,n2:3,c3:5e-9,n3:2.2,threshold:3,transition_1:8,transition_2:25,k_ic:120,p:.5,q:.25,forman_m:.3};
  const back=convertGrowthLaw(convertGrowthLaw(tri,'US','SI'),'SI','US');
  for(const k of Object.keys(tri))assert.ok(Math.abs(back[k]/tri[k]-1)<1e-12,k);
  const t2=convertGrowthLaw(tri,'US','SI');
  for(const k of ['p','q','forman_m'])assert.equal(t2[k],tri[k]);                    // dimensionless
  assert.deepEqual(convertGrowthLaw({crude:'sour',h2s_ppm:50},'SI','US'),{crude:'sour',h2s_ppm:50});
  assert.deepEqual(convertGrowthLaw({c:null,n:3,threshold:''},'US','SI'),{c:null,n:3,threshold:''});
});

test('the physical NASGRO and Forman rates are the same in both unit systems',()=>{
  const us={c:2e-10,n:3.1,threshold:4,k_ic:90,closure_f:.2,p:.5,q:.5,forman_m:.4},si=convertGrowthLaw(us,'US','SI'),kf=UNIT.toughnessKsi,r=.1;
  const nasgro=(g,dk)=>g.c*dk**g.n*((1-g.closure_f)**g.n*(1-g.threshold/dk)**g.p)/((1-r)**g.n*(1-dk/((1-r)*g.k_ic))**g.q);
  const forman=(g,dk)=>{const kmax=dk/(1-r);return g.c*dk**g.n*((1-r)**g.forman_m*(1-g.threshold/dk)**g.p)/(1-kmax/g.k_ic)**g.q;};
  for(const dk of [6,20,50]){
    assert.ok(Math.abs(nasgro(si,dk*kf)/(nasgro(us,dk)*25.4)-1)<1e-12);
    assert.ok(Math.abs(forman(si,dk*kf)/(forman(us,dk)*25.4)-1)<1e-12);
  }
});

// 0.99.41 (R-58, EDR-H82): a malformed load-case polynomial is an error, never "use the base case".
test('a load-case polynomial is blank, five finite numbers, or an error that says why',()=>{
  assert.deepEqual(parseCasePolynomial(''),{value:null,error:null});assert.deepEqual(parseCasePolynomial('  '),{value:null,error:null});
  assert.deepEqual(parseCasePolynomial('100000, 0,0, 0 ,0').value,[100000,0,0,0,0]);
  for(const bad of ['100000,0,0,0,typo','100000,0,0,0','1,2,,4,5','1,2,3,4,Infinity','1,2,3,4,NaN','1,2,3,4,5,6','1;2;3;4;5']){
    const p=parseCasePolynomial(bad);assert.equal(p.value,null,bad);assert.ok(p.error,bad);
  }
  assert.match(parseCasePolynomial('1,2,,4,5').error,/σ2 is empty/);assert.match(parseCasePolynomial('100000,0,0,0,typo').error,/"typo"/);
});

// 0.99.75 (Codex R-89): the recorded membrane-and-bending basis and the builder's staged entries convert with the unit switch; a result
// fitted in the old units is dropped; x/t stays a ratio while a distance x converts.
test('a unit switch converts the membrane-and-bending basis and the builder entries, and drops a stale fit',()=>{
  const blocks={primaryProfile:{method:'membrane_bending',membrane_stress:20000,bending_stress:5000,source:'FEA'},
    profileBuilder:{method:'membrane_bending',x_basis:'x_over_t',text:'0 32712\n0.5 29954\n# note\n1 27000',source:'FEA',membrane_stress:20000,bending_stress:5000,result:{coefficients:[25000,-10000,0,0,0]},basisPoints:[[0,1]],error:null}};
  const si=convertAssessmentExtras(blocks,'US','SI');
  close(si.primaryProfile.membrane_stress,20000*pressureFactor);close(si.primaryProfile.bending_stress,5000*pressureFactor);assert.equal(si.primaryProfile.source,'FEA');
  close(si.profileBuilder.membrane_stress,20000*pressureFactor);close(si.profileBuilder.bending_stress,5000*pressureFactor);
  assert.equal(si.profileBuilder.result,null);assert.equal(si.profileBuilder.basisPoints,null);
  const lines=si.profileBuilder.text.split('\n');
  assert.equal(lines[2],'# note');assert.equal(lines[0].split(' ')[0],'0');close(Number(lines[0].split(' ')[1]),32712*pressureFactor);assert.equal(lines[1].split(' ')[0],'0.5');
  const back=convertAssessmentExtras(si,'SI','US');
  close(back.primaryProfile.membrane_stress,20000);close(back.profileBuilder.bending_stress,5000);close(Number(back.profileBuilder.text.split('\n')[3].split(' ')[1]),27000);
  const distance=convertAssessmentExtras({profileBuilder:{method:'points',x_basis:'distance',text:'0.5 10000',source:'',result:null}},'US','SI');
  close(Number(distance.profileBuilder.text.split(' ')[0]),12.7);close(Number(distance.profileBuilder.text.split(' ')[1]),10000*pressureFactor);   // a distance x converts, a ratio does not
  const untouched={profileBuilder:{method:'points',x_basis:'x_over_t',text:'',source:'',result:null,membrane_stress:null,bending_stress:null}};
  assert.deepEqual(convertAssessmentExtras(untouched,'US','SI').profileBuilder,{...untouched.profileBuilder,basisPoints:null,error:null});
});

// 0.99.76 (Codex R-90): the update notice's clean baseline for the builder is converted with the same call, as a plain object of the
// owner's fields. A clean baseline (nulls and blanks) converts to itself, an edited one converts field by field, and the conversion of a
// builder and of its baseline agree, so "edited" and "untouched" survive the unit change.
test('a builder baseline converts to itself when clean and tracks the builder when edited',()=>{
  const fields=['method','x_basis','text','source','membrane_stress','bending_stress'];
  const snap=o=>JSON.stringify(fields.map(k=>o[k]===undefined?null:o[k]));
  const clean={method:'points',x_basis:'x_over_t',text:'',source:'',membrane_stress:null,bending_stress:null};
  assert.equal(snap(convertAssessmentExtras({profileBuilder:clean},'US','SI').profileBuilder),snap(clean));
  const edited={method:'membrane_bending',x_basis:'x_over_t',text:'',source:'',membrane_stress:20000,bending_stress:5000,result:{coefficients:[1]}};
  const builder=convertAssessmentExtras({profileBuilder:edited},'US','SI').profileBuilder,base=convertAssessmentExtras({profileBuilder:clean},'US','SI').profileBuilder;
  assert.notEqual(snap(builder),snap(base));                                                        // edited stays edited
  assert.equal(snap(builder),snap(convertAssessmentExtras({profileBuilder:{...edited,result:null}},'US','SI').profileBuilder));   // the same entries convert alike
  const sparse={method:'points',x_basis:'distance'};                                                // the fixed keys of #profile-open: absent fields stay absent
  assert.equal(snap(convertAssessmentExtras({profileBuilder:sparse},'US','SI').profileBuilder),snap(sparse));
});
