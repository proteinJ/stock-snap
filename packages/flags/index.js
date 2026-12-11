'use strict';

// 사용자 ID를 0-99 사이 정수로 해싱한다. 같은 ID는 항상 같은 값이 나온다
function hashUserId(userId) {
  let hash = 0;
  for (let i = 0; i < userId.length; i++) {
    hash = ((hash << 5) - hash) + userId.charCodeAt(i);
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

module.exports = {
  hashUserId,
  envOverride,
};
