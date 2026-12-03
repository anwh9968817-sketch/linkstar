import json
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import select

from app.db import (
    KnowledgeCollection,
    KnowledgeDocument,
    KnowledgePublication,
    KnowledgeSummaryJob,
    KnowledgeVersion,
    Membership,
    Organization,
    now,
    transaction,
)
from app.knowledge_collections import claim_summary, process_summary
from app.knowledge_model import KnowledgeModelError, generate_draft


@pytest.fixture
def source(owner):
    with transaction() as db:
        doc = KnowledgeDocument(
            org_id=owner["org_id"],
            source_url="https://example.feishu.cn/docx/TestSource1",
            product_key="sample",
            title="样例资料",
            created_by=owner["user_id"],
            current_sha256="a" * 64,
        )
        db.add(doc)
        db.flush()
        version = KnowledgeVersion(
            org_id=doc.org_id,
            document_id=doc.id,
            source_revision=1,
            sha256=doc.current_sha256,
            state="approved",
            content={
                "title": "样例资料",
                "text": "供电需要匹配适配器，实际电压待核对。",
                "blocks": [],
                "unsupported": [],
            },
        )
        db.add(version)
        db.flush()
        return version.id, doc.id


def create(client):
    r = client.post("/api/v1/knowledge/collections", json={"name": "测试知识合集"})
    assert r.status_code == 200, r.text
    return r.json()


def assemble(client, item, source_id):
    r = client.post(
        f"/api/v1/knowledge/collections/{item['id']}/assemble",
        json={
            "expected_revision": item["revision"],
            "source_version_ids": [str(source_id)],
        },
    )
    assert r.status_code == 200, r.text
    return r.json()


def publish(client, item, departments=None):
    r = client.post(
        f"/api/v1/knowledge/collections/{item['id']}/publish",
        json={
            "expected_revision": item["revision"],
            "departments": departments or ["content"],
        },
    )
    assert r.status_code == 200, r.text
    return r.json()


def role(owner, value, scopes):
    with transaction() as db:
        member = db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        )
        member.role, member.department_scopes = value, scopes


def test_draft_scope_and_immutable_publication(client, owner, source):
    item = assemble(client, create(client), source[0])
    role(owner, "operator", ["content"])
    assert client.get("/api/v1/knowledge/collections").json()["items"] == []
    assert client.get(f"/api/v1/knowledge/collections/{item['id']}").status_code == 404
    role(owner, "owner", [])
    item = publish(client, item)
    old_text = item["publication"]["text"]
    r = client.patch(
        f"/api/v1/knowledge/collections/{item['id']}",
        json={
            "expected_revision": item["revision"],
            "name": "尚未公开的新名称",
            "description": "私有说明",
            "draft_text": "未发布的新正文",
        },
    )
    assert r.status_code == 200
    role(owner, "operator", ["content"])
    visible = client.get(f"/api/v1/knowledge/collections/{item['id']}").json()
    assert (
        visible["name"] == "测试知识合集"
        and visible["draft_text"] is None
        and visible["source_refs"] is None
    )
    assert visible["publication"]["text"] == old_text and visible["description"] == ""
    assert (
        len(client.get("/api/v1/knowledge/collections/search?q=供电").json()["items"])
        == 1
    )
    role(owner, "operator", ["ads"])
    assert not client.get("/api/v1/knowledge/collections/search?q=供电").json()["items"]
    assert (
        client.post("/api/v1/knowledge/collections", json={"name": "no"}).status_code
        == 403
    )


def test_publish_requires_confirmed_source_but_draft_does_not(client, source):
    with transaction() as db:
        db.get(KnowledgeVersion, source[0]).state = "pending"
    item = assemble(client, create(client), source[0])
    assert item["draft_text"] and not item["publication"]
    response = client.post(
        f"/api/v1/knowledge/collections/{item['id']}/publish",
        json={"expected_revision": item["revision"], "departments": ["content"]},
    )
    assert response.status_code == 409


def test_withdraw_and_source_revocation_exclude_queries(client, source):
    item = publish(client, assemble(client, create(client), source[0]))
    with transaction() as db:
        db.get(KnowledgeDocument, source[1]).enabled = False
    assert not client.get("/api/v1/knowledge/collections/search?q=供电").json()["items"]
    assert not client.get(f"/api/v1/knowledge/collections/{item['id']}").json()[
        "publication_available"
    ]
    r = client.post(
        f"/api/v1/knowledge/collections/{item['id']}/unpublish",
        json={"expected_revision": item["revision"]},
    )
    assert r.status_code == 200 and r.json()["publication"] is None
    with transaction() as db:
        assert len(db.scalars(select(KnowledgePublication)).all()) == 1


def test_conflicts_invalid_scope_and_cross_org(client, owner):
    item = create(client)
    data = {
        "expected_revision": item["revision"],
        "name": "same",
        "draft_text": "人工编写的知识正文",
    }
    assert (
        client.patch(
            f"/api/v1/knowledge/collections/{item['id']}", json=data
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/knowledge/collections/{item['id']}", json=data
        ).status_code
        == 409
    )
    assert (
        client.get("/api/v1/knowledge/collections/search?q=%20%20").status_code == 422
    )
    assert (
        client.post(
            f"/api/v1/knowledge/collections/{item['id']}/publish",
            json={"expected_revision": 2, "departments": ["unknown"]},
        ).status_code
        == 422
    )
    with transaction() as db:
        org = Organization(name="other")
        db.add(org)
        db.flush()
        foreign = KnowledgeCollection(
            org_id=org.id, name="secret", created_by=owner["user_id"]
        )
        db.add(foreign)
        db.flush()
        fid = foreign.id
    assert client.get(f"/api/v1/knowledge/collections/{fid}").status_code == 404


@pytest.fixture
def model(monkeypatch, owner):
    config = {
        "provider": "volcengine",
        "org_id": str(owner["org_id"]),
        "api_key": "fake-key",
        "model": "test-model",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
    }
    monkeypatch.setattr(
        "app.knowledge_collections.model_configuration", lambda org_id: config
    )
    monkeypatch.setattr(
        "app.knowledge_collections.generate_draft",
        lambda *args, **kwargs: ("# 汇总草稿\n供电条件待核对。", {"total_tokens": 120}),
    )
    return config


def test_model_queue_dedup_and_only_draft_changes(client, source, model):
    item = publish(client, assemble(client, create(client), source[0]))
    path = f"/api/v1/knowledge/collections/{item['id']}/summarize"
    body = {"expected_revision": item["revision"]}
    first = client.post(path, json=body)
    second = client.post(path, json=body)
    assert (
        first.status_code == 200
        and second.json()["latest_summary"]["id"]
        == first.json()["latest_summary"]["id"]
    )
    process_summary(claim_summary())
    result = client.get(f"/api/v1/knowledge/collections/{item['id']}").json()
    assert result["draft_text"].startswith("# 汇总草稿")
    assert result["publication"]["text"] == item["publication"]["text"]
    assert result["latest_summary"]["state"] == "succeeded"
    assert result["source_refs"] == item["source_refs"]


def test_model_rejects_changed_draft_and_does_not_rebill_after_crash(
    client, source, model
):
    item = assemble(client, create(client), source[0])
    path = f"/api/v1/knowledge/collections/{item['id']}/summarize"
    client.post(path, json={"expected_revision": item["revision"]})
    claim = claim_summary()
    r = client.patch(
        f"/api/v1/knowledge/collections/{item['id']}",
        json={
            "expected_revision": item["revision"],
            "name": item["name"],
            "draft_text": "人工新修改",
        },
    )
    assert r.status_code == 200
    process_summary(claim)
    result = client.get(f"/api/v1/knowledge/collections/{item['id']}").json()
    assert (
        result["draft_text"] == "人工新修改"
        and result["latest_summary"]["state"] == "failed"
    )
    client.post(path, json={"expected_revision": result["revision"]})
    next_claim = claim_summary()
    with transaction() as db:
        db.get(KnowledgeSummaryJob, next_claim[0]).lease_until = now() - timedelta(
            seconds=1
        )
    assert claim_summary() is None
    with transaction() as db:
        assert (
            db.get(KnowledgeSummaryJob, next_claim[0]).error_code
            == "KNOWLEDGE_MODEL_INTERRUPTED_CHECK_BEFORE_RETRY"
        )


def test_model_http_contract_and_error_redaction():
    config = {
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "api_key": "test-only-not-a-key",
        "model": "test-model",
    }

    def handle(request):
        data = json.loads(request.content)
        assert (
            data["store"] is False and data["stream"] is False and "tools" not in data
        )
        assert data["max_output_tokens"] == 4096 and request.url.path.endswith(
            "/responses"
        )
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "test summary"}],
                    }
                ],
                "usage": {"input_tokens": 100, "private": "ignored"},
            },
        )

    text, usage = generate_draft(
        config, "test data", title="title", transport=httpx.MockTransport(handle)
    )
    assert text == "test summary" and usage == {"input_tokens": 100}
    bad = httpx.MockTransport(
        lambda request: httpx.Response(
            401, json={"error": {"message": "private-key-or-provider-detail"}}
        )
    )
    with pytest.raises(KnowledgeModelError, match="^KNOWLEDGE_MODEL_HTTP_401$"):
        generate_draft(config, "x", title="x", transport=bad)
