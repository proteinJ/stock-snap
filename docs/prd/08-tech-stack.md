# 08. 기술 스택

| 제품 | 버전 | 최종 수정 | 관련 가설 |
|---|---|---|---|
| Stock Snap | 0.1 | 2026-12-11 | 전체 |

선택 원칙: ① 2주 내 첫 사용자 도달 ② 분석 이벤트 심기 쉬움 ③ Feature Flag 가능 ④ 팀이 이미 아는 것 ⑤ 무료/종량제 시작

제안서에서 쓰기로 한 스택이 기본값이다(원칙 ④). 서버와 별도 DB를 두지 않는 것은 사용자가 정한 고정 원칙이다. 비용은 저장소가 공개라는 전제로 적었다(공개 여부 확인 필요).

## 1. 아키텍처 개요

```mermaid
flowchart LR
  API[공공데이터포털 시세 API<br/>OpenDART API] --> GA[GitHub Actions schedule<br/>수집 · 감성 라벨 · 추천 · 채점]
  GA --> REPO[(저장소<br/>날짜별 Parquet + 화면용 JSON)]
  REPO --> PG[GitHub Pages<br/>정적 HTML/JS + Chart.js]
  U[방문자 브라우저] --> PG
  PG -. 조회 · 이벤트 .-> AN[분석 스크립트<br/>GoatCounter 후보]
  U -. 설문 .-> GF[Google Forms]
  GA --> IS[주간 성적 Issue]
```

## 2. 계층별 스택

| 계층 | 선택 | 선택 근거 (MVP 관점) | 검토한 대안 | 월 비용 (예상) | 리스크 / 전환 조건 |
|---|---|---|---|---|---|
| 프론트엔드 | 정적 HTML/JS + Chart.js | 원칙 ①④. `site/index.html`이 이미 Pages로 배포되고 있어 빌드 도구 없이 MS0 첫 주에 페이지를 낼 수 있다 | Next.js, 정적 사이트 생성기 — 기각: 새로 배워야 하고 페이지가 4장뿐이다 | 0원 (확인 필요: Chart.js 라이선스 페이지를 열어 보지 않았다) | HTML/JS 경험 확인 필요. 페이지가 4장을 넘으면 정적 사이트 생성기 검토 |
| 백엔드 / API | 없음 (GitHub Actions `schedule` 배치로 대체) | 원칙 ④⑤와 고정 원칙. 하루 한 번 갱신이면 모든 가설을 검증할 수 있다 | FastAPI 서버 — 기각: 호스팅 비용과 운영 부담 | 0원 [2] (공개 저장소의 표준 러너) | 예약 실행이 늦거나 빠질 수 있다 [3]. 전환 조건: 요청 시점 계산이 필요한 가설이 1순위가 될 때 |
| 데이터 | 저장소에 커밋한 날짜별 Parquet(원본)과 화면용 JSON. 조회는 DuckDB, pandas | 원칙 ④⑤. 채점 기록이 커밋 이력으로 남아 나중에 고칠 수 없다는 점이 H4·H5에 맞다 | SQLite 파일 — 기각: 변경 내역을 읽기 어렵다. Supabase — 기각: 고정 원칙 | 0원 [1][4] (저장소 권장 1GB, 파일 100MiB 초과 차단) | 저장소가 계속 커진다. 관심 종목 20개 제한. 전환 조건: 저장소 800MB |
| 인증 | 없음 (공개 읽기 전용). API 키는 Actions Secrets | 원칙 ①⑤. 로그인이 필요한 가설이 없다 | GitHub OAuth 로그인 — 기각: 서버가 필요하다 | 0원 (확인 필요) | 방문자를 구분할 수 없어 M7은 브라우저 단위 추정이다. 전환 조건: 개인화가 다음 가설이 될 때 |
| 호스팅 / 배포 | GitHub Pages | 원칙 ④. 이미 배포 중이다 | Vercel, Netlify — 기각: 계정과 설정이 새로 필요하다 | 0원 (확인 필요: 요금제 조건). 한도는 [1] (사이트 1GB, 월 대역폭 100GB 소프트 한도, 시간당 빌드 10회 소프트 한도) | 한도에 가까워지면 화면용 JSON만 Pages에 두고 원본은 릴리스 파일로 옮긴다 |
| 분석 · 실험 | 쿠키 없는 분석 스크립트 (GoatCounter 후보, 미확정) + Google Forms + 저장소의 플래그 JSON | 원칙 ②⑤. 서버 로그가 없어 브라우저에서 보내는 조회와 이벤트만 셀 수 있다 | PostHog — 기각: 10명 규모에 과하다. Plausible, Umami — 열어 보지 않음(확인 필요) | GoatCounter 0원 [5] ("합리적인 공개 사용"에 무료라고 적혀 있다). Google Forms 0원 (확인 필요) | 이벤트에 속성을 붙일 수 없고 이름만 받는다 [6]. 전환 조건: 동시 실험 3개 초과 또는 방문자 수백 명 |
| CI/CD | GitHub Actions (기존 `ci.yml`, `deploy.yml`에 예약 수집 워크플로 추가) | 원칙 ④. 이미 쓰고 있고 본인이 다룬다 | 다른 CI 서비스 — 기각: 저장소와 배포가 GitHub에 있다 | 0원 [2] | 공개 저장소는 60일 동안 활동이 없으면 예약 워크플로가 꺼진다 [3]. 예약은 기본 브랜치에서만 돈다 [3]. 모델 캐시는 저장소당 10GB 한도 안에서 쓴다 [2] |
| AI 모델 | snunlp/KR-FinBert-SC를 Actions 러너에서 추론 (Hugging Face Transformers) | 원칙 ⑤. 공개 모델이고 러너 사양(4 CPU, 16GB) 안에서 제목 분류를 돌린다 [7] | 호스팅 LLM API — 기각: 예산 월 0원. 공시 유형 규칙 기반 분류 — P3으로 보류 | 0원 (확인 필요: 모델 카드에 라이선스가 적혀 있지 않다 [8]) | 출력 라벨이 3분류인지 확인 필요. M4 < 50%면 P3. 러너에서 실제로 도는지는 MS1 첫날 확인 |

출처 (공식 페이지를 직접 열어 본 것만 번호를 단다):
- [1] https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits (확인일 2026-12-11)
- [2] https://docs.github.com/en/billing/concepts/product-billing/github-actions (확인일 2026-12-11)
- [3] https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (확인일 2026-12-11)
- [4] https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github (확인일 2026-12-11)
- [5] https://www.goatcounter.com/ (확인일 2026-12-11)
- [6] https://www.goatcounter.com/help/events (확인일 2026-12-11)
- [7] https://docs.github.com/en/actions/reference/runners/github-hosted-runners (확인일 2026-12-11)
- [8] https://huggingface.co/snunlp/KR-FinBert-SC (확인일 2026-12-11)

확인하지 못한 것 (확인 필요): OpenDART와 공공데이터포털 API의 요금, 일일 호출 한도, 재배포 약관(소개 페이지에는 적혀 있지 않았다). API 키 발급 여부. KOSPI 지수를 어느 API로 받을지. 거래소 휴장일.

### ADR-1: 서버와 DB 없이 GitHub Actions + GitHub Pages
- 상황: 1인, 예산 월 0원 가정, 이미 CI·배포 워크플로와 Pages가 있다. 모든 가설이 하루 한 번 갱신으로 검증된다
- 결정: 예약 배치가 데이터를 만들어 저장소에 커밋하고 정적 페이지가 그 파일을 읽는다
- 결과: 운영할 서버가 없다. 대신 방문자를 구분할 수 없어 재방문은 추정이고, 배치가 늦게 돌 수 있어 날짜는 데이터 기준일로 계산한다
- 되돌릴 조건: 예약 배치가 한 주에 2회 이상 빠지거나, 저장소가 800MB를 넘을 때

### ADR-2: MS0에서는 모델을 쓰지 않는다
- 상황: H1은 요약을 보는지에 대한 가설이고 모델 정확도(H3)와 무관하다
- 결정: MS0의 공시 요약은 사람이 쓴다. 모델과 수집 자동화는 MS1에서 만든다
- 결과: H1이 기각되면 모델 작업을 하지 않고 Pivot한다. 거래일마다 수동 작업 30분이 든다
- 되돌릴 조건: 수동 작업이 하루 1시간을 넘으면 공시 수집만 먼저 자동화한다

## 3. 분석 · 실험 · Feature Flag

- 이벤트 수집: 분석 스크립트 — `04-requirements.md` §3 이벤트 표 기준. `page_view`는 경로별 조회로, 나머지 4종은 이름만 있는 이벤트로 보낸다
- Feature Flag: 저장소의 `site/flags.json`을 페이지가 읽어 화면 요소를 켜고 끈다 — 노출 비율 100% / 대상 초대 10명. 표본이 30명을 넘으면 브라우저에 저장한 익명 ID의 해시로 50%씩 나눈다. 기기를 바꾸면 다른 쪽을 볼 수 있다
- 일일 지표 수집: M4~M6은 예약 배치가 계산해 JSON으로 커밋한다. M1·M2·M7·M8은 분석 도구 화면에서 격주로 읽어 `05-metrics.md`에 적는다. 임계값 미달 시 Issue 자동 생성은 하지 않는다(§4)
- 코호트: 첫 방문 주차 기준 1주 재방문

## 4. 지금 하지 않을 것

| 하지 않을 것 | 다시 검토할 조건 |
|---|---|
| 실시간 갱신, 장중 알림 | 일 1회 갱신으로 검증할 수 없는 가설이 1순위가 될 때 |
| 로그인, 개인별 설정 | H5가 통과하고 개인화가 다음 가설이 될 때 |
| 별도 DB 서버 | 저장소가 800MB를 넘거나 화면용 JSON 생성이 러너 시간 한도에 가까워질 때 |
| 모델 파인튜닝, 유료 LLM API | M4가 실패 임계값(50%) 미만이고 P3으로도 해결되지 않을 때 |
| 전용 Feature Flag·분석 SaaS, 지표 자동 수집과 미달 알림 | 동시 실험이 3개를 넘거나 방문자가 수백 명 단위가 될 때 |
