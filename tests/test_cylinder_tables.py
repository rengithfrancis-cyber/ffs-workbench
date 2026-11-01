"""Source-node integrity, independent interpolation and automatic-provider workflows."""
import copy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError
from backend.app import create_app
from backend.ffs.coefficients import geometry_ratios
from backend.ffs.cylinder_tables import DATASETS, AXIS_KEYS, _dataset, lookup_coefficients
from backend.ffs.examples import EXAMPLES
from backend.ffs.models import CalculationRequest
from backend.storage import Store
from test_manual_fad import payload, run, to_si

ROOT=Path(__file__).resolve().parents[1]


def automatic(eid='sample-9-5'):
    request=payload(eid)
    request['coefficients']={'mode':'table_9b'}
    request['fad']['interaction_mode']='table_9_3'
    return request


def lookup(surface, point):
    return lookup_coefficients(surface,dict(zip(AXIS_KEYS,point)))


class CylinderDatasetTests(unittest.TestCase):
    def test_both_complete_grids_and_source_identity(self):
        for surface,(filename,digest) in DATASETS.items():
            raw=(ROOT/'backend/ffs/data'/filename).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
            data,nodes=_dataset(surface)
            self.assertEqual([len(a) for a in data['axes']],[12,7,5])
            self.assertEqual(len(nodes),420)
            self.assertEqual(sum(len(n[k]) for n in nodes.values() for k in ['a0','a1']),5880)
            self.assertEqual(data['source']['publication_status'],'unverified')
            for node in nodes.values():
                for row in [node['a0'],node['a1']]:
                    self.assertTrue(all(math.isfinite(v) for v in row))
                    self.assertGreater(row[0],0);self.assertGreater(sum(row),0)

    def test_every_node_returns_original_values_and_one_corner(self):
        for surface in DATASETS:
            _,nodes=_dataset(surface)
            for point,node in nodes.items():
                with self.subTest(surface=surface,point=point):
                    a0,a1,evidence=lookup(surface,point)
                    self.assertEqual(a0,node['a0']);self.assertEqual(a1,node['a1'])
                    self.assertEqual(evidence['corners'],[{**node,'weight':1.0}])
                    self.assertEqual(evidence['snapped_axes'],[])

    def test_independent_weighted_corner_arithmetic(self):
        # Printed first coefficients on PDFs 600–602; X/Y/Z fractions 1/4,1/2,3/4.
        point=[.01+.25*(1/60-.01),.125+.5*(.25-.125),.15]
        a0,a1,e=lookup('inside',point)
        values=[.4065238,.4140502,.6152816,.6241551,.4065238,.4141982,.6152816,.6254105]
        weights=[3/32,9/32,3/32,9/32,1/32,3/32,1/32,3/32]
        self.assertAlmostEqual(a0[0],sum(v*w for v,w in zip(values,weights)),places=14)
        self.assertEqual(len(e['corners']),8)
        self.assertAlmostEqual(sum(c['weight'] for c in e['corners']),1,places=15)
        for result,key in [(a0,'a0'),(a1,'a1')]:
            for j,value in enumerate(result):
                self.assertGreaterEqual(value,min(c[key][j] for c in e['corners']))
                self.assertLessEqual(value,max(c[key][j] for c in e['corners']))

    def test_exact_fraction_axes_and_source_header_anomaly_retained(self):
        _,_,e=lookup('inside',[1/60,.125,.2])
        self.assertEqual(len(e['corners']),1)
        self.assertEqual(e['corners'][0]['t_over_ri_labels'],['0.01667','(1/60)'])
        _,_,decimal=lookup('inside',[.01667,.125,.2])
        self.assertEqual(len(decimal['corners']),2)
        _,_,anomaly=lookup('inside',[3,1,.4])
        self.assertEqual(anomaly['corners'][0]['t_over_ri_labels'],['3.03.0','(3/1)'])
        self.assertIn('duplicated',anomaly['source_header_notes'][0])

    def test_no_extrapolation_or_invalid_lookup_inputs(self):
        for point in [[-1,.125,.2],[3.00000001,.125,.2],[.1,.03124,.2],[.1,2.00001,.2],[.1,.2,.80000001],
                      [True,.2,.2],[float('nan'),.2,.2],[float('inf'),.2,.2],['.1',.2,.2]]:
            with self.subTest(point=point),self.assertRaises(ValueError):lookup('inside',point)
        with self.assertRaises(ValueError):lookup('unknown',[.1,.2,.2])
        with self.assertRaises(ValueError):lookup_coefficients('inside',{'t_over_ri':.1})

    def test_boundary_roundoff_is_explicit_not_general_clamping(self):
        _,_,e=lookup('outside',[3*(1+1e-14),.125,.8])
        self.assertEqual(e['evaluated']['t_over_ri'],3)
        self.assertGreater(e['requested']['t_over_ri'],3)
        self.assertEqual(e['snapped_axes'],['t_over_ri'])
        with self.assertRaises(ValueError):lookup('outside',[3*(1+1e-9),.125,.8])

    def test_inside_outside_are_distinct_and_returned_evidence_is_isolated(self):
        inside=lookup('inside',[.1,.25,.4]);outside=lookup('outside',[.1,.25,.4])
        self.assertNotEqual(inside[0],outside[0])
        inside[2]['corners'][0]['a0'][0]=-999;inside[2]['source']['publication_status']='qualified'
        fresh=lookup('inside',[.1,.25,.4])
        self.assertGreater(fresh[0][0],0)
        self.assertEqual(fresh[2]['source']['publication_status'],'unverified')

    def test_data_hash_failure_never_falls_back_to_example(self):
        _dataset.cache_clear()
        try:
            with patch('backend.ffs.cylinder_tables.Path.read_bytes',return_value=b'{}'):
                with self.assertRaisesRegex(ValueError,'integrity'):run(automatic())
        finally:_dataset.cache_clear()


class CylinderEngineTests(unittest.TestCase):
    def test_example_95_exact_a0_and_original_numerical_sifs(self):
        original=run(payload());current=run(automatic())
        self.assertEqual(current['coefficient_provenance']['a0'],EXAMPLES['sample-9-5']['a0'])
        self.assertIsNotNone(current['coefficient_provenance']['a1'])
        self.assertEqual(current['lr'],original['lr'])
        for before,after in zip(original['points'],current['points']):
            self.assertEqual(before['kp'],after['kp']);self.assertEqual(before['k_sr'],after['k_sr'])
        self.assertIn('G0-only',' '.join(current['limitations']))

    def test_changed_inside_depth_calculates_from_current_geometry(self):
        for eid in ['sample-9-5','demethanizer-cd1-1']:
            request=automatic(eid);base=run(request);request['inputs']['depth']*=1.2
            changed=run(request)
            self.assertTrue(changed['fad']['complete'])
            self.assertNotEqual(changed['coefficient_provenance']['a0'],base['coefficient_provenance']['a0'])
            self.assertEqual(changed['coefficient_provenance']['lookup']['requested'],geometry_ratios(request['inputs']))
            self.assertEqual(changed['disposition'],'not_evaluated');self.assertFalse(changed['applicability']['assessment_complete'])

    def test_new_provider_cannot_reuse_published_xi(self):
        request=automatic();request['fad']['interaction_mode']='published_example'
        result=run(request);self.assertFalse(result['fad']['complete'])
        self.assertTrue(all(p['xi'] is None for p in result['fad']['points']))

    def test_us_si_table_and_numerical_equivalence(self):
        for eid in ['sample-9-5','demethanizer-cd1-1','demethanizer-ab1-2']:
            request=automatic(eid);us=run(request);si=run(to_si(request))
            for key in ['a0','a1']:
                for a,b in zip(us['coefficient_provenance'][key],si['coefficient_provenance'][key]):self.assertAlmostEqual(a,b,places=12)
            for a,b in zip(us['fad']['points'],si['fad']['points']):self.assertAlmostEqual(a['kr'],b['kr'],places=12)

    def test_engine_aspect_ratio_domain_is_the_printed_one(self):
        # 0.99.60 (EDR-H97, plan P3): a/c to 2.0 (Q by Eq. 9B.16 above 1) on the longitudinal route; beyond 2.0 refused; the blend below 0.03125.
        self.assertEqual(len(lookup('inside',[.1,2,.4])[0]),7)
        request=automatic();request['inputs']['half_length']=request['inputs']['depth']/1.1
        self.assertEqual(next(r for r in run(request)['trace'] if r['symbol']=='Q')['reference'],'Eq. 9B.16 (a > c)')
        request['inputs']['half_length']=request['inputs']['depth']/2.0001
        with self.assertRaisesRegex(ValueError,'tabulated to a/c = 2.0'):run(request)

    def test_domain_boundaries_and_long_flaw_rejection(self):
        request=automatic();request['inputs']['depth']=.8
        self.assertTrue(run(request)['fad']['complete'])
        request['inputs']['depth']=.81
        with self.assertRaisesRegex(ValueError,'2021 cylinder domain'):run(request)
        request=automatic();request['inputs']['half_length']=10                                 # a/c = 0.02: the note (e) long-crack blend (0.99.60)
        self.assertIn('long_crack',run(request)['coefficient_provenance'])

    def test_outside_table_is_selected_by_solution_and_restrictions_stay(self):
        request=automatic('demethanizer-cd1-2');first=run(request)
        self.assertEqual(first['coefficient_provenance']['lookup']['table'],'9B.13')
        request['inputs']['pressure']=800;changed=run(request)
        self.assertEqual(changed['primary_loading']['crack_face_pressure'],0)
        self.assertEqual(first['fad']['points'],changed['fad']['points'])
        self.assertEqual(next(c for c in changed['applicability']['checks'] if c['id']=='outside_coordinate_source')['status'],'requires_review')
        request['inputs']['depth']+=.000001
        with self.assertRaisesRegex(ValueError,'original geometry'):run(request)
        request=automatic('demethanizer-cd1-2');request['coefficients']['surface']='inside'
        with self.assertRaises(ValidationError):run(request)

    def test_manual_provider_stays_available_and_has_same_values(self):
        request=automatic('demethanizer-cd1-1');auto=run(request);p=auto['coefficient_provenance']
        request['coefficients']={'mode':'manual','method':'KCSCLE2','surface':'inside','a0':p['a0'],'a1':p['a1'],
                                 'geometry':p['geometry'],'source':'Synthetic equivalence check','entered_by':'Test'}
        manual=run(request)
        self.assertEqual(manual['points'],auto['points']);self.assertEqual(manual['fad']['points'],auto['fad']['points'])
        self.assertNotEqual(manual['input_hash'],auto['input_hash'])


class CylinderArchiveTests(unittest.TestCase):
    def test_study_saves_corners_and_report_without_recalculation(self):
        with tempfile.TemporaryDirectory() as directory,TestClient(create_app(Path(directory)/'test.sqlite')) as client:
            first=automatic('demethanizer-cd1-1');second=copy.deepcopy(first);second['inputs']['depth']=.1
            study={'name':'Automatic cylinder depth study','cases':[{'id':'base','label':'Base','calculation':first},{'id':'depth','label':'Depth','calculation':second}]}
            preview=client.post('/api/studies/preview',json=study).json()
            self.assertEqual(preview['summary']['counts'],{'calculated':2,'incomplete':0,'blocked':0})
            response=client.post('/api/studies',json={'study':study,'expected_study_hash':preview['study_hash'],'idempotency_key':str(uuid4())})
            self.assertEqual(response.status_code,201,response.text);record=response.json()
            with patch('backend.ffs.coefficients.lookup_coefficients',side_effect=AssertionError('No recalculation')):
                self.assertEqual(client.get('/api/studies/'+record['id']).json(),record)
                report=client.get('/api/studies/'+record['id']+'/report').text
            for text in ['Recorded cylinder coefficient lookup','Coefficient corner 8','Printed radius-ratio labels',DATASETS['inside'][1],'Automatic table lookup','unverified','599–615 (table range)']:
                self.assertIn(text,report)
            self.assertNotIn('599, 615',report)
            self.assertEqual(record['preview']['cases'][1]['result']['coefficient_provenance'],preview['cases'][1]['result']['coefficient_provenance'])

    def test_api_bypass_cannot_save_changed_outside_geometry(self):
        with tempfile.TemporaryDirectory() as directory,TestClient(create_app(Path(directory)/'test.sqlite')) as client:
            request=automatic('demethanizer-cd1-2');request['inputs']['depth']+=.01
            self.assertEqual(client.post('/api/calculate',json=request).status_code,422)
            self.assertEqual(client.post('/api/assessments',json={**request,'name':'Invalid'}).status_code,422)
            study={'name':'Invalid','cases':[{'id':'invalid','label':'Invalid','calculation':request},{'id':'valid','label':'Valid','calculation':automatic('demethanizer-cd1-2')}]}
            preview=client.post('/api/studies/preview',json=study).json()
            self.assertEqual(preview['cases'][0]['status'],'blocked')
            self.assertIsNone(preview['cases'][0]['result'])

    def test_previous_engine_070_archive_stays_exact(self):
        original=json.loads((ROOT/'docs/fixtures/engine-070-saved-study-response.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            db=Path(directory)/'test.sqlite';store=Store(db)
            record,_=store.save_study(original['preview'],record_version='1.0.0',project_id=None,source_study_id=None,idempotency_key=str(uuid4()),command_hash='legacy')
            with TestClient(create_app(db)) as client,patch('backend.ffs.coefficients.lookup_coefficients',side_effect=AssertionError('No upgrade')):
                self.assertEqual(client.get('/api/studies/'+record['id']).json()['preview'],original['preview'])
                html=client.get('/api/studies/'+record['id']+'/report').text
                self.assertNotIn('Recorded cylinder coefficient lookup',html)
                self.assertIn(original['preview']['study_hash'],html)


if __name__=='__main__':unittest.main()
