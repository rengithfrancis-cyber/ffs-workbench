// Cross-language contract check: real browser helpers -> in-process FastAPI.
// No socket, browser, workspace database or engineering source table is used.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {randomUUID} from 'node:crypto';
import {withManualCoefficients, xiContext, withManualXi} from '../web/study-data.mjs';
import {createStudy, variableCases, replaceCase, studyRequest} from '../web/studies.mjs';
import {convertAssessmentUnits} from '../web/property-options.mjs';

const root=fileURLToPath(new URL('../',import.meta.url));
const temp=mkdtempSync(join(tmpdir(),'ffs-study-data-'));
const bridge=`import json,sys,os
from fastapi.testclient import TestClient
from backend.app import create_app
command=json.load(sys.stdin)
with TestClient(create_app(os.environ['FFS_DB_PATH'])) as client:
    response=client.request(command['method'],command['path'],json=command.get('data'))
    body=response.json() if 'application/json' in response.headers.get('content-type','') else response.text
    print(json.dumps({'status':response.status_code,'body':body,'headers':dict(response.headers)}))
`;
function api(method,path,data,expected=200) {
  const child=spawnSync(process.env.FFS_PYTHON||'python3',['-c',bridge],{cwd:root,
    env:{...process.env,FFS_DB_PATH:join(temp,'workspace.sqlite'),PYTHONDONTWRITEBYTECODE:'1'},
    input:JSON.stringify({method,path,data}),encoding:'utf8',maxBuffer:8*1024*1024});
  assert.equal(child.status,0,child.stderr||String(child.error));
  const response=JSON.parse(child.stdout);
  assert.equal(response.status,expected,JSON.stringify(response.body));
  return response;
}
const preview=study=>api('POST','/api/studies/preview',studyRequest(study)).body;
const entry=(result,id)=>result.cases.find(c=>c.id===id);
const fields={a0:'.4 1 0 0 0 0 0',source:'Synthetic software fixture — not engineering coefficients',enteredBy:'Automated contract check'};
const lookups={base:{xi:'1.15',source:'Synthetic software fixture — not a table lookup'},edge:{xi:'1.10',source:'Synthetic software fixture — not a table lookup'}};
try {
  const catalog=api('GET','/api/catalog').body;
  const example=catalog.examples.find(e=>e.id==='sample-9-5');
  const calculation={example_id:example.id,inputs:example.inputs,coefficients:{mode:'example'},
    fad:{base_constraint:'plane_strain',edge_constraint:'plane_stress',interaction_mode:'published_example',lr_max:1},
    applicability:{declarations:{},reviews:{inspection:{status:'satisfied',reviewer:'Test',evidence:'Synthetic',bound_scope:'a'.repeat(64)}}}};
  let study=variableCases(createStudy(calculation),'depth',[.21]);
  const blocked=preview(study);assert.equal(entry(blocked,'depth-1').status,'blocked');
  study=replaceCase(study,'depth-1',withManualCoefficients(study.cases[1].calculation,example,fields));
  const incomplete=preview(study);assert.equal(entry(incomplete,'depth-1').status,'incomplete');
  study=replaceCase(study,'depth-1',withManualXi(study.cases[1].calculation,xiContext(incomplete,'depth-1'),lookups));
  // 0.99.41 (EDR-H82, R-51): manual rows now take the whole crack front; the endpoint-bound manual ξ completes both endpoint chains but
  // cannot serve the interior points (the residual K needs ξ there), so the case stays incomplete with its endpoints bound.
  const complete=preview(study);assert.equal(entry(complete,'depth-1').status,'incomplete');
  assert.ok(entry(complete,'depth-1').result.fad.points.every(p=>p.missing===null));assert.equal(entry(complete,'depth-1').result.crack_front.complete,false);
  const exact=api('POST','/api/calculate',study.cases[1].calculation).body;
  assert.deepEqual(entry(complete,'depth-1').result,exact);
  assert.equal(exact.disposition,'not_evaluated');assert.equal(exact.coefficient_provenance.verification,'user_supplied_not_independently_verified');
  assert.deepEqual(study.cases[1].calculation.applicability,calculation.applicability);
  const saved=api('POST','/api/studies',{study:complete.request,expected_study_hash:complete.study_hash,idempotency_key:randomUUID()},201).body;
  assert.deepEqual(saved.preview,complete);
  const report=api('GET',`/api/studies/${saved.id}/report`);
  assert.ok(report.body.includes(fields.source));assert.equal(report.headers['x-content-type-options'],'nosniff');
  assert.deepEqual(api('GET',`/api/studies/${saved.id}`).body,saved);

  // Native SI input ratios and ξ coordinates survive the same helper/API path.
  const converted=convertAssessmentUnits(calculation.inputs,{mode:'supplied'},{residual:{mode:'uniform'},secondary:{mode:'none'}},'SI');
  const si={...structuredClone(calculation),inputs:converted.inputs};
  let siStudy=variableCases(createStudy(si),'depth',[.21*25.4]);
  siStudy=replaceCase(siStudy,'depth-1',withManualCoefficients(siStudy.cases[1].calculation,example,fields));
  const siPreview=preview(siStudy);
  siStudy=replaceCase(siStudy,'depth-1',withManualXi(siStudy.cases[1].calculation,xiContext(siPreview,'depth-1'),lookups));
  const siResult=entry(preview(siStudy),'depth-1');assert.equal(siResult.status,'incomplete');   // the same interior front as US (EDR-H82)
  for(let i=0;i<2;i++)assert.ok(Math.abs(siResult.result.fad.points[i].kr-exact.fad.points[i].kr)<1e-12);

  // Outside rows are explicitly surface-bound, but cannot unlock new geometry.
  const outside=catalog.examples.find(e=>e.id==='demethanizer-cd1-2');
  const outsideCalculation={...structuredClone(calculation),example_id:outside.id,inputs:outside.inputs,
    fad:{base_constraint:'plane_stress',edge_constraint:'plane_stress',interaction_mode:'published_example',lr_max:1}};
  const outsideFields={...fields,a0:outside.a0.join(' '),a1:outside.a1.join(' '),source:'Copied source-example rows for software binding check only'};
  let outsideStudy=variableCases(createStudy(outsideCalculation),'depth',[outside.inputs.depth+.01]);
  outsideStudy=replaceCase(outsideStudy,'depth-1',withManualCoefficients(outsideStudy.cases[1].calculation,outside,outsideFields));
  const outsidePreview=preview(outsideStudy);
  assert.equal(entry(outsidePreview,'depth-1').status,'blocked');
  assert.equal(entry(outsidePreview,'baseline').result.primary_loading.crack_face_pressure,0);
  const originalManual=withManualCoefficients(outsideCalculation,outside,outsideFields);
  const manualOutside=api('POST','/api/calculate',originalManual).body;
  assert.equal(manualOutside.coefficient_provenance.table,'9B.13');
  assert.equal(manualOutside.primary_loading.crack_face_pressure,0);
  const full={...structuredClone(calculation),pressure_sif:'equation_9b_187',
    fad:{...calculation.fad,interaction_mode:'table_9_3'}};
  const fullManual=withManualCoefficients(full,example,{...fields,a1:'.05 .7 0 0 0 0 0'});
  const fullResult=api('POST','/api/calculate',fullManual).body;
  assert.equal(fullResult.pressure_solution.equation,'9B.187');
  assert.deepEqual(fullResult.coefficient_provenance.a1,fullManual.coefficients.a1);
  assert.equal(fullResult.pressure_solution.reference_stress.pb,full.inputs.pressure/2000);
  const fullStudy=variableCases(createStudy(fullManual),'pressure',[300]);
  const fullPreview=preview(fullStudy);
  const fullSaved=api('POST','/api/studies',{study:fullPreview.request,expected_study_hash:fullPreview.study_hash,idempotency_key:randomUUID()},201).body;
  assert.deepEqual(fullSaved.preview,fullPreview);
  assert.ok(api('GET',`/api/studies/${fullSaved.id}/report`).body.includes('Recorded full pressure solution'));
  console.log(JSON.stringify({status:'passed',checks:['inside blocked → manual coefficients → incomplete → manual ξ → endpoints bound, interior front incomplete (EDR-H82)',
    'standalone calculation identical','archive / reopen / report retain manual evidence','US / SI Kr parity',
    'applicability bindings preserved; disposition not evaluated','KCSCLE2 A1 / outside table binding / zero crack-face pressure',
    'outside changed geometry remains blocked','full pressure manual A1 and paired Pb survive helper/API',
    'full pressure study archive/report retain mode and calculation evidence'],engine_version:complete.engine_version},null,2));
} finally {rmSync(temp,{recursive:true,force:true});}
