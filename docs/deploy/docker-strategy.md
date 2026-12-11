# Docker 기반 배포 파이프라인 전략

stock-snap의 `site/`(정적 사이트)를 컨테이너로 배포한다고 할 때의 파이프라인 설계입니다.

- 괄호 안의 `p.N`은 10주차 강의자료(Deploying to Any Platform)의 슬라이드 번호입니다.
- 슬라이드 번호가 없고 "(판단)"이라고 적은 부분은 강의 내용이 아니라 이 프로젝트에 맞춰 제가 정한 것입니다.
- 이미지 빌드·푸시까지만 구현했고, 컨테이너 배포부터는 설계입니다. 구분은 7절 표에 있습니다.

## 1. 배포 유형에서의 위치

강의의 배포 플랫폼 4분류(p.4)로 보면 지금 stock-snap은 **Static Site Hosting**(GitHub Pages, Vercel)에 있습니다.
이 문서는 같은 사이트를 **Container Platforms** 유형으로 옮길 때의 흐름을 다룹니다.

```
push(main) / tag(v*) ─▶ 이미지 빌드 ─▶ GHCR 푸시 ─▶ 서버에서 pull·재시작 ─▶ Health Check ─▶ 완료
                                                                              │ 실패
                                                                              ▼
                                                                         Auto Rollback
```

## 2. 이미지

| 강의 내용 (p.16) | 이 프로젝트 |
|---|---|
| Multi-stage Build로 빌드 환경과 실행 환경을 분리해 이미지 크기를 줄인다 | 빌드 단계가 없는 정적 HTML이라 스테이지를 하나만 썼습니다 (판단). 나중에 프런트엔드 빌드가 생기면 `builder` 스테이지를 추가하고 `COPY --from=builder`로 결과물만 가져옵니다 |
| `USER node`로 루트가 아닌 사용자로 실행한다 | nginx 이미지라 `USER node` 대신 루트가 아닌 사용자로 도는 `nginx-unprivileged` 이미지를 썼습니다 |
| alpine 기반 이미지 | `1.28-alpine` 태그 사용 |

`.dockerignore`로 `site/`와 `metrics/dora.json`만 빌드 컨텍스트에 넣습니다.

## 3. 파이프라인

강의의 "Actions로 Docker 배포"(p.18) 순서를 따릅니다.

| 단계 | 강의 내용 (p.18) | 이 프로젝트 | 상태 |
|---|---|---|---|
| 트리거 | `push`(main), `tags: ['v*']` | 같음. main 푸시는 사이트 관련 파일이 바뀔 때만(`paths`) | 구현 |
| 레지스트리 | `REGISTRY: ghcr.io` | `ghcr.io/proteinj/stock-snap` | 구현 |
| 인증 | `docker/login-action` | `GITHUB_TOKEN` + `packages: write` | 구현 |
| 빌드·푸시 | `docker/build-push-action` | 빌드 후 컨테이너를 띄워 `curl`로 확인하고, 통과하면 푸시 | 구현 |
| 배포 | `appleboy/ssh-action`으로 서버에 접속해 최신 이미지 pull·컨테이너 재시작 | 서버가 없어 만들지 않음 | 설계 |

푸시 전에 컨테이너를 띄워 보는 단계는 슬라이드에 없고 제가 넣었습니다 (판단).
레지스트리에 있는 이미지는 "최소한 뜨기는 하는 이미지"여야 롤백할 때 믿고 고를 수 있기 때문입니다.

## 4. 태그 규칙

| 태그 | 언제 붙나 | 용도 | 근거 |
|---|---|---|---|
| 커밋 SHA | 빌드할 때마다 | 배포와 롤백의 기준 | ECS 예시가 이미지에 Commit SHA 태그를 붙임 (p.22) |
| `vX.Y.Z` | `v*` Git 태그를 푸시할 때 | 릴리스 버전 표시 | `tags: ['v*']` 트리거 (p.18) |
| `latest` | 빌드할 때마다 | 로컬에서 최신 이미지를 받아볼 때 | (판단) |

배포는 SHA 태그로 합니다 (판단). `latest`는 가리키는 이미지가 계속 바뀌어서 "지금 어떤 커밋이 떠 있는지"와 "어디로 되돌릴지"를 알 수 없습니다.

## 5. 환경과 무중단 배포 (설계)

**환경.** 강의는 Dev/Staging/Prod를 나누고(p.26), Best Practice로 환경별 분리를 듭니다(p.42).
슬라이드는 `develop`·`staging`·`main` 브랜치를 Matrix로 환경에 매핑하는데, 이 저장소는 `main` 하나만 쓰므로
main 푸시는 **staging**, `v*` 태그는 **production**으로 보내는 방식으로 바꿨습니다 (판단).
두 환경은 같은 SHA 태그 이미지를 쓰고, 환경마다 다시 빌드하지 않습니다.

**무중단 배포.** 강의의 세 전략 중 Blue-Green을 골랐습니다.

| 전략 | 강의 내용 | 이 프로젝트에서 |
|---|---|---|
| Rolling Update (p.30) | 파드를 점진적으로 교체. `maxSurge: 1`, `maxUnavailable: 0`, Readiness Probe | Kubernetes 기준 설명이라 서버 1대에는 맞지 않음 (판단) |
| **Blue-Green** (p.27) | 라이브(Blue)와 대기(Green) 두 환경을 두고, Green에 새 버전을 올려 헬스 체크 후 트래픽 전환. 즉시 롤백 | 서버 1대에 컨테이너 2개(blue, green)를 띄우고 앞단 프록시가 가리키는 쪽을 바꿈. 롤백은 다시 Blue로 되돌리기만 하면 됨 |
| Canary (p.28) | 트래픽을 10% → 50%로 단계 전환하며 사이에 모니터링 | 트래픽을 비율로 나누는 장치가 필요해서 지금 규모에는 과함 (판단) |

## 6. Health Check & Rollback (설계)

강의의 3단계(p.31)를 그대로 씁니다.

1. 배포 스크립트를 실행하면서 롤백에 쓸 버전 ID를 `$GITHUB_OUTPUT`에 저장한다.
2. `curl`로 30회(5분간) 서비스 응답을 확인하고, 실패하면 파이프라인을 중단한다.
3. `if: failure()`로 검증이 실패했을 때 이전 버전 복구 스크립트를 실행한다 (Auto Rollback).

```yaml
- id: deploy
  run: |
    echo "previous=$(ssh "$SERVER" cat current-tag)" >> "$GITHUB_OUTPUT"
    ssh "$SERVER" ./deploy.sh "$IMAGE:${{ github.sha }}"

- name: Health check
  run: |
    for i in $(seq 1 30); do
      curl --fail --silent "$SERVICE_URL/" > /dev/null && exit 0
      sleep 10
    done
    exit 1

- name: Rollback
  if: failure()
  run: ssh "$SERVER" ./deploy.sh "$IMAGE:${{ steps.deploy.outputs.previous }}"
```

슬라이드는 버전 ID로 `date +%s` 값을 쓰는데, 여기서는 직전에 떠 있던 이미지의 SHA 태그를 저장합니다 (판단).
이미지를 새로 빌드하지 않고 태그만 바꿔 다시 띄우면 되기 때문입니다.
롤백이 되면 `incident` 이슈를 열어 기록합니다. 이 이슈는 DORA 지표의 변경 실패율(실패 배포 ÷ 전체 배포) 계산에 잡힙니다.

## 7. 구현한 범위와 설계만 한 범위

강의의 Best Practices 6가지(p.42)에 맞춰 정리했습니다.

| Best Practice | 상태 | 내용 |
|---|---|---|
| 환경별 분리 | 설계 | staging / production (5절) |
| 자동화된 헬스 체크 | 일부 구현 | 푸시 전 `curl` 확인([`docker.yml`](../../.github/workflows/docker.yml)), 이미지 `HEALTHCHECK`([`Dockerfile`](../../Dockerfile)). 배포 직후 30회 확인은 설계 |
| 롤백 메커니즘 | 설계 | `if: failure()` Auto Rollback (6절). 되돌릴 대상인 SHA 태그 이미지는 구현 |
| 배포 모니터링 | 일부 구현 | Vercel 배포 대상으로 [`healthcheck.yml`](../../.github/workflows/healthcheck.yml)이 주기적으로 확인하고 `incident` 이슈 생성. 컨테이너 배포에는 주소만 바꿔 같은 방식 사용 |
| 점진적 배포 (Canary) | 안 함 | Blue-Green 선택 (5절) |
| IaC | 일부 구현 | 이미지와 파이프라인은 코드(`Dockerfile`, `docker.yml`)로 관리. 서버 설정은 대상 없음 |
