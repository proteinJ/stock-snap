'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { inCanary, runRollout, httpHealthy } = require('./canary');

const users = Array.from({ length: 1000 }, (_, i) => `user-${i * 7919}`);

test('비율을 올려도 먼저 대상이 된 사용자는 계속 대상이다', () => {
  for (const [lower, higher] of [[1, 10], [10, 50], [50, 100]]) {
    for (const user of users.filter((u) => inCanary(u, lower))) {
      assert.ok(inCanary(user, higher), `${user}: ${lower}% → ${higher}%`);
    }
  }
});

test('0%는 아무도, 100%는 모두 대상이고 50%는 절반 근처다', () => {
  assert.equal(users.filter((u) => inCanary(u, 0)).length, 0);
  assert.equal(users.filter((u) => inCanary(u, 100)).length, users.length);
  const half = users.filter((u) => inCanary(u, 50)).length;
  assert.ok(half > 400 && half < 600, `50% 단계 대상 ${half}명`);
});

test('헬스체크가 계속 통과하면 1 → 10 → 50 → 100%까지 간다', async () => {
  const result = await runRollout(() => true);
  assert.deepEqual(result.log.map((step) => step.percent), [1, 10, 50, 100]);
  assert.deepEqual({ percent: result.percent, rolledBack: result.rolledBack }, { percent: 100, rolledBack: false });
});

test('50% 단계에서 헬스체크가 실패하면 100%로 가지 않고 0%로 롤백한다', async () => {
  const result = await runRollout((percent) => percent < 50);
  assert.deepEqual(result.log.map((step) => step.percent), [1, 10, 50]);
  assert.deepEqual({ percent: result.percent, rolledBack: result.rolledBack }, { percent: 0, rolledBack: true });
});

test('연결할 수 없는 주소는 헬스체크 실패로 본다', async () => {
  assert.equal(await httpHealthy('http://127.0.0.1:9/health'), false);
});
