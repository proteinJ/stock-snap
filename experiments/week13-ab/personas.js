'use strict';

// 실사용자가 아닌 LLM 페르소나 10명이다. 값은 Cycle 1 응답(experiments/cycle-1/responses.csv)에서 옮겼다.
// daysDisclosure, daysChart: "평일 5일 중 며칠 열어 볼 것 같은가" (0~5)
// returnNextWeek: "다음 주에도 다시 들어올 가능성" (1~5)
// evidenceConcerns: 불편한 점으로 "라벨을 어떤 기준으로 붙였는지 모르겠다", "원문 링크나 출처가 없다"를
//   말한 횟수 (0~2). experiments/cycle-1/README.md의 정성 응답 집계를 그대로 따랐다
module.exports = [
  { id: 'U01', daysDisclosure: 0, daysChart: 3, returnNextWeek: 2, evidenceConcerns: 1 },
  { id: 'U02', daysDisclosure: 3, daysChart: 2, returnNextWeek: 2, evidenceConcerns: 1 },
  { id: 'U03', daysDisclosure: 1, daysChart: 0, returnNextWeek: 2, evidenceConcerns: 1 },
  { id: 'U04', daysDisclosure: 2, daysChart: 1, returnNextWeek: 2, evidenceConcerns: 2 },
  { id: 'U05', daysDisclosure: 1, daysChart: 0, returnNextWeek: 2, evidenceConcerns: 1 },
  { id: 'U06', daysDisclosure: 1, daysChart: 1, returnNextWeek: 2, evidenceConcerns: 0 },
  { id: 'U07', daysDisclosure: 3, daysChart: 1, returnNextWeek: 2, evidenceConcerns: 1 },
  { id: 'U08', daysDisclosure: 3, daysChart: 1, returnNextWeek: 3, evidenceConcerns: 1 },
  { id: 'U09', daysDisclosure: 2, daysChart: 1, returnNextWeek: 2, evidenceConcerns: 2 },
  { id: 'U10', daysDisclosure: 1, daysChart: 0, returnNextWeek: 1, evidenceConcerns: 0 },
];
