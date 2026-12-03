import json
from datetime import timedelta

from sqlalchemy import select

from app.auth import token_hash
from app.db import (
    KnowledgeApiKey,
    KnowledgeCollection,
    KnowledgeDocument,
    KnowledgePublication,
    KnowledgeVersion,
    Membership,
    Organization,
    now,
    transaction,
)
from app.knowledge_collections import claim_summary, process_summary


CONTENT = {
    "schema_version": "product.v1",
    "overview": "样例产品，参数以确认资料为准。",
    "attributes": [
        {
            "name": "供电",
            "value": "5",
            "unit": "V",
            "condition": "匹配适配器",
            "evidence": "资料1",
        }
    ],
    "documents": [
        {
            "id": "guide-1",
            "title": "安装方法",
            "kind": "guide",
            "body": "## 连接步骤\n先断电，再连接。",
        },
        {
            "id": "faq-1",
            "title": "常见问题",
            "kind": "faq",
            "body": "### 如何供电？\n使用匹配适配器。",
        },
    ],
}


def standard(client):
    item = client.post(
        "/api/v1/knowledge/collections",
        json={"name": "测试规范", "product_key": "sample"},
    ).json()
    response = client.patch(
        f"/api/v1/knowledge/collections/{item['id']}/standard",
        json={
            "expected_revision": item["revision"],
            "name": item["name"],
            "product_key": "sample",
            "content": CONTENT,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def release(client, item, departments=None):
    response = client.post(
        f"/api/v1/knowledge/collections/{item['id']}/publish",
        json={
            "expected_revision": item["revision"],
            "departments": departments or ["content"],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def new_key(client, departments=None):
    response = client.post(
        "/api/v1/knowledge/api-keys",
        json={
            "name": "测试客户端",
            "departments": departments or ["content"],
            "expires_days": 1,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_product_snapshot_and_legacy_edit_coherence(client, owner):
    item = release(client, standard(client))
    assert item["publication"]["content"] == CONTENT
    assert "匹配适配器" in item["publication"]["text"]
    assert item["publication"]["product_key"] == "sample"
    changed = {**CONTENT, "overview": "尚未发布的修改"}
    response = client.patch(
        f"/api/v1/knowledge/collections/{item['id']}/standard",
        json={
            "expected_revision": item["revision"],
            "name": "私有新标题",
            "product_key": "private",
            "content": changed,
        },
    )
    assert response.status_code == 200
    with transaction() as db:
        member = db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        )
        member.role, member.department_scopes = "operator", ["content"]
    visible = client.get(f"/api/v1/knowledge/collections/{item['id']}").json()
    assert visible["draft_content"] is None and visible["product_key"] == "sample"
    assert (
        visible["publication"]["content"] == CONTENT and visible["name"] == "测试规范"
    )
    assert (
        client.get("/api/v1/knowledge/collections/search?q=供电&department=ads").json()[
            "items"
        ]
        == []
    )
    with transaction() as db:
        db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        ).role = "owner"
    response = client.patch(
        f"/api/v1/knowledge/collections/{item['id']}",
        json={
            "expected_revision": response.json()["revision"],
            "name": "纯文本草稿",
            "draft_text": "新的纯文本正文",
        },
    )
    assert response.status_code == 200 and response.json()["draft_content"] is None
    assert response.json()["product_key"] == "private"


def test_standard_validation_and_cross_org(client, owner):
    item = standard(client)
    for content in [
        {**CONTENT, "documents": [CONTENT["documents"][0]] * 2},
        {**CONTENT, "extra": "unexpected"},
        {**CONTENT, "attributes": [{"name": "", "value": "5"}]},
    ]:
        response = client.patch(
            f"/api/v1/knowledge/collections/{item['id']}/standard",
            json={
                "expected_revision": item["revision"],
                "name": item["name"],
                "content": content,
            },
        )
        assert response.status_code == 422
    response = client.patch(
        f"/api/v1/knowledge/collections/{item['id']}/standard",
        json={"expected_revision": 1, "name": item["name"], "content": CONTENT},
    )
    assert response.status_code == 409
    with transaction() as db:
        org = Organization(name="other")
        db.add(org)
        db.flush()
        row = KnowledgeCollection(
            org_id=org.id, name="private", created_by=owner["user_id"]
        )
        db.add(row)
        db.flush()
        foreign_id = row.id
    response = client.patch(
        f"/api/v1/knowledge/collections/{foreign_id}/standard",
        json={"expected_revision": 1, "name": "x", "content": CONTENT},
    )
    assert response.status_code == 404


def test_api_is_read_only_scoped_and_revocable(client, owner):
    item = release(client, standard(client))
    key = new_key(client)
    header = {"Authorization": "Bearer " + key["token"]}
    with transaction() as db:
        stored = db.get(KnowledgeApiKey, key["key"]["id"])
        assert (
            stored.token_hash == token_hash(key["token"])
            and key["token"] != stored.token_hash
        )
    assert "token" not in client.get("/api/v1/knowledge/api-keys").json()[0]
    assert client.get("/api/v1/knowledge/external/search?q=供电").status_code == 401
    result = client.get("/api/v1/knowledge/external/products/sample", headers=header)
    assert result.status_code == 200 and result.json()["items"][0]["content"] == CONTENT
    assert (
        len(client.get("/api/v1/knowledge/collections/search?q=sample").json()["items"])
        == 1
    )
    assert (
        client.get(
            "/api/v1/knowledge/external/search?q=供电&department=ads", headers=header
        ).status_code
        == 403
    )
    otherkey = new_key(client, ["ads"])
    assert (
        client.get(
            "/api/v1/knowledge/external/search?q=供电",
            headers={"Authorization": "Bearer " + otherkey["token"]},
        ).json()["items"]
        == []
    )
    client.post(
        f"/api/v1/knowledge/collections/{item['id']}/unpublish",
        json={"expected_revision": item["revision"]},
    )
    assert (
        client.get("/api/v1/knowledge/external/products/sample", headers=header).json()[
            "items"
        ]
        == []
    )
    assert (
        client.post(f"/api/v1/knowledge/api-keys/{key['key']['id']}/revoke").status_code
        == 200
    )
    assert (
        client.get(
            "/api/v1/knowledge/external/search?q=供电", headers=header
        ).status_code
        == 401
    )
    client.cookies.clear()
    assert (
        client.get(
            "/api/v1/knowledge/external/search?q=供电",
            headers={"Authorization": "Bearer " + otherkey["token"]},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/knowledge/collections",
            json={"name": "denied"},
            headers={"Authorization": "Bearer " + otherkey["token"]},
        ).status_code
        == 401
    )


def test_key_expiry_creator_revocation_and_tenant_boundary(client, owner):
    release(client, standard(client))
    key = new_key(client)
    header = {"Authorization": "Bearer " + key["token"]}
    with transaction() as db:
        db.get(KnowledgeApiKey, key["key"]["id"]).expires_at = now() - timedelta(
            seconds=1
        )
    assert (
        client.get(
            "/api/v1/knowledge/external/search?q=供电", headers=header
        ).status_code
        == 401
    )
    key = new_key(client)
    with transaction() as db:
        org = Organization(name="Other")
        db.add(org)
        db.flush()
        foreign = KnowledgeCollection(
            org_id=org.id, name="foreign", created_by=owner["user_id"]
        )
        db.add(foreign)
        db.flush()
        pub = KnowledgePublication(
            org_id=org.id,
            collection_id=foreign.id,
            version=99,
            title="foreign",
            text="供电 private",
            product_key="sample",
            departments=["content"],
            published_by=owner["user_id"],
        )
        db.add(pub)
        db.flush()
        foreign.current_publication_id = pub.id
    result = client.get(
        "/api/v1/knowledge/external/products/sample",
        headers={"Authorization": "Bearer " + key["token"]},
    )
    assert (
        len(result.json()["items"]) == 1
        and result.json()["items"][0]["title"] == "测试规范"
    )
    with transaction() as db:
        db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        ).role = "operator"
    assert (
        client.get(
            "/api/v1/knowledge/external/search?q=供电",
            headers={"Authorization": "Bearer " + key["token"]},
        ).status_code
        == 401
    )
    assert client.get("/api/v1/knowledge/api-keys").status_code == 403


def test_structured_model_result_and_invalid_json_preserve_draft(
    client, owner, monkeypatch
):
    config = {"model": "test", "base_url": "https://ark.cn-beijing.volces.com/api/v3"}
    monkeypatch.setattr(
        "app.knowledge_collections.model_configuration", lambda _: config
    )

    def model(*args, **kwargs):
        assert kwargs["structured"] is True
        return json.dumps(CONTENT), {"total_tokens": 40}

    monkeypatch.setattr("app.knowledge_collections.generate_draft", model)
    item = standard(client)
    path = f"/api/v1/knowledge/collections/{item['id']}"
    client.post(
        path + "/summarize",
        json={"expected_revision": item["revision"], "output_format": "product"},
    )
    process_summary(claim_summary())
    result = client.get(path).json()
    assert (
        result["draft_content"] == CONTENT
        and result["latest_summary"]["state"] == "succeeded"
        and result["publication"] is None
    )
    monkeypatch.setattr(
        "app.knowledge_collections.generate_draft",
        lambda *a, **k: ("invalid JSON secret provider text", {}),
    )
    client.post(
        path + "/summarize",
        json={"expected_revision": result["revision"], "output_format": "product"},
    )
    process_summary(claim_summary())
    bad = client.get(path).json()
    assert (
        bad["latest_summary"]["error_code"] == "KNOWLEDGE_MODEL_STANDARD_INVALID"
        and bad["draft_content"] == CONTENT
    )


def test_external_reader_stops_serving_invalid_sources(client, owner):
    item = standard(client)
    with transaction() as db:
        doc = KnowledgeDocument(
            org_id=owner["org_id"],
            source_url="https://example.feishu.cn/docx/Source01",
            product_key="sample",
            title="source",
            created_by=owner["user_id"],
            current_sha256="a" * 64,
        )
        db.add(doc)
        db.flush()
        version = KnowledgeVersion(
            org_id=owner["org_id"],
            document_id=doc.id,
            source_revision=1,
            sha256=doc.current_sha256,
            state="approved",
            content={"text": "sample"},
        )
        db.add(version)
        db.flush()
        db.get(KnowledgeCollection, item["id"]).source_refs = [
            {"version_id": str(version.id), "sha256": version.sha256}
        ]
        doc_id = doc.id
    release(client, item)
    key = new_key(client)
    header = {"Authorization": "Bearer " + key["token"]}
    assert (
        len(
            client.get(
                "/api/v1/knowledge/external/products/sample", headers=header
            ).json()["items"]
        )
        == 1
    )
    with transaction() as db:
        db.get(KnowledgeDocument, doc_id).last_error = "FEISHU_PERMISSION_DENIED"
    assert (
        client.get("/api/v1/knowledge/external/products/sample", headers=header).json()[
            "items"
        ]
        == []
    )
