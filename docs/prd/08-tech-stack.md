# 08. 기술 스택

| 제품 | 버전 | 최종 수정 | 관련 가설 |
|---|---|---|---|
| Stock Snap | 0.1 | 2026-12-12 | 전체 |

선택 원칙: ① 2주 내 첫 사용자 도달 ② 분석 이벤트 심기 쉬움 ③ Feature Flag 가능 ④ 팀이 이미 아는 것 ⑤ 무료/종량제 시작

스택은 사용자가 제안서에서 이미 정했다. 여기서는 바꾸지 않고, 각 계층을 MVP 관점에서 어떻게 쓰는지와 확인한 한도를 적는다. 저장소에 지금 있는 것은 CI·배포·DORA 워크플로와 안내 문구만 있는 `site/index.html`이다.

## 1. 아키텍처 개요

```mermaid
flowchart LR
  P[공공데이터포털 주식시세 API] --> B[GitHub Actions 예약 배치<br/>Python, pandas, DuckDB]
  D[OpenDART API] --> B
  B --> R[(저장소<br/>일별 종가·공시 JSON + 화면용 JSON)]
  R --> S[GitHub Pages<br/>HTML/JS + Chart.js]
  U[사용자 브라우저] --> S
  S -. 이벤트 .-> A[쿠키 없는 페이지 분석]
  F[플래그 설정 파일] --> S
```

## 2. 계층별 스택

| 계층 | 선택 | 선택 근거 (MVP 관점) | 검토한 대안 | 월 비용 (예상) | 리스크 / 전환 조건 |
|---|---|---|---|---|---|
| 프론트엔드 | 정적 HTML/JS + Chart.js | ④ 정해진 스택. ① 빌드 도구 없이 바로 배포 | 정적 사이트 생성기 — 페이지가 4장을 넘기 전에는 필요 없다 | 0원 (확인 필요) | 페이지가 4장을 넘으면 생성기 검토 |
| 백엔드 / API | 없음 (GitHub Actions 예약 배치로 대체) | 사용자 원칙. ⑤ 고정비 없음 | FastAPI 서버 — 원칙에 어긋나고 하루 1회 갱신에는 과하다 | 0원, 공개 저장소의 표준 러너는 무료 [2] | 요청 시점 계산이 필요한 가설이 생길 때 |
| 데이터 | 저장소에 커밋한 일별 종가·공시 JSON + 화면용 JSON (시세 원본 응답은 커밋하지 않는다, R1). 조회는 pandas(MS0), DuckDB(MS1부터). 소스는 공공데이터포털 주식시세 API와 OpenDART | ④ 정해진 스택. 관심 종목을 20개로 묶어 크기를 누른다 | 별도 DB 서버 — 원칙에 어긋난다 | 시세 API 무료 [5], OpenDART 원칙적 무료 [6], 시세 API 일일 호출 한도 (확인 필요) | 시세 자료는 재배포 금지 조항이 있다 [5] → `10-risks-and-pivot.md` R1. 저장소 1 GB 미만 권장 [4]. OpenDART 요청 제한은 보통 20,000건 [7] |
| 인증 | 없음 (공개 읽기 전용). API 키는 Actions Secrets | 가설에 로그인이 필요 없다 | 로그인 — 03 Out | 0원 (확인 필요) | 사용자를 구분할 수 없어 재방문은 브라우저 단위 추정이다. H5 통과 후 개인화가 가설이 되면 검토 |
| 호스팅 / 배포 | GitHub Pages (기존 deploy 워크플로) | ④ 이미 배포 중. ⑤ | Vercel, Netlify — 옮길 이유가 없다 | 0원 (확인 필요), 사이트 1 GB·월 100 GB 소프트 한도 [1] | 한도에 가까워지면 화면용 JSON을 최근 구간만 남긴다 |
| 분석 · 실험 | 쿠키 없는 페이지 분석 스크립트(GoatCounter 후보, 미확정) + Google Forms + GitHub Traffic API | ② 스크립트 한 줄과 이름만 있는 이벤트로 충분하다 | PostHog — Feature Flag와 코호트가 있지만 10명 단계에는 과하다 | GoatCounter 호스팅은 "reasonable public usage"에 무료 [8], Google Forms 0원 (확인 필요) | 이벤트에 임의 속성을 붙일 수 없다 (title·referrer만 보낼 수 있다) [13]. Traffic API는 최근 14일만 준다 [10]. 동시 실험이 3개를 넘으면 전용 도구 검토 |
| CI/CD | GitHub Actions (기존 CI, 배포, 예약 수집) | ④ 이미 쓰고 있다 | 없음 — 원칙상 GitHub만 쓴다 | 0원, 공개 저장소의 표준 러너는 무료 [2] | 예약 실행은 늦어질 수 있고, 60일간 저장소 활동이 없으면 꺼진다 [3]. 날짜는 데이터 기준일로 계산한다 |
| AI / ML | snunlp/KR-FinBert-SC (Transformers, 러너에서 CPU 추론). MS1부터 | ④ 정해진 스택. MS0에서는 쓰지 않는다 (ADR-2) | 공시 유형 규칙 기반 분류 — P3로 남겨 둔다 | 0원 (확인 필요) | 모델 카드에 라이선스 표기가 없다 [11] (확인 필요). 러너 4코어·16 GB [12], 캐시 10 GB·7일 미사용 시 삭제 [9] |

출처 (공식 페이지를 직접 열어 본 것만 번호를 단다):
- [1] https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits (확인일 2026-12-11)
- [2] https://docs.github.com/en/billing/concepts/product-billing/github-actions (확인일 2026-12-11)
- [3] https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (확인일 2026-12-11)
- [4] https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github (확인일 2026-12-11)
- [5] https://www.data.go.kr/data/15094808/openapi.do (확인일 2026-12-11) — 금융위원회_주식시세정보. 제안서의 "공공데이터포털 주식시세정보 API"가 이것이라고 보았다 (확인 필요)
- [6] https://opendart.fss.or.kr/intro/terms.do (확인일 2026-12-11)
- [7] https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001 (확인일 2026-12-11)
- [8] https://www.goatcounter.com/ (확인일 2026-12-11)
- [9] https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching (확인일 2026-12-11)
- [10] https://docs.github.com/en/rest/metrics/traffic (확인일 2026-12-11)
- [11] https://huggingface.co/snunlp/KR-FinBert-SC (확인일 2026-12-11)
- [12] https://docs.github.com/en/actions/reference/runners/github-hosted-runners (확인일 2026-12-11)
- [13] https://www.goatcounter.com/help/events (확인일 2026-12-11)

[5]에서 읽은 것: 자료는 기준일의 다음 영업일 오후 1시 이후에 갱신된다. 이용허락범위는 공공누리 4유형(출처표시, 상업적 이용금지, 변경금지)이고 "상업적 목적 여부와 상관 없이 제3자 무단 제공 및 재배포가 엄격히 금지"라고 적혀 있다.

### ADR-1: 서버와 DB 없이 GitHub Actions + GitHub Pages만 쓴다
- 상황: 1인, 예산 월 0원. 사용자가 바꾸지 않는 원칙으로 정했다. 가설 다섯 개 모두 하루 1회 갱신으로 검증할 수 있다
- 결정: 예약 배치가 데이터를 만들어 저장소에 커밋하고 정적 페이지가 읽는다
- 결과: 서버 로그와 로그인이 없어 방문은 분석 스크립트로, 재방문은 브라우저 단위로만 센다. 시세 원본을 공개 저장소에 두는 것이 약관에 맞는지 확인해야 한다
- 되돌릴 조건: 요청 시점 계산이나 개인별 화면이 필요한 가설이 1순위가 될 때. 원칙을 바꾸는 일이라 사용자가 정한다

### ADR-2: MS0에서는 모델 대신 사람이 판단을 단다
- 상황: H1은 모델 없이도 검증된다. 모델 추론과 캐시 구성은 MS0 구축 시간을 넘긴다
- 결정: MS0의 한 줄 판단은 수동. 모델은 MS1의 E2에서 일치율을 본 뒤에 붙인다
- 결과: 거래일마다 15분의 운영 부담. 사람 라벨이 E2의 비교 자료로 남는다
- 되돌릴 조건: 수동 판단이 거래일당 30분을 넘으면 관심 종목 수를 줄인다

## 3. 분석 · 실험 · Feature Flag

- 이벤트 수집: 쿠키 없는 페이지 분석 스크립트 — `04-requirements.md` §3 이벤트 표 기준. 이벤트는 이름만 보낸다
- Feature Flag: 저장소의 플래그 설정 파일(`site/flags.config.js`)을 페이지가 읽어 기능을 켜고 끈다 (MS2의 근거 펼침, MS3의 성적표). 이번 범위에서는 켜고 끄기만 한다. 노출 비율을 나누는 A/B는 방문자가 50명을 넘을 때 브라우저의 익명 ID를 해시해 나눈다
- 배치 지표: M3·M4·M10·M11·M12는 예약 배치가 저장소에 남긴 파일에서 계산하고, 마일스톤 리뷰 때 `05-metrics.md` 기준값 열에 옮겨 적는다
- 코호트: 첫 방문 주차 기준, 다음 주 재방문 (이벤트 두 개로 근사)
- 저장소 조회 수: GitHub Traffic API를 주 1회 저장한다 (MS3, H5의 참고 자료)

## 4. 지금 하지 않을 것

| 하지 않을 것 | 다시 검토할 조건 |
|---|---|
| 실시간 갱신, 장중 알림 | 하루 1회 갱신으로 검증할 수 없는 가설이 1순위가 될 때 |
| 로그인, 개인별 관심 종목 | H5가 통과하고 개인화가 다음 가설이 될 때 |
| 별도 서버, DB | 저장소가 1 GB에 가까워지거나 조회가 느려질 때 |
| 자체 모델 학습·파인튜닝 | P3를 적용한 뒤에도 M3가 실패 임계값 아래일 때 |
| 전용 Feature Flag·분석 SaaS | 동시 실험이 3개를 넘거나 방문자가 수백 명이 될 때 |
| 지표 임계값 미달 시 자동 Issue 생성 | 마일스톤 리뷰를 한 번이라도 빠뜨렸을 때 |
