from dataclasses import replace
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, text

from app.db import Artifact, Membership, Organization, PluginState, Task, transaction
from app.plugins.contracts import ExecutionPlan, PluginError, binding
from app.plugins.registry import REGISTRY, Registry
from app.plugins.runtime import read_data
from app.plugins.builtin import read_demo
import app.plugins.runtime as runtime
import app.providers as providers
import app.plugins.registry as registry_module
from app.worker import claim_job, process_claim


def create(client, **extra):
    return client.post(
        "/api/v1/tasks",
        headers={"Idempotency-Key": uuid4().hex},
        json={"template_key": "selection_analysis", "goal": "插件选品测试", **extra},
    )


def step():
    with transaction() as db:
        db.execute(text("UPDATE jobs SET available_at=now() WHERE status='queued'"))
    claim = claim_job()
    if claim:
        assert process_claim(claim)
    return claim


def finish():
    for _ in range(8):
        if not step():
            return
    raise AssertionError("Plugin task failed to drain")


def toggle(client, id, enabled, revision=0):
    return client.patch(
        f"/api/v1/plugins/{id}",
        json={"enabled": enabled, "expected_revision": revision},
    )


def test_plugin_catalog_and_registry_contract(client):
    page = client.get("/api/v1/plugins").json()
    assert page["can_manage"] and len(page["items"]) == 6
    assert sum(p["manifest"]["kind"] == "strategy" for p in page["items"]) == 5
    assert all(
        p["status"] == "demo_only" and not p["manifest"]["external_access"]
        for p in page["items"]
    )
    plugin = REGISTRY.default("selection_analysis")
    with pytest.raises(PluginError, match="PLUGIN_DUPLICATE"):
        Registry([plugin, plugin])
    connector = REGISTRY.get("source.synthetic")
    incompatible = replace(
        connector,
        manifest=connector.manifest.model_copy(
            update={"capabilities": ("ads.metrics.v1",)}
        ),
    )
    plan = ExecutionPlan(
        strategy=binding(plugin),
        connector=binding(incompatible),
        capability="product.unit-costs.v1",
    )
    with pytest.raises(PluginError, match="PLUGIN_CAPABILITY_MISSING"):
        Registry([plugin, incompatible]).resolve(plan, "selection_analysis")


def test_second_selection_strategy_and_frozen_exports(client):
    response = create(
        client,
        strategy_id="selection.ad-cost-ceiling",
        strategy_config={"target_contribution": "2.50"},
    )
    assert response.status_code == 202, response.text
    task = response.json()
    plan = task["execution_plan"]
    assert plan["strategy"]["id"] == "selection.ad-cost-ceiling"
    assert plan["parameters"] == {"target_contribution": "2.50"}
    finish()
    detail = client.get(f"/api/v1/tasks/{task['id']}").json()
    assert detail["task"]["status"] == "in_review"
    artifact = detail["artifacts"][0]
    assert artifact["validation"]["execution_plan"] == plan
    complete = [r for r in artifact["content"]["results"] if r["status"] == "complete"]
    assert complete
    for row in complete:
        assert Decimal(row["ad_cost_ceiling_per_order"]) == max(
            Decimal(0), Decimal(row["unit_contribution_before_ads"]) - Decimal("2.50")
        )
    json_file = next(
        f for f in artifact["files"] if f["original_name"].endswith(".json")
    )
    exported = client.get(f"/api/v1/files/{json_file['id']}/download").json()
    assert exported["execution_plan"] == plan


@pytest.mark.parametrize(
    "extra,code",
    [
        ({"strategy_id": "not.registered"}, "PLUGIN_NOT_REGISTERED"),
        ({"connector_id": "source.fastmoss"}, "PLUGIN_NOT_REGISTERED"),
        ({"strategy_id": "content.script-package"}, "PLUGIN_TEMPLATE_MISMATCH"),
        ({"strategy_id": "source.synthetic"}, "PLUGIN_KIND_MISMATCH"),
        (
            {
                "strategy_id": "selection.ad-cost-ceiling",
                "strategy_config": {"target_contribution": "-1"},
            },
            "PLUGIN_PARAMETERS_INVALID",
        ),
        (
            {"strategy_config": {"api_key": "placeholder-not-a-secret"}},
            "PLUGIN_PARAMETERS_INVALID",
        ),
    ],
)
def test_invalid_or_unavailable_plugins_reject_without_fallback(client, extra, code):
    response = create(client, **extra)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == code


def test_disable_at_final_checkpoint_and_retry_same_plan(client):
    task = create(client).json()
    for _ in range(3):
        assert step()
    assert toggle(client, "selection.unit-contribution", False).status_code == 200
    assert create(client).json()["error"]["code"] == "PLUGIN_DISABLED"
    finish()
    detail = client.get(f"/api/v1/tasks/{task['id']}").json()
    assert detail["task"]["blocked_reason"] == "PLUGIN_DISABLED"
    assert detail["artifacts"] == []
    assert toggle(client, "selection.unit-contribution", True, 0).status_code == 409
    assert toggle(client, "selection.unit-contribution", True, 1).status_code == 200
    assert (
        client.post(
            f"/api/v1/tasks/{task['id']}/retry",
            json={"expected_revision": detail["task"]["revision"]},
        ).status_code
        == 202
    )
    finish()
    done = client.get(f"/api/v1/tasks/{task['id']}").json()
    assert done["task"]["status"] == "in_review"
    assert done["task"]["execution_plan"] == task["execution_plan"]


def test_plugin_state_tenant_scope_and_role_permissions(client, owner):
    with transaction() as db:
        other = Organization(name="Other plugin tenant")
        db.add(other)
        db.flush()
        db.add(
            PluginState(org_id=other.id, plugin_id="source.synthetic", enabled=False)
        )
    assert create(client).status_code == 202
    with transaction() as db:
        member = db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        )
        member.role, member.department_scopes = "operator", ["selection"]
    page = client.get("/api/v1/plugins").json()
    assert not page["can_manage"] and len(page["items"]) == 3
    assert toggle(client, "source.synthetic", False).status_code == 403
    assert create(client, template_key="content_package").status_code == 403


def test_version_mismatch_is_not_silently_rebound(client):
    task = create(client).json()
    with transaction() as db:
        record = db.get(Task, UUID(task["id"]))
        plan = dict(record.execution_plan)
        plan["strategy"] = {**plan["strategy"], "fingerprint": "unavailable-code-hash"}
        record.execution_plan = plan
    finish()
    detail = client.get(f"/api/v1/tasks/{task['id']}").json()
    assert detail["task"]["blocked_reason"] == "PLUGIN_VERSION_UNAVAILABLE"
    assert not detail["artifacts"]


def test_legacy_task_adoption_and_host_scoped_connector(client, owner):
    task = create(client).json()
    with transaction() as db:
        record = db.get(Task, UUID(task["id"]))
        record.execution_plan = {}
    assert (
        client.get(f"/api/v1/tasks/{task['id']}").json()["task"]["execution_plan"]
        is None
    )
    finish()
    detail = client.get(f"/api/v1/tasks/{task['id']}").json()
    assert detail["task"]["status"] == "in_review"
    plan = detail["task"]["execution_plan"]
    assert plan["legacy_adopted"]
    with transaction() as db:
        with pytest.raises(PluginError, match="PLUGIN_TOOL_MISMATCH"):
            read_data(
                db,
                owner["org_id"],
                "selection_analysis",
                plan,
                "inspect_demo_data",
                {"capability": plan["capability"], "org_id": str(uuid4())},
            )
        assert db.scalar(select(Artifact).where(Artifact.task_id == UUID(task["id"])))


def test_registry_fingerprint_tracks_loaded_deployment(monkeypatch):
    registry = Registry(REGISTRY.all())
    strategy = registry.default("selection_analysis")
    plan = ExecutionPlan(
        strategy=registry.binding(strategy.manifest.id),
        connector=registry.binding("source.synthetic"),
        capability="product.unit-costs.v1",
    )
    monkeypatch.setattr(registry_module, "fingerprint", lambda plugin: "new-deployment")
    assert registry.binding(strategy.manifest.id) == plan.strategy
    registry.resolve(plan, "selection_analysis")
    with pytest.raises(PluginError, match="PLUGIN_VERSION_UNAVAILABLE"):
        Registry(REGISTRY.all()).resolve(plan, "selection_analysis")


def read_alternate(db, org_id, capability):
    data = read_demo(db, org_id, capability)
    for row in data["data"]:
        row["net_revenue"] = str(Decimal(row["net_revenue"]) + 10)
    return data


def test_same_strategy_uses_another_registered_connector_without_worker_changes(
    client, monkeypatch
):
    source = REGISTRY.get("source.synthetic")
    alternate = replace(
        source,
        manifest=source.manifest.model_copy(
            update={
                "id": "source.test-alternate",
                "name": "Alternate test source",
                "capabilities": ("product.unit-costs.v1",),
            }
        ),
        read=read_alternate,
    )
    extended = Registry([*REGISTRY.all(), alternate])
    monkeypatch.setattr(runtime, "REGISTRY", extended)
    monkeypatch.setattr(providers, "REGISTRY", extended)
    response = create(client, connector_id="source.test-alternate")
    assert response.status_code == 202, response.text
    task = response.json()
    finish()
    detail = client.get(f"/api/v1/tasks/{task['id']}").json()
    assert detail["task"]["status"] == "in_review"
    assert (
        detail["task"]["execution_plan"]["connector"]["id"] == "source.test-alternate"
    )
    assert (
        detail["artifacts"][0]["content"]["results"][0]["unit_contribution_before_ads"]
        == "32.69"
    )


def test_host_rejects_external_plugin_even_when_it_is_registered(client, monkeypatch):
    source = REGISTRY.get("source.synthetic")
    external = replace(
        source,
        manifest=source.manifest.model_copy(
            update={"id": "source.test-external", "external_access": True}
        ),
    )
    monkeypatch.setattr(runtime, "REGISTRY", Registry([*REGISTRY.all(), external]))
    response = create(client, connector_id="source.test-external")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "PLUGIN_MODE_UNAVAILABLE"


def test_unreachable_target_and_missing_cost_never_produce_a_positive_budget(client):
    task = create(
        client,
        strategy_id="selection.ad-cost-ceiling",
        strategy_config={"target_contribution": "999.00"},
    ).json()
    finish()
    rows = client.get(f"/api/v1/tasks/{task['id']}").json()["artifacts"][0]["content"][
        "results"
    ]
    assert rows[0]["target_feasible_before_ads"] is False
    assert Decimal(rows[0]["ad_cost_ceiling_per_order"]) == 0
    assert rows[1]["ad_cost_ceiling_per_order"] is None
