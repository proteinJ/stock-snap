# Vercel 배포 설정

`site/`와 서버리스 함수 `api/health.js`를 Vercel에 배포합니다.
배포 자동화는 Vercel의 Git 연동을 씁니다. 저장소를 한 번 연결하면 main 푸시는 Production으로, PR은 Preview로 배포됩니다.

## 저장소에 들어 있는 것

| 파일 | 역할 |
|---|---|
| [`vercel.json`](../../vercel.json) | 빌드 때 `metrics/dora.json`을 `site/`로 복사하고, `site/`를 출력 폴더로 지정 |
| [`api/health.js`](../../api/health.js) | `GET /api/health` → `{"status":"ok","version":"<커밋 SHA>","time":"<ISO 시각>"}` |
| [`healthcheck.yml`](../../.github/workflows/healthcheck.yml) | 매시 17분에 `/api/health`를 3번까지 확인, 모두 실패하면 `incident` 이슈 생성(이미 열려 있으면 댓글) |

## 처음 한 번 할 일

1. https://vercel.com 에 로그인하고 **Add New… → Project**를 누릅니다.
2. **Import Git Repository**에서 `proteinJ/stock-snap`을 고릅니다.
   목록에 없으면 **Adjust GitHub App Permissions**에서 이 저장소를 추가합니다.
3. 설정 화면에서 Framework Preset은 **Other**, Root Directory는 `./` 그대로 둡니다.
   Build Command와 Output Directory는 `vercel.json`이 정하므로 건드리지 않습니다.
4. **Deploy**를 누르고, 끝나면 Production 주소(예: `https://stock-snap.vercel.app`)를 확인합니다.
5. 헬스체크가 볼 주소를 저장소 변수로 등록합니다. (Settings → Secrets and variables → Actions → Variables 탭에서 해도 됩니다.)

   ```bash
   gh variable set VERCEL_URL --body "https://<배포 주소>"
   ```

6. 헬스체크를 한 번 수동으로 돌려 봅니다.

   ```bash
   gh workflow run healthcheck.yml
   ```

## 확인 방법

```bash
curl -s https://<배포 주소>/api/health
curl -sI https://<배포 주소>/ | head -1
curl -sI https://<배포 주소>/dora.json | head -1
```

- PR 프리뷰: PR을 열면 Vercel 봇이 PR에 Preview 주소를 댓글로 답니다. 그 주소에서도 `/api/health`가 응답하고 `version`이 PR 커밋 SHA로 나옵니다.
- 모니터링: Actions 탭의 `healthcheck` 실행 기록과 `incident` 라벨 이슈로 확인합니다. 함수 로그는 Vercel 대시보드에서 봅니다.
- `VERCEL_URL` 변수가 없으면 `healthcheck` job은 건너뜁니다(skipped).

## 확인 필요

직접 확인하지 못한 내용입니다. 연결한 뒤 대시보드에서 확인해야 합니다.

- Hobby(무료) 플랜의 빌드 횟수, 함수 실행량 한도
- Preview 배포에 로그인 보호(Deployment Protection)가 기본으로 걸려 있는지. 걸려 있으면 채점자가 Preview 주소를 못 열 수 있습니다.
- Dependabot PR에도 Preview 배포가 만들어지는지
- `version` 값은 Vercel이 넣어 주는 `VERCEL_GIT_COMMIT_SHA` 환경 변수에서 읽습니다. 값이 `dev`로 나오면 프로젝트 설정에서 시스템 환경 변수 노출이 꺼져 있는지 확인합니다.
