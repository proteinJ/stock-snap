"""scripts/dora.py의 API 수집, 등급 판정, 리포트·차트 출력 테스트 (커버리지 80% 기준용).

네트워크는 쓰지 않고 가짜 세션과 임시 폴더로 확인한다.
"""

from datetime import UTC, datetime
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import dora  # noqa: E402

plt.switch_backend("Agg")  # 화면이 없는 CI에서도 차트를 그릴 수 있게


class FakeResponse:
    def __init__(self, payload, link: str = "") -> None:
        self._payload = payload
        self.headers = {"Link": link}

    def raise_for_status(self) -> None:
        pass

    def json(self):
        return self._payload


def make_api(responses: dict) -> dora.GitHubApi:
    """URL별로 미리 정한 응답 목록을 순서대로 돌려주는 가짜 세션을 단 GitHubApi."""
    api = dora.GitHubApi(repository="o/r", token="t")

    class Session:
        headers: dict = {}

        def get(self, url, params=None, timeout=None):
            return responses[url].pop(0)

    api.session = Session()
    return api


def test_paginate_follows_link_header_and_unwraps_workflow_runs() -> None:
    first = FakeResponse({"workflow_runs": [{"id": 1}, "x"]}, '<https://next>; rel="next"')
    second = FakeResponse({"items": [{"id": 2}]})
    api = make_api({"https://first": [first], "https://next": [second]})

    assert api.paginate("https://first") == [{"id": 1}, {"id": 2}]


def test_paginate_ignores_dict_without_list_and_keeps_list_payload() -> None:
    api = make_api({"https://a": [FakeResponse({"items": "oops"})], "https://b": [FakeResponse([{"id": 3}])]})

    assert api.paginate("https://a") == []
    assert api.paginate("https://b") == [{"id": 3}]


def test_fetch_helpers_filter_and_parse_results() -> None:
    base = "https://api.github.com/repos/o/r"
    api = make_api(
        {
            f"{base}/actions/workflows/deploy.yml/runs": [FakeResponse({"workflow_runs": [{"id": 1}]})],
            f"{base}/pulls": [
                FakeResponse([{"number": 1, "merged_at": "x", "merge_commit_sha": "s"}, {"number": 2, "merged_at": None}])
            ],
            f"{base}/pulls/1/commits": [
                FakeResponse([{"commit": {"author": {"date": "2026-10-01T00:00:00Z"}}}]),
            ],
            f"{base}/pulls/2/commits": [FakeResponse([])],
            f"{base}/issues": [FakeResponse([{"number": 5}, {"number": 6, "pull_request": {}}])],
        }
    )

    assert api.fetch_deploy_workflow_runs() == [{"id": 1}]
    assert [pr["number"] for pr in api.fetch_merged_pull_requests()] == [1]
    assert api.fetch_pr_first_commit_author_date(1) == datetime(2026, 10, 1, tzinfo=UTC)
    assert api.fetch_pr_first_commit_author_date(2) is None
    assert [issue["number"] for issue in api.fetch_incident_issues()] == [5]


def test_request_raises_on_http_error() -> None:
    api = dora.GitHubApi(repository="o/r", token="t")

    class Failing:
        def raise_for_status(self) -> None:
            raise RuntimeError("403")

    class Session:
        def get(self, url, params=None, timeout=None):
            return Failing()

    api.session = Session()
    with pytest.raises(RuntimeError):
        api.paginate("https://x")


def test_date_helpers() -> None:
    assert dora.parse_github_datetime(None) is None
    assert dora.parse_github_datetime("2026-10-01T09:00:00Z") == datetime(2026, 10, 1, 9, tzinfo=UTC)
    assert dora.iso_week_label(datetime(2026, 10, 1, tzinfo=UTC)) == "2026-W40"
    starts = dora.recent_week_starts(datetime(2026, 10, 1, 15, tzinfo=UTC), count=3)
    assert [s.day for s in starts] == [14, 21, 28]  # 월요일 3개, 9월 14·21·28일
    assert all(s.weekday() == 0 and s.hour == 0 for s in starts)


@pytest.mark.parametrize(
    ("value", "grade"),
    [(None, "N/A"), (7, "Elite"), (1, "High"), (0.25, "Medium"), (0, "Low")],
)
def test_grade_deployment_frequency(value, grade) -> None:
    assert dora.grade_deployment_frequency(value) == grade


@pytest.mark.parametrize(
    ("value", "grade"),
    [(None, "N/A"), (10.0, "Elite"), (100.0, "High"), (500.0, "Medium"), (900.0, "Low")],
)
def test_grade_lead_time_and_mttr_use_hour_thresholds(value, grade) -> None:
    assert dora.grade_lead_time(value) == grade
    assert dora.grade_mttr(value) == grade


@pytest.mark.parametrize(
    ("value", "grade"),
    [(None, "N/A"), (0.1, "Elite"), (0.2, "High"), (0.4, "Medium"), (0.5, "Low")],
)
def test_grade_change_failure_rate_uses_ratio_thresholds(value, grade) -> None:
    assert dora.grade_change_failure_rate(value) == grade


def test_build_metric_rows_rounds_floats_and_keeps_missing_as_none() -> None:
    rows = dora.build_metric_rows(["2026-W40"], {"2026-W40": 2}, {"2026-W40": 1.234}, {}, {"2026-W40": 3})

    assert rows == [
        {
            "week": "2026-W40",
            "deployment_frequency": 2,
            "lead_time_hours": 1.23,
            "change_failure_rate": None,
            "mttr_hours": None,  # float이 아닌 값(int)은 None 처리
        }
    ]


def test_format_and_delta_helpers() -> None:
    assert dora._format_metric(None) == "N/A"
    assert dora._format_metric(3) == "3"
    assert dora._format_metric(1.5, "hours") == "1.50 hours"
    assert dora._delta(None, 1) == "N/A"
    assert dora._delta(3, 1) == "+2"
    assert dora._delta(1.0, 2.5, "hours") == "-1.50 hours"


def test_write_weekly_report_includes_grades_and_delta(tmp_path: Path) -> None:
    rows = [
        {"week": "2026-W39", "deployment_frequency": 1, "lead_time_hours": 10.0, "change_failure_rate": 0.1, "mttr_hours": 5.0},
        {"week": "2026-W40", "deployment_frequency": 3, "lead_time_hours": 4.0, "change_failure_rate": None, "mttr_hours": None},
    ]

    path = dora.write_weekly_report(rows, tmp_path)

    text = path.read_text(encoding="utf-8")
    assert path.name == "weekly-2026-W40.md"
    assert "Deployment Frequency: 3 (High)" in text
    assert "Deployment Frequency: +2" in text
    assert "Change Failure Rate: N/A (N/A)" in text


def test_write_weekly_report_with_single_row_compares_with_itself(tmp_path: Path) -> None:
    rows = [{"week": "2026-W40", "deployment_frequency": 0, "lead_time_hours": None, "change_failure_rate": None, "mttr_hours": None}]

    assert "Deployment Frequency: +0" in dora.write_weekly_report(rows, tmp_path).read_text(encoding="utf-8")


def test_render_dashboard_image_creates_png_in_new_folder(tmp_path: Path) -> None:
    rows = dora.build_metric_rows(["2026-W40"], {"2026-W40": 1}, {"2026-W40": 2.0}, {"2026-W40": 0.1}, {"2026-W40": 3.0})
    out = tmp_path / "nested" / "dashboard.png"

    dora.render_dashboard_image(rows, out)

    assert out.stat().st_size > 0


def test_generate_outputs_requires_repository_and_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)

    with pytest.raises(RuntimeError, match="GITHUB_REPOSITORY"):
        dora.generate_outputs()


def test_generate_outputs_writes_metrics_report_and_image(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeApi:
        def __init__(self, repository: str, token: str) -> None:
            pass

        def fetch_deploy_workflow_runs(self):
            now = datetime.now(UTC).isoformat()
            return [{"event": "push", "conclusion": "success", "updated_at": now, "head_sha": "sha-1"}]

        def fetch_merged_pull_requests(self):
            return [{"number": 1, "merge_commit_sha": "sha-1"}, {"number": "bad"}]

        def fetch_pr_first_commit_author_date(self, number: int):
            return datetime(2020, 1, 1, tzinfo=UTC)

        def fetch_incident_issues(self):
            return []

    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    monkeypatch.setattr(dora, "GitHubApi", FakeApi)
    monkeypatch.chdir(tmp_path)

    dora.generate_outputs()

    assert (tmp_path / "metrics" / "dora.json").exists()
    assert list((tmp_path / "reports").glob("weekly-*.md"))
    assert (tmp_path / "docs" / "images" / "dora-dashboard.png").exists()


def test_compute_functions_skip_incomplete_records() -> None:
    labels = ["2026-W40"]
    # 닫히지 않았거나 닫힘이 생성보다 이른 이슈는 MTTR에서 빠진다
    issues = [
        {"created_at": "2026-10-01T00:00:00Z", "closed_at": None},
        {"created_at": "2026-10-01T10:00:00Z", "closed_at": "2026-10-01T00:00:00Z"},
        {"created_at": None},
    ]
    assert dora.compute_mttr_hours(issues, labels) == {"2026-W40": None}
    assert dora.compute_change_failure_rate(issues, {"2026-W40": 2}, labels) == {"2026-W40": 1.0}  # created_at이 있는 2건 ÷ 배포 2회
    # 배포 정보가 없는 run과 병합 정보가 없는 PR은 리드타임에서 빠진다
    runs = [{"head_sha": None, "updated_at": "2026-10-01T00:00:00Z"}]
    prs = [{"number": 1, "merge_commit_sha": "s"}, {"number": "x"}]
    assert dora.compute_lead_time_for_changes(prs, {1: datetime(2026, 9, 30, tzinfo=UTC)}, runs, labels) == {"2026-W40": None}
