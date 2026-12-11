# 11주차 과제: Feature Flags와 A/B 테스트

사이트(`site/`)에 Feature Flag 3개와 A/B 테스트 1개를 넣었습니다. 판정 함수는 `packages/flags` 패키지에 있고, 사이트는 그 파일의 사본(`site/flags.js`)을 불러 씁니다.
용어와 방식은 강의자료 week10 "Feature Flags Lifecycle"을 따랐고, 아래 (p.N)은 그 슬라이드의 쪽 번호입니다.

## 1. Feature Flag 3개 (유형별 1개씩)

강의자료의 4가지 플래그 유형(p.7 Release, Experiment, Ops, Permission)에 맞춰 하나씩 만들었습니다. Experiment Flag는 2번의 A/B 테스트입니다.

| 플래그 | 유형 | 토글 기준 | 기본값 | 화면 변화 | 수명 |
|---|---|---|---|---|---|
| `show-scorecard` | Release Flag (p.8) | 환경 변수 `FEATURE_SHOW_SCORECARD` | 꺼짐 | 아직 완성하지 않은 "추천 성적표" 카드를 숨긴 채 배포, 켜면 공개 | 단기. 공개가 끝나면 플래그 제거 |
| `enable-recommendation` | Ops Flag (p.10) | 환경 변수 `FEATURE_ENABLE_RECOMMENDATION` | 켜짐 | 킬 스위치. `false`면 추천 카드를 내리고 중단 안내를 띄움 | 장기. 계속 유지 |
| `show-beta-watchlist` | Permission Flag (p.11) | 대상 사용자 목록(`proteinj`, `tester01`) | 꺼짐 | 베타 참여자에게만 "관심 종목(베타)" 카드 | 장기. 계속 유지 |

- 이름은 kebab-case에 `show-`, `enable-` 같은 동사를 붙였고, 실험은 `experiment-`로 시작합니다(p.28 명명 규칙).
- 환경 변수는 강의자료의 `process.env.FEATURE_NEW_UI === 'true'` 방식대로 `FEATURE_` + 플래그 이름이고, 값이 `'true'`/`'false'`일 때만 적용합니다(p.13).
- 판정 순서는 환경 변수 > 대상 사용자 > 설정의 `enabled` 값입니다. 그래서 대상 사용자에게 열어 둔 기능도 환경 변수 `false`로 끌 수 있습니다.
- 플래그가 켜졌을 때와 꺼졌을 때를 각각 테스트했습니다(p.31, `index.test.js`의 `isEnabled`).

| 항목 | 위치 |
|---|---|
| 플래그 코드 | [`packages/flags/index.js`](../../packages/flags/index.js)의 `isEnabled`, `envOverride`, `isTargeted` |
| 롤아웃 설정 | [`site/flags.config.js`](../../site/flags.config.js) (플래그와 실험 정의를 이 파일에 모음) |
| 화면 적용 | [`site/index.html`](../../site/index.html) 아래쪽 스크립트 |
| 환경 변수 | [`site/env.js`](../../site/env.js), [`deploy.yml`](../../.github/workflows/deploy.yml)의 `Inject feature flag env` 단계 |

정적 사이트라서 환경 변수는 배포할 때 파일로 넣습니다. 저장소 Settings > Secrets and variables > Actions > Variables에 `FEATURE_SHOW_SCORECARD=true`를 넣고 deploy 워크플로를 실행하면, 워크플로가 `FEATURE_`로 시작하는 변수를 `site/env.js`에 써넣고 배포합니다.
환경 변수 방식은 값을 바꾸려면 재배포가 필요하다는 제약이 있습니다(p.13). 그래서 여기 Ops Flag도 끄려면 deploy 워크플로를 다시 돌려야 합니다.

## 2. A/B 테스트 (variant 2개)

실험 `experiment-reason-preview` (Experiment Flag, p.9): 추천 카드에 근거를 미리 보여 주면 근거 보기 클릭이 늘어나는지 봅니다.

| variant | 화면 |
|---|---|
| A (대조군) | "추천 근거 보기" 버튼만 보임 |
| B (실험군) | 근거 한 줄 미리 보기 + "근거 자세히 보기" 버튼 |

- 사용자 할당 일관성(p.21): 랜덤 대신 사용자 ID를 해싱해서(`hashUserId`, 0-99) 누적 가중치 `[50, 50]` 범위로 variant를 정합니다(`getVariant`). 저장하지 않아도 같은 사용자는 항상 같은 variant를 받습니다. 예를 들어 `someone`은 A, `proteinj`는 B입니다. 테스트에서 같은 사용자 20번 호출과 1000명 분포(40~60%)를 확인합니다.
- 이벤트 추적(p.22, p.38): 실험 화면이 보이면 노출 이벤트 `experiment_viewed`, 버튼을 누르면 목표 달성 이벤트 `experiment_converted`를 `analytics.track`으로 기록합니다. 서버가 없어서 콘솔에 찍고 브라우저 localStorage의 `stock-snap-events`에 쌓습니다.

```json
{ "event": "experiment_converted", "timestamp": 1796994845120, "experiment": "experiment-reason-preview", "variant": "B", "userId": "proteinj" }
```

같은 함수를 Node에서도 쓸 수 있습니다(`require('./packages/flags')`, `require('./site/flags.config.js')`). 실험을 운영한 로그와 결과 분석(p.23의 전환율, 개선율)은 13주차 과제에서 다룹니다.

## 3. 확인 방법

```bash
python3 -m http.server 8000 --directory site
```

- http://localhost:8000/?user=proteinj : 대상 사용자라서 "관심 종목(베타)" 카드가 보이고, variant B 화면이 나옵니다.
- http://localhost:8000/?user=someone : 베타 카드가 없고, variant A 화면이 나옵니다.
- `site/env.js`를 `window.FEATURE_ENV = { FEATURE_SHOW_SCORECARD: 'true', FEATURE_ENABLE_RECOMMENDATION: 'false' };`로 바꾸고 새로 고치면 성적표 카드가 나타나고, 추천 카드 대신 중단 안내가 뜹니다.
- 페이지 맨 아래 "플래그 상태"를 펼치면 사용자 ID, 플래그 값, variant, 쌓인 이벤트 수가 보입니다.
- `?user=`를 안 붙이면 임의 ID(`anon-...`)를 만들어 브라우저에 저장하고 계속 씁니다.

## 4. 강의자료에 없어서 정한 것, 다르게 한 것

- 목표 달성 이벤트의 이름 `experiment_converted`는 직접 정했습니다. 강의자료에는 노출 이벤트 이름(`experiment_viewed`)만 있습니다.
- 환경 변수 > 대상 사용자 > `enabled` 순서도 직접 정했습니다. 강의자료에는 방식별 예제만 있고 섞어 쓸 때의 순서는 없습니다.
- 네 번째 유형은 슬라이드 표기대로 Permission Flag라고 썼습니다. 시험 공지의 용어 목록에는 Permissioning Flag로 적혀 있습니다.
- 강의자료의 `FeatureFlags`, `ABTest` 클래스(p.14, p.21) 대신 설정을 인자로 받는 함수로 만들었습니다. 해시 식과 누적 가중치 계산은 슬라이드와 같고, 숫자 ID도 해싱되도록 문자열 변환만 더했습니다(1.0.1).
- 강의자료 과제는 React/Vue 컴포넌트에서 쓰는 것인데(p.37), 이 사이트는 정적 HTML이라 플래그 이름과 같은 id의 영역을 보이거나 숨기는 방식으로 적용했습니다.
- 롤아웃 비율(p.14), Canary·Ring 배포(p.25~26), 플래그 관리 플랫폼 연동(p.15~16)은 선택 과제라서 하지 않았습니다.
