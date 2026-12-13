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
지금 저장소 변수에 `FEATURE_SHOW_SCORECARD=true`를 넣어 둔 상태라 https://proteinj.github.io/stock-snap/ 에 성적표 카드가 보입니다([배포 실행](https://github.com/proteinJ/stock-snap/actions/runs/49118400228)).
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

## 4. 선택 과제: Canary 롤아웃과 자동 롤백

| 항목 | 위치 |
|---|---|
| 롤아웃 설정 (플래그, 단계 1 → 10 → 50 → 100%) | [`experiments/week11-canary/rollout.json`](../../experiments/week11-canary/rollout.json) |
| 대상 판정과 롤아웃·롤백 로직 | [`experiments/week11-canary/canary.js`](../../experiments/week11-canary/canary.js) |
| 시나리오 검사 5개 | [`experiments/week11-canary/canary.test.js`](../../experiments/week11-canary/canary.test.js) |
| 실행 워크플로 | [`.github/workflows/canary.yml`](../../.github/workflows/canary.yml) (수동 실행) |
| 실행 결과 | https://github.com/proteinJ/stock-snap/actions/runs/49122162657 (실행 요약에 단계별 표) |

- 대상 판정은 A/B와 같은 `hashUserId`(0-99)를 씁니다. 해시가 비율보다 작으면 대상이라서, 비율을 올려도 먼저 들어온 사용자는 계속 대상입니다.
- 단계마다 `/api/health`를 호출해서 200과 `status: ok`가 아니면 그 자리에서 멈추고 0%로 되돌립니다.
- 워크플로는 정상 엔드포인트(100%까지 진행)와 없는 엔드포인트(1%에서 롤백) 두 경우를 돌려 결과 표를 실행 요약에 남깁니다.
- 실제 트래픽을 나누는 것은 아니고 시나리오 검증입니다. 사이트의 플래그 판정(`isEnabled`)에는 비율을 연결하지 않았습니다.

## 5. 강의자료와 다르게 한 것

- 목표 달성 이벤트 이름 `experiment_converted`와 판정 순서(환경 변수 > 대상 사용자 > `enabled`)는 강의자료에 없어서 정했습니다.
- 정적 HTML 사이트라서 React 컴포넌트(p.37) 대신 플래그 이름과 같은 id의 영역을 보이거나 숨깁니다.

## 제출 URL

- https://github.com/proteinJ/stock-snap/blob/main/docs/assignments/week11.md
