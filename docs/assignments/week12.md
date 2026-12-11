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

## 3. 강의자료에 없어서 정한 것, 다르게 한 것

- 강의자료에는 "Git 커밋 메시지에 TDD 단계 명시 (feat/test/refactor)"라고만 있고(p.34), 어느 타입이 어느 단계인지는 없습니다. 그래서 RED는 `test`, GREEN은 `feat`(버그 수정은 `fix`), REFACTOR는 `refactor`로 쓰고 제목 끝에 단계를 괄호로 적었습니다.
- 강의자료의 TDD 실습은 Todo App의 CRUD 기능 5개입니다(p.34). Canvas 과제 문구가 "핵심 기능 5개 이상"이라서 이 프로젝트에 필요한 플래그 함수 6개로 했습니다.
- 강의자료 예제는 `import`/`export`를 쓰는데, 이 패키지는 `require`/`module.exports`로 썼습니다. 같은 파일을 브라우저 `<script>`와 Node 양쪽에서 쓰고, Jest를 Babel 설정 없이 돌리려고 그렇게 했습니다.
- 워크플로의 Node 버전은 강의자료의 `'20'`(p.23) 대신 수업 실습 환경으로 공지된 22를, `actions/checkout`은 저장소의 다른 워크플로와 같은 버전을 썼습니다.
- 강의자료의 CI 순서에는 린트가 먼저 있습니다(p.23). JS 린터는 넣지 않았고, 린트는 기존 `ci.yml`의 `ruff`(Python)만 있습니다.
- 테스트는 전부 단위 테스트입니다. 통합 테스트와 E2E 테스트(p.6의 70/20/10 비율)는 선택 과제라서 하지 않았습니다.
