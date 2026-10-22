"""0.99.26 (EDR-H65): the staged deployment pipeline — Terraform layout, role trust, promotion order and the edge smoke check.
Terraform itself is validated and mock-applied by the CI terraform job (deploy/aws/modules/stage/tests/stage.tftest.hcl)."""
import os
import re
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import smoke_deployment as smoke  # noqa: E402
from backend.app import APP_VERSION, create_app  # noqa: E402

AWS = ROOT/'deploy/aws'
STAGES = ('beta', 'gamma', 'prod')


def stage_values(stage):
    text = (AWS/'stages'/stage/'main.tf').read_text()
    block = text[text.index('stage = {'):text.index('\n  }\n')]
    return {k: v.strip('"') for k, v in re.findall(r'^\s+(\w+)\s+=\s+(.+)$', block, re.M)}


def workflow(name):
    data = yaml.safe_load((ROOT/'.github/workflows'/name).read_text())
    data['on'] = data.pop(True, data.get('on'))                  # YAML 1.1 reads the key `on` as True
    return data


class TerraformLayoutTests(unittest.TestCase):
    def test_stage_roots_differ_only_in_sizing(self):
        for name in ('versions.tf', 'variables.tf', 'outputs.tf'):
            texts = {(AWS/'stages'/s/name).read_text() for s in STAGES}
            self.assertEqual(len(texts), 1, name)
        calls = {(AWS/'stages'/s/'main.tf').read_text().split('module "stage"')[1] for s in STAGES}
        self.assertEqual(len(calls), 1)                                         # the module call is identical
        values = {s: stage_values(s) for s in STAGES}
        for s in STAGES:
            self.assertEqual(values[s]['environment'], s)
            self.assertIn(f'key          = "ffs-workbench/{s}.tfstate"', (AWS/'stages'/s/'backend.hcl.example').read_text())
        self.assertEqual(len({v['vpc_cidr'] for v in values.values()}), 3)      # stages can share an account

    def test_stage_shapes(self):
        beta, gamma, prod = (stage_values(s) for s in STAGES)
        # beta reproduces the hand-built ffs-pe-eval evaluation environment it replaces
        self.assertEqual((beta['nat_gateway'], beta['app_count'], beta['app_max_count'], beta['db_instance_class'], beta['db_multi_az'], beta['cognito_sign_in']),
                         ('false', '1', '1', 'db.t4g.micro', 'false', 'true'))
        self.assertEqual((prod['nat_gateway'], prod['app_count'], prod['db_multi_az'], prod['db_backup_retention_days'], prod['cognito_sign_in']),
                         ('true', '2', 'true', '14', 'true'))
        self.assertEqual((gamma['nat_gateway'], gamma['app_count'], gamma['db_instance_class']), (prod['nat_gateway'], prod['app_count'], prod['db_instance_class']))
        self.assertIn('not qualified', beta['workspace_name'])

    def test_role_trust(self):
        shared = (AWS/'shared/main.tf').read_text()
        self.assertIn('values   = ["repo:${var.github_repository}:ref:refs/heads/main"]', shared)    # only main builds images
        module = (AWS/'modules/stage/github.tf').read_text()
        self.assertIn('values   = ["repo:${var.github_repository}:environment:${var.environment}"]', module)
        self.assertNotIn('ecr:PutImage', module)                                  # stage roles cannot push images
        for tf in AWS.rglob('*.tf'):
            self.assertNotIn('refs/tags', tf.read_text(), tf)                     # no tag may deploy
            self.assertNotIn('StringLike', tf.read_text(), tf)                    # exact subjects only
        self.assertNotIn('aws_ecr_repository"', (AWS/'modules/stage/app.tf').read_text().replace(' ', ''))

    def test_module_tests_cover_each_shape(self):
        tests = (AWS/'modules/stage/tests/stage.tftest.hcl').read_text()
        for run in ('beta_shape', 'prod_shape', 'no_outer_sign_in', 'unknown_stage_refused'):
            self.assertIn(f'run "{run}"', tests)
        self.assertIn('mock_provider "aws"', tests)


class PipelineTests(unittest.TestCase):
    def test_ci_no_longer_deploys(self):
        ci = workflow('ci.yml')
        self.assertNotIn('deploy-aws', ci['jobs'])
        self.assertNotIn('configure-aws-credentials', (ROOT/'.github/workflows/ci.yml').read_text())
        steps = ' '.join(str(s.get('run', '')) for s in ci['jobs']['terraform']['steps'])
        for d in ('shared', 'modules/stage', 'stages/beta', 'stages/gamma', 'stages/prod'):
            self.assertIn(d, steps)
        self.assertIn('terraform test', steps)

    def test_promotion_chain(self):
        d = workflow('deploy.yml')
        self.assertEqual(d['on']['workflow_run'], {'workflows': ['CI'], 'types': ['completed'], 'branches': ['main']})
        self.assertIs(d['concurrency']['cancel-in-progress'], False)
        jobs = d['jobs']
        self.assertEqual(list(jobs), ['image', 'beta', 'gamma', 'prod'])
        self.assertIn("vars.AWS_BUILD_ROLE_ARN != ''", jobs['image']['if'])     # inert until the shared layer exists
        self.assertIn("conclusion == 'success'", jobs['image']['if'])
        self.assertEqual(jobs['beta']['needs'], 'image')
        self.assertEqual(jobs['gamma']['needs'], ['image', 'beta'])
        self.assertEqual(jobs['prod']['needs'], ['image', 'gamma'])
        for stage in STAGES:
            job = jobs[stage]
            self.assertEqual(job['environment']['name'], stage)                 # the stage role trusts only this environment
            self.assertEqual(job['if'], f"contains(format(',{{0}},', vars.DEPLOY_STAGES), ',{stage},')")
            self.assertEqual(job['permissions']['id-token'], 'write')
            self.assertEqual(job['steps'][-1]['uses'], './.github/actions/deploy-stage')
            self.assertEqual(job['steps'][-1]['with']['image'], '${{ needs.image.outputs.image }}')   # the one image, promoted
        text = (ROOT/'.github/workflows/deploy.yml').read_text()
        self.assertEqual(text.count('docker build'), 1)                          # built once
        self.assertIn('--workflow ci.yml --commit "$SHA" --branch main --event push', text)   # hand-started runs need green CI

    def test_stage_action(self):
        action = yaml.safe_load((ROOT/'.github/actions/deploy-stage/action.yml').read_text())
        text = (ROOT/'.github/actions/deploy-stage/action.yml').read_text()
        self.assertEqual(action['runs']['using'], 'composite')
        self.assertIn('wait-for-service-stability: true', text)
        self.assertIn('rolloutState', text)
        self.assertIn('scripts/smoke_deployment.py', text)


def fake(responses):
    def get(url):
        parts = urllib.parse.urlsplit(url)
        return responses(parts.scheme, parts.path or '/')
    return get


class SmokeTests(unittest.TestCase):
    URL = 'https://beta.ffs.example.com'

    def test_cognito_edge(self):
        cognito = 'https://ffs-beta-0a1b2c3d.auth.us-east-2.amazoncognito.com/oauth2/authorize?client_id=x'
        good = fake(lambda scheme, path: (301, {'location': 'https://beta.ffs.example.com' + path}, b'') if scheme == 'http' else (302, {'location': cognito}, b''))
        self.assertEqual(smoke.check(self.URL, 'cognito', '0.99.26', get=good), [])
        leaky = fake(lambda scheme, path: (301, {'location': 'https://beta.ffs.example.com/'}, b'') if scheme == 'http' else
                     ((200, {}, b'{}') if path == '/api/health' else (302, {'location': cognito}, b'')))
        self.assertEqual(len(smoke.check(self.URL, 'cognito', '0.99.26', get=leaky)), 1)          # health answered without sign-in
        wrong = fake(lambda scheme, path: (301, {'location': 'https://beta.ffs.example.com/'}, b'') if scheme == 'http' else (302, {'location': 'https://evil.example.com/'}, b''))
        self.assertEqual(len(smoke.check(self.URL, 'cognito', '0.99.26', get=wrong)), len(smoke.PATHS))
        plain = fake(lambda scheme, path: (302, {'location': cognito}, b''))
        self.assertTrue(any('HTTPS' in f for f in smoke.check(self.URL, 'cognito', '0.99.26', get=plain)))
        self.assertEqual(smoke.check('http://beta.ffs.example.com', 'cognito', '0.99.26', get=good), ['http://beta.ffs.example.com: the stage URL must be https'])

    def test_open_edge_against_the_application(self):
        # The real application in production mode behind an emulated HTTPS edge: readiness, version, mode and refused anonymous access.
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {'FFS_MODE': 'production'}):
            with TestClient(create_app(Path(tmp)/'s.sqlite')) as client:
                def get(url):
                    parts = urllib.parse.urlsplit(url)
                    if parts.scheme == 'http':
                        return 301, {'location': 'https://' + parts.hostname + parts.path}, b''
                    r = client.get(parts.path, follow_redirects=False)
                    return r.status_code, {k.lower(): v for k, v in r.headers.items()}, r.content
                dialect = client.get('/api/health').json()['database']                  # sqlite, or postgres under run_tests_postgres.py
                self.assertEqual(smoke.check(self.URL, 'none', APP_VERSION, get=get, database=dialect), [])
                failures = smoke.check(self.URL, 'none', '0.0.1', get=get, database=dialect)
                self.assertEqual(failures, [f"/api/health: version is '{APP_VERSION}', expected '0.0.1'"])
                other = 'sqlite' if dialect == 'postgres' else 'postgres'
                self.assertEqual(len(smoke.check(self.URL, 'none', APP_VERSION, get=get, database=other)), 1)   # the wrong database is reported


if __name__ == '__main__':
    unittest.main()
