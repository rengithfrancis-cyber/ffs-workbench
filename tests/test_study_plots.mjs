import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {plotInput, studyPlotModel, plotScale, studyPlotSvg, studyPlotDetail} from '../web/study-plots.mjs';
import {pressureFactor} from '../web/property-options.mjs';

const fixture=JSON.parse(await readFile(new URL('../docs/fixtures/study-preview-response.json',import.meta.url),'utf8'));
const preview=()=>structuredClone(fixture);

test('plot rows join by case ID in request order, retaining exact results and missing values',()=>{
  const data=preview();data.cases.reverse();const before=structuredClone(data);
  const model=studyPlotModel(data);
  assert.deepEqual(model.rows.map(r=>r.id),fixture.request.cases.map(c=>c.id));
  assert.equal(model.rows[0].lr,fixture.cases[0].result.lr);
  assert.equal(model.rows[0].baseKr,fixture.cases[0].result.fad.points[0].kr);
  assert.equal(model.rows[0].edgeKr,fixture.cases[0].result.fad.points[1].kr);
  assert.equal(model.rows[1].baseKr,null);assert.equal(model.rows[2].lr,null);
  assert.equal(model.rows[2].lrMax,null);assert.equal(model.rows[2].krLimit,null);
  assert.deepEqual(model.counts,{lr:2,baseKr:1,edgeKr:1});
  assert.match(model.rows[2].notes.join(' '),/Geometry differs/);
  assert.deepEqual(data,before,'building or selecting a plot cannot mutate its preview');
});

test('all plot axes use the captured case inputs and preserve exact zero results',()=>{
  const data=preview();data.cases[0].result.lr=0;data.cases[0].result.fad.points[0].kr=0;
  for(const axis of ['pressure','temperature','depth']) {
    const model=studyPlotModel(data,{axis});
    for(let i=0;i<model.rows.length;i++)assert.equal(model.rows[i].x,data.request.cases[i].calculation.inputs[axis]);
  }
  const model=studyPlotModel(data);
  assert.deepEqual(model.rows.map(r=>r.x),[1,2,3]);assert.equal(model.rows[0].lr,0);assert.equal(model.rows[0].baseKr,0);
  assert.match(studyPlotSvg(model,'kr'),/data-plot-value="0"/);
});

test('mixed US/SI plot coordinates convert independently without changing input records',()=>{
  const data=preview(),si=data.request.cases[1].calculation.inputs;
  si.unit_system='SI';si.pressure=280*pressureFactor;si.depth=.2*25.4;si.temperature=(50-32)*5/9;
  const before=structuredClone(data);
  for(const [axis,value] of [['pressure',280],['depth',.2],['temperature',50]]) {
    const model=studyPlotModel(data,{axis,unitSystem:'US'}),row=model.rows[1];
    assert.ok(Math.abs(row.x-value)<1e-12);assert.equal(row.originalX,si[axis]);assert.equal(row.originalUnitSystem,'SI');
  }
  const siPlot=studyPlotModel(data,{axis:'depth',unitSystem:'SI'});
  assert.equal(siPlot.rows[0].x,.2*25.4);assert.equal(siPlot.unit,'mm');
  assert.equal(studyPlotModel(data,{axis:'pressure',unitSystem:'SI'}).unit,'MPa');
  assert.equal(studyPlotModel(data,{axis:'temperature',unitSystem:'SI'}).unit,'°C');
  assert.deepEqual(data,before);
});

test('display conversions reject invalid or unrepresentable inputs without manufacturing zeros',()=>{
  for(const value of [null,undefined,'1',Infinity,NaN])assert.equal(plotInput(value,'depth','US','SI'),null);
  assert.equal(plotInput(1,'depth','unknown','SI'),null);
  assert.equal(plotInput(Number.MAX_VALUE,'depth','US','SI'),null);
  assert.equal(plotInput(0,'pressure','US','SI'),0);
  const data=preview();data.request.cases[0].calculation.inputs.depth=Number.MAX_VALUE;
  const model=studyPlotModel(data,{axis:'depth',unitSystem:'SI'});
  assert.equal(model.rows[0].x,null);assert.equal(model.counts.baseKr,0);
  assert.match(model.rows[0].notes.join(' '),/not plotted/);
});

test('known exceedances and partial tips retain recorded limits instead of recomputing them',()=>{
  const data=preview(),result=data.cases[1].result;
  result.lr=1.2;result.fad.lr=1.2;result.fad.lr_max=.9;result.fad.kr_limit=null;result.fad.status='outside_envelope';
  result.fad.points[0].kr=1.3;result.fad.points[1].kr=null;
  const model=studyPlotModel(data,{caseId:data.cases[1].id}),row=model.rows[1];
  assert.equal(row.status,'incomplete');assert.equal(row.envelope,'outside_envelope');
  assert.equal(row.lrMax,.9);assert.equal(row.krLimit,null);assert.equal(row.baseKr,1.3);assert.equal(row.edgeKr,null);
  const html=studyPlotDetail(model);assert.match(html,/outside envelope/);assert.match(html,/Not available/);
  assert.doesNotMatch(studyPlotSvg(model,'kr'),new RegExp(`data-plot-case="${row.id}" data-plot-series="krLimit"`));
  result.fad.kr_limit=.12345678901234567;
  assert.equal(studyPlotModel(data).rows[1].krLimit,.12345678901234567,'use the recorded limit even if a current formula would differ');
});

test('omitted FAD and all-blocked cases produce no invented points or thresholds',()=>{
  const noFad=preview();noFad.cases[0].result.fad=null;noFad.cases[0].status='incomplete';
  const row=studyPlotModel(noFad).rows[0];assert.equal(row.lr,noFad.cases[0].result.lr);
  assert.equal(row.baseKr,null);assert.equal(row.lrMax,null);assert.match(row.notes.join(' '),/not requested/);
  const blocked=preview();for(const c of blocked.cases){c.status='blocked';c.result=null;c.error={message:'Unavailable'};}
  const model=studyPlotModel(blocked);assert.deepEqual(model.counts,{lr:0,baseKr:0,edgeKr:0});
  assert.doesNotMatch(studyPlotSvg(model,'lr'),/data-plot-case=/);
  assert.doesNotMatch(studyPlotSvg(model,'kr'),/data-plot-case=/);
});

test('inconsistent identities, statuses and duplicate crack-tip results fail closed',()=>{
  for(const mutate of [d=>d.cases.pop(),d=>d.cases.push(d.cases[0]),d=>d.cases[0].id='wrong',d=>d.request.cases[1].id=d.request.cases[0].id,
    d=>d.cases[0].label='wrong',d=>d.cases[0].status='blocked',d=>d.cases[0].result.fad.points.push(d.cases[0].result.fad.points[0])]) {
    const data=preview();mutate(data);assert.throws(()=>studyPlotModel(data),/Study plot unavailable/);
  }
  assert.throws(()=>studyPlotModel(preview(),{axis:'unknown'}),/supported plot axis/);
  assert.throws(()=>studyPlotModel(preview(),{unitSystem:'other'}),/supported plot axis/);
});

test('selection preserves coincident coordinates and puts the selected case last for inspection',()=>{
  const data=preview(),model=studyPlotModel(data,{axis:'temperature',caseId:'pressure-280'});
  assert.equal(model.selectedId,'pressure-280');assert.deepEqual(model.rows.map(r=>r.x),[50,50,50]);
  const svg=studyPlotSvg(model,'lr');
  assert.ok(svg.lastIndexOf('data-plot-case="pressure-280"')>svg.lastIndexOf('data-plot-case="baseline"'));
  const positions=[...svg.matchAll(/data-plot-x="([^"]+)"/g)].map(m=>m[1]);assert.ok(positions.every(x=>x==='50'));
  assert.equal(studyPlotModel(data,{caseId:'missing'}).selectedId,'baseline');
});

test('scale and SVG coordinates remain finite for zero spans, negative values and extreme finite values',()=>{
  for(const values of [[],[0,0],[5,5],[-4,-4],[-200,10],[-Number.MAX_VALUE,Number.MAX_VALUE],[Number.MAX_VALUE,Number.MAX_VALUE]]) {
    const scale=plotScale(values);assert.ok(scale.ticks.every(t=>Number.isFinite(t.value)&&Number.isFinite(t.fraction)));
    for(const value of values)assert.ok(scale.fraction(value)>=0&&scale.fraction(value)<=1);
  }
  const data=preview();data.cases[0].result.lr=Number.MAX_VALUE;data.cases[0].result.fad.points[0].kr=Number.MAX_VALUE;
  data.request.cases[0].calculation.inputs.temperature=-Number.MAX_VALUE;
  data.request.cases[1].calculation.inputs.temperature=Number.MAX_VALUE;
  const model=studyPlotModel(data,{axis:'temperature'});
  for(const kind of ['lr','kr'])assert.doesNotMatch(studyPlotSvg(model,kind),/NaN|Infinity/);
});

test('plot ticks use round steps while exact marker values are retained',()=>{
  assert.deepEqual(plotScale([0,1],true).ticks.map(t=>t.value),[0,.25,.5,.75,1]);
  assert.deepEqual(plotScale([0,1.295861167],true).ticks.map(t=>t.value),[0,.5,1]);
  const model=studyPlotModel(preview()),svg=studyPlotSvg(model,'lr');
  assert.ok(svg.includes(`data-plot-value="${model.rows[0].lr}"`));
  assert.match(svg,/text x="102"/);
});

test('rendered labels and notes are escaped and markers support keyboard inspection',()=>{
  const data=preview(),literal='<img src=x onerror="alert(1)"> &';
  data.request.cases[0].label=literal;data.cases[0].label=literal;
  data.cases[0].result.fad.points[0].missing='<script>bad</script>';
  const model=studyPlotModel(data),svg=studyPlotSvg(model,'kr'),detail=studyPlotDetail(model);
  for(const html of [svg,detail]){assert.doesNotMatch(html,/<img|<script>/);assert.match(html,/&lt;img/);}
  assert.match(svg,/role="button" tabindex="0"/);assert.match(svg,/aria-pressed="true"/);
  assert.match(detail,/&lt;script&gt;/);
});

test('legacy archives plot their own recorded values with no current catalogue or engine dependency',async()=>{
  for(const version of ['040','050','060','070']) {
    const record=JSON.parse(await readFile(new URL(`../docs/fixtures/engine-${version}-saved-study-response.json`,import.meta.url),'utf8'));
    const before=structuredClone(record),model=studyPlotModel(record.preview);
    for(const row of model.rows){
      const result=record.preview.cases.find(c=>c.id===row.id).result;
      assert.equal(row.lr,result?.lr??null);
      assert.equal(row.krLimit,result?.fad?.kr_limit??null);
    }
    studyPlotSvg(model,'lr');studyPlotSvg(model,'kr');studyPlotDetail(model);
    assert.deepEqual(record,before);
  }
});
