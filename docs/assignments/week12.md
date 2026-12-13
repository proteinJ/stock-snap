# 12주차 과제: Shift-Left 테스트

테스트 대상은 `packages/flags`입니다. 사이트에서 쓰는 Feature Flag와 A/B 테스트 함수를 모은 작은 npm 패키지입니다.
용어와 방식은 강의자료 week12 "Shift Left Testing"을 따랐고, 아래 (p.N)은 그 슬라이드의 쪽 번호입니다.

## 1. 단위 테스트 커버리지 80% 이상 + CI 자동 실행

| 항목 | 위치 |
|---|---|
| 테스트 코드 (Jest, 27개) | [`packages/flags/index.test.js`](../../packages/flags/index.test.js) |
| 커버리지 기준 80% | [`packages/flags/package.json`](../../packages/flags/package.json)의 `jest.coverageThreshold` |
| CI 워크플로 | [`.github/workflows/test.yml`](../../.github/workflows/test.yml) |
| CI 실행 결과 | https://github.com/proteinJ/stock-snap/actions/workflows/test.yml |
| Python 쪽 (`scripts/`) | [`tests/test_dora_coverage.py`](../../tests/test_dora_coverage.py) 등 pytest 57개, [`reusable-test.yml`](../../.github/workflows/reusable-test.yml)에서 `pytest --cov=scripts --cov-fail-under=80`으로 80% 미만이면 CI 실패. 커버리지 98% |

- 구현 `index.js` 옆에 테스트 `index.test.js`를 두고, `describe`로 묶어 `test`로 케이스를 씁니다(p.10).
- 테스트 이름은 시나리오와 기대 결과가 드러나는 문장으로 쓰고, 단계가 나뉘는 테스트는 Arrange / Act / Assert 주석으로 구분했습니다(p.33 AAA 패턴, 명확한 이름).
- `package.json`에 `"test": "jest"`, `"test:coverage": "jest --coverage"` 스크립트와 `coverageThreshold`(branches, functions, lines, statements 모두 80)를 넣었습니다(p.32).
- `test.yml`은 main 브랜치의 `push`와 `pull_request`에서 실행됩니다(p.23). 순서는 Setup Node.js → Install dependencies(`npm ci`) → `npm run test:coverage`입니다.
- 커버리지가 80% 아래면 Jest가 실패해서 CI도 실패합니다(p.26 품질 게이트).

로컬에서 확인하는 방법:

```bash
cd packages/flags
npm ci
npm run test:coverage
```

```
----------|---------|----------|---------|---------|-------------------
File      | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s
----------|---------|----------|---------|---------|-------------------
All files |     100 |      100 |     100 |     100 |
 index.js |     100 |      100 |     100 |     100 |
----------|---------|----------|---------|---------|-------------------
Tests:       27 passed, 27 total
```

브라우저에서만 실행되는 전역 등록 분기 한 줄은 Node에서 실행할 수 없어서 측정에서 뺐습니다(`istanbul ignore`).

## 2. TDD(Red-Green-Refactor)로 핵심 기능 5개 이상 구현

사이클은 강의자료 p.28의 세 단계를 따랐습니다.

| 단계 | 강의자료 설명 (p.28) | 이 저장소에서 한 일 |
|---|---|---|
| RED | 실패하는 테스트 작성. 아직 구현체가 없으므로 테스트가 실패함을 확인 | 테스트만 추가하고 `npm test`가 실패하는 상태로 커밋 |
| GREEN | 테스트를 통과하기 위한 최소한의 코드 작성 | 그 테스트를 통과시키는 구현만 추가해서 커밋 |
| REFACTOR | 기능 변경 없이 구조만 개선, 테스트는 계속 통과 | 구현을 정리하고 테스트가 그대로 통과하는지 확인 후 커밋 |

기능 6개를 이 순서로 만들었습니다. 커밋 이력은 https://github.com/proteinJ/stock-snap/commits/main/packages/flags 에서 볼 수 있습니다.

| 기능 | RED 커밋 | GREEN 커밋 |
|---|---|---|
| `hashUserId` 사용자 ID를 0-99로 해싱 | test(flags): hashUserId 실패하는 테스트 작성 (RED) | feat(flags): hashUserId 최소 구현으로 테스트 통과 (GREEN) |
| `envOverride` 환경 변수로 플래그 켜고 끄기 | test(flags): envOverride 실패하는 테스트 작성 (RED) | feat(flags): envOverride 최소 구현으로 테스트 통과 (GREEN) |
| `isTargeted` 대상 사용자 판정 | test(flags): isTargeted 실패하는 테스트 작성 (RED) | feat(flags): isTargeted 최소 구현으로 테스트 통과 (GREEN) |
| `isEnabled` 플래그 판정 | test(flags): isEnabled 실패하는 테스트 작성 (RED) | feat(flags): isEnabled 최소 구현으로 테스트 통과 (GREEN) |
| `getVariant` A/B variant 할당 | test(flags): getVariant 실패하는 테스트 작성 (RED) | feat(flags): getVariant 최소 구현으로 테스트 통과 (GREEN) |
| `createAnalytics` 이벤트 기록 | test(flags): createAnalytics 실패하는 테스트 작성 (RED) | feat(flags): createAnalytics 최소 구현으로 테스트 통과 (GREEN) |

- REFACTOR: `isEnabled`는 GREEN에서 중첩 if로 일단 통과시킨 뒤, `refactor(flags): isEnabled의 중첩 if를 early return으로 정리 (REFACTOR)` 커밋에서 구조만 바꿨습니다.
- 첫 RED 커밋에는 `index.js`가 아예 없어서 `Cannot find module './index'`로 실패합니다. 그 뒤 RED 커밋들은 `... is not a function`으로 실패합니다.
- 버그 수정도 같은 순서로 했습니다. 숫자 사용자 ID가 모두 0으로 해싱되는 문제를 테스트로 먼저 재현하고(RED) 고쳤습니다(GREEN). 이 수정이 패키지 1.0.1입니다.
- 커밋을 하나씩 체크아웃해서 `npm test`를 돌리면 실패 → 통과 순서를 확인할 수 있습니다.

## 3. 선택 과제: Playwright E2E와 레거시 테스트 보강

| 항목 | 위치 |
|---|---|
| E2E 시나리오 1개 | [`e2e/recommendation.spec.js`](../../e2e/recommendation.spec.js) |
| 설정 (실패 시 스크린샷) | [`e2e/playwright.config.js`](../../e2e/playwright.config.js)의 `screenshot: 'only-on-failure'` |
| CI 워크플로 | [`.github/workflows/e2e.yml`](../../.github/workflows/e2e.yml) |
| 실행 결과 | https://github.com/proteinJ/stock-snap/actions/workflows/e2e.yml |

- 시나리오: 베타 참여자(`?user=proteinj`)가 사이트를 열면 베타 카드와 variant B 화면이 보이고, "근거 자세히 보기"를 누르면 근거가 펼쳐지며 `experiment_viewed`, `experiment_converted` 이벤트가 순서대로 남는지 확인합니다.
- 실패하면 Playwright가 `e2e/test-results/`에 스크린샷을 남기고, 워크플로의 `if: failure()` 단계가 `playwright-screenshots` 아티팩트로 올립니다. 로컬에서 버튼 이름을 일부러 틀리게 바꿔 실패시켜서 스크린샷 파일이 생기는 것을 확인했습니다.
- 레거시 테스트 보강: 기존 Python 코드(`scripts/dora.py`)에 테스트를 추가해 커버리지를 42%에서 98%로 올렸습니다([`tests/test_dora_coverage.py`](../../tests/test_dora_coverage.py)). 리팩토링은 하지 않았습니다.

## 4. 강의자료와 다르게 한 것

- 커밋 타입은 RED=`test`, GREEN=`feat`(버그 수정은 `fix`), REFACTOR=`refactor`로 정했습니다(p.34).
- 브라우저와 Node에서 같은 파일을 쓰려고 `require`/`module.exports`를 썼고, Node는 22를 씁니다.

## 제출 URL

- https://github.com/proteinJ/stock-snap/blob/main/docs/assignments/week12.md
