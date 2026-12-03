"""Revocable, organization-bound API credentials for published knowledge only."""

import secrets
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from .auth import current_identity, db_session, fail, token_hash
from .db import AuditEvent, KnowledgeApiKey, KnowledgeCollection, Membership, User, now
from .knowledge import owner
from .knowledge_collections import (
    Department,
    PublicationView,
    publication_for,
    sources_available,
)
from .services import audit

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge API"])
bearer = HTTPBearer(auto_error=False, scheme_name="KnowledgeReadOnlyKey")


class NewKey(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    departments: list[Department] = Field(min_length=1, max_length=4)
    expires_days: int = Field(default=90, ge=1, le=365)


class KeyView(BaseModel):
    id: UUID
    name: str
    prefix: str
    department_scopes: list[Department]
    expires_at: datetime
    revoked: bool
    last_used_at: datetime | None


class CreatedKey(BaseModel):
    key: KeyView
    token: str


def key_view(row):
    return KeyView(**{k: getattr(row, k) for k in KeyView.model_fields})


@router.get("/api-keys", response_model=list[KeyView])
def keys(identity=Depends(current_identity), db=Depends(db_session)):
    owner(identity)
    return [
        key_view(k)
        for k in db.scalars(
            select(KnowledgeApiKey)
            .where(KnowledgeApiKey.org_id == identity.member.org_id)
            .order_by(KnowledgeApiKey.created_at.desc())
            .limit(100)
        )
    ]


@router.post("/api-keys", response_model=CreatedKey)
def create_key(
    body: NewKey,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    token = "lkb_" + secrets.token_urlsafe(32)
    row = KnowledgeApiKey(
        org_id=identity.member.org_id,
        name=body.name,
        token_hash=token_hash(token),
        prefix=token[:12],
        department_scopes=sorted(set(body.departments)),
        created_by=identity.user.id,
        expires_at=now() + timedelta(days=body.expires_days),
    )
    db.add(row)
    db.flush()
    audit(
        db,
        identity,
        "knowledge.api_key.create",
        row.id,
        request.state.request_id,
        departments=row.department_scopes,
    )
    return CreatedKey(key=key_view(row), token=token)


@router.post("/api-keys/{key_id}/revoke", response_model=KeyView)
def revoke(
    key_id: UUID,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = db.scalar(
        select(KnowledgeApiKey)
        .where(
            KnowledgeApiKey.id == key_id,
            KnowledgeApiKey.org_id == identity.member.org_id,
        )
        .with_for_update()
    )
    if not row:
        fail(404, "KNOWLEDGE_KEY_NOT_FOUND", "API 密钥不存在")
    row.revoked = True
    audit(db, identity, "knowledge.api_key.revoke", row.id, request.state.request_id)
    return key_view(row)


def api_reader(
    authorization: HTTPAuthorizationCredentials | None = Depends(bearer),
    db=Depends(db_session),
):
    if not authorization or len(authorization.credentials) > 200:
        fail(401, "KNOWLEDGE_KEY_INVALID", "请提供有效的知识库 API 密钥")
    row = db.scalar(
        select(KnowledgeApiKey).where(
            KnowledgeApiKey.token_hash == token_hash(authorization.credentials)
        )
    )
    if not row or row.revoked or row.expires_at <= now():
        fail(401, "KNOWLEDGE_KEY_INVALID", "知识库 API 密钥无效或已过期")
    user = db.get(User, row.created_by)
    member = db.scalar(
        select(Membership).where(
            Membership.user_id == row.created_by, Membership.org_id == row.org_id
        )
    )
    if not user or user.disabled or not member or member.role != "owner":
        fail(401, "KNOWLEDGE_KEY_INVALID", "知识库 API 授权已撤回")
    row.last_used_at = now()
    return row


class ExternalResults(BaseModel):
    items: list[PublicationView]
    mode: str = "published_product_knowledge"


def published(db, reader, *, q="", product_key="", department=None):
    if department and department not in reader.department_scopes:
        fail(403, "KNOWLEDGE_DEPARTMENT_DENIED", "API 密钥没有该部门的查询权限")
    items = []
    rows = db.scalars(
        select(KnowledgeCollection)
        .where(
            KnowledgeCollection.org_id == reader.org_id,
            KnowledgeCollection.current_publication_id.is_not(None),
        )
        .order_by(KnowledgeCollection.updated_at.desc())
        .limit(200)
    )
    for row in rows:
        pub = publication_for(db, row)
        if not pub or not set(pub.departments).intersection(reader.department_scopes):
            continue
        if department and department not in pub.departments:
            continue
        if product_key and pub.product_key != product_key:
            continue
        if (
            q
            and q.casefold()
            not in (pub.title + "\n" + pub.product_key + "\n" + pub.text).casefold()
        ):
            continue
        if sources_available(db, row.org_id, pub.source_refs):
            items.append(
                PublicationView(
                    **{k: getattr(pub, k) for k in PublicationView.model_fields}
                )
            )
        if len(items) == 10:
            break
    return ExternalResults(items=items)


def record_query(db, key, request, count):
    db.add(
        AuditEvent(
            org_id=key.org_id,
            actor_id=None,
            action="knowledge.api.query",
            target_ref=str(key.id),
            request_id=request.state.request_id,
            details={"hits": count},
        )
    )


@router.get("/external/search", response_model=ExternalResults)
def external_search(
    request: Request,
    q: str = Query(min_length=2, max_length=120),
    department: Department | None = None,
    key=Depends(api_reader),
    db=Depends(db_session),
):
    if len(q.strip()) < 2:
        fail(422, "COLLECTION_QUERY_INVALID", "请输入至少两个非空白字符")
    result = published(db, key, q=q.strip(), department=department)
    record_query(db, key, request, len(result.items))
    return result


@router.get("/external/products/{product_key}", response_model=ExternalResults)
def external_product(
    product_key: str,
    request: Request,
    department: Department | None = None,
    key=Depends(api_reader),
    db=Depends(db_session),
):
    if not product_key or len(product_key) > 80:
        fail(422, "PRODUCT_KEY_INVALID", "产品标识不正确")
    result = published(db, key, product_key=product_key, department=department)
    record_query(db, key, request, len(result.items))
    return result
