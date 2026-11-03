"""0.99.26 (EDR-H65): the staged deployment pipeline — Terraform layout, role trust, promotion order and the edge smoke check.
Terraform itself is validated and mock-applied by the CI terraform job (deploy/aws/modules/stage/tests/stage.tftest.hcl and
deploy/aws/cutover/tests/cutover.tftest.hcl), which also initializes every backend configuration (deploy/aws/tests/check_backends.sh).
0.99.28 adds the corrections for Codex review R-40–R-44; tests/test_cutover_restore.py runs the cutover copy for real."""
import json
import os
import re
import subprocess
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
import ecr_cleanup as cleanup  # noqa: E402
import smoke_deployment as smoke  # noqa: E402
from backend.app import APP_VERSION, create_app  # noqa: E402

AWS = ROOT/'deploy/aws'
STAGES = ('alpha', 'beta', 'gamma', 'prod')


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
        self.assertEqual(len({v['vpc_cidr'] for v in values.values()}), 4)      # stages can share an account

    def test_stage_shapes(self):
        alpha, beta, gamma, prod = (stage_values(s) for s in STAGES)
        # alpha and beta are isolated, small non-production cells
        self.assertEqual((beta['nat_gateway'], beta['app_count'], beta['app_max_count'], beta['db_instance_class'], beta['db_multi_az'], beta['cognito_sign_in']),
                         ('false', '1', '1', 'db.t4g.micro', 'false', 'true'))
        self.assertEqual((prod['nat_gateway'], prod['app_count'], prod['db_multi_az'], prod['db_backup_retention_days'], prod['cognito_sign_in']),
                         ('true', '2', 'true', '14', 'true'))
        self.assertEqual((gamma['nat_gateway'], gamma['app_count'], gamma['db_instance_class']), (prod['nat_gateway'], prod['app_count'], prod['db_instance_class']))
        self.assertIn('not qualified', beta['workspace_name'])
        self.assertEqual(alpha['app_count'], '1')
        self.assertEqual(alpha['db_instance_class'], beta['db_instance_class'])
        self.assertEqual(alpha['nat_gateway'], 'false')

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
        for run in ('alpha_shape', 'beta_shape', 'prod_shape', 'no_outer_sign_in', 'unknown_stage_refused', 'paused_restore_target'):
            self.assertIn(f'run "{run}"', tests)
        self.assertIn('mock_provider "aws"', tests)
        self.assertIn('run "copy_tasks"', (AWS/'cutover/tests/cutover.tftest.hcl').read_text())

    def test_terraform_version_supports_the_backend_locking(self):
        # R-40: use_lockfile (S3 native state locking) needs Terraform 1.10; every root, CI and the guide must agree with it.
        roots = ['shared', 'modules/stage', 'cutover'] + [f'stages/{s}' for s in STAGES]
        for root in roots:
            self.assertIn('required_version = ">= 1.10"', (AWS/root/'versions.tf').read_text(), root)
        for root in ['shared', 'cutover'] + [f'stages/{s}' for s in STAGES]:
            self.assertRegex((AWS/root/'backend.hcl.example').read_text(), r'use_lockfile\s*=\s*true', root)   # locking stays on
        ci = workflow('ci.yml')['jobs']['terraform']['steps']
        pinned = [s['with']['terraform_version'] for s in ci if 'setup-terraform' in s.get('uses', '')]
        self.assertEqual(len(pinned), 1)
        self.assertGreaterEqual(tuple(int(p) for p in pinned[0].split('.')[:2]), (1, 10))
        runs = ' '.join(str(s.get('run', '')) for s in ci)
        self.assertIn('bash tests/check_backends.sh', runs)                       # the backend settings are parsed, not skipped
        check = (AWS/'tests/check_backends.sh').read_text()
        for root in ('shared', 'stages/alpha', 'stages/beta', 'stages/gamma', 'stages/prod', 'cutover'):
            self.assertIn(root, check)
        self.assertIn('-backend-config="$work/backend.hcl"', check)
        self.assertNotIn('1.6 or later', (ROOT/'docs/DEPLOYMENT.md').read_text())
        self.assertIn('Terraform 1.10 or later', (ROOT/'docs/DEPLOYMENT.md').read_text())

    def test_only_protected_images_reach_a_stage_and_are_never_deleted(self):
        # R-42 (0.99.30): an ECR lifecycle rule can only expire, so the repository has none and the pipeline deletes old images itself:
        # only sha-* images without keep-*, never the run's own. Every image a stage can start carries keep-* (the stage jobs get the
        # protect step's output, the action and the stage module refuse anything else), so it is never deleted, at any count.
        shared = (AWS/'shared/main.tf').read_text()
        self.assertNotIn('resource "aws_ecr_lifecycle_policy"', shared)
        self.assertIn('"ecr:BatchDeleteImage"', shared)
        self.assertNotIn('BatchDeleteImage', (AWS/'modules/stage/github.tf').read_text())   # stage roles cannot delete images
        self.assertIn('IMAGE_RETENTION_COUNT', (AWS/'shared/outputs.tf').read_text())

        def img(tag, n, *more):
            return {'imageDigest': f'sha256:{tag}', 'imageTags': [tag, *more], 'imagePushedAt': f'2026-01-01T00:00:00+00:00' if n is None
                    else 1767225600 + n}
        build = lambda n: f'sha-{n:012x}'
        deployed = img(build(0), 0, 'keep-' + build(0)[4:])
        images = [deployed] + [img(build(i), i) for i in range(1, 201)]
        gone = cleanup.removable(images, 60)
        self.assertNotIn(deployed['imageDigest'], gone)                          # the oldest image, deployed, survives 200 newer builds
        self.assertEqual(len(gone), 200 - 60)
        self.assertEqual(set(gone), {f'sha256:{build(i)}' for i in range(1, 141)})  # the oldest unprotected ones
        protected = [img(build(i), i, 'keep-' + build(i)[4:]) for i in range(20001)]
        self.assertEqual(cleanup.removable(protected + images[1:], 60), gone)     # no count of protected images makes one expire
        # the automatic-bootstrap case: a green main build while DEPLOY_STAGES is empty is not protected and is deleted in time, so
        # a stage may not be started from it; the stage module refuses its sha-* tag (terraform test unprotected_image_refused)
        bootstrap = img(build(999), -1)
        self.assertIn(bootstrap['imageDigest'], cleanup.removable([bootstrap] + images[1:], 60))
        module = (AWS/'modules/stage/variables.tf').read_text()
        self.assertIn('condition     = can(regex("^keep-[0-9a-f]{12}$", var.image_tag))', module)
        self.assertIn('run "unprotected_image_refused"', (AWS/'modules/stage/tests/stage.tftest.hcl').read_text())
        for st in STAGES:
            self.assertRegex((AWS/'stages'/st/'terraform.tfvars.example').read_text(), r'image_tag\s+= "keep-[0-9a-f]{12}"')
        # untagged images, other tags and the run's own image are never touched; at least one image is always kept
        odd = [{'imageDigest': 'sha256:u', 'imagePushedAt': 0}, img('release-1', 1), img(build(500), 2, 'latest')]
        self.assertEqual(cleanup.removable(odd + [img(build(7), 3)], 1), [])
        self.assertEqual(cleanup.removable([img(build(1), 1), img(build(2), 2)], 1, current_tag=build(1)), [])
        with self.assertRaises(ValueError):
            cleanup.removable(images, 0)
        with tempfile.TemporaryDirectory() as tmp:                               # the command prints batches of at most 100
            path = Path(tmp)/'images.json'
            path.write_text(json.dumps({'imageDetails': [img(build(i), i) for i in range(260)]}))
            out = subprocess.run([sys.executable, str(ROOT/'scripts/ecr_cleanup.py'), str(path), '--keep', '10'], capture_output=True,
                                 text=True, check=True).stdout.splitlines()
            self.assertEqual([len(json.loads(line)) for line in out], [100, 100, 50])

        image = workflow('deploy.yml')['jobs']['image']
        names = [s.get('name', '') for s in image['steps']]
        protect = next(s for s in image['steps'] if s.get('id') == 'protect')
        self.assertIn('keep="keep-${SHA:0:12}"', protect['run'])
        self.assertIn('[ "$kept" = "$digest" ]', protect['run'])                # the keep tag names the very same bytes
        self.assertIn('echo "image=$REGISTRY/$REPOSITORY@$digest"', protect['run'])
        self.assertEqual(image['outputs']['image'], '${{ steps.protect.outputs.image }}')   # stages receive the digest protected by that tag
        self.assertIn("vars.DEPLOY_STAGES != ''", protect['if'])
        self.assertIn("github.event_name == 'workflow_dispatch'", protect['if'])
        self.assertEqual([s.get('id') for s in image['steps']].index('push') + 1, image['steps'].index(protect))
        clean = image['steps'][names.index('Delete old images that no stage can run')]
        self.assertGreater(names.index('Delete old images that no stage can run'), image['steps'].index(protect))
        self.assertIn('python3 pipeline/scripts/ecr_cleanup.py', clean['run'])       # pipeline tooling (R-41), after the build
        self.assertEqual(image['steps'][names.index('Cleanup tooling from the pipeline revision (R-41)')]['with'],
                         {'ref': '${{ github.sha }}', 'path': 'pipeline'})
        self.assertNotIn('if', clean)                                              # also while DEPLOY_STAGES is empty
        action = (ROOT/'.github/actions/deploy-stage/action.yml').read_text()
        self.assertIn('@sha256:[0-9a-f]{64}$ ]]', action)
        self.assertLess(action.index('@sha256:[0-9a-f]{64}$'), action.index('amazon-ecs-deploy-task-definition'))


class PipelineTests(unittest.TestCase):
    def test_ci_no_longer_deploys(self):
        ci = workflow('ci.yml')
        self.assertNotIn('deploy-aws', ci['jobs'])
        self.assertNotIn('configure-aws-credentials', (ROOT/'.github/workflows/ci.yml').read_text())
        steps = ' '.join(str(s.get('run', '')) for s in ci['jobs']['terraform']['steps'])
        for d in ('shared', 'modules/stage', 'stages/alpha', 'stages/beta', 'stages/gamma', 'stages/prod'):
            self.assertIn(d, steps)
        self.assertIn('terraform test', steps)

    def test_paused_stage(self):
        # R-44: a restore target runs no task and the pipeline refuses to deploy into it.
        module = (AWS/'modules/stage/app.tf').read_text()
        self.assertIn('desired_count                      = var.app_paused ? 0 : var.app_count', module)
        self.assertIn('max_capacity = var.app_paused ? 0 : var.app_max_count', module)
        for s in STAGES:
            self.assertIn('app_paused                   = var.app_paused', (AWS/'stages'/s/'main.tf').read_text())
        action = (ROOT/'.github/actions/deploy-stage/action.yml').read_text()
        self.assertLess(action.index('The stage is not paused'), action.index('amazon-ecs-deploy-task-definition'))
        self.assertIn('[ "$desired" != "0" ]', action)

    def test_rollback_uses_pipeline_tooling(self):
        # R-41: stage jobs take the action and the smoke script from the pipeline revision, never from the deployed commit.
        jobs = workflow('deploy.yml')['jobs']
        checkout = [s for s in jobs['image']['steps'] if s.get('uses') == 'actions/checkout@v4']
        self.assertEqual(checkout[0]['with']['ref'], '${{ steps.commit.outputs.sha }}')          # only the build reads the commit
        for stage in STAGES:
            steps = jobs[stage]['steps']
            self.assertEqual(steps[0]['with'], {'ref': '${{ github.sha }}', 'path': 'pipeline'})
            self.assertNotIn('needs.image.outputs.sha', str(steps))
        action = (ROOT/'.github/actions/deploy-stage/action.yml').read_text()
        self.assertIn('python3 "$GITHUB_ACTION_PATH/../../../scripts/smoke_deployment.py"', action)
        self.assertTrue((ROOT/'.github/actions/deploy-stage/../../../scripts/smoke_deployment.py').resolve().is_file())
        self.assertIn('[ -f Dockerfile ]', str(jobs['image']['steps']))

    def test_pre_pipeline_commit_is_deployable(self):
        # The hosted 0.99.25 revision predates the pipeline: it has no deploy-stage action, but the image job can build it.
        rev = 'be5ea605acc16045c2d955cb3831a5e6c3d71744'
        def show(path):
            return subprocess.run(['git', 'show', f'{rev}:{path}'], cwd=ROOT, capture_output=True, text=True)
        if show('backend/app.py').returncode != 0:
            self.skipTest('the 0.99.25 commit is not in this clone (shallow checkout)')
        self.assertNotEqual(show('.github/actions/deploy-stage/action.yml').returncode, 0)
        self.assertEqual(show('Dockerfile').returncode, 0)
        sed = re.search(r"sed -n \"s/\^APP_VERSION = '\\\(\.\*\\\)'\$/\\1/p\" backend/app.py", (ROOT/'.github/workflows/deploy.yml').read_text())
        self.assertIsNotNone(sed)
        self.assertEqual(re.findall(r"^APP_VERSION = '(.*)'$", show('backend/app.py').stdout, re.M), ['0.99.25'])

    def test_promotion_chain(self):
        d = workflow('deploy.yml')
        self.assertEqual(d['on']['workflow_run'], {'workflows': ['CI'], 'types': ['completed'], 'branches': ['main']})
        self.assertIs(d['concurrency']['cancel-in-progress'], False)
        jobs = d['jobs']
        self.assertEqual(list(jobs), ['image', 'alpha', 'beta', 'gamma', 'prod'])
        self.assertIn("vars.AWS_BUILD_ROLE_ARN != ''", jobs['image']['if'])     # inert until the shared layer exists
        self.assertIn("conclusion == 'success'", jobs['image']['if'])
        self.assertEqual(jobs['alpha']['needs'], 'image')
        self.assertEqual(jobs['beta']['needs'], ['image', 'alpha'])
        self.assertEqual(jobs['gamma']['needs'], ['image', 'beta'])
        self.assertEqual(jobs['prod']['needs'], ['image', 'gamma'])
        for stage in STAGES:
            job = jobs[stage]
            self.assertEqual(job['environment']['name'], stage)                 # the stage role trusts only this environment
            self.assertEqual(job['if'], f"contains(format(',{{0}},', vars.DEPLOY_STAGES), ',{stage},')")
            self.assertEqual(job['permissions']['id-token'], 'write')
            self.assertEqual(job['steps'][-1]['uses'], './pipeline/.github/actions/deploy-stage')
            self.assertEqual(job['steps'][-1]['with']['image'], '${{ needs.image.outputs.image }}')   # the one image, promoted
            self.assertEqual(job['steps'][-1]['with']['cognito-domain'], '${{ vars.COGNITO_DOMAIN }}')
            self.assertEqual(job['steps'][-1]['with']['cognito-client-id'], '${{ vars.COGNITO_CLIENT_ID }}')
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
        for arg in ('--cognito-domain', '--cognito-client-id', '--listener-rules', '--target-group', '--load-balancer-dns'):
            self.assertIn(arg, text)                                             # R-43: exact identity, bound to this service
        self.assertIn('COGNITO_DOMAIN    = var.cognito_sign_in', (AWS/'modules/stage/outputs.tf').read_text())
        github = (AWS/'modules/stage/github.tf').read_text()
        self.assertIn('elasticloadbalancing:DescribeRules', github)
        self.assertNotIn('elasticloadbalancing:Modify', github)


def fake(responses):
    def get(url):
        parts = urllib.parse.urlsplit(url)
        return responses(parts.scheme, parts.path or '/')
    return get


class SmokeTests(unittest.TestCase):
    URL = 'https://beta.ffs.example.com'
    DOMAIN = 'ffs-beta-0a1b2c3d.auth.us-east-2.amazoncognito.com'
    CLIENT = '1beta2client3id'

    def authorize(self, domain=DOMAIN, client=CLIENT, callback='https://beta.ffs.example.com/oauth2/idpresponse', path='/oauth2/authorize'):
        query = urllib.parse.urlencode({'client_id': client, 'redirect_uri': callback, 'response_type': 'code', 'scope': 'openid', 'state': 's'})
        return f'https://{domain}{path}?{query}'

    def edge(self, location, health=None):
        return fake(lambda scheme, path: (301, {'location': 'https://beta.ffs.example.com' + path}, b'') if scheme == 'http' else
                    (health if health and path == '/api/health' else (302, {'location': location}, b'')))

    def check(self, get, **kw):
        return smoke.check(self.URL, 'cognito', '0.99.28', get=get, **{'cognito_domain': self.DOMAIN, 'cognito_client_id': self.CLIENT, **kw})

    def test_cognito_edge(self):
        self.assertEqual(self.check(self.edge(self.authorize())), [])
        self.assertEqual(len(self.check(self.edge(self.authorize(), health=(200, {}, b'{}')))), 1)   # health answered without sign-in
        self.assertEqual(len(self.check(self.edge('https://evil.example.com/'))), len(smoke.PATHS))
        plain = fake(lambda scheme, path: (302, {'location': self.authorize()}, b''))
        self.assertTrue(any('HTTPS' in f for f in self.check(plain)))
        self.assertEqual(smoke.check('http://beta.ffs.example.com', 'cognito', '0.99.28', get=plain, cognito_domain=self.DOMAIN, cognito_client_id=self.CLIENT),
                         ['http://beta.ffs.example.com: the stage URL must be https'])
        self.assertEqual(smoke.check(self.URL, 'cognito', '0.99.28', get=self.edge(self.authorize())), ['--edge cognito needs the expected Cognito domain and client'])

    def test_cognito_edge_refuses_another_stage_sign_in(self):
        # R-43: a genuine Cognito redirect is not enough; it must be this stage's pool domain, client and callback.
        for wrong in (self.authorize(domain='ffs-gamma-9f8e7d6c.auth.us-east-2.amazoncognito.com'),
                      self.authorize(client='other-client'),
                      self.authorize(callback='https://other.example.com/oauth2/idpresponse'),
                      self.authorize(path='/login'),
                      self.authorize().replace('response_type=code', 'response_type=token')):
            failures = self.check(self.edge(wrong))
            self.assertEqual(len(failures), len(smoke.PATHS), wrong)

    def rule(self, host='beta.ffs.example.com', tg='arn:tg/beta', client=CLIENT, domain='ffs-beta-0a1b2c3d', cognito=True):
        actions = [{'Type': 'forward', 'TargetGroupArn': tg, 'Order': 2}]
        if cognito:
            actions.insert(0, {'Type': 'authenticate-cognito', 'Order': 1, 'AuthenticateCognitoConfig': {'UserPoolClientId': client, 'UserPoolDomain': domain}})
        return {'Priority': '10', 'Conditions': [{'Field': 'host-header', 'HostHeaderConfig': {'Values': [host]}}], 'Actions': actions}

    def test_url_is_bound_to_the_deployed_service(self):
        default = {'Priority': 'default', 'Conditions': [], 'Actions': [{'Type': 'fixed-response'}]}
        bind = lambda rules, edge='cognito': smoke.check_binding(self.URL, edge, rules, 'arn:tg/beta', self.DOMAIN if edge == 'cognito' else '', self.CLIENT if edge == 'cognito' else '')
        self.assertEqual(bind([self.rule(), default]), [])
        self.assertEqual(len(bind([self.rule(tg='arn:tg/gamma')])), 1)              # the URL is another service's
        self.assertEqual(len(bind([self.rule(host='gamma.ffs.example.com')])), 1)  # this service serves another host
        self.assertEqual(len(bind([self.rule(client='gamma-client')])), 1)
        self.assertEqual(len(bind([self.rule(domain='ffs-gamma-9f8e7d6c')])), 1)
        self.assertEqual(len(bind([self.rule(cognito=False)])), 1)                  # sign-in missing at the load balancer
        self.assertEqual(bind([self.rule(cognito=False)], edge='none'), [])
        self.assertEqual(len(bind([self.rule()], edge='none')), 1)
        addresses = {'beta.ffs.example.com': {'192.0.2.1', '192.0.2.2'}, 'beta-lb.example.com': {'192.0.2.2', '192.0.2.3'}, 'gamma-lb.example.com': {'198.51.100.1'}}
        self.assertEqual(smoke.check_dns(self.URL, 'beta-lb.example.com', resolve=addresses.get), [])
        self.assertEqual(len(smoke.check_dns(self.URL, 'gamma-lb.example.com', resolve=addresses.get)), 1)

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
