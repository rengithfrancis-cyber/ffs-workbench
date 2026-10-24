"""Full 9B.187 checks against integrated weight functions, not the engine's Gi sum."""
import copy
from decimal import Decimal, localcontext
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from backend.app import create_app
from backend.comparison import compare_runs
from backend.ffs.coefficients import geometry_ratios
from backend.ffs.models import CalculationRequest
from backend.ffs.pressure import equation_9b_187
from backend.storage import Store
from test_manual_fad import payload, run, to_si, bind_xi


def full_pressure():
    data=payload()
    data.update(coefficients={'mode':'table_9b'},pressure_sif='equation_9b_187')
    data['fad']['interaction_mode']='table_9_3'
    return data


def integrated_pressure(values, a0, a1, base):
    """50-digit exact polynomial integral of 9B.262/263 after x/a substitution.

    Expand the fourth-order pressure traction in u; multiply by the M/N
    weight polynomial and integrate each monomial. No G2/G3/G4 or engine
    pressure sum is used. Pi is independently specified here.
    """
    with localcontext() as ctx:
        ctx.prec=50
        D=lambda x:Decimal(str(x))
        pi=D('3.1415926535897932384626433832795028841971693993751')
        a,r,t,p=(D(values[k]) for k in ('depth','inside_radius','thickness','pressure'))
        q=1+D('1.464')*(a/D(values['half_length']))**D('1.65')
        g0=sum(map(D,a0)) if base else D(a0[0])
        g1=sum(map(D,a1)) if base else D(a1[0])
        if base:
            w=[D(1),2*pi/(2*q).sqrt()*(3*g1-g0)-D(24)/5,D(3),6*pi/(2*q).sqrt()*(g0-2*g1)+D(8)/5]
            scale=4*(a/(2*pi)).sqrt()
        else:
            w=[D(1),3*pi/q.sqrt()*(2*g0-5*g1)-8,15*pi/q.sqrt()*(3*g1-g0)+15,3*pi/q.sqrt()*(3*g0-10*g1)-8]
            scale=4*(a/pi).sqrt()
        traction=[D(0)]*9
        for j,coefficient in enumerate([2,-2,3,-4,5]):
            value=D(coefficient)*(a/r)**j
            if base:  # x/a = 1-u^2
                for k in range(j+1):traction[2*k]+=value*D(math.comb(j,k)*(-1)**k)
            else:traction[2*j]+=value  # x/a = u^2
        integral=sum(v*h/D(i+k+1) for i,v in enumerate(traction) for k,h in enumerate(w))
        return float(p*(r+t)**2/((r+t)**2-r**2)*scale*integral)


class FullPressureTests(unittest.TestCase):
    def test_pressure_agrees_with_independent_weight_integrals_at_both_tips(self):
        for r,t,a,c in [(60,1,.2,1.6),(10,2,1,2),(10,9.9,7.92,7.92),(10,1,.8,25.6)]:
            data=full_pressure();data['inputs'].update(inside_radius=r,thickness=t,depth=a,half_length=c)
            result=run(data);provider=result['coefficient_provenance']
            for point in result['points']:
                expected=integrated_pressure(data['inputs'],provider['a0'],provider['a1'],point['position']=='base')*.001
                self.assertAlmostEqual(point['kp']/expected,1,places=12)
            self.assertEqual(result['primary_loading']['crack_face_pressure'],275)
            self.assertEqual(result['pressure_solution']['equation'],'9B.187')
            self.assertEqual(result['pressure_solution']['source']['publication_status'],'unverified')
            self.assertEqual(result['disposition'],'not_evaluated')
            self.assertFalse(result['applicability']['assessment_complete'])

    def test_matched_reference_branch_includes_bending_at_original_geometry(self):
        result=run(full_pressure());ref=result['pressure_solution']['reference_stress']
        self.assertEqual(ref['pm'],16.5);self.assertEqual(ref['pb'],.1375)
        # Independently evaluated 9C.8/18/19/32/48/49/85/86 at the sample geometry.
        self.assertAlmostEqual(ref['lambda_a'],.8396982315093918,places=14)
        self.assertAlmostEqual(ref['ms'],1.0258900905483046,places=14)
        self.assertAlmostEqual(ref['g'],.9953390987710514,places=14)
        self.assertAlmostEqual(ref['sigma_ref'],16.98661432325712,places=12)
        explicit=full_pressure();explicit['pressure_reference']='include_bending'
        self.assertEqual(run(explicit)['lr'],result['lr'])
        self.assertGreater(result['lr'],run(payload())['lr'])

    def test_manual_rows_match_automatic_and_a1_is_mandatory(self):
        data=full_pressure();result=run(data);c=result['coefficient_provenance']
        data['coefficients']={'mode':'manual','method':'KCSCLE1','surface':'inside','a0':c['a0'],'a1':c['a1'],
                              'geometry':c['geometry'],'source':'Synthetic equivalence check','entered_by':'Test'}
        manual=run(data);self.assertEqual(manual['points'],result['points'])
        self.assertEqual(manual['pressure_solution'],result['pressure_solution'])
        data['coefficients']['a1']=None
        with self.assertRaisesRegex(ValueError,'requires all seven A1'):run(data)
        data['coefficients']={'mode':'example'}
        with self.assertRaisesRegex(ValueError,'requires all seven A1'):run(data)

    def test_unsupported_template_reference_choice_and_heavy_wall_domain_fail_closed(self):
        data=full_pressure();data['pressure_reference']='neglect_small_bending'
        with self.assertRaisesRegex(ValueError,'requires pressure bending'):run(data)
        for key in ['demethanizer-cd1-1','demethanizer-cd1-2']:
            data=payload(key);data.update(pressure_sif='equation_9b_187',coefficients={'mode':'table_9b'})
            with self.assertRaisesRegex(ValueError,'inside-surface KCSCLE1'):run(data)
        # Heavy wall (0.17.0): Table 9C.2 starts at a/t = 0.2 and is never extrapolated.
        data=full_pressure();data['inputs'].update(inside_radius=1,thickness=1)
        self.assertEqual(run(data)['pressure_solution']['reference_branch'],'heavy_wall_9c14')
        for ratio in (1.000001,3):
            data=full_pressure();data['inputs'].update(inside_radius=1,thickness=ratio)
            with self.assertRaisesRegex(ValueError,'outside Table 9C.2'):run(data)
        data=full_pressure();data['inputs'].update(inside_radius=1,thickness=3.01,depth=1)
        with self.assertRaisesRegex(ValueError,r't/Ri = 3.01 is outside Table 9C.2'):run(data)
        data=full_pressure();data['inputs']['inside_radius']=1.000001
        result=run(data);self.assertTrue(math.isfinite(result['lr']))
        self.assertEqual(result['pressure_solution']['reference_branch'],'shell_9c85')

    def test_zero_pressure_has_zero_reference_and_primary_without_double_face_pressure(self):
        data=full_pressure();data['inputs']['pressure']=0
        result=run(data);self.assertEqual(result['lr'],0)
        self.assertTrue(all(p['kp']==0 for p in result['points']))
        self.assertTrue(all(p['xi']==1 for p in result['fad']['points']))
        for point in result['pressure_solution']['points']:
            self.assertGreater(point['bracket'],0)
        # In the a/Ri -> 0 limit, bracket tends to 2G0, not 3G0.
        value,proof=equation_9b_187(100,1e8,1,.2,1,[1,.5,.3,.2,.1])
        self.assertAlmostEqual(proof['bracket'],2,places=8)
        self.assertGreater(value,0)

    def test_unit_and_dimension_scaling_pressure_linearity_and_inactive_polynomial(self):
        data=full_pressure();first=run(data);si=run(to_si(data))
        self.assertAlmostEqual(si['lr'],first['lr'],places=12)
        for x,y in zip(si['fad']['points'],first['fad']['points']):self.assertAlmostEqual(x['kr'],y['kr'],places=12)
        scaled=copy.deepcopy(data)
        for k in ('inside_radius','thickness','depth','half_length'):scaled['inputs'][k]*=4
        second=run(scaled);self.assertEqual(first['lr'],second['lr'])
        for a,b in zip(first['points'],second['points']):self.assertAlmostEqual(b['kp'],2*a['kp'],places=12)
        doubled=copy.deepcopy(data);doubled['inputs']['pressure']*=2
        second=run(doubled);self.assertAlmostEqual(second['lr'],2*first['lr'],places=12)
        for a,b in zip(first['points'],second['points']):self.assertAlmostEqual(b['kp'],2*a['kp'],places=12)
        data['inputs']['primary_stress']=[-5000,9,80000,-7,5]
        self.assertEqual(run(data)['points'],first['points'])
        self.assertEqual(run(data)['lr'],first['lr'])

    def test_mode_changes_invalidate_published_xi_and_manual_coordinate_binding(self):
        data=full_pressure();data['fad']['interaction_mode']='published_example'
        self.assertFalse(run(data)['fad']['complete'])
        manual=bind_xi(full_pressure());bound=run(manual)
        self.assertTrue(all(p['kr'] is not None for p in bound['fad']['points']))     # the bound ξ completes both endpoints
        # 0.99.36 (EDR-H75): an endpoint-bound manual ξ cannot serve the interior front, so the assessment is not complete
        self.assertFalse(bound['crack_front']['complete']);self.assertFalse(bound['fad']['complete'])
        manual['pressure_sif']='example_g0'
        changed=run(manual);self.assertFalse(changed['fad']['complete'])
        self.assertIn('different Lr/X',changed['fad']['points'][0]['missing'])
        # Explicit legacy default remains the same numerical path.
        original=payload();legacy=copy.deepcopy(original);legacy['pressure_sif']='example_g0'
        for key in ('points','lr','fad','trace'):self.assertEqual(run(original)[key],run(legacy)[key])

    def test_full_mode_supports_nonuniform_residual_with_a1_and_no_added_face_load(self):
        data=full_pressure();data['inputs']['pressure']=0
        data['stress_profiles']={'residual':{'mode':'polynomial','coefficients':[1000,200,30,4,5],'source':'Synthetic check'}}
        result=run(data)
        for point in result['points']:
            v=data['inputs'];q=1+1.464*(v['depth']/v['half_length'])**1.65
            expected=sum(point['gi'][i]*x*(v['depth']/v['thickness'])**i for i,x in enumerate([1000,200,30,4,5]))*math.sqrt(math.pi*v['depth']/q)*.001
            self.assertAlmostEqual(point['k_residual'],expected,places=12)
            self.assertEqual(point['kp'],0)
        data['pressure_sif']='example_g0'
        with self.assertRaisesRegex(ValueError,'Nonuniform'):run(data)

    def test_bad_mode_and_negative_driving_force_are_refused(self):
        data=full_pressure();data['pressure_sif']='typo'
        with self.assertRaises(ValueError):CalculationRequest.model_validate(data)
        with self.assertRaisesRegex(ValueError,'negative crack driving'):
            equation_9b_187(1,10,1,1,1,[1,100,0,0,0])


class FullPressureArchiveTests(unittest.TestCase):
    def test_study_and_run_archive_pressure_evidence_without_recalculation(self):
        with tempfile.TemporaryDirectory() as directory,TestClient(create_app(Path(directory)/'test.sqlite')) as client:
            data=full_pressure();other=copy.deepcopy(data);other['inputs']['depth']=.21
            study={'name':'Full pressure','cases':[{'id':'p','label':'Original','calculation':data},{'id':'d','label':'Depth','calculation':other}]}
            preview=client.post('/api/studies/preview',json=study).json()
            response=client.post('/api/studies',json={'study':study,'expected_study_hash':preview['study_hash'],'idempotency_key':str(uuid4())})
            self.assertEqual(response.status_code,201,response.text);record=response.json()
            run_record=client.post('/api/assessments',json={**data,'name':'Pressure'}).json()
            with patch('backend.app.calculate',side_effect=AssertionError('No recalculation')),patch('backend.studies.calculate',side_effect=AssertionError('No recalculation')):
                for url in ['/api/studies/'+record['id']+'/report','/api/assessments/'+run_record['id']+'/report']:
                    html=client.get(url).text
                    for value in ('Recorded full pressure solution','9B.187','Bracket sum','Paired reference-stress calculation','Reference stress, σref (9C.85)','Shell parameter, λa (9C.19)',record['preview']['cases'][0]['result']['pressure_solution']['source']['sha256']):self.assertIn(value,html)
                    self.assertNotIn('other entries in that branch are placeholders',html)
                self.assertEqual(client.get('/api/studies/'+record['id']).json(),record)
            legacy=client.post('/api/assessments',json={**payload(),'name':'Legacy'}).json()
            comparison=compare_runs([legacy,run_record])
            self.assertEqual([r['pressure_sif'] for r in comparison['runs']],['example_g0','equation_9b_187'])
            project=client.post('/api/projects',json={'name':'Pressure project'}).json()
            draft=client.post('/api/drafts',json={'project_id':project['id'],'title':'Full pressure','calculation':data}).json()
            self.assertEqual(draft['calculation']['pressure_sif'],'equation_9b_187')
            response=client.post('/api/drafts/'+draft['id']+'/runs',json={'expected_revision':draft['revision']})
            self.assertEqual(response.status_code,201,response.text)
            self.assertEqual(response.json()['result']['pressure_solution'],run_record['result']['pressure_solution'])

    def test_invalid_full_mode_cannot_calculate_save_or_run_draft(self):
        with tempfile.TemporaryDirectory() as directory,TestClient(create_app(Path(directory)/'test.sqlite')) as client:
            data=full_pressure();data['coefficients']={'mode':'example'}
            for url,body in [('/api/calculate',data),('/api/assessments',{**data,'name':'Bad'})]:
                self.assertEqual(client.post(url,json=body).status_code,422)
            screen=client.post('/api/applicability',json=data).json();self.assertFalse(screen['calculation_allowed'])
            project=client.post('/api/projects',json={'name':'Test'}).json()
            draft=client.post('/api/drafts',json={'project_id':project['id'],'title':'Pending A1','calculation':data}).json()
            self.assertEqual(client.post('/api/drafts/'+draft['id']+'/runs',json={'expected_revision':draft['revision']}).status_code,422)
            study={'name':'Mixed','cases':[{'id':'bad','label':'Bad','calculation':data},{'id':'ok','label':'Good','calculation':full_pressure()}]}
            preview=client.post('/api/studies/preview',json=study).json()
            self.assertEqual(preview['cases'][0]['status'],'blocked');self.assertIsNone(preview['cases'][0]['result'])
            self.assertEqual(preview['cases'][1]['status'],'calculated')

    def test_engine_080_archive_is_not_upgraded_or_reinterpreted(self):
        original=json.loads(Path('docs/fixtures/engine-080-saved-study-response.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            db=Path(directory)/'test.sqlite';store=Store(db)
            record,_=store.save_study(original['preview'],record_version='1.0.0',project_id=None,source_study_id=None,idempotency_key=str(uuid4()),command_hash='legacy')
            with TestClient(create_app(db)) as client,patch('backend.ffs.engine.calculate',side_effect=AssertionError('No upgrade')):
                self.assertEqual(client.get('/api/studies/'+record['id']).json()['preview'],original['preview'])
                report=client.get('/api/studies/'+record['id']+'/report').text
                self.assertNotIn('Recorded full pressure solution',report)
                self.assertIn('0.8.0',report)
