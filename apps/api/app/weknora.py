"""Department-scoped evidence retrieval from a separately managed WeKnora instance."""

import json
import math
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from .auth import current_identity, db_session, fail
from .knowledge_api import api_reader
from .knowledge_collections import Department
from .services import audit
from .settings import local_path

router = APIRouter(prefix="/api/v1/knowledge", tags=["WeKnora"])


class WeKnoraError(ValueError):
    pass


def configuration(org_id):
    path = local_path("WEKNORA_CREDENTIAL_FILE", ".local/secrets/weknora.json")
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if data.get("org_id") != str(org_id):
            raise WeKnoraError("WEKNORA_NOT_BOUND")
        parsed = urlparse(data.get("base_url", ""))
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
            or (
                parsed.scheme == "http"
                and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            )
        ):
            raise WeKnoraError("WEKNORA_ENDPOINT_INVALID")
        if not data.get("api_key") or not isinstance(
            data.get("department_knowledge_bases"), dict
        ):
            raise WeKnoraError("WEKNORA_NOT_CONFIGURED")
        for department, ids in data["department_knowledge_bases"].items():
            if (
                department not in {"content", "bd", "selection", "ads"}
                or not isinstance(ids, list)
                or len(ids) > 20
                or any(not isinstance(i, str) or not i or len(i) > 100 for i in ids)
            ):
                raise WeKnoraError("WEKNORA_SCOPE_INVALID")
        return data
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        if isinstance(exc, WeKnoraError):
            raise
        raise WeKnoraError("WEKNORA_NOT_CONFIGURED") from None


class ProviderView(BaseModel):
    provider: str
    configured: bool
    management_url: str | None = None


@router.get("/provider", response_model=ProviderView)
def provider(identity=Depends(current_identity)):
    selected = local_path(
        "WEKNORA_CREDENTIAL_FILE", ".local/secrets/weknora.json"
    ).exists()
    try:
        config = configuration(identity.member.org_id)
    except WeKnoraError:
        config = None
    return ProviderView(
        provider="weknora" if selected else "local",
        configured=bool(config),
        management_url=config["base_url"]
        if config and identity.member.role == "owner"
        else None,
    )


class KnowledgeQuery(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(min_length=2, max_length=200)
    department: Department


class Evidence(BaseModel):
    knowledge_base_id: str
    knowledge_id: str
    chunk_id: str
    title: str
    text: str
    score: float


class KnowledgePack(BaseModel):
    provider: str = "weknora"
    department: Department
    query: str
    items: list[Evidence]


def retrieve(config, body, *, transport=None):
    allowed = config["department_knowledge_bases"].get(body.department, [])
    if not allowed:
        return KnowledgePack(department=body.department, query=body.query, items=[])
    try:
        with httpx.Client(
            timeout=httpx.Timeout(40, connect=5),
            follow_redirects=False,
            transport=transport,
            trust_env=urlparse(config["base_url"]).hostname
            not in {"127.0.0.1", "localhost", "::1"},
        ) as client:
            with client.stream(
                "POST",
                config["base_url"].rstrip("/") + "/api/v1/knowledge-search",
                headers={"X-API-Key": config["api_key"]},
                json={
                    "query": body.query,
                    "knowledge_base_ids": allowed,
                    "match_count": 5,
                    "rerank": {"enabled": False},
                },
            ) as response:
                if not response.is_success:
                    raise WeKnoraError("WEKNORA_HTTP_" + str(response.status_code))
                raw = bytearray()
                for part in response.iter_bytes():
                    if len(raw) + len(part) > 2_000_000:
                        raise WeKnoraError("WEKNORA_RESPONSE_TOO_LARGE")
                    raw.extend(part)
        payload = json.loads(raw)
        if payload.get("success") is not True or not isinstance(
            payload.get("data"), list
        ):
            raise WeKnoraError("WEKNORA_RESPONSE_INVALID")
        items = []
        for item in payload["data"][:20]:
            kb = item.get("knowledge_base_id")
            if kb not in allowed:
                raise WeKnoraError("WEKNORA_RESPONSE_SCOPE_MISMATCH")
            score = float(item.get("score") or 0)
            items.append(
                Evidence(
                    knowledge_base_id=kb,
                    knowledge_id=str(item.get("knowledge_id", ""))[:100],
                    chunk_id=str(item.get("id", ""))[:100],
                    title=str(item.get("knowledge_title") or "知识片段")[:200],
                    text=str(item.get("content", ""))[:10000],
                    score=score if math.isfinite(score) else 0,
                )
            )
            if len(items) == 5:
                break
        return KnowledgePack(department=body.department, query=body.query, items=items)
    except (ValueError, TypeError, AttributeError, httpx.HTTPError) as exc:
        if isinstance(exc, WeKnoraError):
            raise
        raise WeKnoraError("WEKNORA_UNAVAILABLE") from None


def execute(org_id, body):
    try:
        config = configuration(org_id)
        if not config:
            raise WeKnoraError("WEKNORA_NOT_CONFIGURED")
        return retrieve(config, body)
    except WeKnoraError as exc:
        fail(503, str(exc), "WeKnora 暂时不可查询，请检查知识服务连接或授权范围")


@router.post("/weknora/search", response_model=KnowledgePack)
def search(
    body: KnowledgeQuery,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    if not identity.can_read(body.department):
        fail(403, "KNOWLEDGE_DEPARTMENT_DENIED", "没有该部门的知识查询权限")
    result = execute(identity.member.org_id, body)
    audit(
        db,
        identity,
        "weknora.search",
        body.department,
        request.state.request_id,
        hits=len(result.items),
    )
    return result


@router.post("/external/weknora/search", response_model=KnowledgePack)
def external_search(
    body: KnowledgeQuery,
    request: Request,
    key=Depends(api_reader),
    db=Depends(db_session),
):
    if body.department not in key.department_scopes:
        fail(403, "KNOWLEDGE_DEPARTMENT_DENIED", "API 密钥没有该部门的知识查询权限")
    result = execute(key.org_id, body)
    from .knowledge_api import record_query

    record_query(db, key, request, len(result.items))
    return result
