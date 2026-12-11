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

module.exports = {
  hashUserId,
  envOverride,
  isTargeted,
  isEnabled,
};
