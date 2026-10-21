"""Development area data (/api/development), workspace label and the demo workspace seed."""
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import APP_VERSION, create_app
from backend.development import _version_key, effect_class
from workspace_db import POSTGRES

ROOT = Path(__file__).resolve().parents[1]


class DevelopmentTests(unittest.TestCase):
    def test_development_summary(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'w.sqlite')) as client:
            data = client.get('/api/development').json()
        self.assertEqual(data['versions']['application'], APP_VERSION)
        versions = [r['version'] for r in data['releases']]
        self.assertEqual(versions, sorted(versions, key=_version_key, reverse=True))
        self.assertTrue(all(r['scope'] and r['manifest'].startswith('docs/evidence/') for r in data['releases']))
        decisions = data['decisions']
        self.assertGreater(decisions['total'], 80); self.assertEqual(sum(decisions['by_effect'].values()), decisions['total'])
        self.assertTrue(all(x['id'].startswith('EDR-') and 'non-conservative' in x['effect'].lower() for x in decisions['needs_attention']))
        self.assertTrue(data['roadmap']['phases']); self.assertIn('not an independent validation', data['verification_note'])
        self.assertEqual(effect_class('Fit: non-conservative possible'), 'risk'); self.assertEqual(effect_class('Conservative'), 'safe')

    def test_changelog_from_readme(self):
        from backend.development import changelog
        items = changelog()
        self.assertGreater(len(items), 10)
        versions = [i['version'] for i in items]
        self.assertEqual(versions, sorted(versions, key=lambda v: tuple(int(n) for n in v.split('.')), reverse=True))
        latest = next(i for i in items if i['version'] == '0.78.0')
        self.assertEqual(latest['doc'], 'docs/CUTOFF_STEPS_0780_INCREMENT.md')
        self.assertIn('STEP 1', latest['summary']); self.assertNotIn('](', latest['summary'])
        self.assertTrue(all(len(i['summary']) <= 420 for i in items))

    def test_workspace_label(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {'FFS_WORKSPACE_NAME': 'Demo workspace', 'FFS_WORKSPACE_DEMO': '1'}):
                with TestClient(create_app(Path(directory)/'demo.sqlite')) as client:
                    info = client.get('/api/workspace').json()
        self.assertEqual((info['name'], info['demo']), ('Demo workspace', True))
        self.assertEqual((info['database'], info['database_kind']), (info['database'], 'postgres') if POSTGRES else ('demo.sqlite', 'sqlite'))


class DemoSeedTests(unittest.TestCase):
    def test_seed_creates_demo_records_and_protects_the_normal_workspace(self):
        module = runpy.run_path(str(ROOT/'scripts/seed_demo_workspace.py'))
        with tempfile.TemporaryDirectory() as directory:
            projects = {p['name']: p for p in module['seed'](Path(directory)/'demo.sqlite')}
        circ = 'Circumferential cracks · PTB-14 Examples 9.6 and 9.7'
        sph = 'Spherical vessel · illustrative sphere cracks'
        plt = 'Flat plate · illustrative plate cracks'
        emb = 'Embedded cracks · illustrative subsurface flaws'
        noz = 'Nozzle corner cracks · illustrative crack G'
        brs = 'Round bars and bolts · illustrative cracks'
        rng = 'Ring-stiffened cylinder · illustrative ring-toe cracks'
        fwj = 'Fillet-weld tee joint · illustrative toe cracks'
        starter = 'Starter cases · coverage integration (illustrative, for PE review)'      # 0.99.10 (EDR-H49)
        self.assertEqual(set(projects), {'Demethanizer revalidation 2026', 'Example 9.5 benchmark', 'Scratch project', circ, sph, plt, emb, noz, brs, rng, fwj, starter})
        self.assertEqual((projects[starter]['draft_count'], projects[starter]['run_count']), (len(module['STARTER_CASES']), len(module['STARTER_CASES'])))
        self.assertEqual(len(module['STARTER_CASES']), 32)
        self.assertEqual((projects[fwj]['draft_count'], projects[fwj]['run_count']), (2, 2))
        self.assertEqual((projects[rng]['draft_count'], projects[rng]['run_count']), (2, 2))
        self.assertEqual((projects[brs]['draft_count'], projects[brs]['run_count']), (2, 2))
        self.assertEqual((projects[noz]['draft_count'], projects[noz]['run_count']), (2, 2))
        self.assertEqual((projects[emb]['draft_count'], projects[emb]['run_count']), (2, 2))
        self.assertEqual((projects[plt]['draft_count'], projects[plt]['run_count']), (2, 2))
        self.assertEqual((projects[sph]['draft_count'], projects[sph]['run_count']), (2, 2))
        self.assertEqual((projects[circ]['draft_count'], projects[circ]['run_count'], projects[circ]['study_count']), (2, 2, 1))
        demeth, benchmark = projects['Demethanizer revalidation 2026'], projects['Example 9.5 benchmark']
        self.assertEqual((demeth['draft_count'], demeth['run_count'], demeth['study_count']), (3, 5, 2))
        self.assertEqual((benchmark['draft_count'], benchmark['run_count'], benchmark['study_count']), (3, 3, 1))
        self.assertEqual(projects['Scratch project']['draft_count'], 0)
        with patch.object(sys, 'argv', ['seed', '--database', str(ROOT/'data'/'workbench.sqlite')]):
            with self.assertRaisesRegex(SystemExit, 'Refusing to seed the normal workspace'):
                module['main']()


if __name__ == '__main__':
    unittest.main()
