"""Promotion gates and release-image failures must stop deployment, without touching AWS."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_deploy_config as config
import check_release_image as release


class PromotionGates(unittest.TestCase):
    def test_only_ordered_prefixes_are_allowed(self):
        for count in range(5):
            self.assertEqual(config.stages(','.join(config.CELLS[:count])), config.CELLS[:count])
        for value in ('beta', 'prod', 'alpha,prod', 'alpha,gamma,beta', 'alpha,alpha',
                      'alpha,beta,gamma,prod,extra', 'alpha,', ' alpha', 'ALPHA'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                config.stages(value)

    def test_production_requires_a_real_reviewer_rule(self):
        for document in ({}, {'name': 'beta'}, {'name': 'prod'},
                         {'name': 'prod', 'protection_rules': [{'type': 'wait_timer', 'wait_timer': 10}]},
                         {'name': 'prod', 'protection_rules': [{'type': 'required_reviewers', 'reviewers': []}]}):
            with self.subTest(document=document), self.assertRaises(ValueError):
                config.environment_gate('prod', document)
        config.environment_gate('prod', {'name': 'prod', 'protection_rules': [
            {'type': 'required_reviewers', 'reviewers': [{'type': 'User', 'reviewer': {'id': 1}}]}]})

    def test_every_enabled_environment_must_exist(self):
        def fetch(path):
            name = path.rsplit('/', 1)[1]
            return {'name': name} if name != 'gamma' else {}
        config.check(('alpha', 'beta'), 'owner/repo', fetch)
        with self.assertRaisesRegex(ValueError, 'gamma'):
            config.check(config.CELLS, 'owner/repo', fetch)

    def test_cli_is_inert_when_disabled_and_fails_invalid_order(self):
        script = str(ROOT / 'scripts/check_deploy_config.py')
        result = subprocess.run([sys.executable, script, '--stages', '', '--check-environments'],
                                env={'PATH': '', 'GITHUB_REPOSITORY': 'owner/repo'}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)  # no gh invocation needed
        result = subprocess.run([sys.executable, script, '--stages', 'beta'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)

    def test_failed_cell_cannot_be_bypassed_by_later_cells(self):
        jobs = yaml.safe_load((ROOT / '.github/workflows/deploy.yml').read_text())['jobs']
        for i, name in enumerate(config.CELLS):
            job = jobs[name]
            dependencies = job['needs'] if isinstance(job['needs'], list) else [job['needs']]
            self.assertIn('image', dependencies)
            if i:
                self.assertIn(config.CELLS[i - 1], dependencies)
            self.assertNotIn('always()', job['if'])  # GitHub's implicit success() must stay in force
        steps = jobs['image']['steps']
        gate = next(i for i, step in enumerate(steps) if 'check_deploy_config.py' in step.get('run', ''))
        auth = next(i for i, step in enumerate(steps) if 'configure-aws-credentials' in step.get('uses', ''))
        self.assertLess(gate, auth)
        smoke = next(s for s in steps if 'check_release_image.py' in s.get('run', ''))
        self.assertNotIn('continue-on-error', smoke)
        self.assertIn('steps.protect.outputs.image', smoke['env']['IMAGE'])
        prod = jobs['prod']['steps']
        self.assertIn('check_deploy_config.py', prod[-2]['run'])

    def test_stage_rejects_tags_and_malformed_digests_before_aws(self):
        action = yaml.safe_load((ROOT / '.github/actions/deploy-stage/action.yml').read_text())
        script = action['runs']['steps'][0]['run']
        prefix = '123456789012.dkr.ecr.us-east-2.amazonaws.com/ffs-workbench'
        for image, expected in ((prefix + '@sha256:' + 'a' * 64, 0), (prefix + ':latest', 1),
                                (prefix + ':keep-0123456789ab', 1), (prefix + '@sha256:abc', 1),
                                ('untrusted.example/a@sha256:' + 'a' * 64, 1)):
            with self.subTest(image=image):
                env = dict(os.environ, ROLE='role', URL='https://alpha.example.com', EDGE='none', IMAGE=image)
                result = subprocess.run(['bash', '-c', script], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stdout)


class ImageFailureTests(unittest.TestCase):
    def test_failed_image_is_removed_and_never_reported_as_pass(self):
        calls = []
        def docker(*args, **kwargs):
            calls.append(args)
            if args[:1] == ('port',):
                return '127.0.0.1:12345'
            if args[:1] == ('exec',):
                return '10001'
            return 'ok'
        with mock.patch.object(release, 'docker', side_effect=docker), \
             mock.patch.object(release, 'verify_http', side_effect=RuntimeError('Wrong version')):
            with self.assertRaisesRegex(RuntimeError, 'Wrong version'):
                release.run('repo@sha256:' + 'a' * 64, '0.99.76')
        self.assertEqual(calls[-2][:3], ('rm', '-f', '-v'))
        self.assertEqual(calls[-1][:2], ('network', 'rm'))
        self.assertTrue(all(name.startswith('ffs-release-') for name in calls[-2][3:]))

    def test_wrong_version_stops_before_admin_or_writes(self):
        admin = mock.Mock()
        health = (200, {}, json.dumps({'version': 'wrong', 'mode': 'production', 'database': 'postgres'}).encode())
        with mock.patch.object(release, 'request', return_value=health):
            with self.assertRaisesRegex(RuntimeError, 'version mismatch'):
                release.verify_http('http://127.0.0.1:1', '0.99.76', 'test', admin)
        admin.assert_not_called()

    def test_unready_image_times_out(self):
        with mock.patch.object(release.time, 'monotonic', side_effect=[0, 2]), \
             mock.patch.object(release.time, 'sleep'):
            with self.assertRaisesRegex(RuntimeError, 'timed out'):
                release.wait_until(lambda: False, timeout=1)


if __name__ == '__main__':
    unittest.main()
