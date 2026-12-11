import json
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = REPO_ROOT / ".github" / "workflows"


def _load(name: str) -> dict:
    workflow = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    workflow["on"] = workflow.pop(True)  # PyYAML은 키 on을 True로 읽는다
    return workflow


def test_docker_workflow_builds_checks_then_pushes_to_ghcr() -> None:
    workflow = _load("docker.yml")

    assert workflow["on"]["push"]["branches"] == ["main"]
    assert workflow["on"]["push"]["tags"] == ["v*"]
    assert "workflow_dispatch" in workflow["on"]
    assert "pull_request" not in workflow["on"]
    assert workflow["permissions"] == {"contents": "read", "packages": "write"}
    assert workflow["env"] == {"REGISTRY": "ghcr.io", "IMAGE": "ghcr.io/proteinj/stock-snap"}

    steps = workflow["jobs"]["build-push"]["steps"]
    uses = [step.get("uses", "").split("@")[0] for step in steps]
    assert uses[:3] == ["actions/checkout", "docker/login-action", "docker/build-push-action"]
    # 푸시는 헬스 체크 뒤에만 한다
    assert steps[2]["with"].get("push") is None
    assert "curl" in steps[3]["run"]
    assert "docker push" in steps[4]["run"]


def test_dependabot_groups_minor_and_patch_updates() -> None:
    config = yaml.safe_load((REPO_ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8"))
    updates = {update["package-ecosystem"]: update for update in config["updates"]}

    assert updates["npm"]["directory"] == "/packages/flags"
    for ecosystem in ("pip", "github-actions", "npm"):
        (group,) = updates[ecosystem]["groups"].values()
        assert group["update-types"] == ["minor", "patch"]
        assert updates[ecosystem]["schedule"]["interval"] == "weekly"


def test_automerge_is_limited_to_dependabot_patch_and_minor() -> None:
    job = _load("dependabot-automerge.yml")["jobs"]["automerge"]

    assert job["if"] == "github.event.pull_request.user.login == 'dependabot[bot]'"
    merge_step = job["steps"][-1]
    assert "gh pr merge --auto" in merge_step["run"]
    assert "semver-patch" in merge_step["if"]
    assert "semver-minor" in merge_step["if"]
    assert "semver-major" not in merge_step["if"]


def test_security_audit_runs_weekly_and_can_write_issues() -> None:
    workflow = _load("security-audit.yml")

    assert {"schedule", "workflow_dispatch"} <= set(workflow["on"])
    assert workflow["permissions"]["issues"] == "write"
    script = workflow["jobs"]["npm-audit"]["steps"][-1]["run"]
    assert "npm audit --json" in script
    assert "--label security" in script


def test_healthcheck_skips_without_url_and_opens_incident_on_failure() -> None:
    workflow = _load("healthcheck.yml")

    assert {"schedule", "workflow_dispatch"} <= set(workflow["on"])
    job = workflow["jobs"]["check"]
    assert job["if"] == "vars.VERCEL_URL != ''"
    check_step, issue_step = job["steps"]
    assert "/api/health" in check_step["run"]
    assert "seq 1 30" in check_step["run"]
    assert issue_step["if"] == "failure()"
    assert "--label incident" in issue_step["run"]


def test_vercel_serves_site_directory_with_health_function() -> None:
    config = json.loads((REPO_ROOT / "vercel.json").read_text(encoding="utf-8"))

    assert config["outputDirectory"] == "site"
    assert (REPO_ROOT / "api" / "health.js").is_file()
