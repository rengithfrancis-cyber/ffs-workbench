"""The complete source index is browseable without implying qualification."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.app import create_app
from backend.ffs.coverage import INVENTORY_SHA256, _inventory, coverage_export, coverage_summary
from scripts.build_coverage_inventory import clause_heading
from test_saved_studies import snapshot


class CoverageInventoryTests(unittest.TestCase):
    def test_source_identity_counts_and_continuous_equation_sequences(self):
        data=coverage_export()
        self.assertEqual(len(data['entries']),1652)
        self.assertEqual(data['reconciliation']['contents_clauses_checked'],254)
        self.assertEqual(data['reconciliation']['contents_only_headings'],[])
        self.assertEqual(data['source']['publication_status'],'unverified')
        ids=[r['id'] for r in data['entries']]
        self.assertEqual(len(ids),len(set(ids)))
        for area,count in {'9':23,'9A':0,'9B':300,'9C':124,'9D':65,'9E':32,'9F':178}.items():
            rows=[r for r in data['entries'] if r['area']==area and r['kind']=='equation']
            self.assertEqual({r['source_id'] for r in rows},{f'{area}.{n}' for n in range(1,count+1)})
        raw=Path('backend/ffs/data/coverage_2021.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),INVENTORY_SHA256)

    def test_all_named_pairs_and_uncoded_families_remain_in_scope(self):
        data=coverage_export();rows={r['source_id']:r for r in data['entries'] if r['kind']=='solution'}
        self.assertEqual(len(rows),101)
        for code,row in rows.items():
            if code=='KNCC':
                self.assertEqual(row['implementation_status'],'reference_only')
                continue
            self.assertIn(row['paired_solution'],rows)
            self.assertEqual(rows[row['paired_solution']]['paired_solution'],code)
        for family in ['9BC-ELBOWS','9BC-SLEEVE-REINFORCED','9BC-CLAD','9C-HEAVY-WALL','9E-COA','9F-GROWTH-DATA']:
            self.assertIn(family,data['work_packages'])
            self.assertTrue(any(r['work_package']==family for r in data['entries']))

    def test_statuses_do_not_qualify_methods_and_sources_stay_locatable(self):
        data=coverage_export()
        self.assertEqual(data['qualification_status'],'no_complete_assessment_method_qualified')
        for row in data['entries']:
            self.assertEqual(row['qualification_status'],'not_qualified')
            self.assertTrue(row['remaining']);self.assertTrue(row['validation_required'])
            self.assertIn(row['work_package'],data['work_packages'])
            low,high=data['summary'][row['area']]['pdf_pages']
            self.assertTrue(all(low<=p<=high for p in row['pdf_pages']))
        implemented={(r['kind'],r['source_id']) for r in data['entries'] if r['implementation_status']=='implemented_pending_review'}
        # 0.98.3: Annex 9E is covered completely through the coverage map (tests/test_coverage_map.py); the tables below are the
        # transcribed datasets the builder marks itself.
        # 0.98.4: clauses, equations and figures are covered through the coverage map; this list is the builder's own table marking.
        self.assertLessEqual({'9.3','9B.12','9B.13','9C.2','9E.1','9E.2','9F.4','9F.4M','9F.5','9F.5M','9E.3','9E.4','9E.5','9E.6','9B.10','9C.1','9B.6','9B.7','9B.8','9B.9','9.2','9.2M','9.12','9.13','9.14','9.15','9.16','9.17','9.18','9.12M','9.13M','9.14M','9.15M','9.16M','9.17M','9.18M','9B.11','9B.14','9B.15','9B.16','9B.17','9B.18','9B.19','9B.20','9B.2','9B.4','9B.5','9B.21','9B.22'}, {s for k,s in implemented if k in ('table','figure')})
        self.assertTrue(all(r['implementation_files'] for r in data['entries'] if r['implementation_status']=='implemented_pending_review'))
        refs={d['reference'] for d in data['external_dependencies']}
        self.assertTrue({'Annex 9G','Annex 2D','ASTM E1921','ASME BPVC XI','API RP 1176'}<=refs)

    def test_partial_parents_do_not_claim_unimplemented_child_procedures(self):
        clauses={r['source_id']:r for r in coverage_export()['entries'] if r['kind']=='clause'}
        # 0.99.21 (EDR-H60): the Part 9 procedure has no unimplemented clause left; 9.8.x are mapped to the documentation checks.
        for identifier in ['9.8','9.8.1','9.8.2','9.8.3','9.8.4']:
            self.assertEqual(clauses[identifier]['implementation_status'],'implemented_pending_review',identifier)
        self.assertEqual(clauses['9B.14.4']['implementation_status'],'implemented_pending_review')   # 0.99.35 (EDR-H74): adopted kernel
        # 0.16.0 maps these clauses to their own eligibility code, not by inheritance.
        # 0.99.34 (EDR-H73): 9.4.3.1 applied literally by owner policy, with its own eligibility verdict.
        self.assertEqual(clauses['9.4.3.1']['implementation_status'],'implemented_pending_review')
        for identifier in ['9.4.3','9.4.3.2','9.4.3.3','9.4.3.4','9.4.3.5','9.4.3.6']:      # 0.99.18/0.99.19 (EDR-H57/H58)
            self.assertEqual(clauses[identifier]['implementation_status'],'implemented_pending_review',identifier)
        self.assertEqual(clauses['9.4.3.1']['implementation_files'],['backend/ffs/applicability.py','backend/ffs/engine.py','backend/reports.py'])
        # 0.99.15 (EDR-H54): 9.2.1-9.2.3 are mapped to the Part 9 scope and eligibility checks.
        self.assertEqual(clauses['9.2.2']['implementation_status'],'implemented_pending_review')
        self.assertEqual(clauses['9.2.2']['implementation_files'],['backend/ffs/applicability.py','backend/ffs/level1.py'])
        # 0.18.0 maps single-flaw characterization clauses to their own code.
        # 0.99.17 (EDR-H56): characterization complete for surface, embedded, branched and multiple flaws.
        self.assertEqual(clauses['9.3.6.5']['implementation_files'],['backend/ffs/multiple_flaws.py','backend/ffs/characterization.py'])
        for identifier in ['9.3.6','9.3.6.1','9.3.6.2','9.3.6.3','9.3.6.4','9.3.6.6']:
            self.assertEqual(clauses[identifier]['implementation_status'],'implemented_pending_review',identifier)
        for identifier in ['9.2.1','9.2.3']:
            self.assertEqual(clauses[identifier]['implementation_status'],'implemented_pending_review',identifier)
        self.assertEqual(clauses['9.10']['implementation_status'],'reference_only')

    def test_clause_locations_exclude_wrapped_cross_references(self):
        clauses={r['source_id']:r for r in coverage_export()['entries'] if r['kind']=='clause'}
        expected={
            '9.10':('References',[483]),
            '9B.5':('Stress Intensity Factor Solutions for Cylinders',[545]),
            '9B.14.3':('The weight function coefficients defined above',[567]),
            '9F.3':('Fracture Toughness',[878]),
            '9F.4.7.2':('Effect of Tramp Elements on the Fracture Toughness of 1.25Cr-0.5Mo',[893]),
        }
        for identifier,(title,pages) in expected.items():
            with self.subTest(clause=identifier):
                self.assertTrue(clauses[identifier]['title'].startswith(title))
                self.assertEqual(clauses[identifier]['pdf_pages'],pages)

    def test_heading_parser_rejects_wrapped_references_and_sentence_endings(self):
        for area,line in [('9B','9B.14.3 or 9B.14.4'),('9B','9B.5 for d1/t'),
                          ('9F','9F.4.7.2 or 9F.4.7.3'),('9','9.10. The three assessment levels'),
                          ('9F','9F.3. The equations')]:
            self.assertIsNone(clause_heading(area,line),line)
        self.assertEqual(clause_heading('9B','9B.5 Stress Intensity Factor Solutions for Cylinders').groups(),
                         ('9B.5','Stress Intensity Factor Solutions for Cylinders'))
        self.assertEqual(clause_heading('9F','9F.3','Fracture Toughness').groups(),('9F.3','Fracture Toughness'))

    def test_api_filter_pagination_export_and_catalogue_are_read_only(self):
        with tempfile.TemporaryDirectory() as directory,TestClient(create_app(Path(directory)/'inventory.sqlite')) as client:
            db=Path(directory)/'inventory.sqlite';before=snapshot(db)
            first=client.get('/api/coverage?area=9B&kind=solution&limit=7').json()
            second=client.get('/api/coverage?area=9B&kind=solution&limit=7&offset=7').json()
            self.assertEqual(first['total'],51);self.assertEqual(len(first['entries']),7)
            self.assertFalse({r['id'] for r in first['entries']} & {r['id'] for r in second['entries']})
            response=client.get('/api/coverage/export')
            self.assertIn('attachment;',response.headers['content-disposition'])
            self.assertEqual(response.json(),coverage_export())
            self.assertEqual(client.get('/api/catalog').json()['coverage'],coverage_summary())
            self.assertEqual(client.get('/api/coverage?offset=99999').json()['entries'],[])
            self.assertEqual(snapshot(db),before)

    def test_invalid_filters_and_unbounded_pages_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory,TestClient(create_app(Path(directory)/'inventory.sqlite')) as client:
            for query in ['area=9G','kind=anything','offset=-1','limit=0','limit=201']:
                self.assertEqual(client.get('/api/coverage?'+query).status_code,422,query)

    def test_returned_data_cannot_mutate_cached_inventory(self):
        summary=coverage_summary();summary['solutions'][0]['qualification_status']='qualified'
        exported=coverage_export();exported['entries'].clear()
        self.assertEqual(len(coverage_export()['entries']),1652)
        self.assertEqual(coverage_summary()['solutions'][0]['qualification_status'],'not_qualified')

    def test_corrupt_inventory_fails_integrity_check(self):
        _inventory.cache_clear()
        try:
            with patch('backend.ffs.coverage.Path.read_bytes',return_value=b'{}'):
                with self.assertRaisesRegex(ValueError,'integrity'):coverage_export()
        finally:_inventory.cache_clear()
