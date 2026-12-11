import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / ".claude" / "skills" / "lean-prd" / "scripts" / "validate_prd.py"

spec = importlib.util.spec_from_file_location("validate_prd", SCRIPT)
validate_prd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_prd)

METRICS = """## 2. AARRR 지표

| ID | 단계 | 지표 | 정의 | 기준값 | 목표 (MVP) | 목표 근거 | 검증 가설 |
|---|---|---|---|---|---|---|---|
| M1 | Activation | 클릭 비율 | a / b | 측정 전 | ≥ 50% | 임의-보정 예정 | H1 |
"""


def _run(rule, tmp_path: Path, files: dict[str, str]) -> list[str]:
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    report = validate_prd.Report()
    rule(tmp_path, report)
    return report.fails


def _experiment(passing: str) -> str:
    return f"## 3. 판단 기준\n\n| 실험 | 지표 | 통과 ≥ | 실패 < | 회색 |\n|---|---|---|---|---|\n| E1 | M1 | {passing} | 30% | 재시도 |\n"


def test_threshold_rule_catches_number_that_differs_from_metric_target(tmp_path: Path) -> None:
    rule = validate_prd.rule_thresholds_match_metrics
    same = _run(rule, tmp_path, {"05-metrics.md": METRICS, "06-experiment-plan.md": _experiment("50%")})
    assert same == []

    different = _run(rule, tmp_path, {"06-experiment-plan.md": _experiment("40%")})
    assert len(different) == 1 and "06 §3 'E1'" in different[0]


def test_cost_rule_requires_source_or_unverified_mark(tmp_path: Path) -> None:
    def stack(cost: str) -> str:
        return (
            "## 2. 계층별 스택\n\n| 계층 | 선택 | 근거 | 대안 | 월 비용 | 리스크 |\n|---|---|---|---|---|---|\n"
            f"| 호스팅 | Pages | ① | Vercel | {cost} | 한도 |\n\n출처:\n- [1] https://example.com/pricing (확인일 2026-12-11)\n"
        )

    rule = validate_prd.rule_cost_sources
    assert _run(rule, tmp_path, {"08-tech-stack.md": stack("$0 [1]")}) == []
    assert _run(rule, tmp_path, {"08-tech-stack.md": stack("$0 (확인 필요)")}) == []
    assert len(_run(rule, tmp_path, {"08-tech-stack.md": stack("$0")})) == 1
    assert len(_run(rule, tmp_path, {"08-tech-stack.md": stack("$0 [2]")})) == 1


def test_cycle_rule_requires_all_fields_and_summary_row(tmp_path: Path) -> None:
    fields = [
        "- 가설(그대로 인용): H1",
        "- Build: 시나리오",
        "- Measure: M1 10명 중 6명",
        "- 사전 임계값: 통과 ≥ 50% / 실패 < 30%",
        "- Learn: 통과",
        "- 결정: Persevere",
        "- 변경된 섹션: 01",
    ]

    def log(lines: list[str], summary_row: str = "| 1 | 2026-12-11 | H1 |\n") -> str:
        return (
            "## 사이클 요약\n\n| Cycle | 날짜 | 가설 |\n|---|---|---|\n| 0 | — | — |\n"
            + summary_row
            + "\n## Cycle 0 — 초기 가정\n\n- 기본 가정: 없음\n\n## Cycle 1 — 2026-12-11 — 대상 가설: H1\n"
            + "\n".join(lines)
            + "\n\n## 검토 메모\n"
        )

    rule = validate_prd.rule_cycle_blocks
    assert _run(rule, tmp_path, {"11-bml-log.md": log(fields)}) == []

    missing_field = _run(rule, tmp_path, {"11-bml-log.md": log(fields[:4] + fields[5:])})
    assert missing_field == ["[cycle] Cycle 1: '- Learn' 줄 없음"]

    missing_row = _run(rule, tmp_path, {"11-bml-log.md": log(fields, summary_row="")})
    assert missing_row == ["[cycle] Cycle 1: '사이클 요약' 표에 행이 없음"]


def test_mvp0_rule_rejects_in_items_for_later_milestones(tmp_path: Path) -> None:
    milestones = "## 2. 마일스톤 상세\n\n### MS0 — 문제 검증\n- 검증 가설: H1\n\n### MS1 — 가치 검증\n- 검증 가설: H2\n"

    def mvp(hypothesis: str, days: str = "4") -> str:
        return (
            "## 3. MVP 범위 (In / Out)\n\n| 기능 | In/Out | 검증 가설 | 비고 |\n|---|---|---|---|\n"
            f"| 요약 페이지 | In | {hypothesis} | |\n| 이벤트 | In | — | 측정 장치 |\n\n구축 기간 추정 (1인): {days}일\n"
        )

    rule = validate_prd.rule_mvp_is_ms0_scope
    assert _run(rule, tmp_path, {"09-milestones.md": milestones, "03-solution-and-mvp.md": mvp("H1")}) == []
    assert len(_run(rule, tmp_path, {"03-solution-and-mvp.md": mvp("H2")})) == 1
    assert len(_run(rule, tmp_path, {"03-solution-and-mvp.md": mvp("H1", days="12")})) == 1


def test_id_patterns_match_ids_followed_by_korean_particles() -> None:
    assert validate_prd.H_ID_RE.findall("H1은 통과, H12가 남음") == ["H1", "H12"]
    assert validate_prd.M_ID_RE.findall("M7이 30% 이상, MS0, PM1") == ["M7"]
