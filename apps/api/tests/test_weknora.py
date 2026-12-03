import json

import httpx
import pytest
from sqlalchemy import select

from app.db import Membership, transaction
from app.weknora import (
    KnowledgePack,
    KnowledgeQuery,
    WeKnoraError,
    configuration,
    retrieve,
)


def config():
    return {
        "base_url": "http://127.0.0.1:8080",
        "api_key": "test-private-key",
        "department_knowledge_bases": {"content": ["kb-content"], "ads": ["kb-ads"]},
    }


def test_weknora_wire_scope_and_bounded_evidence():
    def handle(request):
        body = json.loads(request.content)
        assert body["knowledge_base_ids"] == ["kb-content"] and body["rerank"] == {
            "enabled": False
        }
        assert (
            "knowledge_ids" not in body
            and request.headers["X-API-Key"] == "test-private-key"
        )
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": [
                    {
                        "knowledge_base_id": "kb-content",
                        "knowledge_id": "k1",
                        "id": "chunk1",
                        "content": "供电条件需要确认",
                        "knowledge_title": "产品说明",
                        "score": 0.8,
                    }
                ],
            },
        )

    result = retrieve(
        config(),
        KnowledgeQuery(query="供电条件", department="content"),
        transport=httpx.MockTransport(handle),
    )
    assert result.items[0].knowledge_id == "k1" and result.items[0].score == 0.8

    def unexpected(request):
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": [{"knowledge_base_id": "raw-materials", "content": "private"}],
            },
        )

    with pytest.raises(WeKnoraError, match="WEKNORA_RESPONSE_SCOPE_MISMATCH"):
        retrieve(
            config(),
            KnowledgeQuery(query="供电", department="content"),
            transport=httpx.MockTransport(unexpected),
        )
    with pytest.raises(WeKnoraError, match="WEKNORA_HTTP_403") as error:
        retrieve(
            config(),
            KnowledgeQuery(query="供电", department="content"),
            transport=httpx.MockTransport(
                lambda _: httpx.Response(403, text="test-private-key private source")
            ),
        )
    assert "test-private-key" not in str(error.value)


def test_empty_scope_never_falls_back_to_all_knowledge():
    def denied(request):
        raise AssertionError("No upstream request permitted")

    result = retrieve(
        config(),
        KnowledgeQuery(query="供电", department="bd"),
        transport=httpx.MockTransport(denied),
    )
    assert result.items == []


def test_configuration_binding_and_endpoint(tmp_path, monkeypatch, owner):
    path = tmp_path / "weknora.json"
    monkeypatch.setenv("WEKNORA_CREDENTIAL_FILE", str(path))
    assert configuration(owner["org_id"]) is None
    data = {**config(), "org_id": str(owner["org_id"])}
    path.write_text(json.dumps(data))
    assert configuration(owner["org_id"])["api_key"] == "test-private-key"
    with pytest.raises(WeKnoraError, match="WEKNORA_NOT_BOUND"):
        configuration("other-org")
    for url in [
        "http://external.example.com",
        "http://127.0.0.1:8080/other",
        "https://user:secret@example.com",
    ]:
        path.write_text(json.dumps({**data, "base_url": url}))
        with pytest.raises(WeKnoraError, match="WEKNORA_ENDPOINT_INVALID"):
            configuration(owner["org_id"])


def test_session_and_external_department_checks(client, owner, monkeypatch):
    calls = []

    def execute(org_id, body):
        calls.append(body.department)
        return KnowledgePack(department=body.department, query=body.query, items=[])

    monkeypatch.setattr("app.weknora.execute", execute)
    key = client.post(
        "/api/v1/knowledge/api-keys", json={"name": "test", "departments": ["content"]}
    ).json()
    with transaction() as db:
        member = db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        )
        member.role, member.department_scopes = "operator", ["content"]
    assert (
        client.post(
            "/api/v1/knowledge/weknora/search",
            json={"query": "供电", "department": "ads"},
        ).status_code
        == 403
    )
    assert calls == []
    assert (
        client.post(
            "/api/v1/knowledge/weknora/search",
            json={"query": "供电", "department": "content"},
        ).status_code
        == 200
    )
    client.cookies.clear()
    assert (
        client.post(
            "/api/v1/knowledge/external/weknora/search",
            json={"query": "供电", "department": "content"},
        ).status_code
        == 401
    )
    with transaction() as db:
        db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        ).role = "owner"
    header = {"Authorization": "Bearer " + key["token"]}
    assert (
        client.post(
            "/api/v1/knowledge/external/weknora/search",
            headers=header,
            json={"query": "供电", "department": "ads"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/knowledge/external/weknora/search",
            headers=header,
            json={"query": "供电", "department": "content"},
        ).status_code
        == 200
    )
