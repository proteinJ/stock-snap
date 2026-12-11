# @proteinj/stock-snap-flags

Stock Snap 사이트에서 쓰는 Feature Flag와 A/B 테스트 함수 모음입니다. 의존성이 없고 Node와 브라우저에서 같은 파일을 씁니다.

## 설치

GitHub Packages에 올라가 있어서 `.npmrc`에 레지스트리를 적어야 합니다.

```
@proteinj:registry=https://npm.pkg.github.com
```

```bash
npm install @proteinj/stock-snap-flags
```

## 사용

```js
const { isEnabled, getVariant, createAnalytics } = require('@proteinj/stock-snap-flags');

const flags = { 'show-beta-watchlist': { enabled: false, users: ['proteinj'] } };
isEnabled(flags, 'show-beta-watchlist', { userId: 'proteinj', env: process.env }); // true

const experiments = { 'experiment-reason-preview': { variants: ['A', 'B'], weights: [50, 50] } };
const variant = getVariant(experiments, 'experiment-reason-preview', 'user-1');

const analytics = createAnalytics();
analytics.track('experiment_viewed', { experiment: 'experiment-reason-preview', variant, userId: 'user-1' });
```

| 함수 | 하는 일 |
|---|---|
| `isEnabled(flags, flagName, { userId, env })` | 환경 변수 > 대상 사용자 > `enabled` 값 순서로 플래그를 판정 |
| `envOverride(flagName, env)` | 환경 변수 `FEATURE_<FLAG_NAME>`이 `'true'`/`'false'`인지 읽음 |
| `isTargeted(flag, userId)` | 사용자가 플래그의 `users` 목록에 있는지 확인 |
| `hashUserId(userId)` | 사용자 ID를 0-99 사이 정수로 해싱 |
| `getVariant(experiments, experimentName, userId)` | 해시 값과 누적 가중치로 variant 할당 (같은 사용자는 항상 같은 variant) |
| `createAnalytics(sink)` | `track(event, props)`로 이벤트를 기록하고 sink 함수로 넘김 |

## 테스트

```bash
npm ci
npm test                 # jest
npm run test:coverage    # jest --coverage, 80% 미만이면 실패
```

커버리지 리포트 (`npm run test:coverage`):

```
----------|---------|----------|---------|---------|-------------------
File      | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s
----------|---------|----------|---------|---------|-------------------
All files |     100 |      100 |     100 |     100 |
 index.js |     100 |      100 |     100 |     100 |
----------|---------|----------|---------|---------|-------------------
```
