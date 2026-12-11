// 롤아웃 설정: 사이트의 Feature Flag와 A/B 실험 정의를 이 파일 한 곳에 모은다.
// 판정 순서는 환경 변수(env.js의 FEATURE_*) > 대상 사용자(users) > enabled 값이다.
const FLAG_CONFIG = {
  flags: {
    // Release Flag: 아직 완성하지 않은 추천 성적표를 숨긴 채로 배포한다.
    // FEATURE_SHOW_SCORECARD=true로 공개하고, 공개가 끝나면 이 플래그를 지운다
    'show-scorecard': { type: 'release', enabled: false },
    // Ops Flag: 추천 카드 킬 스위치. 문제가 생기면 FEATURE_ENABLE_RECOMMENDATION=false로 끈다
    'enable-recommendation': { type: 'ops', enabled: true },
    // Permission Flag: 베타 프로그램 참여자에게만 보여 준다
    'show-beta-watchlist': { type: 'permission', enabled: false, users: ['proteinj', 'tester01'] },
  },
  experiments: {
    // Experiment Flag: 추천 근거를 미리 보여 주면(B) 근거 보기 클릭이 늘어나는지 본다
    'experiment-reason-preview': { variants: ['A', 'B'], weights: [50, 50] },
  },
};

// Node 스크립트에서도 require로 같은 설정을 읽는다
if (typeof module !== 'undefined' && module.exports) {
  module.exports = FLAG_CONFIG;
}
