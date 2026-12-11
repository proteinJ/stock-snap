실사용자 없음, LLM 페르소나 시뮬레이션. 이 표는 `analyze.js`가 `events.jsonl`에서 만든 것이고 실제 사용 기록이 아니다.

# A/B 시뮬레이션 결과 (experiment-reason-preview)

## variant별 핵심 지표 (M2 근거 펼침률 = 펼침 ÷ 노출)

| 기간 | variant | 사용자 | 노출 (experiment_viewed) | 펼침 (experiment_converted) | M2 |
|---|---|---|---|---|---|
| 전체 14일 | A | 3 | 8 | 5 | 62.5% |
| 전체 14일 | B | 5 | 15 | 7 | 46.7% |
| 1주차 | A | 3 | 7 | 4 | 57.1% |
| 1주차 | B | 5 | 12 | 6 | 50.0% |
| 2주차 | A | 1 | 1 | 1 | 100.0% |
| 2주차 | B | 2 | 3 | 1 | 33.3% |

- 개선율(Lift) = ((B - A) / A) × 100 = -25.3%
- 추천 카드 노출 합계 23회. PRD의 판정 조건은 30회 이상이다 (미달)

## 사용자별 할당과 행동

| 페르소나 | 사용자 ID | variant | 노출 | 펼침 |
|---|---|---|---|---|
| U01 | anon-pmj0nkkc | B | 2 | 1 |
| U02 | anon-ksy9jwz7 | A | 4 | 3 |
| U04 | anon-kvu48uzy | B | 4 | 2 |
| U05 | anon-b162pujb | B | 1 | 0 |
| U07 | anon-vp7k0eek | B | 3 | 2 |
| U08 | anon-f94dlo48 | B | 5 | 2 |
| U09 | anon-ofgs6g9e | A | 3 | 2 |
| U10 | anon-kg866wg6 | A | 1 | 0 |

- 할당 일관성: 로그에 나온 사용자 8명 모두 14일 동안 variant가 하나뿐이다 (일관됨)
