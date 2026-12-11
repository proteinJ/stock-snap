'use strict';

// events.jsonl에서 variant별 핵심 지표를 계산해 results.md를 만든다.
// 실행: node experiments/week13-ab/analyze.js

const fs = require('fs');
const path = require('path');
const { START, DAY } = require('./simulate');

// M2 근거 펼침률 = experiment_converted ÷ experiment_viewed (PRD 05의 expand_reason ÷ view_recommendations)
function summarize(events) {
  const result = {};
  for (const event of events) {
    const row = result[event.variant] || (result[event.variant] = { users: new Set(), views: 0, conversions: 0 });
    row.users.add(event.userId);
    if (event.event === 'experiment_viewed') row.views += 1;
    if (event.event === 'experiment_converted') row.conversions += 1;
  }
  for (const row of Object.values(result)) {
    row.users = row.users.size;
    row.rate = row.views === 0 ? null : row.conversions / row.views;
  }
  return result;
}

// 개선율(Lift) = ((B - A) / A) * 100. A가 0이거나 한쪽에 노출이 없으면 계산하지 않는다
function lift(a, b) {
  if (!a || !b || !a.rate || b.rate === null) return null;
  return ((b.rate - a.rate) / a.rate) * 100;
}

// 사용자마다 받은 variant 목록. 할당이 일관되면 모두 1개씩이다
function variantsByUser(events) {
  const result = {};
  for (const event of events) {
    if (!result[event.userId]) result[event.userId] = [];
    if (!result[event.userId].includes(event.variant)) result[event.userId].push(event.variant);
  }
  return result;
}

function weekOf(timestamp) {
  return Math.floor((timestamp - START) / (7 * DAY)) + 1;
}

const percent = (rate) => (rate === null || rate === undefined ? '-' : `${(rate * 100).toFixed(1)}%`);

function metricRows(label, summary) {
  return ['A', 'B'].map((variant) => {
    const row = summary[variant] || { users: 0, views: 0, conversions: 0, rate: null };
    return `| ${label} | ${variant} | ${row.users} | ${row.views} | ${row.conversions} | ${percent(row.rate)} |`;
  });
}

function report(events) {
  const total = summarize(events);
  const liftValue = lift(total.A, total.B);
  const byUser = variantsByUser(events);
  const consistent = Object.values(byUser).every((variants) => variants.length === 1);
  const views = events.filter((event) => event.event === 'experiment_viewed').length;

  const lines = [
    '실사용자 없음, LLM 페르소나 시뮬레이션. 이 표는 `analyze.js`가 `events.jsonl`에서 만든 것이고 실제 사용 기록이 아니다.',
    '',
    '# A/B 시뮬레이션 결과 (experiment-reason-preview)',
    '',
    '## variant별 핵심 지표 (M2 근거 펼침률 = 펼침 ÷ 노출)',
    '',
    '| 기간 | variant | 사용자 | 노출 (experiment_viewed) | 펼침 (experiment_converted) | M2 |',
    '|---|---|---|---|---|---|',
    ...metricRows('전체 14일', total),
    ...metricRows('1주차', summarize(events.filter((event) => weekOf(event.timestamp) === 1))),
    ...metricRows('2주차', summarize(events.filter((event) => weekOf(event.timestamp) === 2))),
    '',
    `- 개선율(Lift) = ((B - A) / A) × 100 = ${liftValue === null ? '계산 불가' : `${liftValue.toFixed(1)}%`}`,
    `- 추천 카드 노출 합계 ${views}회. PRD의 판정 조건은 30회 이상이다 (${views >= 30 ? '충족' : '미달'})`,
    '',
    '## 사용자별 할당과 행동',
    '',
    '| 페르소나 | 사용자 ID | variant | 노출 | 펼침 |',
    '|---|---|---|---|---|',
  ];

  const personas = {};
  for (const event of events) {
    const row = personas[event.persona] || (personas[event.persona] = { userId: event.userId, views: 0, conversions: 0 });
    if (event.event === 'experiment_viewed') row.views += 1;
    if (event.event === 'experiment_converted') row.conversions += 1;
  }
  for (const persona of Object.keys(personas).sort()) {
    const row = personas[persona];
    lines.push(`| ${persona} | ${row.userId} | ${byUser[row.userId].join(', ')} | ${row.views} | ${row.conversions} |`);
  }
  lines.push(
    '',
    `- 할당 일관성: 로그에 나온 사용자 ${Object.keys(byUser).length}명 모두 14일 동안 variant가 ${consistent ? '하나뿐이다 (일관됨)' : '바뀐 적이 있다 (일관되지 않음)'}`,
    ''
  );
  return lines.join('\n');
}

if (require.main === module) {
  const text = fs.readFileSync(path.join(__dirname, 'events.jsonl'), 'utf8');
  const events = text.trim().split('\n').map((line) => JSON.parse(line));
  fs.writeFileSync(path.join(__dirname, 'results.md'), report(events));
  console.log(`results.md: 이벤트 ${events.length}건 분석`);
}

module.exports = { summarize, lift, variantsByUser, weekOf, report };
