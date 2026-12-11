#!/usr/bin/env python3
"""
validate_prd.py — lean-prd 스킬이 생성한 docs/prd/ 의 *형식*을 검사한다.

사용법:
    python3 validate_prd.py docs/prd            # 검사
    python3 validate_prd.py docs/prd --strict   # 경고(WARN)도 실패로 처리

검사하는 것 (형식):
    - 12개 파일 존재, 파일명 규격
    - 각 파일의 첫 헤딩과 메타 블록(제품/버전/최종 수정/관련 가설)
    - 파일별 필수 헤딩 (references/prd-section-guide.md 와 동일)
    - 템플릿 자리표시자({{…}})와 TODO 잔존 여부
    - 가설 ID(H#)가 01에 정의되고 05·06·09에서 참조되는지
    - 03의 In 항목에 가설 ID 또는 명시된 예외 사유가 있는지
    - 08 계층별 표의 6열이 비어 있지 않은지
    - 09 마일스톤 블록(MS0~MS3)에 검증 가설·숫자 종료 조건이 있는지
    - 09의 No-Go가 가리키는 Pivot 옵션 P#가 10에 존재하는지
    - 10의 Pivot 트리거에 숫자가 있는지
    - 11에 Cycle 0 블록과 검토 메모 섹션이 있는지

추가 규칙 (CUSTOM_RULES, 2026-12-11):
    - [threshold] 03 성공 기준 · 06 통과 임계값 · 09 종료 조건의 숫자가 05의 M# 목표치와 같은지,
      05에 없는 M#를 다른 파일이 참조하지 않는지
    - [cost] 08 월 비용 칸마다 출처 번호([n] → URL + 확인일) 또는 "확인 필요" 표시가 있는지
    - [cycle] 11의 Cycle 1 이후 블록에 7개 필드와 결정이 있고 사이클 요약 표에 행이 있는지
    - [mvp0] 03의 In 항목이 MS0에서 검증하는 가설에만 묶여 있는지, 구축 기간 추정이 10일 이하인지
      (1차 생성에서 8주치 기능 11개가 전부 In에 들어간 것을 보고 추가)

검사하지 않는 것 (내용):
    - 기술 스택 근거가 타당한지, 가격이 맞는지
    - 가설이 정말 "가장 위험한" 것인지
  → 이것들은 SKILL.md 4단계(교차 참조 검사)에서 사람이/모델이 확인한다.

ID 네임스페이스: 가설 H#, 지표 M#, 실험 E#, 마일스톤 MS#, Pivot 옵션 P#, 트리거 T#.
  (지표와 마일스톤을 둘 다 M#로 쓰면 "M2 ≥ 50%"가 지표인지 마일스톤인지 읽을 수 없어 분리한다.)

학생 확장 지점: 파일 하단 CUSTOM_RULES 에 함수를 추가한다 (과제 Part A-3).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 규격 정의
# ---------------------------------------------------------------------------

FILES = [
    "00-overview.md",
    "01-problem-and-hypotheses.md",
    "02-target-customer.md",
    "03-solution-and-mvp.md",
    "04-requirements.md",
    "05-metrics.md",
    "06-experiment-plan.md",
    "07-team.md",
    "08-tech-stack.md",
    "09-milestones.md",
    "10-risks-and-pivot.md",
    "11-bml-log.md",
]

REQUIRED_HEADINGS: dict[str, list[str]] = {
    "00-overview.md": ["## 1. 한 줄 정의", "## 2. 비전과 현재 단계", "## 3. Lean Canvas 요약", "## 4. 문서 맵"],
    "01-problem-and-hypotheses.md": ["## 1. 문제 정의", "## 2. 현재 대안과 한계", "## 3. 가설 목록", "## 4. 가장 위험한 가정 순위"],
    "02-target-customer.md": ["## 1. 고객 세그먼트", "## 2. 얼리어답터 페르소나", "## 3. 접근 채널과 첫 10명"],
    "03-solution-and-mvp.md": ["## 1. 솔루션 개요", "## 2. MVP 유형과 선택 이유", "## 3. MVP 범위 (In / Out)", "## 4. MVP 성공 기준"],
    "04-requirements.md": ["## 1. 사용자 스토리", "## 2. 기능 요구사항", "## 3. 비기능 요구사항", "## 4. 우선순위 (MoSCoW)"],
    "05-metrics.md": ["## 1. North Star Metric", "## 2. AARRR 지표", "## 3. Actionable vs Vanity", "## 4. 측정 방법과 이벤트"],
    "06-experiment-plan.md": ["## 1. 실험 우선순위", "## 2. 실험 설계", "## 3. 판단 기준", "## 4. 일정과 샘플"],
    "07-team.md": ["## 1. 역할과 책임", "## 2. 마일스톤별 팀 구성", "## 3. 채용 / 외주 우선순위", "## 4. 의사결정 규칙"],
    "08-tech-stack.md": ["## 1. 아키텍처 개요", "## 2. 계층별 스택", "## 3. 분석 · 실험 · Feature Flag", "## 4. 지금 하지 않을 것"],
    "09-milestones.md": ["## 1. 마일스톤 개요", "## 2. 마일스톤 상세", "## 3. GitHub 매핑", "## 4. 일정"],
    "10-risks-and-pivot.md": ["## 1. 리스크 레지스터", "## 2. Pivot 트리거", "## 3. 사전 정의된 Pivot 옵션", "## 4. Kill 조건"],
    "11-bml-log.md": ["## 사이클 요약", "## 검토 메모"],
}

REQUIRED_LAYERS_08 = ["프론트엔드", "백엔드", "데이터", "인증", "호스팅", "분석", "CI/CD"]

PLACEHOLDER_RE = re.compile(r"\{\{.*?\}\}")
TODO_RE = re.compile(r"\bTODO\b|\bTBD\b")
# 2026-12-11 수정: \b 는 한글도 단어 문자로 봐서 "H1은", "M7이"처럼 조사가 붙은 ID를 놓쳤다.
# 앞뒤가 영문·숫자가 아닌지만 본다.
H_ID_RE = re.compile(r"(?<![A-Za-z0-9_])H\d+(?![A-Za-z0-9_])")
M_ID_RE = re.compile(r"(?<![A-Za-z0-9_])M\d+(?![A-Za-z0-9_])")
MS_ID_RE = re.compile(r"(?<![A-Za-z0-9_])MS\d+(?![A-Za-z0-9_])")
P_ID_RE = re.compile(r"(?<![A-Za-z0-9_])P\d+(?![A-Za-z0-9_])")
NUMBER_RE = re.compile(r"\d")

# ---------------------------------------------------------------------------
# 결과 수집
# ---------------------------------------------------------------------------


class Report:
    def __init__(self) -> None:
        self.fails: list[str] = []
        self.warns: list[str] = []
        self.passes: list[str] = []

    def fail(self, msg: str) -> None:
        self.fails.append(msg)

    def warn(self, msg: str) -> None:
        self.warns.append(msg)

    def ok(self, msg: str) -> None:
        self.passes.append(msg)


def read(prd: Path, name: str) -> str:
    p = prd / name
    return p.read_text(encoding="utf-8") if p.exists() else ""


def section(text: str, heading: str) -> str:
    """heading(예: '## 3. MVP 범위 (In / Out)') 아래부터 다음 같은 레벨 헤딩 전까지."""
    level = heading.split(" ")[0]
    lines = text.splitlines()
    out: list[str] = []
    inside = False
    for line in lines:
        if line.strip() == heading:
            inside = True
            continue
        if inside and line.startswith(level + " "):
            break
        if inside:
            out.append(line)
    return "\n".join(out)


def table_rows(text: str) -> list[list[str]]:
    """마크다운 표의 데이터 행(헤더·구분선 제외)을 셀 리스트로."""
    rows = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue  # 구분선
        rows.append(cells)
    # 첫 행은 헤더로 간주
    return rows[1:] if rows else []


# ---------------------------------------------------------------------------
# 기본 규칙
# ---------------------------------------------------------------------------


def rule_files_exist(prd: Path, r: Report) -> None:
    missing = [f for f in FILES if not (prd / f).exists()]
    if missing:
        r.fail(f"[files] 누락: {', '.join(missing)}")
    else:
        r.ok("[files] 12개 파일 존재")
    extra = sorted(p.name for p in prd.glob("*.md") if p.name not in FILES and p.name != "README.md")
    if extra:
        r.warn(f"[files] 규격 외 파일 (허용되지만 확인): {', '.join(extra)}")


def rule_header_and_meta(prd: Path, r: Report) -> None:
    for name in FILES:
        text = read(prd, name)
        if not text:
            continue
        num = name[:2]
        first = next((l for l in text.splitlines() if l.strip()), "")
        if not re.match(rf"# {num}\. ", first):
            r.fail(f"[header] {name}: 첫 줄이 '# {num}. <제목>' 형식이 아님 → '{first[:40]}'")
        head = "\n".join(text.splitlines()[:8])
        if "| 제품 |" not in head or "최종 수정" not in head:
            r.fail(f"[meta] {name}: 상단 메타 블록(제품/버전/최종 수정/관련 가설) 없음")
    r.ok("[header/meta] 검사 완료")


def rule_required_headings(prd: Path, r: Report) -> None:
    for name, heads in REQUIRED_HEADINGS.items():
        text = read(prd, name)
        if not text:
            continue
        lines = {l.strip() for l in text.splitlines()}
        for h in heads:
            if h not in lines:
                r.fail(f"[heading] {name}: 필수 헤딩 없음 → '{h}'")
    r.ok("[heading] 검사 완료")


def rule_no_placeholders(prd: Path, r: Report) -> None:
    for name in FILES:
        text = read(prd, name)
        # HTML 주석 안의 안내문은 제외
        stripped = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        ph = PLACEHOLDER_RE.findall(stripped)
        if ph:
            r.fail(f"[placeholder] {name}: 템플릿 자리표시자 {len(ph)}개 잔존 (예: {ph[0][:30]})")
        if TODO_RE.search(stripped):
            r.fail(f"[placeholder] {name}: TODO/TBD 잔존")
    r.ok("[placeholder] 검사 완료")


def rule_hypothesis_references(prd: Path, r: Report) -> None:
    t01 = read(prd, "01-problem-and-hypotheses.md")
    defined = set()
    for row in table_rows(section(t01, "## 3. 가설 목록")):
        if row and H_ID_RE.fullmatch(row[0]):
            defined.add(row[0])
    if not defined:
        r.fail("[H#] 01 §3 가설 목록 표에서 H# 를 찾지 못함")
        return
    if len(defined) < 3:
        r.warn(f"[H#] 가설이 {len(defined)}개 — 최소 가치 2 + 성장 1 권장")
    for name, label in [("05-metrics.md", "지표"), ("06-experiment-plan.md", "실험"), ("09-milestones.md", "마일스톤")]:
        refs = set(H_ID_RE.findall(read(prd, name)))
        orphan = sorted(defined - refs)
        if orphan:
            r.fail(f"[H#] {name}: 가설 {', '.join(orphan)} 가 {label}에서 참조되지 않음")
    # 정의되지 않은 H# 참조
    for name in FILES:
        refs = set(H_ID_RE.findall(read(prd, name)))
        unknown = sorted(refs - defined)
        if unknown and name != "11-bml-log.md":  # 로그는 기각된 가설 이력을 가질 수 있음
            r.warn(f"[H#] {name}: 01에 없는 가설 참조 {', '.join(unknown)}")
    r.ok(f"[H#] 가설 {len(defined)}개 정의·참조 검사 완료")


def rule_metrics_cover_hypotheses(prd: Path, r: Report) -> None:
    t01 = read(prd, "01-problem-and-hypotheses.md")
    t05 = read(prd, "05-metrics.md")
    defined = {row[0] for row in table_rows(section(t01, "## 3. 가설 목록")) if row and H_ID_RE.fullmatch(row[0])}
    rows = table_rows(section(t05, "## 2. AARRR 지표"))
    covered = set()
    for row in rows:
        covered |= set(H_ID_RE.findall(" ".join(row)))
    missing = sorted(defined - covered)
    if missing:
        r.fail(f"[M#] 05 §2 지표 표에 가설 {', '.join(missing)} 를 검증하는 지표가 없음")
    # 가설(H#)에 연결된 지표만 숫자 목표를 요구한다. Revenue처럼 "측정만" 하는 단계는 가설 열이 "—"이면 면제.
    linked = [row for row in rows if len(row) >= 8 and H_ID_RE.search(row[7])]
    no_num = [row[0] for row in linked if not NUMBER_RE.search(row[5])]
    if no_num:
        r.fail(f"[M#] 05 §2: 가설에 연결됐는데 목표(MVP) 열에 숫자가 없는 지표 → {', '.join(no_num)}")
    r.ok("[M#] 지표-가설 커버리지 검사 완료")


def rule_mvp_in_items_have_hypothesis(prd: Path, r: Report) -> None:
    t03 = read(prd, "03-solution-and-mvp.md")
    rows = table_rows(section(t03, "## 3. MVP 범위 (In / Out)"))
    if not rows:
        r.fail("[MVP] 03 §3 In/Out 표를 찾지 못함")
        return
    bad = []
    for row in rows:
        if len(row) < 3:
            continue
        feat, scope, hyp = row[0], row[1], row[2]
        note = row[3] if len(row) > 3 else ""
        if scope.lower().startswith("in"):
            if not H_ID_RE.search(hyp) and not re.search(r"측정 장치|최소 동작", note):
                bad.append(feat)
    if bad:
        r.fail(f"[MVP] 03 §3: 가설 없는 In 항목 → {', '.join(bad)} (측정 장치/최소 동작 조건이면 비고에 명시)")
    if "## 4. MVP 성공 기준" in t03 and not M_ID_RE.search(section(t03, "## 4. MVP 성공 기준")):
        r.fail("[MVP] 03 §4 성공 기준에 M# 인용 없음")
    r.ok("[MVP] In/Out 검사 완료")


def rule_tech_stack_table(prd: Path, r: Report) -> None:
    t08 = read(prd, "08-tech-stack.md")
    rows = table_rows(section(t08, "## 2. 계층별 스택"))
    if not rows:
        r.fail("[stack] 08 §2 계층별 표를 찾지 못함")
        return
    joined = " ".join(row[0] for row in rows if row)
    for layer in REQUIRED_LAYERS_08:
        if layer not in joined:
            r.fail(f"[stack] 08 §2: 계층 '{layer}' 행 없음")
    for row in rows:
        if len(row) < 6:
            r.fail(f"[stack] 08 §2: '{row[0]}' 행이 6열 미만")
            continue
        empty = [i for i, c in enumerate(row[:6]) if not c or c in ("—", "-")]
        if empty:
            r.fail(f"[stack] 08 §2: '{row[0]}' 행의 빈 열 {len(empty)}개 (근거·대안·비용·리스크는 비워 둘 수 없음)")
    if "ADR-" not in t08:
        r.warn("[stack] 08: ADR 블록 없음 (큰 결정 1개 이상 권장)")
    nots = table_rows(section(t08, "## 4. 지금 하지 않을 것"))
    if len(nots) < 3:
        r.fail(f"[stack] 08 §4 '지금 하지 않을 것' {len(nots)}개 — 최소 3개")
    r.ok("[stack] 기술 스택 표 검사 완료")


def rule_milestones(prd: Path, r: Report) -> None:
    t09 = read(prd, "09-milestones.md")
    t10 = read(prd, "10-risks-and-pivot.md")
    blocks = re.split(r"^### (MS\d)", section(t09, "## 2. 마일스톤 상세"), flags=re.M)
    # blocks = [pre, 'MS0', body, 'MS1', body, ...]
    ids = blocks[1::2]
    bodies = blocks[2::2]
    if len(ids) < 4:
        r.fail(f"[milestone] 09 §2: 마일스톤 블록 {len(ids)}개 — '### MS0 — …' ~ '### MS3 — …' 4개 필요 (M0가 아니라 MS0)")
    pivots = set(P_ID_RE.findall(section(t10, "## 3. 사전 정의된 Pivot 옵션")))
    for mid, body in zip(ids, bodies):
        if not re.search(r"검증 가설\s*:\s*.*H\d", body):
            r.fail(f"[milestone] {mid}: '검증 가설: H#' 줄 없음")
        m = re.search(r"종료 조건\s*:\s*(.*)", body)
        if not m or not NUMBER_RE.search(m.group(1)):
            r.fail(f"[milestone] {mid}: 숫자 종료 조건 없음")
        if "No-Go" not in body:
            r.fail(f"[milestone] {mid}: No-Go 분기 없음")
        else:
            refs = set(P_ID_RE.findall(body))
            unknown = sorted(refs - pivots)
            if unknown:
                r.fail(f"[milestone] {mid}: No-Go가 가리키는 {', '.join(unknown)} 가 10 §3에 없음")
    if "gantt" not in t09:
        r.warn("[milestone] 09 §4: Mermaid gantt 없음 (권장)")
    r.ok("[milestone] 마일스톤 검사 완료")


def rule_pivot_triggers_numeric(prd: Path, r: Report) -> None:
    t10 = read(prd, "10-risks-and-pivot.md")
    rows = table_rows(section(t10, "## 2. Pivot 트리거"))
    if not rows:
        r.fail("[pivot] 10 §2 트리거 표 없음")
        return
    for row in rows:
        if len(row) >= 2 and not NUMBER_RE.search(row[1]):
            r.fail(f"[pivot] 10 §2 트리거 '{row[0]}' 조건에 숫자가 없음")
    if not table_rows(section(t10, "## 3. 사전 정의된 Pivot 옵션")):
        r.fail("[pivot] 10 §3 Pivot 옵션 표 없음")
    r.ok("[pivot] Pivot 트리거·옵션 검사 완료")


def rule_bml_log(prd: Path, r: Report) -> None:
    t11 = read(prd, "11-bml-log.md")
    if not re.search(r"^## Cycle 0", t11, flags=re.M):
        r.fail("[log] 11: '## Cycle 0 — 초기 가정' 블록 없음")
    memo = section(t11, "## 검토 메모")
    if not table_rows(memo):
        r.warn("[log] 11 검토 메모가 비어 있음 — 제출 전 검토 내역을 남길 것")
    r.ok("[log] BML 로그 검사 완료")


BASE_RULES = [
    rule_files_exist,
    rule_header_and_meta,
    rule_required_headings,
    rule_no_placeholders,
    rule_hypothesis_references,
    rule_metrics_cover_hypotheses,
    rule_mvp_in_items_have_hypothesis,
    rule_tech_stack_table,
    rule_milestones,
    rule_pivot_triggers_numeric,
    rule_bml_log,
]

# ---------------------------------------------------------------------------
# 학생 확장 지점 (과제 Part A-3): 아래에 함수를 추가하고 CUSTOM_RULES 에 등록
# 예시 규칙 두 개가 주석으로 있다. 참고해서 자신만의 규칙을 최소 2개 작성할 것.
# ---------------------------------------------------------------------------

# def rule_events_match(prd: Path, r: Report) -> None:
#     """04 §3 이벤트 이름과 05 §4 이벤트 이름이 일치하는지."""
#     ev = re.compile(r"`([a-z_]+)`")
#     e04 = set(ev.findall(section(read(prd, "04-requirements.md"), "## 3. 비기능 요구사항")))
#     e05 = set(ev.findall(section(read(prd, "05-metrics.md"), "## 4. 측정 방법과 이벤트")))
#     if e04 != e05:
#         r.fail(f"[events] 04/05 이벤트 불일치: 04에만 {sorted(e04 - e05)}, 05에만 {sorted(e05 - e04)}")
#     else:
#         r.ok("[events] 04/05 이벤트 이름 일치")

# def rule_team_fte(prd: Path, r: Report) -> None:
#     """07 §1 역할 표의 FTE 열에 숫자가 있는지."""
#     rows = table_rows(section(read(prd, "07-team.md"), "## 1. 역할과 책임"))
#     for row in rows:
#         if len(row) >= 4 and not re.search(r"\d", row[3]):
#             r.fail(f"[team] 07 §1 '{row[0]}' 투입(FTE)에 숫자 없음")
#     r.ok("[team] FTE 검사 완료")

# "M3 D14 리텐션 ≥ **45%**" 처럼 굵게 쓴 숫자도 읽는다
COMPARE_RE = re.compile(r"(M\d+)[^|\n]*?(?:≥|≤|>=|<=|>|<)\s*\**\s*(\d+(?:\.\d+)?)")
NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def metric_targets(prd: Path) -> dict[str, set[float]]:
    """05 §2 표에서 M# → 목표(MVP) 칸에 적힌 숫자들."""
    out: dict[str, set[float]] = {}
    for row in table_rows(section(read(prd, "05-metrics.md"), "## 2. AARRR 지표")):
        if len(row) >= 6 and M_ID_RE.fullmatch(row[0]):
            out[row[0]] = {float(n) for n in NUM_RE.findall(row[5])}
    return out


def rule_thresholds_match_metrics(prd: Path, r: Report) -> None:
    """같은 M#의 숫자가 03 · 06 · 09에서 05의 목표치와 같은지. 파일을 나눠 쓰면 가장 자주 어긋나는 곳."""
    targets = metric_targets(prd)
    if not targets:
        r.fail("[threshold] 05 §2 표에서 M# 를 찾지 못함")
        return
    for name in ["01-problem-and-hypotheses.md", "03-solution-and-mvp.md", "06-experiment-plan.md",
                 "09-milestones.md", "10-risks-and-pivot.md"]:
        unknown = sorted(set(M_ID_RE.findall(read(prd, name))) - set(targets))
        if unknown:
            r.fail(f"[threshold] {name}: 05 §2에 없는 지표 참조 {', '.join(unknown)}")

    def check(label: str, text: str) -> None:
        for mid, num in COMPARE_RE.findall(text):
            if mid in targets and float(num) not in targets[mid]:
                r.fail(f"[threshold] {label}: {mid} 기준 {num} 이 05 §2 목표({sorted(targets[mid])})와 다름")

    t03 = section(read(prd, "03-solution-and-mvp.md"), "## 4. MVP 성공 기준")
    # "실패로 간주: M1 < 30" 줄은 실패 임계값이라 목표치와 다른 것이 정상
    check("03 §4", "\n".join(line for line in t03.splitlines() if "실패" not in line))

    for row in table_rows(section(read(prd, "06-experiment-plan.md"), "## 3. 판단 기준")):
        if len(row) < 4:
            continue
        passes = [float(n) for n in NUM_RE.findall(row[2])]
        mids = [m for m in M_ID_RE.findall(row[1]) if m in targets]
        if not mids or not passes:
            r.fail(f"[threshold] 06 §3 '{row[0]}': 지표 M# 또는 통과 숫자가 없음")
            continue
        allowed = set().union(*(targets[m] for m in mids))
        if passes[0] not in allowed:
            r.fail(f"[threshold] 06 §3 '{row[0]}': 통과 {row[2]} 가 05 §2의 {', '.join(mids)} 목표({sorted(allowed)})와 다름")
        if not NUMBER_RE.search(row[3]):
            r.fail(f"[threshold] 06 §3 '{row[0]}': 실패 임계값에 숫자가 없음 (회색 지대를 정할 수 없음)")

    blocks = re.split(r"^### (MS\d)", section(read(prd, "09-milestones.md"), "## 2. 마일스톤 상세"), flags=re.M)
    for mid, body in zip(blocks[1::2], blocks[2::2]):
        m = re.search(r"종료 조건\s*:\s*(.*)", body)
        if not m:
            continue  # 기본 규칙이 이미 FAIL 처리
        if not M_ID_RE.search(m.group(1)):
            r.fail(f"[threshold] 09 {mid}: 종료 조건에 M# 인용이 없음")
        check(f"09 {mid} 종료 조건", m.group(1))
    r.ok("[threshold] 05 목표치와 03 · 06 · 09 숫자 대조 완료")


def rule_cost_sources(prd: Path, r: Report) -> None:
    """08 §2 월 비용 칸: 직접 확인한 값은 [n] 출처(URL + 확인일), 아니면 '확인 필요'. 기억으로 쓴 가격이 섞이는 것을 막는다."""
    t08 = read(prd, "08-tech-stack.md")
    sources = {}
    for line in t08.splitlines():
        m = re.match(r"\s*-\s*\[(\d+)\]\s*(.*)", line)
        if m:
            sources[m.group(1)] = m.group(2)
    for row in table_rows(section(t08, "## 2. 계층별 스택")):
        if len(row) < 6:
            continue
        cost = row[4]
        refs = re.findall(r"\[(\d+)\]", cost)
        if not refs and "확인 필요" not in cost:
            r.fail(f"[cost] 08 §2 '{row[0]}': 월 비용에 출처 번호([n])도 '확인 필요'도 없음 → '{cost[:30]}'")
        for n in refs:
            src = sources.get(n)
            if src is None:
                r.fail(f"[cost] 08 §2 '{row[0]}': 출처 [{n}] 이 출처 목록에 없음")
            elif not re.search(r"https?://", src) or not re.search(r"\d{4}-\d{2}-\d{2}", src):
                r.fail(f"[cost] 08 출처 [{n}]: URL 또는 확인일(YYYY-MM-DD)이 없음")
    r.ok("[cost] 08 비용 출처 검사 완료")


CYCLE_FIELDS = ["가설", "Build", "Measure", "사전 임계값", "Learn", "결정", "변경된 섹션"]


def rule_cycle_blocks(prd: Path, r: Report) -> None:
    """11의 Cycle 1 이후 블록이 bml-cycle.md §4 형식(7개 필드)인지. 빠지면 나중에 결정 이유를 되짚을 수 없다."""
    t11 = re.sub(r"<!--.*?-->", "", read(prd, "11-bml-log.md"), flags=re.S)
    summary = {row[0] for row in table_rows(section(t11, "## 사이클 요약")) if row}
    blocks = re.split(r"^## Cycle (\d+)(.*)$", t11, flags=re.M)
    # blocks = [pre, '0', 제목 나머지, body, '1', 제목 나머지, body, ...]
    for num, title, body in zip(blocks[1::3], blocks[2::3], blocks[3::3]):
        if num == "0":
            continue
        body = body.split("\n## ")[0]
        if not H_ID_RE.search(title):
            r.fail(f"[cycle] Cycle {num}: 제목에 대상 가설 H# 없음")
        for field in CYCLE_FIELDS:
            if not re.search(rf"^- {re.escape(field)}", body, flags=re.M):
                r.fail(f"[cycle] Cycle {num}: '- {field}' 줄 없음")
        # Measure는 한 줄일 수도, 들여쓴 하위 목록일 수도 있다
        measure = re.search(r"^- Measure.*(?:\n[ \t]+.*)*", body, flags=re.M)
        if measure and not (M_ID_RE.search(measure.group(0)) and NUMBER_RE.search(measure.group(0))):
            r.fail(f"[cycle] Cycle {num}: Measure 줄에 M# 와 측정값이 없음")
        decision = re.search(r"^- 결정.*", body, flags=re.M)
        if decision and not re.search(r"Persevere|Pivot|Kill|재실험", decision.group(0)):
            r.fail(f"[cycle] Cycle {num}: 결정이 Persevere / Pivot / Kill / 재실험 중 하나가 아님")
        if num not in summary:
            r.fail(f"[cycle] Cycle {num}: '사이클 요약' 표에 행이 없음")
    r.ok("[cycle] 사이클 블록 검사 완료")


def rule_mvp_is_ms0_scope(prd: Path, r: Report) -> None:
    """03 §3의 In은 MVP 0(MS0에서 검증하는 가설)만. 뒤 마일스톤 기능까지 In이면 MVP가 아니라 완제품 계획이다."""
    t03 = read(prd, "03-solution-and-mvp.md")
    blocks = re.split(r"^### (MS\d)", section(read(prd, "09-milestones.md"), "## 2. 마일스톤 상세"), flags=re.M)
    ms0 = dict(zip(blocks[1::2], blocks[2::2])).get("MS0", "")
    m = re.search(r"검증 가설\s*:\s*(.*)", ms0)
    ms0_h = set(H_ID_RE.findall(m.group(1))) if m else set()
    if not ms0_h:
        return  # 기본 규칙이 MS0 검증 가설 누락을 FAIL 처리
    for row in table_rows(section(t03, "## 3. MVP 범위 (In / Out)")):
        if len(row) >= 3 and row[1].lower().startswith("in"):
            later = sorted(set(H_ID_RE.findall(row[2])) - ms0_h)
            if later and not (set(H_ID_RE.findall(row[2])) & ms0_h):
                r.fail(f"[mvp0] 03 §3 In '{row[0][:20]}': {', '.join(later)} 는 MS0 검증 가설({', '.join(sorted(ms0_h))})이 아님 → Out으로 보내고 비고에 마일스톤을 적을 것")
    est = re.search(r"구축 기간 추정[^:\n]*:\s*(\d+(?:\.\d+)?)\s*일", t03)
    if not est:
        r.fail("[mvp0] 03 §3: '구축 기간 추정 (1인): N일' 줄이 없음")
    elif float(est.group(1)) > 10:
        r.fail(f"[mvp0] 03 §3: 구축 기간 {est.group(1)}일 — 상한 10영업일 초과")
    r.ok("[mvp0] MVP 0 범위 검사 완료")


CUSTOM_RULES: list = [
    rule_thresholds_match_metrics,
    rule_cost_sources,
    rule_cycle_blocks,
    rule_mvp_is_ms0_scope,
]

# ---------------------------------------------------------------------------


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    prd = Path(argv[1])
    strict = "--strict" in argv
    if not prd.is_dir():
        print(f"디렉터리 없음: {prd}")
        return 2

    r = Report()
    for rule in BASE_RULES + CUSTOM_RULES:
        try:
            rule(prd, r)
        except Exception as e:  # 규칙 자체의 버그가 검증을 멈추지 않도록
            r.fail(f"[internal] {rule.__name__} 실행 오류: {e}")

    print(f"validate_prd — {prd}\n")
    for m in r.fails:
        print("FAIL ", m)
    for m in r.warns:
        print("WARN ", m)
    for m in r.passes:
        print("ok   ", m)
    print(f"\n결과: FAIL {len(r.fails)} · WARN {len(r.warns)} · ok {len(r.passes)}")
    failed = bool(r.fails) or (strict and bool(r.warns))
    print("=> " + ("실패 — 위 항목을 고치고 다시 실행" if failed else "통과"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
