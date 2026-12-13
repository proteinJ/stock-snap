'use strict';

// Canary 롤아웃: 1% → 10% → 50% → 100%로 넓히고, 단계마다 헬스체크가 실패하면 0%로 되돌린다.
// 사용법: node canary.js <헬스체크 URL>   (예: https://stock-snap-pi.vercel.app/api/health)
const { hashUserId } = require('../../packages/flags');
const rollout = require('./rollout.json');

// 해시(0-99)가 비율보다 작으면 대상. 비율을 올려도 먼저 들어온 사용자는 계속 대상이다
function inCanary(userId, percent) {
  return hashUserId(userId) < percent;
}

// checkHealth(percent)가 false를 돌려주면 그 자리에서 멈추고 0%로 롤백한다
async function runRollout(checkHealth, stages = rollout.stages) {
  const log = [];
  for (const percent of stages) {
    const healthy = await checkHealth(percent);
    log.push({ percent, healthy });
    if (!healthy) {
      return { percent: 0, rolledBack: true, log };
    }
  }
  return { percent: stages.at(-1), rolledBack: false, log };
}

// 헬스체크: 응답이 200이고 본문의 status가 ok여야 통과. 연결 실패도 실패로 본다
async function httpHealthy(url) {
  try {
    const response = await fetch(url, { signal: AbortSignal.timeout(10000) });
    return response.ok && (await response.json()).status === 'ok';
  } catch {
    return false;
  }
}

if (require.main === module) {
  const url = process.argv[2];
  if (!url) {
    console.error('사용법: node canary.js <헬스체크 URL>');
    process.exit(2);
  }
  runRollout(() => httpHealthy(url)).then((result) => {
    console.log(`| 단계 | 헬스체크 |\n|---|---|`);
    for (const step of result.log) {
      console.log(`| ${step.percent}% | ${step.healthy ? '통과' : '실패'} |`);
    }
    console.log(`\n결과: ${rollout.flag} ${result.rolledBack ? '0%로 자동 롤백' : `${result.percent}% 롤아웃 완료`}`);
  });
}

module.exports = { inCanary, runRollout, httpHealthy };
