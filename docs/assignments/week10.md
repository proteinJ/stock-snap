# 10주차 과제: 배포 자동화

## ① 프런트엔드 자동 배포와 PR 프리뷰

| 항목 | 위치 | 내용 |
|---|---|---|
| GitHub Pages 자동 배포 | [`.github/workflows/deploy.yml`](../../.github/workflows/deploy.yml) | 기존 구성. main 푸시에서 Build → Test → Deploy |
| Vercel 자동 배포 | [`vercel.json`](../../vercel.json) | Git 연동으로 main 푸시마다 Production 배포 |
| PR 프리뷰 | Vercel Git 연동 | PR마다 Preview 배포가 만들어지고 PR에 주소가 댓글로 달림 |

연결 절차는 [`docs/deploy/vercel.md`](../deploy/vercel.md)에 있습니다.

- Pages URL: https://proteinj.github.io/stock-snap/
- Vercel Production URL: (연결 후 채우기)
- 프리뷰가 달린 PR URL: (연결 후 PR 하나 열어서 채우기)

## ② Docker 기반 배포 파이프라인 전략

[`docs/deploy/docker-strategy.md`](../deploy/docker-strategy.md)

빌드 → 스모크 테스트 → 레지스트리 → 배포 → 헬스체크 → 롤백 흐름과 태그 규칙을 정리했습니다.
이미지 빌드·푸시([`docker.yml`](../../.github/workflows/docker.yml))까지 구현했고 컨테이너 배포와 롤백은 설계만 했습니다.

## ③ 외부 클라우드 서버리스 배포 자동화와 헬스체크/모니터링

플랫폼은 Vercel입니다.

| 항목 | 위치 | 내용 |
|---|---|---|
| 서버리스 함수 | [`api/health.js`](../../api/health.js) | `GET /api/health`가 상태, 버전(커밋 SHA), 시각을 JSON으로 반환 |
| 배포 자동화 | Vercel Git 연동 + `vercel.json` | 푸시하면 사이트와 함수가 같이 배포됨 |
| 헬스체크/모니터링 | [`.github/workflows/healthcheck.yml`](../../.github/workflows/healthcheck.yml) | 매시 17분과 수동 실행. 10초 간격으로 3번 확인하고 모두 실패하면 `incident` 이슈 생성 |

확인 방법:

```bash
curl -s https://<배포 주소>/api/health
gh workflow run healthcheck.yml
gh run list --workflow healthcheck.yml --limit 3
```

- 헬스체크 응답: (연결 후 `curl` 결과 붙여넣기)
- healthcheck 실행 URL: (첫 실행 후 채우기)

## 올리기 전에 할 일

1. 이 브랜치를 main에 머지합니다.
2. Vercel에서 저장소를 import합니다. ([절차](../deploy/vercel.md))
3. 저장소 변수 `VERCEL_URL`을 등록합니다. 없으면 `healthcheck`는 건너뜁니다.

## 제출 URL

- 배포 워크플로: https://github.com/proteinJ/stock-snap/actions/workflows/deploy.yml
- 라이브 URL: (Vercel Production URL)
