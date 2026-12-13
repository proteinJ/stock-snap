LLM 페르소나 10명의 피드백과 14일 A/B 로그로 한 사이클을 돌리고, 실제 사람 5명의 설문을 보강 자료로 붙였습니다.

# 13주차 과제: Lean Startup 실험 운영

Build → Measure → Learn(BML) 한 사이클을 사이트의 추천 카드 실험으로 돌려 봤습니다. Measure는 과제 요건대로 LLM 페르소나 10명으로 했고, 지인 5명의 실제 설문으로 보강했습니다.

## 1. 사용자 시나리오와 페르소나 10명 피드백

| 항목 | 위치 |
|---|---|
| 페르소나 10명 정의 (U01~U10) | `experiments/cycle-1/personas.md` |
| 보여 준 시나리오(화면 3장)와 질문 | `experiments/cycle-1/scenario.md` |
| 응답 원문 10건 | `experiments/cycle-1/responses.csv` |
| 생성 방법, 집계, 한계 | `experiments/cycle-1/README.md` |
| 시나리오를 코드로 옮긴 화면 | [`site/index.html`](../../site/index.html)의 추천 카드 (variant A/B) |

- 페르소나는 호의적일 만한 사람 3명, 중립 3명, 회의적일 만한 사람 4명으로 서로 다르게 잡았고, 한 명씩 따로 LLM을 호출해 응답을 받았습니다.
- 10명 중 6명이 "호재·악재 라벨을 누가 어떤 기준으로 붙였는지 모르겠다", 4명이 "원문 링크나 출처가 없다"고 답했습니다. 그래서 다음 실험을 "추천에 근거를 보여 주면 펼쳐 보는가"(H2)로 잡았습니다.
- 한계: 이 피드백은 공시 요약과 차트를 글로 옮긴 프로토타입에 대한 것입니다. 추천 카드 화면을 직접 보여 주고 받은 피드백은 아닙니다.

### 실제 사람 5명 보강 (2026-12-12)

같은 화면 3장(`scenario.md`)을 지인 5명에게 보여 주고 질문 3개를 물었습니다. 응답 원문은 `experiments/cycle-1/responses-real.csv`에 그대로 옮겼고 신원은 A~E로만 적었습니다.

| 응답자 | 먼저 누를 링크 | 이유 (요약) | 판단을 믿는 데 필요한 것 |
|---|---|---|---|
| A 소액 투자 입문자 | 시세 차트 | 내 주식이 올랐는지부터 본다 | 왜 호재인지 한 줄 |
| B 주식을 안 하는 친구 | 안 누름 | 평소 들어올 일이 없다 | 용어 설명 |
| C 코딩 잘하는 선배 | 공시 요약 | AI 요약이 차별점 같다 | 정확도를 어떻게 쟀는지 |
| D 밤에 폰으로 보는 친구 | 공시 요약 | 짧게 읽고 끝내고 싶다 | 원문 링크 |
| E 주식 하는 부모님 | 시세 차트 | 늘 보던 게 가격이다 | 누가 판단했는지, 지난번에 맞았는지 |

- 먼저 누를 링크는 공시 요약 2, 시세 차트 2, 안 누름 1입니다. 5명 모두 판단을 그냥 믿지는 않는다고 답했고, 필요한 것으로 근거 한 줄(A), 판단 기준·정확도(C, E), 용어 설명(B), 원문 링크(D)를 들었습니다.
- LLM 페르소나 10명의 답(라벨 기준을 모르겠다 6명, 출처가 없다 4명)과 같은 방향입니다. 근거를 보여 주면 펼쳐 볼 것이라는 H2를 다음 실험으로 잡은 이유입니다.
- 5명은 제 지인이고 방문 기록이 아니라 화면을 보고 답한 것이라서 A/B 지표(M2)에는 넣지 않았습니다.

## 2. Feature Flag 기반 A/B 테스트 (LLM 페르소나 14일)

| 항목 | 위치 |
|---|---|
| 실험 문서 (설계, 가정, 결과, 한계) | [`experiments/week13-ab/README.md`](../../experiments/week13-ab/README.md) |
| 데이터 (이벤트 로그 35건) | [`experiments/week13-ab/events.jsonl`](../../experiments/week13-ab/events.jsonl) |
| 지표 표 (전체, 주차별, 사용자별) | [`experiments/week13-ab/results.md`](../../experiments/week13-ab/results.md) |
| 스크립트와 검사 | `simulate.js`, `analyze.js`, `week13.test.js` |

| BML | 한 일 |
|---|---|
| Build | Experiment Flag `experiment-reason-preview`로 추천 카드를 둘로 나눔. 대조군 A는 버튼만, 실험군 B는 근거 한 줄 미리 보기 |
| Measure | 페르소나 10명의 14일 방문을 생성해 노출(`experiment_viewed`)과 펼침(`experiment_converted`) 이벤트를 기록 |
| Learn | 아래 결정 기록 |

지표는 PRD(`docs/prd/05-metrics.md`, `06-experiment-plan.md`)의 정의와 기준을 그대로 썼습니다.

- Primary(Key metric): M2 근거 펼침률 = 펼침 ÷ 추천 노출. 통과 ≥ 30%, 실패 < 15%, 노출 30회 이상이어야 판정.
- Secondary(Guardrail metric): M9 "추천을 신뢰한다" 응답 비율. 설문이 없어서 재지 못했습니다.
- 누적 노출 수 같은 숫자는 올라가기만 하는 허영 지표(Vanity metrics)라서 판단에 쓰지 않고, 비율인 M2를 실행 지표(Actionable metrics)로 봤습니다.

| 기간 | variant | 사용자 | 노출 | 펼침 | M2 |
|---|---|---|---|---|---|
| 전체 14일 | A (대조군) | 3 | 8 | 5 | 62.5% |
| 전체 14일 | B (실험군) | 5 | 15 | 7 | 46.7% |
| 1주차 | A / B | 3 / 5 | 7 / 12 | 4 / 6 | 57.1% / 50.0% |
| 2주차 | A / B | 1 / 2 | 1 / 3 | 1 / 1 | 100.0% / 33.3% |

- 개선율(Lift)은 −25.3%입니다. 로그를 만들 때 A와 B의 펼침 확률을 같게 넣었으므로 이 차이는 배정된 인원과 난수에서 나온 값이고, B의 효과로 해석하지 않습니다.
- M2의 높낮이는 로그 생성 규칙에서 나온 값이라 30% 기준과 직접 비교하지 않습니다.
- 같은 사용자는 14일 동안 항상 같은 variant를 받았습니다(할당 일관성).

## 3. 결정 기록

**Persevere. H2(근거를 보여 주면 펼쳐 본다)를 유지하고, 같은 실험을 실제 방문자로 이어 갑니다.**

정량 기준(M2 통과 ≥ 30%, 실패 < 15%)으로는 통과도 실패도 판정하지 않았습니다. 방향을 바꿀(Pivot) 근거가 없고 정성 피드백이 가설을 지지해서 Persevere로 정했습니다.

- 이유 1: 노출이 23회로 PRD의 판정 조건(30회)에 못 미칩니다. PRD 규칙상 표본이 모자라면 통과도 실패도 아니고 재실험입니다.
- 이유 2: 로그가 LLM 페르소나 10명을 기준으로 만든 14일치(실제로 로그에 나온 사람은 8명)라 통계적 결론은 내지 않습니다.
- 이유 3: 실제 사람 5명의 설문도 근거·출처·원문 링크를 요구해 H2의 방향을 지지합니다. 그래서 가설을 버리지 않고(Pivot 아님) 같은 실험을 이어 갑니다.
- 확인한 것: 실험 파이프라인은 동작합니다. 플래그로 variant를 나누고, 이벤트를 기록하고, 로그에서 지표 표를 다시 만드는 데까지 같은 코드로 재현됩니다.
- 다음에 할 일: 배포된 사이트(https://proteinj.github.io/stock-snap/)를 초대한 사용자에게 열어 2주 동안 `experiment_viewed`, `experiment_converted`를 모으고, 같은 `analyze.js`로 M2를 계산해 그때 Pivot/Persevere를 정합니다. 사이트는 지금 이 이벤트를 방문자 브라우저의 localStorage에만 쌓으므로, 한곳에 모으려면 전송 장치를 먼저 붙여야 합니다.

## 4. 선택 과제: 실험 백로그와 주간 리포트 자동화

| 항목 | 위치 |
|---|---|
| 실험 백로그 | `experiment` 라벨 이슈. 양식은 [`.github/ISSUE_TEMPLATE/experiment.md`](../../.github/ISSUE_TEMPLATE/experiment.md) |
| 지표 수집과 주간 리포트 | [`.github/workflows/experiment-report.yml`](../../.github/workflows/experiment-report.yml) |
| 실행 결과 | https://github.com/proteinJ/stock-snap/actions/runs/49122165552, 리포트 이슈 https://github.com/proteinJ/stock-snap/issues/56 |
| 백로그 이슈 | https://github.com/proteinJ/stock-snap/issues/54 (실제 방문자 재측정), https://github.com/proteinJ/stock-snap/issues/55 (이벤트 전송 장치) |

- 워크플로는 매주 월요일과 수동 실행에서 `analyze.js`로 `events.jsonl`의 지표를 다시 계산하고, 열린 백로그 이슈 목록과 지표 표를 "주간 실험 리포트" 이슈에 씁니다. 열린 리포트 이슈가 있으면 본문을 갱신합니다.
- GitHub Projects 보드는 만들지 않았고 이슈 라벨로만 관리합니다.

## 5. 확인 방법

```bash
node experiments/week13-ab/simulate.js     # events.jsonl 다시 만들기 (시드 고정, 같은 결과)
node experiments/week13-ab/analyze.js      # results.md 다시 만들기
node --test experiments/week13-ab/week13.test.js
```

## 제출 URL

- https://github.com/proteinJ/stock-snap/blob/main/docs/assignments/week13.md
