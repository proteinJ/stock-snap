# 9주차 과제: 패키지·이미지 배포와 의존성 보안

## ① npm 패키지 GitHub Packages 배포

| 항목 | 위치 |
|---|---|
| 패키지 | [`packages/flags`](../../packages/flags) (`@proteinj/stock-snap-flags`) |
| 배포 워크플로 | [`.github/workflows/publish-package.yml`](../../.github/workflows/publish-package.yml) — `flags-v*` 태그를 올리면 테스트 후 `npm publish`, 태그와 `package.json` 버전이 다르면 실패 |
| 버전 업데이트 | 1.0.0 → 1.0.1 (숫자 사용자 ID 해싱 버그 수정) |

배포 순서 (flags 브랜치를 main에 **Rebase and merge**한 뒤):

```bash
git fetch origin
git tag flags-v1.0.0 "$(git log origin/main --format=%H --grep='GitHub Packages 배포 워크플로 추가' -1)"
git push origin flags-v1.0.0
```

위 실행이 성공한 것을 Actions 탭에서 확인한 뒤:

```bash
git tag flags-v1.0.1 origin/main
git push origin flags-v1.0.1
```

- 1.0.0 실행 URL: https://github.com/proteinJ/stock-snap/actions/runs/49067188750
- 1.0.1 실행 URL: https://github.com/proteinJ/stock-snap/actions/runs/49067299260
- 패키지 URL: https://github.com/proteinJ/stock-snap/pkgs/npm/stock-snap-flags

## ② Docker 이미지 자동 빌드/푸시와 로컬 실행 검증

| 항목 | 위치 |
|---|---|
| 이미지 정의 | [`Dockerfile`](../../Dockerfile), [`.dockerignore`](../../.dockerignore) |
| 자동 빌드/푸시 | [`.github/workflows/docker.yml`](../../.github/workflows/docker.yml) |
| 이미지 주소 | `ghcr.io/proteinj/stock-snap` (`latest`, 커밋 SHA, `v*` 태그를 푸시하면 그 버전) |

- 워크플로는 10주차 강의자료의 "Actions로 Docker 배포"(p.18) 순서를 따랐습니다: `push`(main)·`tags: ['v*']` 트리거 → `docker/login-action`으로 GHCR 인증 → `docker/build-push-action`으로 빌드. 푸시 전에 컨테이너를 띄워 `curl`로 확인하는 단계는 제가 추가했습니다.
- 이미지는 강의의 Dockerfile 설명(p.16)대로 alpine 기반에 루트가 아닌 사용자로 실행됩니다(`nginx-unprivileged`, 포트 8080). 빌드 단계가 없는 정적 사이트라 Multi-stage는 쓰지 않았습니다.
- 인증은 `GITHUB_TOKEN`과 `packages: write` 권한만 씁니다. 따로 등록할 Secret은 없습니다.

로컬 실행 검증:

```bash
docker build -t stock-snap:local .
docker run -d --rm --name stock-snap -p 8080:8080 stock-snap:local
curl -sI http://localhost:8080/ | head -1
curl -s http://localhost:8080/dora.json | head -c 200
docker inspect --format '{{.State.Health.Status}}' stock-snap
docker stop stock-snap
```

- 로컬 실행 결과 (2026-12-12, Docker 29.4.1):

```text
$ curl -sI http://localhost:8080/ | head -1
HTTP/1.1 200 OK
$ curl -s http://localhost:8080/dora.json | head -c 60
[ { "week": "2026-W39", "deployment_frequency": 0, ...
$ docker inspect --format '{{.State.Health.Status}}' stock-snap
healthy
$ docker exec stock-snap whoami
nginx
```
- 워크플로 실행 URL: https://github.com/proteinJ/stock-snap/actions/runs/49066000194 (첫 시도는 GHCR 푸시가 `denied`로 실패했고 재실행에서 성공), https://github.com/proteinJ/stock-snap/actions/runs/49120987839 (base 이미지 1.31 업데이트 뒤 수동 실행)
- 패키지 URL: https://github.com/proteinJ/stock-snap/pkgs/container/stock-snap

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
- 보안 리포트 이슈 URL: https://github.com/proteinJ/stock-snap/issues/48 ([실행 기록](https://github.com/proteinJ/stock-snap/actions/runs/49067556924))
- 자동머지된 PR URL: https://github.com/proteinJ/stock-snap/pull/46 (docker), https://github.com/proteinJ/stock-snap/pull/47 (pip minor·patch 그룹)

## 올릴 때 한 일

1. flags-tdd 브랜치를 먼저 **Rebase and merge**로 합쳤습니다. Squash로 합치면 TDD 커밋과 1.0.0 커밋이 사라집니다. `packages/flags`가 없으면 Dependabot의 npm 항목이 오류로 표시되고, 보안 스캔은 건너뜁니다.
2. Settings → General → **Allow auto-merge**를 켰습니다.
3. main에는 브랜치 보호 규칙을 걸지 않았습니다. 그래서 위 두 PR은 `--auto`가 CI를 기다리지 않고 바로 병합됐습니다. CI 통과를 조건으로 하려면 필수 상태 체크가 있는 보호 규칙이 필요합니다.
4. 이미지는 로그인 없이 태그 목록이 조회되는 것을 확인했습니다(`latest`, 커밋 SHA).

## 제출 URL

- 이 문서: https://github.com/proteinJ/stock-snap/blob/main/docs/assignments/week09.md
