'use strict';

// 사용자 ID를 0-99 사이 정수로 해싱한다. 같은 ID는 항상 같은 값이 나온다
function hashUserId(userId) {
  // 숫자 ID는 length가 없어서 전부 0이 되므로 문자열로 바꿔서 해싱한다
  const id = String(userId);
  let hash = 0;
  for (let i = 0; i < id.length; i++) {
    hash = ((hash << 5) - hash) + id.charCodeAt(i);
  }
  return Math.abs(hash % 100);
}

// 플래그 'show-scorecard'는 환경 변수 FEATURE_SHOW_SCORECARD로 켜고 끈다. 값이 없으면 undefined
function envOverride(flagName, env = {}) {
  const value = env[`FEATURE_${flagName.toUpperCase().replace(/-/g, '_')}`];
  if (value === 'true') return true;
  if (value === 'false') return false;
  return undefined;
}

// 사용자 ID가 플래그의 users 목록에 있는지 본다 (Permission Flag)
function isTargeted(flag, userId) {
  return Boolean(userId) && (flag.users || []).includes(userId);
}

// 판정 순서: 환경 변수 > 대상 사용자 > 설정의 enabled 값
function isEnabled(flags, flagName, { userId, env } = {}) {
  const flag = flags[flagName];
  if (!flag) return false;
  const override = envOverride(flagName, env);
  if (override !== undefined) return override;
  return isTargeted(flag, userId) || flag.enabled === true;
}

// 해시 값(0-99)이 누적 가중치 범위 안에 드는 variant를 고른다. 같은 사용자는 항상 같은 variant를 받는다
function getVariant(experiments, experimentName, userId) {
  const exp = experiments[experimentName];
  if (!exp) return 'A';
  const hash = hashUserId(userId);
  let cumulative = 0;
  for (let i = 0; i < exp.variants.length; i++) {
    cumulative += exp.weights[i];
    if (hash < cumulative) return exp.variants[i];
  }
  return exp.variants[0];
}

// analytics.track('experiment_viewed', { ... })로 이벤트를 기록한다. sink가 있으면 저장(localStorage, 파일 등)을 맡긴다
function createAnalytics(sink) {
  const events = [];
  function track(event, props = {}) {
    const record = { event, timestamp: Date.now(), ...props };
    events.push(record);
    if (sink) sink(record);
    return record;
  }
  return { track, events };
}

const api = {
  hashUserId,
  envOverride,
  isTargeted,
  isEnabled,
  getVariant,
  createAnalytics,
};

// Node에서는 require로, 브라우저에서는 <script>로 불러 쓴다
/* istanbul ignore else: 브라우저 쪽 분기는 Jest(Node)에서 실행되지 않는다 */
if (typeof module !== 'undefined' && module.exports) {
  module.exports = api;
} else {
  globalThis.StockSnapFlags = api;
}
