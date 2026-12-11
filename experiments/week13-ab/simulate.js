'use strict';

// 실사용자가 없어서 LLM 페르소나 10명의 14일치 방문을 시뮬레이션한다. 여기서 나온 로그는 실제 사용 기록이 아니다.
// 실행: node experiments/week13-ab/simulate.js  →  events.jsonl

const fs = require('fs');
const path = require('path');
const flags = require('../../packages/flags');
const config = require('../../site/flags.config.js');
const personas = require('./personas');

const EXPERIMENT = 'experiment-reason-preview';
const SEED = 20270111;
const HOUR = 60 * 60 * 1000;
const DAY = 24 * HOUR;
// 시각은 실제 날짜가 아니라 실험 1일차(월요일) 0시부터의 경과 시간이다

// 시드가 같으면 항상 같은 난수열을 내는 생성기 (mulberry32)
function createRandom(seed) {
  let state = seed >>> 0;
  return function random() {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// 가정 1: 평일 하루에 방문할 확률. 1주차는 "5일 중 며칠 열겠다"는 응답, 2주차는 거기에 재방문 의향을 곱한다
function visitProbability(persona, week) {
  const firstWeek = Math.max(persona.daysDisclosure, persona.daysChart) / 5;
  if (week === 1) return firstWeek;
  return firstWeek * ((persona.returnNextWeek - 1) / 4);
}

// 가정 2: 추천 카드를 봤을 때 근거를 펼칠 확률. 근거·출처를 문제 삼은 사람일수록 높게 잡았다.
// variant에 따른 차이는 응답에서 알 수 없어서 넣지 않았다 (B의 효과 0)
function clickProbability(persona) {
  return 0.2 + 0.2 * persona.evidenceConcerns;
}

function simulate() {
  const random = createRandom(SEED);
  const analytics = flags.createAnalytics();

  // 사이트(site/index.html)가 처음 온 브라우저에 붙이는 것과 같은 형식의 ID
  const users = personas.map((persona) => {
    let suffix = '';
    for (let i = 0; i < 8; i++) suffix += Math.floor(random() * 36).toString(36);
    return { ...persona, userId: `anon-${suffix}` };
  });

  for (let day = 0; day < 14; day++) {
    if (day % 7 >= 5) continue; // 주말에는 갱신이 없어 방문하지 않는다고 본다
    const week = day < 7 ? 1 : 2;
    for (const user of users) {
      if (random() >= visitProbability(user, week)) continue;

      // 사이트와 똑같이 방문할 때마다 variant를 다시 계산한다
      const variant = flags.getVariant(config.experiments, EXPERIMENT, user.userId);
      const props = { experiment: EXPERIMENT, variant, userId: user.userId, persona: user.id, simulated: true };
      const elapsedMs = day * DAY + 17 * HOUR + Math.floor(random() * 5 * HOUR);
      // createAnalytics가 붙이는 현재 시각은 지우고 일차와 경과 시간만 남긴다
      const when = { timestamp: undefined, day: day + 1 };

      analytics.track('experiment_viewed', { ...props, ...when, elapsedMs });
      if (random() < clickProbability(user)) {
        analytics.track('experiment_converted', { ...props, ...when, elapsedMs: elapsedMs + 5000 + Math.floor(random() * 55000) });
      }
    }
  }

  const events = analytics.events.slice().sort((a, b) => a.elapsedMs - b.elapsedMs);
  return { users, events };
}

function toJsonl(events) {
  return events.map((event) => JSON.stringify(event)).join('\n') + '\n';
}

if (require.main === module) {
  const { events } = simulate();
  fs.writeFileSync(path.join(__dirname, 'events.jsonl'), toJsonl(events));
  console.log(`events.jsonl: ${events.length}건`);
}

module.exports = { simulate, toJsonl, visitProbability, clickProbability, EXPERIMENT };
