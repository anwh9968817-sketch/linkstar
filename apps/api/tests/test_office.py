from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from app.db import (
    Agent,
    AgentConfig,
    Artifact,
    FileRecord,
    Job,
    Membership,
    Organization,
    Task,
    User,
    engine,
    now,
    transaction,
)
from app.main import app
from app.providers import ads, inspect_demo_data, selection
from app.seed import demo_fixture, seed_organization
from app.services import event
from app.worker import claim_job, heartbeat, process_claim


def create(client, template="content_package", inputs=None, key=None):
    response = client.post(
        "/api/v1/tasks",
        headers={"Idempotency-Key": key or uuid4().hex},
        json={
            "template_key": template,
            "goal": "验收测试：检查实际任务闭环",
            "input": inputs or {},
        },
    )
    assert response.status_code == 202, response.text
    return response.json()


def drain(limit=30):
    for _ in range(limit):
        with transaction() as db:
            db.execute(
                text("UPDATE jobs SET available_at = now() WHERE status='queued'")
            )
        claim = claim_job()
        if not claim:
            return
        assert process_claim(claim)
    raise AssertionError("Worker did not drain queue")


@pytest.mark.parametrize(
    "path",
    [
        "/tasks",
        "/office/snapshot",
        "/events",
        "/events/poll",
        f"/files/{uuid4()}/download",
    ],
)
def test_unauthenticated_business_endpoints(path):
    with TestClient(app) as client:
        assert client.get("/api/v1" + path).status_code == 401


def test_login_csrf_revocation_and_rate_limit(client, owner):
    no_csrf = client.post(
        "/api/v1/tasks",
        headers={"X-CSRF-Token": "wrong"},
        json={"template_key": "content_package", "goal": "CSRF check"},
    )
    assert no_csrf.status_code == 403
    wrong_origin = client.post(
        "/api/v1/auth/logout", headers={"Origin": "https://untrusted.invalid"}
    )
    assert wrong_origin.status_code == 403
    with transaction() as db:
        db.get(User, owner["user_id"]).disabled = True
    assert client.get("/api/v1/tasks").status_code == 403
    with TestClient(app) as unauth:
        for _ in range(10):
            assert (
                unauth.post(
                    "/api/v1/auth/login",
                    json={"login": "unknown", "password": "invalid"},
                ).status_code
                == 401
            )
        assert (
            unauth.post(
                "/api/v1/auth/login", json={"login": "unknown", "password": "invalid"}
            ).status_code
            == 429
        )


def test_organization_seed_and_immutable_config(client, owner):
    heartbeat()
    snapshot = client.get("/api/v1/office/snapshot").json()
    assert len(snapshot["agents"]) == 12
    assert len(snapshot["departments"]) == 4
    assert snapshot["worker_online"] is True
    with transaction() as db:
        seed_organization(db, db.get(Organization, owner["org_id"]))
        assert db.scalar(select(func.count()).select_from(Agent)) == 12
    with pytest.raises(Exception, match="immutable"):
        with transaction() as db:
            config = db.scalar(select(AgentConfig).limit(1))
            config.config = {"changed": True}
    assert client.get("/api/v1/office/snapshot").status_code == 200


def test_idempotency_and_persistence(client):
    key = uuid4().hex
    task = create(client, key=key)
    again = create(client, key=key)
    assert task["id"] == again["id"]
    conflict = client.post(
        "/api/v1/tasks",
        headers={"Idempotency-Key": key},
        json={"template_key": "content_package", "goal": "changed goal"},
    )
    assert conflict.status_code == 409
    engine.dispose()  # A new connection sees committed tasks, independent of request memory.
    assert (
        client.get(f"/api/v1/tasks/{task['id']}").json()["task"]["goal"] == task["goal"]
    )
    with transaction() as db:
        assert db.scalar(select(func.count()).select_from(Job)) == 1


@pytest.mark.parametrize(
    "template",
    ["content_package", "bd_shortlist", "selection_analysis", "ads_analysis"],
)
def test_demo_execution_approval_and_real_files(client, template):
    task = create(client, template)
    drain()
    detail = client.get(f"/api/v1/tasks/{task['id']}").json()
    assert detail["task"]["status"] == "in_review"
    assert detail["runs"][0]["step"] == 4
    artifact = detail["artifacts"][0]
    assert len(artifact["files"]) == 2
    for record in artifact["files"]:
        download = client.get(f"/api/v1/files/{record['id']}/download")
        assert download.status_code == 200
        assert len(download.content) == record["size_bytes"]
        assert "attachment" in download.headers["content-disposition"]
        assert not record["original_name"].endswith(".mp4")
    approval = detail["approvals"][0]
    body = {
        "decision": "approve",
        "expected_revision": approval["revision"],
        "payload_hash": approval["payload_hash"],
    }
    assert (
        client.post(
            f"/api/v1/approvals/{approval['id']}/decision",
            json={**body, "payload_hash": "changed"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            f"/api/v1/approvals/{approval['id']}/decision", json=body
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/approvals/{approval['id']}/decision", json=body
        ).status_code
        == 409
    )
    assert (
        client.get(f"/api/v1/tasks/{task['id']}").json()["task"]["status"]
        == "succeeded"
    )
    if template == "content_package":
        shots = artifact["content"]["shots"]
        assert shots[0]["start_sec"] == 0 and shots[-1]["end_sec"] == 30
        assert all(a["end_sec"] == b["start_sec"] for a, b in zip(shots, shots[1:]))
    if template == "bd_shortlist":
        assert artifact["content"]["actual"] < artifact["content"]["requested"]
        assert all(
            c["outreach_status"] == "draft_only"
            for c in artifact["content"]["candidates"]
        )


def test_missing_input_failure_retry_cancel(client):
    task = create(client, inputs={"missing_language": True})
    drain()
    waiting = client.get(f"/api/v1/tasks/{task['id']}").json()["task"]
    assert waiting["status"] == "waiting_input"
    assert (
        client.post(
            f"/api/v1/tasks/{task['id']}/input",
            json={
                "expected_revision": waiting["revision"],
                "input": {"language": "es-US"},
            },
        ).status_code
        == 202
    )
    drain()
    assert (
        client.get(f"/api/v1/tasks/{task['id']}").json()["task"]["status"]
        == "in_review"
    )
    failure = create(client, inputs={"simulate_failure": True})
    drain()
    failed = client.get(f"/api/v1/tasks/{failure['id']}").json()["task"]
    assert failed["status"] == "failed"
    assert (
        client.post(
            f"/api/v1/tasks/{failed['id']}/retry",
            json={"expected_revision": failed["revision"]},
        ).status_code
        == 202
    )
    drain()
    retried = client.get(f"/api/v1/tasks/{failure['id']}").json()
    assert retried["task"]["status"] == "in_review" and len(retried["runs"]) == 2
    cancel = create(client)
    assert (
        client.post(
            f"/api/v1/tasks/{cancel['id']}/cancel",
            json={"expected_revision": cancel["revision"]},
        ).status_code
        == 202
    )
    drain()
    cancelled = client.get(f"/api/v1/tasks/{cancel['id']}").json()
    assert cancelled["task"]["status"] == "cancelled" and not cancelled["artifacts"]
    assert (
        client.post(
            f"/api/v1/tasks/{cancel['id']}/cancel",
            json={"expected_revision": cancelled["task"]["revision"]},
        ).status_code
        == 409
    )


def test_rejected_artifact_retains_history(client):
    task = create(client)
    drain()
    approval = client.get(f"/api/v1/tasks/{task['id']}").json()["approvals"][0]
    assert (
        client.post(
            f"/api/v1/approvals/{approval['id']}/decision",
            json={
                "decision": "reject",
                "expected_revision": approval["revision"],
                "payload_hash": approval["payload_hash"],
            },
        ).status_code
        == 200
    )
    failed = client.get(f"/api/v1/tasks/{task['id']}").json()["task"]
    assert (
        client.post(
            f"/api/v1/tasks/{task['id']}/retry",
            json={"expected_revision": failed["revision"]},
        ).status_code
        == 202
    )
    drain()
    artifacts = client.get(f"/api/v1/tasks/{task['id']}").json()["artifacts"]
    assert len(artifacts) == 2 and {a["version"] for a in artifacts} == {1, 2}


def test_worker_crash_reclaim_and_fencing(client):
    task = create(client)
    old_claim = claim_job("crashed-worker")
    with transaction() as db:
        db.get(Job, old_claim[0]).lease_until = now() - timedelta(seconds=1)
    new_claim = claim_job("replacement-worker")
    assert new_claim[1] > old_claim[1]
    assert process_claim(old_claim) is False
    assert process_claim(new_claim) is True
    drain()
    with transaction() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(Artifact)
                .where(Artifact.task_id == UUID(task["id"]))
            )
            == 1
        )


def test_permission_scopes_files_events_and_revoked_worker(client, owner):
    content = create(client)
    bd = create(client, "bd_shortlist")
    drain()
    bd_file = client.get(f"/api/v1/tasks/{bd['id']}").json()["artifacts"][0]["files"][
        0
    ]["id"]
    with transaction() as db:
        member = db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        )
        member.role, member.department_scopes = "operator", ["content"]
    assert client.get(f"/api/v1/tasks/{bd['id']}").status_code == 404
    assert client.get(f"/api/v1/files/{bd_file}/download").status_code == 404
    assert (
        client.post(
            "/api/v1/tasks",
            headers={"Idempotency-Key": uuid4().hex},
            json={"template_key": "bd_shortlist", "goal": "unauthorized"},
        ).status_code
        == 403
    )
    visible = client.get("/api/v1/events/poll?after=0").json()
    assert all(item["task_id"] != bd["id"] for item in visible["items"])
    assert visible["cursor"] > 0
    approval = client.get(f"/api/v1/tasks/{content['id']}").json()["approvals"][0]
    assert (
        client.post(
            f"/api/v1/approvals/{approval['id']}/decision",
            json={
                "decision": "approve",
                "expected_revision": approval["revision"],
                "payload_hash": approval["payload_hash"],
            },
        ).status_code
        == 403
    )
    queued = create(client)
    with transaction() as db:
        db.get(User, owner["user_id"]).disabled = True
    drain()
    with transaction() as db:
        assert db.get(Task, UUID(queued["id"])).blocked_reason == "PERMISSION_REVOKED"


def test_event_cursor_commit_order_and_replay(client, owner):
    before = client.get("/api/v1/office/snapshot").json()["cursor"]

    def add_event(number):
        with transaction() as db:
            event(db, owner["org_id"], "acceptance.concurrent", number=number)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(add_event, range(8)))
    page = client.get(f"/api/v1/events/poll?after={before}").json()
    cursors = [item["cursor"] for item in page["items"]]
    assert cursors == list(range(before + 1, before + 9))
    assert (
        client.get(f"/api/v1/events/poll?after={page['cursor']}").json()["items"] == []
    )


def test_controlled_upload_and_download(client):
    result = client.post(
        "/api/v1/files",
        files={"file": ("../../note.md", "# Safe local text\n", "text/markdown")},
    )
    assert result.status_code == 201
    record = result.json()
    assert record["original_name"] == "note.md"
    assert (
        client.get(f"/api/v1/files/{record['id']}/download").content
        == b"# Safe local text\n"
    )
    assert (
        client.post(
            "/api/v1/files",
            files={"file": ("run.html", "<script>bad()</script>", "text/html")},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/files",
            files={"file": ("large.txt", b"a" * (5 * 1024 * 1024 + 1), "text/plain")},
        ).status_code
        == 413
    )
    with transaction() as db:
        file = db.get(FileRecord, UUID(record["id"]))
        file.storage_key = "../../etc/passwd"
    assert client.get(f"/api/v1/files/{record['id']}/download").status_code == 404


def test_tool_boundaries_and_metrics():
    with pytest.raises(ValueError):
        inspect_demo_data(None, uuid4(), {"kind": "creator", "org_id": "forged"})
    with pytest.raises(ValueError):
        inspect_demo_data(None, uuid4(), {"kind": "secrets"})
    result = ads(
        [
            {
                "currency": "USD",
                "source_timezone": "UTC",
                "attribution_window": "7d",
                "impressions": 0,
                "clicks": 0,
                "spend": 0,
                "attributed_orders": 0,
                "attributed_revenue": 0,
            },
            {
                "currency": "EUR",
                "source_timezone": "UTC",
                "attribution_window": "7d",
                "impressions": 100,
                "clicks": 2,
                "spend": 5,
                "attributed_orders": 1,
                "attributed_revenue": 15,
            },
        ]
    )
    assert len(result["summaries"]) == 2
    assert result["summaries"][0]["roas"] is None
    assert Decimal(result["summaries"][1]["roas"]) == Decimal(3)
    costs = [r[2] for r in demo_fixture() if r[0] == "cost"]
    values = selection(costs)["results"]
    assert values[0]["unit_contribution_before_ads"] == "22.69"
    assert values[1]["unit_contribution_before_ads"] is None


@pytest.mark.parametrize("variable", ["TASK_MAX_MODEL_CALLS", "TASK_MAX_TOOL_CALLS"])
def test_runtime_limits_are_enforced(client, monkeypatch, variable):
    monkeypatch.setenv(variable, "0")
    task = create(client)
    drain()
    detail = client.get(f"/api/v1/tasks/{task['id']}").json()
    assert detail["task"]["status"] == "failed"
    assert detail["task"]["blocked_reason"] in {"MODEL_CALL_LIMIT", "TOOL_CALL_LIMIT"}
    assert detail["artifacts"] == []


def test_untrusted_input_cannot_select_tools_or_data_mode(client):
    for inputs in [
        {"org_id": str(uuid4())},
        {"data_mode": "live"},
        {"tool": "send_creator_message"},
        {"candidate_limit": 100000},
    ]:
        response = client.post(
            "/api/v1/tasks",
            headers={"Idempotency-Key": uuid4().hex},
            json={
                "template_key": "bd_shortlist",
                "goal": "拒绝不可信字段",
                "input": inputs,
            },
        )
        assert response.status_code == 422
