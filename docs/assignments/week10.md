# 10주차 과제: 배포 자동화

괄호 안의 `p.N`은 10주차 강의자료(Deploying to Any Platform)의 슬라이드 번호입니다.

## ① 프런트엔드 자동 배포와 PR 프리뷰

| 항목 | 위치 | 내용 |
|---|---|---|
| GitHub Pages 자동 배포 | [`.github/workflows/deploy.yml`](../../.github/workflows/deploy.yml) | 기존 구성. main 푸시에서 Build → Test → Deploy |
| Vercel 자동 배포 | [`vercel.json`](../../vercel.json) | Git 연동으로 main 푸시마다 Production 배포 |
| PR 프리뷰 | Vercel Git 연동 | PR마다 Preview 배포가 만들어지고 PR에 주소가 댓글로 달림 |

- Pages 워크플로는 강의자료(p.6)의 구성을 따릅니다: main 푸시·수동 트리거, `pages: write`·`id-token: write` 권한, `concurrency`, Build Job과 Deploy Job 분리.
- Vercel은 강의의 실습 과제 2(p.32–36)처럼 저장소를 import해서 PR 프리뷰와 Production 배포를 받습니다. Actions + Secrets 방식(p.10)과의 차이와 연결 절차는 [`docs/deploy/vercel.md`](../deploy/vercel.md)에 있습니다.

- Pages URL: https://proteinj.github.io/stock-snap/
- Vercel Production URL: https://stock-snap-pi.vercel.app/
- 프리뷰가 달린 PR URL: https://github.com/proteinJ/stock-snap/pull/49 (Vercel 봇 댓글과 `Vercel` 체크에 Preview 배포가 표시됨. Preview 주소는 Vercel 기본 설정인 Deployment Protection 때문에 로그인해야 열림)

## ② Docker 기반 배포 파이프라인 전략

[`docs/deploy/docker-strategy.md`](../deploy/docker-strategy.md)

강의자료의 Docker 배포 파이프라인(p.18), 환경별 배포(p.26), 무중단 배포 3전략(p.27–30), Health Check & Rollback(p.31)을 이 프로젝트에 맞춰 정리했습니다.
무중단 배포는 Blue-Green을 골랐습니다. 이미지 빌드·푸시([`docker.yml`](../../.github/workflows/docker.yml))까지 구현했고 컨테이너 배포와 Auto Rollback은 설계만 했습니다.

## ③ 외부 클라우드 서버리스 배포 자동화와 헬스체크/모니터링

플랫폼은 Vercel입니다.

| 항목 | 위치 | 내용 |
|---|---|---|
| 서버리스 함수 | [`api/health.js`](../../api/health.js) | `GET /api/health`가 상태, 버전(커밋 SHA), 시각을 JSON으로 반환 |
| 배포 자동화 | Vercel Git 연동 + `vercel.json` | 푸시하면 사이트와 함수가 같이 배포됨 |
| 헬스체크/모니터링 | [`.github/workflows/healthcheck.yml`](../../.github/workflows/healthcheck.yml) | 매시 17분·47분과 수동 실행. 강의자료(p.31)처럼 `curl`로 30회(5분간) 확인하고, 끝까지 실패하면 `if: failure()`로 `incident` 이슈 생성 |

자동 롤백은 넣지 않았습니다. 배포를 Vercel이 하기 때문에 워크플로에 되돌릴 배포 단계가 없어서, 실패하면 `incident` 이슈로 알리는 데까지만 합니다.

확인 방법:

```bash
curl -s https://stock-snap-pi.vercel.app/api/health
gh workflow run healthcheck.yml
gh run list --workflow healthcheck.yml --limit 3
```

- 헬스체크 응답 (2026-12-13):

```text
$ curl -s https://stock-snap-pi.vercel.app/api/health
{"status":"ok","version":"e84230680b7c45420b8e790d7289a9e475b9f3ed","time":"2026-12-13T04:38:43.435Z"}
```

- healthcheck 실행 URL: https://github.com/proteinJ/stock-snap/actions/runs/49067555033, https://github.com/proteinJ/stock-snap/actions/runs/49120990534 (둘 다 수동 실행)
- 스케줄 실행: 이 문서를 쓰는 시점(2026-12-13 23:50)에는 첫 자동 실행을 기다리는 중입니다. 스케줄(`17,47 * * * *`)은 등록돼 있지만 GitHub Actions의 스케줄 실행이 지연되고 있습니다(같은 저장소의 `dora` 워크플로도 예약보다 4~5시간 늦게 실행됨). 이후 실행된 기록은 [스케줄 실행 목록](https://github.com/proteinJ/stock-snap/actions/workflows/healthcheck.yml?query=event%3Aschedule)에서 볼 수 있습니다.

## 올릴 때 한 일

1. 이 브랜치를 main에 머지했습니다.
2. Vercel에서 저장소를 import했습니다. ([절차](../deploy/vercel.md))
3. 저장소 변수 `VERCEL_URL`을 등록했습니다. 없으면 `healthcheck`는 건너뜁니다.

## 제출 URL

- 배포 워크플로: https://github.com/proteinJ/stock-snap/actions/workflows/deploy.yml
- 라이브 URL: https://stock-snap-pi.vercel.app/
