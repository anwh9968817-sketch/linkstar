"""Organization-owner-only document intake. Approval is separate from syncing."""

from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, or_, select

from .auth import current_identity, db_session, fail
from .db import (
    KnowledgeDocument,
    KnowledgeSyncJob,
    KnowledgeVersion,
    Membership,
    User,
    now,
    transaction,
)
from .feishu import FeishuClient, FeishuError, credentials, source_url
from .services import audit

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


class RegisterDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_url: str = Field(max_length=1000)
    product_key: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")


class ReviewVersion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_state: Literal["pending", "approved", "retired"]
    state: Literal["approved", "retired"]


class JobView(BaseModel):
    id: UUID
    state: str
    attempts: int
    error_code: str | None
    version_id: UUID | None
    created_at: datetime


class VersionView(BaseModel):
    id: UUID
    source_revision: int
    sha256: str
    state: str
    created_at: datetime
    reviewed_at: datetime | None
    characters: int
    unsupported_count: int


class DocumentView(BaseModel):
    id: UUID
    source_url: str
    product_key: str
    title: str
    enabled: bool
    last_synced_at: datetime | None
    last_error: str | None
    versions: list[VersionView]
    latest_job: JobView | None


class LibraryView(BaseModel):
    configured: bool
    items: list[DocumentView]


class PreviewView(BaseModel):
    version: VersionView
    title: str
    source_url: str
    text: str
    blocks: list[dict]
    unsupported: list[dict]


class SearchHit(BaseModel):
    title: str
    product_key: str
    version_id: UUID
    sha256: str
    source_url: str
    source_ref: str
    text: str


class SearchView(BaseModel):
    items: list[SearchHit]
    mode: Literal["approved_keyword_search"] = "approved_keyword_search"


@router.get("/search", response_model=SearchView)
def search(
    q: str = Query(min_length=2, max_length=120),
    product_key: str | None = None,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    hits = []
    rows = db.execute(
        select(KnowledgeDocument, KnowledgeVersion)
        .join(KnowledgeVersion, KnowledgeVersion.document_id == KnowledgeDocument.id)
        .where(
            KnowledgeDocument.org_id == identity.member.org_id,
            KnowledgeVersion.org_id == identity.member.org_id,
            KnowledgeDocument.enabled.is_(True),
            KnowledgeDocument.last_error.is_(None),
            KnowledgeVersion.state == "approved",
        )
    )
    for doc, version in rows:
        if (
            product_key and doc.product_key != product_key
        ) or version.sha256 != doc.current_sha256:
            continue
        for paragraph in version.content["text"].split("\n\n"):
            if q.strip().casefold() in paragraph.casefold():
                hits.append(
                    SearchHit(
                        title=version.content["title"],
                        product_key=doc.product_key,
                        version_id=version.id,
                        sha256=version.sha256,
                        source_url=doc.source_url,
                        source_ref=f"knowledge:{version.id}:{version.sha256}",
                        text=paragraph[:2000],
                    )
                )
                if len(hits) == 8:
                    return SearchView(items=hits)
    return SearchView(items=hits)


def owner(identity):
    if identity.member.role != "owner":
        fail(403, "KNOWLEDGE_OWNER_REQUIRED", "首版飞书资料仅向企业负责人开放")


def configuration(org_id):
    data = credentials()
    if data["org_id"] != str(org_id):
        raise FeishuError("FEISHU_ORGANIZATION_NOT_BOUND")
    return data


def document_for(db, org_id, document_id, *, lock=False):
    q = select(KnowledgeDocument).where(
        KnowledgeDocument.id == document_id, KnowledgeDocument.org_id == org_id
    )
    row = db.scalar(
        q.with_for_update().execution_options(populate_existing=True) if lock else q
    )
    if not row:
        fail(404, "KNOWLEDGE_NOT_FOUND", "资料不存在或不在当前企业")
    return row


def version_view(row):
    return VersionView(
        id=row.id,
        source_revision=row.source_revision,
        sha256=row.sha256,
        state=row.state,
        created_at=row.created_at,
        reviewed_at=row.reviewed_at,
        characters=len(row.content["text"]),
        unsupported_count=len(row.content["unsupported"]),
    )


def job_view(row):
    return JobView(**{k: getattr(row, k) for k in JobView.model_fields})


def document_view(db, row):
    versions = db.scalars(
        select(KnowledgeVersion)
        .where(
            KnowledgeVersion.document_id == row.id,
            KnowledgeVersion.org_id == row.org_id,
        )
        .order_by(KnowledgeVersion.created_at.desc())
    ).all()
    job = db.scalar(
        select(KnowledgeSyncJob)
        .where(
            KnowledgeSyncJob.document_id == row.id,
            KnowledgeSyncJob.org_id == row.org_id,
        )
        .order_by(KnowledgeSyncJob.created_at.desc())
        .limit(1)
    )
    return DocumentView(
        **{
            k: getattr(row, k)
            for k in (
                "id",
                "source_url",
                "product_key",
                "title",
                "enabled",
                "last_synced_at",
                "last_error",
            )
        },
        versions=[version_view(v) for v in versions],
        latest_job=job_view(job) if job else None,
    )


def queue_sync(db, row, user_id):
    # Caller holds the document lock, so concurrent clicks share one active job.
    active = db.scalar(
        select(KnowledgeSyncJob).where(
            KnowledgeSyncJob.document_id == row.id,
            KnowledgeSyncJob.state.in_(["queued", "running"]),
        )
    )
    if active:
        return active
    job = KnowledgeSyncJob(org_id=row.org_id, document_id=row.id, requested_by=user_id)
    db.add(job)
    db.flush()
    return job


@router.get("", response_model=LibraryView)
def library(identity=Depends(current_identity), db=Depends(db_session)):
    owner(identity)
    try:
        configuration(identity.member.org_id)
        configured = True
    except FeishuError:
        configured = False
    return LibraryView(
        configured=configured,
        items=[
            document_view(db, d)
            for d in db.scalars(
                select(KnowledgeDocument)
                .where(KnowledgeDocument.org_id == identity.member.org_id)
                .order_by(KnowledgeDocument.created_at.desc())
            )
        ],
    )


@router.post("/documents", response_model=DocumentView)
def register(
    body: RegisterDocument,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    try:
        configuration(identity.member.org_id)
        _, _, url = source_url(body.source_url)
    except FeishuError as e:
        fail(422, str(e), "请检查飞书凭据、企业绑定及文档链接")
    # Serialize registration on a canonical URL without using provider tokens as logs.
    from sqlalchemy import text
    from .services import digest

    db.execute(
        text("SELECT pg_advisory_xact_lock(:key)"),
        {"key": int(digest([str(identity.member.org_id), url])[:15], 16)},
    )
    row = db.scalar(
        select(KnowledgeDocument)
        .where(
            KnowledgeDocument.org_id == identity.member.org_id,
            KnowledgeDocument.source_url == url,
        )
        .with_for_update()
    )
    if row and row.product_key != body.product_key:
        fail(409, "KNOWLEDGE_PRODUCT_CONFLICT", "该文档已关联其他商品，请核对后再登记")
    if not row:
        row = KnowledgeDocument(
            org_id=identity.member.org_id,
            source_url=url,
            product_key=body.product_key,
            created_by=identity.user.id,
        )
        db.add(row)
        db.flush()
    if row.enabled:
        queue_sync(db, row, identity.user.id)
    audit(db, identity, "knowledge.register", row.id, request.state.request_id)
    return document_view(db, row)


@router.post("/documents/{document_id}/sync", response_model=JobView)
def sync(
    document_id: UUID,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = document_for(db, identity.member.org_id, document_id, lock=True)
    if not row.enabled:
        fail(409, "KNOWLEDGE_DISABLED", "该资料已停用")
    try:
        configuration(row.org_id)
    except FeishuError as e:
        fail(422, str(e), "飞书连接尚未绑定本企业")
    job = queue_sync(db, row, identity.user.id)
    audit(db, identity, "knowledge.sync", row.id, request.state.request_id)
    return job_view(job)


@router.post("/documents/{document_id}/toggle", response_model=DocumentView)
def toggle(
    document_id: UUID,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = document_for(db, identity.member.org_id, document_id, lock=True)
    row.enabled = not row.enabled
    if not row.enabled:
        for job in db.scalars(
            select(KnowledgeSyncJob).where(
                KnowledgeSyncJob.document_id == row.id,
                KnowledgeSyncJob.state.in_(["queued", "running"]),
            )
        ):
            job.state, job.finished_at = "cancelled", now()
    audit(
        db,
        identity,
        "knowledge.toggle",
        row.id,
        request.state.request_id,
        enabled=row.enabled,
    )
    db.flush()
    return document_view(db, row)


def get_version(db, identity, version_id):
    row = db.scalar(
        select(KnowledgeVersion).where(
            KnowledgeVersion.id == version_id,
            KnowledgeVersion.org_id == identity.member.org_id,
        )
    )
    if not row:
        fail(404, "KNOWLEDGE_VERSION_NOT_FOUND", "资料版本不存在")
    doc = document_for(db, identity.member.org_id, row.document_id)
    return row, doc


@router.get("/versions/{version_id}", response_model=PreviewView)
def preview(
    version_id: UUID, identity=Depends(current_identity), db=Depends(db_session)
):
    owner(identity)
    row, doc = get_version(db, identity, version_id)
    return PreviewView(
        version=version_view(row),
        title=row.content["title"],
        source_url=doc.source_url,
        text=row.content["text"],
        blocks=row.content["blocks"],
        unsupported=row.content["unsupported"],
    )


@router.post("/versions/{version_id}/review", response_model=VersionView)
def review(
    version_id: UUID,
    body: ReviewVersion,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row, doc = get_version(db, identity, version_id)
    document_for(db, identity.member.org_id, doc.id, lock=True)
    db.refresh(row)
    if not doc.enabled or row.state != body.expected_state:
        fail(409, "KNOWLEDGE_REVIEW_CONFLICT", "资料已停用或审核状态已变化，请刷新")
    if body.state == "approved":
        if row.state != "pending" or doc.last_error:
            fail(409, "KNOWLEDGE_NOT_REVIEWABLE", "仅可确认连接正常的待审版本")
        if doc.current_sha256 != row.sha256:
            fail(409, "KNOWLEDGE_SUPERSEDED", "请审核最新资料版本")
        for old in db.scalars(
            select(KnowledgeVersion).where(
                KnowledgeVersion.document_id == doc.id,
                KnowledgeVersion.state == "approved",
            )
        ):
            old.state = "retired"
    row.state, row.reviewed_by, row.reviewed_at = body.state, identity.user.id, now()
    audit(
        db,
        identity,
        "knowledge.review",
        row.id,
        request.state.request_id,
        state=body.state,
    )
    return version_view(row)


def claim_sync():
    with transaction() as db:
        job = db.scalar(
            select(KnowledgeSyncJob)
            .where(
                or_(
                    KnowledgeSyncJob.state == "queued",
                    and_(
                        KnowledgeSyncJob.state == "running",
                        KnowledgeSyncJob.lease_until < now(),
                    ),
                )
            )
            .order_by(KnowledgeSyncJob.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not job:
            return None
        if job.attempts >= 3:
            job.state, job.error_code, job.finished_at = (
                "failed",
                "FEISHU_RECOVERY_LIMIT",
                now(),
            )
            return None
        job.state, job.attempts = "running", job.attempts + 1
        job.lease_token = uuid4().hex
        job.lease_until = now() + timedelta(seconds=60)
        return job.id, job.lease_token


def sync_permission(db, job, doc):
    user = db.get(User, job.requested_by)
    member = db.scalar(
        select(Membership).where(
            Membership.user_id == job.requested_by, Membership.org_id == job.org_id
        )
    )
    return bool(
        doc
        and doc.enabled
        and user
        and not user.disabled
        and member
        and member.role == "owner"
    )


def process_sync(claim, heartbeat=lambda: None):
    job_id, lease_token = claim

    def pulse():
        heartbeat()
        with transaction() as db:
            j = db.scalar(
                select(KnowledgeSyncJob)
                .where(KnowledgeSyncJob.id == job_id)
                .with_for_update()
            )
            d = db.get(KnowledgeDocument, j.document_id)
            if (
                j.state != "running"
                or j.lease_token != lease_token
                or j.lease_until <= now()
                or not sync_permission(db, j, d)
            ):
                raise FeishuError("FEISHU_SYNC_CANCELLED")
            j.lease_until = now() + timedelta(seconds=60)

    snapshot, error, client = None, None, None
    try:
        pulse()
        with transaction() as db:
            j = db.get(KnowledgeSyncJob, job_id)
            d = db.get(KnowledgeDocument, j.document_id)
            config, url = configuration(j.org_id), d.source_url
        client = FeishuClient(config, pulse=pulse)
        snapshot = client.document(url)
    except Exception as e:
        # Never persist repr/tracebacks or provider error payloads.
        error = str(e) if isinstance(e, FeishuError) else "FEISHU_SYNC_FAILED"
    finally:
        if client:
            client.close()
    with transaction() as db:
        # Same lock order as API mutation: document then job.
        candidate = db.get(KnowledgeSyncJob, job_id)
        doc = db.scalar(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.id == candidate.document_id)
            .with_for_update()
        )
        job = db.scalar(
            select(KnowledgeSyncJob)
            .where(KnowledgeSyncJob.id == job_id)
            .with_for_update()
        )
        if (
            job.state != "running"
            or job.lease_token != lease_token
            or job.lease_until <= now()
        ):
            return
        if not sync_permission(db, job, doc):
            job.state, job.finished_at = "cancelled", now()
            return
        if error:
            job.state, job.error_code, doc.last_error = "failed", error, error
        else:
            version = db.scalar(
                select(KnowledgeVersion).where(
                    KnowledgeVersion.document_id == doc.id,
                    KnowledgeVersion.sha256 == snapshot.sha256,
                )
            )
            if version is None:
                # New facts require review; stale approval stops being searchable.
                for old in db.scalars(
                    select(KnowledgeVersion).where(
                        KnowledgeVersion.document_id == doc.id,
                        KnowledgeVersion.state == "approved",
                    )
                ):
                    old.state = "retired"
                version = KnowledgeVersion(
                    org_id=doc.org_id,
                    document_id=doc.id,
                    source_revision=snapshot.revision,
                    sha256=snapshot.sha256,
                    content=snapshot.__dict__,
                )
                db.add(version)
                db.flush()
            elif doc.current_sha256 != snapshot.sha256:
                # Reverting the source to previously seen content still needs review.
                for old in db.scalars(
                    select(KnowledgeVersion).where(
                        KnowledgeVersion.document_id == doc.id,
                        KnowledgeVersion.state == "approved",
                    )
                ):
                    old.state = "retired"
                version.state, version.reviewed_by, version.reviewed_at = (
                    "pending",
                    None,
                    None,
                )
            doc.title, doc.last_synced_at, doc.last_error = snapshot.title, now(), None
            doc.current_sha256 = snapshot.sha256
            job.state, job.version_id = "succeeded", version.id
        job.finished_at = now()
        job.lease_token, job.lease_until = None, None
