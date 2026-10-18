import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {geometryBinding, coefficientRow, withManualCoefficients, dataSession, applyCaseData, xiContext, withManualXi} from '../web/study-data.mjs';
import {createStudy, variableCases, studyRequest} from '../web/studies.mjs';

const request=JSON.parse(await readFile(new URL('../docs/fixtures/study-preview-request.json',import.meta.url),'utf8'));
const response=JSON.parse(await readFile(new URL('../docs/fixtures/study-preview-response.json',import.meta.url),'utf8'));
const calculation=()=>structuredClone(request.cases[0].calculation);
const example={id:'sample-9-5',method:'KCSCLE1',surface:'inside'};
const fields=()=>({a0:'1, -2; 3 4 5 6 7e-1',a1:'7 6 5 4 3 2 1',source:' Synthetic software fixture ',enteredBy:' Test analyst '});

test('manual rows require exactly seven finite numeric values and provenance',()=>{
  assert.deepEqual(coefficientRow(fields().a0,'A0'),[1,-2,3,4,5,6,.7]);
  for(const bad of ['', '1 2 3 4 5 6', '1 2 3 4 5 6 7 8', '1 2 3 4 5 6 Infinity','1 2 3 4 5 6 0x10','1 2 3 4 5 6 1e999'])
    assert.throws(()=>coefficientRow(bad,'A0'),/A0 needs exactly 7/);
  for(const key of ['source','enteredBy'])for(const value of ['', ' ', 'x'.repeat(2001)])
    assert.throws(()=>withManualCoefficients(calculation(),example,{...fields(),[key]:value}),/1–2000/);
});

test('coefficients bind the selected case geometry, surface and method without changing other inputs',()=>{
  const original=calculation();original.inputs.depth=.21;
  original.fad.base={xi:1.2,bound_lr:.5,bound_x:.8,source:'Old lookup'};
  original.applicability.reviews.inspection={status:'satisfied',reviewer:'R',evidence:'UT',bound_scope:'prior'};
  const snapshot=structuredClone(original),updated=withManualCoefficients(original,example,fields());
  assert.deepEqual(original,snapshot);
  assert.deepEqual({...updated,coefficients:snapshot.coefficients},snapshot);
  assert.deepEqual(updated.coefficients,{mode:'manual',method:'KCSCLE1',surface:'inside',
    a0:[1,-2,3,4,5,6,.7],a1:null,geometry:{t_over_ri:1/60,a_over_c:.21/1.6,a_over_t:.21},
    source:'Synthetic software fixture',entered_by:'Test analyst'});
  const outside={...example,method:'KCSCLE2',surface:'outside'};
  const next=withManualCoefficients(original,outside,fields());
  assert.equal(next.coefficients.surface,'outside');assert.deepEqual(next.coefficients.a1,[7,6,5,4,3,2,1]);
  assert.throws(()=>withManualCoefficients(original,outside,{...fields(),a1:''}),/A1/);
  for(const bad of [{...example,id:'another'},{...example,surface:'unknown'},{...example,method:'new'}])
    assert.throws(()=>withManualCoefficients(original,bad,fields()),/matching method/);
});

test('dimensionless geometry binding respects US and SI values and rejects incomplete geometry',()=>{
  const us=calculation().inputs,si=structuredClone(us);
  si.unit_system='SI';for(const key of ['inside_radius','thickness','depth','half_length'])si[key]*=25.4;
  const one=geometryBinding(us),two=geometryBinding(si);
  for(const key of Object.keys(one))assert.ok(Math.abs(one[key]-two[key])<1e-15);
  for(const bad of [{depth:null},{thickness:0},{depth:1},{half_length:.1},{inside_radius:Infinity},{inside_radius:1e-320}])
    assert.throws(()=>geometryBinding({...us,...bad}),/valid Ri|geometry range/);
});

test('case edits preserve identity, unrelated cases, source links and original snapshots',()=>{
  const study={...variableCases(createStudy(calculation()),'depth',[.21]),sourceStudyId:'archived',projectId:'p'};
  const session=dataSession(study,'depth-1',8,null),snapshot=structuredClone(study);
  const changed=withManualCoefficients(session.entry.calculation,example,fields());
  const next=applyCaseData(study,session,8,changed);
  assert.deepEqual(study,snapshot);assert.deepEqual(next.cases[0],study.cases[0]);
  assert.equal(next.cases[1].id,'depth-1');assert.equal(next.cases[1].label,study.cases[1].label);
  assert.equal(next.sourceStudyId,'archived');assert.equal(next.projectId,'p');
  changed.coefficients.a0[0]=99;assert.equal(next.cases[1].calculation.coefficients.a0[0],1);
  session.entry.calculation.inputs.depth=.22;assert.equal(study.cases[1].calculation.inputs.depth,.21);
});

test('obsolete dialog sessions cannot overwrite edits or a new preview',()=>{
  const study=variableCases(createStudy(calculation()),'pressure',[280]);
  const session=dataSession(study,'pressure-1',12,response),changed=withManualCoefficients(session.entry.calculation,example,fields());
  assert.throws(()=>applyCaseData(study,session,13,changed),/study changed/);
  const edited=structuredClone(study);edited.cases[1].label='Renamed';
  assert.throws(()=>applyCaseData(edited,session,12,changed),/study changed/);
  edited.cases.pop();assert.throws(()=>applyCaseData(edited,session,12,changed),/study changed/);
  assert.throws(()=>dataSession(study,'missing',12,response),/no longer exists/);
  session.preview.cases[0].result.lr=999;assert.notEqual(response.cases[0].result.lr,999);
});

test('ξ coordinates join cases by ID and retain the full engine precision',()=>{
  const shuffled=structuredClone(response);shuffled.cases.reverse();
  const context=xiContext(shuffled,'pressure-280'),point=response.cases[1].result.fad;
  assert.equal(context.reason,null);assert.equal(context.points[0].lr,point.lr);
  assert.equal(context.points[0].x,point.points[0].x);
  const original=request.cases[1].calculation,snapshot=structuredClone(original);
  const updated=withManualXi(original,context,{base:{xi:'1.123456789',source:'Reviewed table row'},edge:{xi:'0',source:'Zero test'}});
  assert.deepEqual(original,snapshot);assert.deepEqual({...updated,fad:snapshot.fad},snapshot);
  assert.deepEqual(updated.fad.base,{xi:1.123456789,bound_lr:point.lr,bound_x:point.points[0].x,source:'Reviewed table row'});
  assert.equal(updated.fad.edge.xi,0);assert.equal(updated.fad.edge.bound_x,point.points[1].x);
  assert.equal(updated.fad.base_constraint,original.fad.base_constraint);
  assert.equal(updated.fad.interaction_mode,'manual');
  assert.notEqual(updated.fad.base.bound_x,Number(point.points[0].x.toFixed(8)));
});

test('ξ requires valid entries, source and coordinates, leaving blank tips explicitly pending',()=>{
  const context=xiContext(response,'pressure-280');
  const valid={xi:'1.1',source:'Manual reference'};
  const original=calculation();original.fad.edge={xi:2,bound_lr:1,bound_x:1,source:'Stale'};
  const partial=withManualXi(original,context,{base:valid,edge:{xi:' ',source:' '}});
  assert.equal(partial.fad.edge,null);
  for(const bad of ['', 'NaN','Infinity','-1','1 2','0x10'])
    assert.throws(()=>withManualXi(original,context,{base:{...valid,xi:bad}}),/nonnegative/);
  for(const source of ['', ' ', 'x'.repeat(2001)])
    assert.throws(()=>withManualXi(original,context,{base:{...valid,source}}),/1–2000/);
  assert.throws(()=>withManualXi(original,context,{}),/at least one/);
  assert.throws(()=>withManualXi({...original,fad:null},context,{base:valid}),/Preview this case/);
});

test('blocked, missing, duplicate, zero-driving-force and undefined-X cases cannot invent lookups',()=>{
  for(const [preview,id] of [[null,'baseline'],[response,'absent'],[response,'depth-021']])
    assert.equal(xiContext(preview,id).points.length,0);
  assert.equal(xiContext(response,'depth-021').reason,response.cases[2].error.message);
  const duplicate=structuredClone(response);duplicate.cases.push(duplicate.cases[0]);
  assert.equal(xiContext(duplicate,'baseline').points.length,0);
  const special=structuredClone(response),result=special.cases[1].result;
  result.points[0].k_sr=0;result.fad.points[0].x=0;
  result.fad.points[1].x=null;
  const context=xiContext(special,'pressure-280');
  assert.ok(context.points.every(p=>!p.eligible));assert.match(context.points[0].reason,/not needed/);
  assert.match(context.points[1].reason,/No usable X/);
  assert.throws(()=>withManualXi(calculation(),context,{base:{xi:'1',source:'S'}}),/usable Lr\/X/);
});

test('an unsupported tip is retained when another eligible tip receives ξ',()=>{
  const preview=structuredClone(response);preview.cases[1].result.fad.points[1].x=null;
  const original=calculation();original.fad.edge={xi:9,bound_lr:.5,bound_x:.6,source:'Historical entry'};
  const next=withManualXi(original,xiContext(preview,'pressure-280'),{base:{xi:'1',source:'Test'}});
  assert.deepEqual(next.fad.edge,original.fad.edge);
  const study=variableCases(createStudy(original),'pressure',[280]);
  assert.deepEqual(studyRequest(study).cases[0].calculation,original);
});

test('full pressure cases require and retain A1 without changing the selected pressure mode',()=>{
  const full={...calculation(),pressure_sif:'equation_9b_187'};
  const result=withManualCoefficients(full,example,fields());
  assert.equal(result.pressure_sif,'equation_9b_187');
  assert.deepEqual(result.coefficients.a1,[7,6,5,4,3,2,1]);
  assert.throws(()=>withManualCoefficients(full,example,{...fields(),a1:''}),/A1/);
  const legacy=withManualCoefficients(calculation(),example,{...fields(),a1:''});
  assert.equal(legacy.coefficients.a1,null);
});
