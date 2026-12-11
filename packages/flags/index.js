'use strict';

// 사용자 ID를 0-99 사이 정수로 해싱한다. 같은 ID는 항상 같은 값이 나온다
function hashUserId(userId) {
  let hash = 0;
  for (let i = 0; i < userId.length; i++) {
    hash = ((hash << 5) - hash) + userId.charCodeAt(i);
  }
  return Math.abs(hash % 100);
}

module.exports = {
  hashUserId,
};
