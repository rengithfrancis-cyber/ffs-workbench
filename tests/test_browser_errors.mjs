import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import fixtures from './browser/fixtures.cjs';

test('expected browser resource failures require explicit scenario, exact path and allowed code', () => {
  const allowed = ['404', '409', 'ERR_FAILED'].map(code => ({pathname: '/api/studies', code}));
  const {expectedResourceError: matches} = fixtures;
  const url = 'http://127.0.0.1:9999/api/studies';
  for (const code of ['404', '409']) {
    const message = `Failed to load resource: the server responded with a status of ${code} (Error)`;
    assert.equal(matches(message, url, allowed), true);
    assert.equal(matches(message, url), false);
    assert.equal(matches(message, url + '/record', allowed), false);
    assert.equal(matches(message, url + '/preview', allowed), false);
  }
  assert.equal(matches('Failed to load resource: net::ERR_FAILED', url, allowed), true);
  assert.equal(matches('Failed to load resource: the server responded with a status of 401 (Unauthorized)', url, allowed), false);
  assert.equal(matches('Failed to load resource: the server responded with a status of 401 (Unauthorized)', url, [{pathname: '/api/studies', code: '401'}]), true);
  assert.equal(matches('Application error: status of 404', url, allowed), false);
  assert.equal(matches('Failed to load resource: status of 500', url, allowed), false);
  assert.equal(matches('Failed to load resource: net::ERR_CONNECTION_REFUSED', url, allowed), false);
});

test('the actual saved-study spec resolves complete error lists through Playwright test.use', async () => {
  // Use the pinned runner's loader/pool, without running hooks, fixtures, tests,
  // browsers or servers. Direct matcher tests cannot detect fixture-tuple parsing.
  const require = createRequire(import.meta.url);
  const runner = path.dirname(require.resolve('playwright/package.json'));
  const {loadTestFile} = require(path.join(runner, 'lib/common/testLoader.js'));
  const {PoolBuilder} = require(path.join(runner, 'lib/common/poolBuilder.js'));
  const spec = fileURLToPath(new URL('./browser/saved-studies.spec.cjs', import.meta.url));
  const errors = [];
  const suite = await loadTestFile(spec, path.dirname(spec), errors);
  PoolBuilder.createForWorker().buildPools(suite, errors);
  assert.deepEqual(errors, []);
  const expected = ['404', '409', 'ERR_FAILED'].map(code => ({pathname: '/api/studies', code}));
  let intentional = 0;
  for (const scenario of suite.allTests()) {
    const allowed = scenario._pool.resolve('expectedResourceErrors').fn;
    if (scenario.titlePath().includes('intentional save failures')) {
      assert.deepEqual(allowed, expected, scenario.title);
      intentional++;
    } else assert.deepEqual(allowed, [], scenario.title);
  }
  assert.equal(intentional, 2);
});
