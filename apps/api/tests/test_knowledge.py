from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select

from app.db import (
    KnowledgeDocument,
    KnowledgeVersion,
    Membership,
    Organization,
    transaction,
)
from app.feishu import DocumentSnapshot, FeishuClient, FeishuError, source_url
from app.knowledge import claim_sync, process_sync

URL = "https://example.feishu.cn/wiki/TestNode123"


def snapshot(revision=1, text="供电需要匹配适配器"):
    return DocumentSnapshot(
        "测试产品", "TestDoc123", revision, [], text, [], str(revision) * 64
    )


@pytest.fixture
def configured(monkeypatch, owner):
    monkeypatch.setattr(
        "app.knowledge.credentials",
        lambda: {
            "app_id": "test",
            "app_secret": "not-real",
            "org_id": str(owner["org_id"]),
        },
    )


@pytest.fixture
def fake_source(monkeypatch):
    data = {"snapshot": snapshot()}

    class Client:
        def __init__(self, config, pulse):
            self.pulse = pulse

        def document(self, url):
            self.pulse()
            if isinstance(data["snapshot"], Exception):
                raise data["snapshot"]
            return data["snapshot"]

        def close(self):
            pass

    monkeypatch.setattr("app.knowledge.FeishuClient", Client)
    return data


def register(client):
    response = client.post(
        "/api/v1/knowledge/documents",
        json={"source_url": URL, "product_key": "test-product"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_sync_is_idempotent_and_pending_not_searchable(client, configured, fake_source):
    doc = register(client)
    same = register(client)
    assert same["latest_job"]["id"] == doc["latest_job"]["id"]
    process_sync(claim_sync())
    library = client.get("/api/v1/knowledge").json()
    version = library["items"][0]["versions"][0]
    assert version["state"] == "pending"
    assert client.get("/api/v1/knowledge/search?q=供电").json()["items"] == []
    client.post(f"/api/v1/knowledge/documents/{doc['id']}/sync")
    process_sync(claim_sync())
    assert len(client.get("/api/v1/knowledge").json()["items"][0]["versions"]) == 1


def test_approval_new_version_and_reversion(client, configured, fake_source):
    doc = register(client)
    process_sync(claim_sync())
    v = client.get("/api/v1/knowledge").json()["items"][0]["versions"][0]
    r = client.post(
        f"/api/v1/knowledge/versions/{v['id']}/review",
        json={"expected_state": "pending", "state": "approved"},
    )
    assert r.status_code == 200
    hits = client.get("/api/v1/knowledge/search?q=供电").json()["items"]
    assert len(hits) == 1 and v["id"] in hits[0]["source_ref"]
    fake_source["snapshot"] = snapshot(2, "新的供电条件")
    client.post(f"/api/v1/knowledge/documents/{doc['id']}/sync")
    process_sync(claim_sync())
    assert not client.get("/api/v1/knowledge/search?q=供电").json()["items"]
    old = client.post(
        f"/api/v1/knowledge/versions/{v['id']}/review",
        json={"expected_state": "retired", "state": "approved"},
    )
    assert old.status_code == 409
    fake_source["snapshot"] = snapshot()
    client.post(f"/api/v1/knowledge/documents/{doc['id']}/sync")
    process_sync(claim_sync())
    reverted = client.get(f"/api/v1/knowledge/versions/{v['id']}").json()
    assert reverted["version"]["state"] == "pending"
    assert (
        client.post(
            f"/api/v1/knowledge/versions/{v['id']}/review",
            json={"expected_state": "pending", "state": "approved"},
        ).status_code
        == 200
    )


def test_failure_is_sanitized_and_stops_search(client, configured, fake_source):
    doc = register(client)
    process_sync(claim_sync())
    version = client.get("/api/v1/knowledge").json()["items"][0]["versions"][0]
    client.post(
        f"/api/v1/knowledge/versions/{version['id']}/review",
        json={"expected_state": "pending", "state": "approved"},
    )
    fake_source["snapshot"] = RuntimeError("private provider secret must not leak")
    client.post(f"/api/v1/knowledge/documents/{doc['id']}/sync")
    process_sync(claim_sync())
    library = client.get("/api/v1/knowledge")
    assert "private provider" not in library.text
    assert library.json()["items"][0]["last_error"] == "FEISHU_SYNC_FAILED"
    assert not client.get("/api/v1/knowledge/search?q=供电").json()["items"]


def test_disable_cancels_claim_and_rejects_stale_completion(
    client, configured, fake_source
):
    doc = register(client)
    claim = claim_sync()
    assert (
        client.post(f"/api/v1/knowledge/documents/{doc['id']}/toggle").status_code
        == 200
    )
    process_sync(claim)
    library = client.get("/api/v1/knowledge").json()["items"][0]
    assert library["versions"] == [] and library["latest_job"]["state"] == "cancelled"
    assert (
        client.post(f"/api/v1/knowledge/documents/{doc['id']}/sync").status_code == 409
    )


def test_owner_only_and_cross_org_not_found(client, configured, fake_source, owner):
    doc = register(client)
    with transaction() as db:
        other = Organization(name="Another organization")
        db.add(other)
        db.flush()
        foreign_doc = KnowledgeDocument(
            org_id=other.id,
            source_url=URL,
            product_key="private",
            created_by=owner["user_id"],
        )
        db.add(foreign_doc)
        db.flush()
        foreign_version = KnowledgeVersion(
            org_id=other.id,
            document_id=foreign_doc.id,
            source_revision=1,
            sha256="a" * 64,
            content=snapshot().__dict__,
        )
        db.add(foreign_version)
        db.flush()
        foreign_doc_id, foreign_version_id = foreign_doc.id, foreign_version.id
    assert (
        client.post(f"/api/v1/knowledge/documents/{foreign_doc_id}/sync").status_code
        == 404
    )
    assert (
        client.get(f"/api/v1/knowledge/versions/{foreign_version_id}").status_code
        == 404
    )
    assert client.post(f"/api/v1/knowledge/documents/{uuid4()}/sync").status_code == 404
    with transaction() as db:
        member = db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        )
        member.role = "operator"
    assert client.get("/api/v1/knowledge").status_code == 403
    assert (
        client.post(f"/api/v1/knowledge/documents/{doc['id']}/sync").status_code == 403
    )
    assert client.get("/api/v1/knowledge/search?q=供电").status_code == 403


def test_reclaimed_sync_rejects_old_lease(client, configured, fake_source):
    from datetime import timedelta
    from app.db import KnowledgeSyncJob, now

    register(client)
    old_claim = claim_sync()
    with transaction() as db:
        job = db.get(KnowledgeSyncJob, old_claim[0])
        job.lease_until = now() - timedelta(seconds=1)
    new_claim = claim_sync()
    assert old_claim[0] == new_claim[0] and old_claim[1] != new_claim[1]
    process_sync(old_claim)
    assert client.get("/api/v1/knowledge").json()["items"][0]["versions"] == []
    process_sync(new_claim)
    doc = client.get("/api/v1/knowledge").json()["items"][0]
    assert doc["latest_job"]["state"] == "succeeded" and len(doc["versions"]) == 1


def test_credential_org_binding_and_invalid_urls(client, monkeypatch, owner):
    monkeypatch.setattr("app.knowledge.credentials", lambda: {"org_id": str(uuid4())})
    assert client.get("/api/v1/knowledge").json()["configured"] is False
    assert (
        client.post(
            "/api/v1/knowledge/documents", json={"source_url": URL, "product_key": "x"}
        ).status_code
        == 422
    )
    for url in (
        "http://example.feishu.cn/wiki/123456",
        "https://evil.test/wiki/123456",
        "https://example.feishu.cn:bad/wiki/123456",
        "https://evil.feishu.cn@127.0.0.1/wiki/123456",
        "https://example.feishu.cn.evil.test/wiki/123456",
    ):
        with pytest.raises(FeishuError):
            source_url(url)


def test_client_pagination_latest_revision_and_structure():
    calls = []

    def handle(request):
        calls.append(request)
        if "tenant_access_token" in request.url.path:
            return httpx.Response(
                200,
                json={"code": 0, "tenant_access_token": "fake-token", "expire": 7200},
            )
        if "get_node" in request.url.path:
            return httpx.Response(
                200,
                json={
                    "code": 0,
                    "data": {"node": {"obj_type": "docx", "obj_token": "Doc123456"}},
                },
            )
        if request.url.path.endswith("blocks"):
            assert request.url.params["document_revision_id"] == "-1"
            if "page_token" not in request.url.params:
                data = {
                    "items": [
                        {
                            "block_id": "cell1",
                            "parent_id": "table1",
                            "block_type": 2,
                            "text": {
                                "elements": [{"text_run": {"content": "参数表内容"}}]
                            },
                        }
                    ],
                    "has_more": True,
                    "page_token": "next&unsafe=1",
                }
            else:
                assert request.url.params["page_token"] == "next&unsafe=1"
                data = {
                    "items": [{"block_id": "img1", "block_type": 27}],
                    "has_more": False,
                }
            return httpx.Response(200, json={"code": 0, "data": data})
        return httpx.Response(
            200,
            json={"code": 0, "data": {"document": {"title": "测试", "revision_id": 7}}},
        )

    client = FeishuClient(
        {"app_id": "fake", "app_secret": "fake"}, transport=httpx.MockTransport(handle)
    )
    result = client.document(URL)
    client.close()
    assert result.text == "参数表内容"
    assert result.blocks[0]["parent_id"] == "table1"
    assert len(result.unsupported) == 1 and result.revision == 7


def test_client_does_not_expose_provider_payload_or_retry_permissions():
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(
            403, json={"code": 1770032, "msg": "provider-private-secret"}
        )

    client = FeishuClient(
        {"app_id": "fake", "app_secret": "fake"}, transport=httpx.MockTransport(handle)
    )
    with pytest.raises(FeishuError, match="^FEISHU_API_1770032$"):
        client.authenticate()
    client.close()
    assert len(calls) == 1
