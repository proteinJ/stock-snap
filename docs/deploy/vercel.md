# Vercel 배포 설정

`site/`와 서버리스 함수 `api/health.js`를 Vercel에 배포합니다.
괄호 안의 `p.N`은 10주차 강의자료(Deploying to Any Platform)의 슬라이드 번호이고, "(판단)"은 강의 내용이 아니라 제가 정한 부분입니다.

## 배포 방식

강의에는 Vercel 배포 방법이 두 가지 나옵니다.

| 방법 | 강의 내용 | 이 프로젝트 |
|---|---|---|
| GitHub Actions 통합 (p.10) | `amondnet/vercel-action` + Secrets 3개(Token, Org ID, Project ID). `--prod`를 붙이면 Production, 생략하면 Preview 배포 | 쓰지 않음 |
| 저장소 import (실습 과제 2, p.32–36) | 플랫폼에 레포를 import하고, PR 프리뷰 URL과 main 병합 시 Production 배포를 확인 | **이 방식** |

import 방식을 고른 이유는 Secrets를 등록하지 않아도 main 푸시는 Production, PR은 Preview로 배포되기 때문입니다 (판단).

## 저장소에 들어 있는 것

| 파일 | 역할 |
|---|---|
| [`vercel.json`](../../vercel.json) | 빌드 때 `metrics/dora.json`을 `site/`로 복사하고, `site/`를 출력 폴더로 지정. 슬라이드(p.9)의 `builds`·`routes`·`env`는 빌드할 소스와 SPA 라우팅이 없어서 쓰지 않음 |
| [`api/health.js`](../../api/health.js) | `GET /api/health` → `{"status":"ok","version":"<커밋 SHA>","time":"<ISO 시각>"}` |
| [`healthcheck.yml`](../../.github/workflows/healthcheck.yml) | 아래 "헬스 체크와 모니터링" 참고 |

## 처음 한 번 할 일

1. https://vercel.com 에 로그인하고 **Add New… → Project**를 누릅니다.
2. **Import Git Repository**에서 `proteinJ/stock-snap`을 고릅니다.
   목록에 없으면 **Adjust GitHub App Permissions**에서 이 저장소를 추가합니다.
3. 설정 화면에서 Framework Preset은 **Other**, Root Directory는 `./` 그대로 둡니다.
   Build Command와 Output Directory는 `vercel.json`이 정하므로 건드리지 않습니다.
4. **Deploy**를 누르고, 끝나면 Production 주소(예: `https://stock-snap.vercel.app`)를 확인합니다.
5. 헬스 체크가 볼 주소를 저장소 변수로 등록합니다. (Settings → Secrets and variables → Actions → Variables 탭에서 해도 됩니다.)

   ```bash
   gh variable set VERCEL_URL --body "https://<배포 주소>"
   ```

6. 헬스 체크를 한 번 수동으로 돌려 봅니다.

   ```bash
   gh workflow run healthcheck.yml
   ```

## 헬스 체크와 모니터링

강의의 Health Check & Rollback(p.31)에서 2단계와 3단계의 형태를 가져왔습니다.

| 강의 내용 (p.31) | `healthcheck.yml` |
|---|---|
| `curl`로 30회(5분간) 서비스 응답을 확인하고, 실패하면 파이프라인 중단 | `/api/health`를 10초 간격으로 30번 확인. 한 번이라도 `status`가 `ok`면 성공, 끝까지 실패하면 job 실패 |
| `if: failure()`로 이전 버전 복구 스크립트 실행 | `if: failure()`로 `incident` 라벨 이슈를 생성(이미 열려 있으면 댓글). 복구 대신 알림에 쓴 것은 제 판단입니다 |

- 실행 시점은 매시 17분·47분(`schedule`)과 수동 실행(`workflow_dispatch`)입니다. 배포는 Vercel이 하기 때문에 워크플로 안에 배포 단계가 없어서, 배포 직후가 아니라 주기적으로 확인합니다 (판단). 스케줄 헬스 체크는 1주차 강의자료에서 MTTR 측정 방법으로 나온 방식입니다(p.20).
- `incident` 이슈는 이 저장소의 DORA 대시보드에서 변경 실패율 계산에 잡힙니다.
- `VERCEL_URL` 변수가 없으면 `healthcheck` job은 건너뜁니다(skipped).
- 롤백: 워크플로가 자동으로 되돌리지는 않습니다. `incident` 이슈가 열리면 Vercel 대시보드에서 이전 배포로 되돌리거나 원인 커밋을 revert합니다. 대시보드의 롤백 기능이 무료 플랜에서 어디까지 되는지는 확인이 필요합니다.

## 확인 방법

```bash
curl -s https://<배포 주소>/api/health
curl -sI https://<배포 주소>/ | head -1
curl -sI https://<배포 주소>/dora.json | head -1
```

- PR 프리뷰: PR을 열면 Vercel 봇이 PR에 Preview 주소를 댓글로 답니다. 그 주소에서도 `/api/health`가 응답하고 `version`이 PR 커밋 SHA로 나옵니다.
- 모니터링: Actions 탭의 `healthcheck` 실행 기록과 `incident` 라벨 이슈로 확인합니다. 함수 로그는 Vercel 대시보드에서 봅니다.

## 확인 필요

직접 확인하지 못한 내용입니다. 연결한 뒤 대시보드에서 확인해야 합니다.

- Hobby(무료) 플랜의 빌드 횟수, 함수 실행량 한도
- Preview 배포에 로그인 보호(Deployment Protection)가 기본으로 걸려 있는지. 걸려 있으면 채점자가 Preview 주소를 못 열 수 있습니다.
- Dependabot PR에도 Preview 배포가 만들어지는지
- `version` 값은 Vercel이 넣어 주는 `VERCEL_GIT_COMMIT_SHA` 환경 변수에서 읽습니다. 값이 `dev`로 나오면 프로젝트 설정에서 시스템 환경 변수 노출이 꺼져 있는지 확인합니다.
