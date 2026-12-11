# 9주차 과제: 패키지·이미지 배포와 의존성 보안

## ① npm 패키지 GitHub Packages 배포

flags-tdd 브랜치

## ② Docker 이미지 자동 빌드/푸시와 로컬 실행 검증

| 항목 | 위치 |
|---|---|
| 이미지 정의 | [`Dockerfile`](../../Dockerfile), [`.dockerignore`](../../.dockerignore) |
| 자동 빌드/푸시 | [`.github/workflows/docker.yml`](../../.github/workflows/docker.yml) |
| 이미지 주소 | `ghcr.io/proteinj/stock-snap` (`latest`, `sha-<커밋 7자리>`) |

- main에 `site/`, `metrics/dora.json`, `Dockerfile`이 바뀌어 푸시되거나 수동 실행하면 빌드 → 스모크 테스트 → GHCR 푸시 순서로 돕니다.
- 인증은 `GITHUB_TOKEN`과 `packages: write` 권한만 씁니다. 따로 등록할 Secret은 없습니다.

로컬 실행 검증:

```bash
docker build -t stock-snap:local .
docker run -d --rm --name stock-snap -p 8080:80 stock-snap:local
curl -sI http://localhost:8080/ | head -1
curl -s http://localhost:8080/dora.json | head -c 200
docker inspect --format '{{.State.Health.Status}}' stock-snap
docker stop stock-snap
```

- 로컬 실행 로그: (실행 후 붙여넣기)
- 워크플로 실행 URL: (첫 실행 후 채우기)
- 패키지 URL: https://github.com/proteinJ/stock-snap/pkgs/container/stock-snap (첫 푸시 후 생성)

## ③ Dependabot 정책과 보안 스캔 자동화

| 항목 | 위치 | 내용 |
|---|---|---|
| 스케줄 | [`.github/dependabot.yml`](../../.github/dependabot.yml) | pip, github-actions, npm(`/packages/flags`), docker 모두 매주 월요일 09:00 (Asia/Seoul) |
| 그룹 | `dependabot.yml`의 `groups` | minor·patch는 생태계별로 한 PR에 묶고 major는 개별 PR (이슈 #33의 그룹화 부분) |
| 자동머지 조건 | [`dependabot-automerge.yml`](../../.github/workflows/dependabot-automerge.yml) | 작성자가 `dependabot[bot]`이고 업데이트가 patch 또는 minor일 때만 `gh pr merge --auto --squash` |
| 보안 스캔 | [`security-audit.yml`](../../.github/workflows/security-audit.yml) | 매주 월요일과 수동 실행에서 `packages/flags`의 `npm audit --json` 실행 |
| 스캔 결과 리포트 | `security` 라벨 이슈 "주간 npm audit 리포트" | 심각도별 건수와 취약 패키지 목록. 열린 이슈가 있으면 본문을 갱신 |

확인 방법:

```bash
gh workflow run security-audit.yml
gh issue list --label security
```

- Dependabot 실행 기록: Insights → Dependency graph → Dependabot
- 보안 리포트 이슈 URL: (첫 실행 후 채우기)
- 자동머지된 PR URL: (생기면 채우기)

## 올리기 전에 할 일

1. flags-tdd 브랜치를 먼저 머지합니다. `packages/flags`가 없으면 Dependabot의 npm 항목이 오류로 표시되고, 보안 스캔은 건너뜁니다.
2. Settings → General → **Allow auto-merge**를 켭니다. (지금은 꺼져 있습니다.)
3. main에 필수 상태 체크가 있는 브랜치 보호 규칙을 겁니다. (지금은 보호 규칙이 없습니다.)
   규칙이 없으면 `--auto`가 CI를 기다리지 않거나 실패할 수 있습니다. 어느 쪽인지는 확인이 필요합니다.
4. 첫 이미지 푸시 뒤 패키지가 private이면 Package settings에서 public으로 바꿉니다. 그래야 로그인 없이 `docker pull`이 됩니다.

## 제출 URL

- 웹사이트: https://proteinj.github.io/stock-snap/
