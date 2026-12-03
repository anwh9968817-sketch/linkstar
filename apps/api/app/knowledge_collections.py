"""Knowledge publications share LinkStar identity, storage and audit boundaries."""

from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, func, or_, select

from .auth import current_identity, db_session, fail
from .db import (
    KnowledgeCollection,
    KnowledgeDocument,
    KnowledgePublication,
    KnowledgeVersion,
    KnowledgeSummaryJob,
    Membership,
    User,
    now,
    transaction,
)
from .knowledge_model import KnowledgeModelError, generate_draft, model_configuration
from .knowledge import owner
from .services import audit
from .product_knowledge import ProductContent, render_content

router = APIRouter(
    prefix="/api/v1/knowledge/collections", tags=["knowledge collections"]
)
Department = Literal["content", "bd", "selection", "ads"]


class NewCollection(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    product_key: str = Field(default="", pattern=r"^[a-zA-Z0-9_-]{0,80}$")


class EditCollection(NewCollection):
    expected_revision: int = Field(ge=1)
    draft_text: str = Field(max_length=80000)


class RevisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)


class StandardEdit(NewCollection):
    expected_revision: int = Field(ge=1)
    content: ProductContent


class SummaryRequest(RevisionRequest):
    output_format: Literal["text", "product"] = "text"


class AssembleRequest(RevisionRequest):
    source_version_ids: list[UUID] = Field(min_length=1, max_length=10)


class PublishRequest(RevisionRequest):
    departments: list[Department] = Field(min_length=1, max_length=4)


class PublicationView(BaseModel):
    id: UUID
    version: int
    title: str
    product_key: str
    content: ProductContent | None
    text: str
    source_refs: list[dict]
    departments: list[Department]
    created_at: datetime


class SummaryJobView(BaseModel):
    id: UUID
    state: str
    error_code: str | None
    model: str
    usage: dict
    created_at: datetime


class CollectionView(BaseModel):
    id: UUID
    name: str
    description: str
    product_key: str
    draft_content: ProductContent | None
    revision: int
    updated_at: datetime
    can_manage: bool
    draft_text: str | None
    source_refs: list[dict] | None
    publication: PublicationView | None
    publication_available: bool
    latest_summary: SummaryJobView | None


class CollectionsView(BaseModel):
    can_manage: bool
    items: list[CollectionView]
    model_ready: bool
    model_name: str | None


class CollectionHit(BaseModel):
    collection_id: UUID
    publication_id: UUID
    version: int
    title: str
    product_key: str
    text: str
    source_refs: list[dict]


class CollectionResults(BaseModel):
    items: list[CollectionHit]
    mode: Literal["published_keyword_search"] = "published_keyword_search"


def find_collection(db, org_id, collection_id, *, lock=False):
    query = select(KnowledgeCollection).where(
        KnowledgeCollection.id == collection_id, KnowledgeCollection.org_id == org_id
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = db.scalar(query)
    if not row:
        fail(404, "COLLECTION_NOT_FOUND", "知识合集不存在或不可访问")
    return row


def check_revision(row, expected):
    if row.revision != expected:
        fail(
            409,
            "COLLECTION_REVISION_CONFLICT",
            "合集已被修改，请先重新加载；未保存文字可保留后合并",
        )


def bump(row):
    row.revision += 1
    row.updated_at = now()


def approved_source(db, org_id, version_id):
    version = db.scalar(
        select(KnowledgeVersion).where(
            KnowledgeVersion.id == version_id, KnowledgeVersion.org_id == org_id
        )
    )
    if not version:
        fail(404, "KNOWLEDGE_VERSION_NOT_FOUND", "来源版本不存在或不在当前企业")
    doc = db.get(KnowledgeDocument, version.document_id)
    if (
        not doc
        or doc.org_id != org_id
        or not doc.enabled
        or doc.last_error
        or version.state not in {"pending", "approved"}
        or doc.current_sha256 != version.sha256
    ):
        fail(
            409,
            "COLLECTION_SOURCE_UNAVAILABLE",
            "来源未确认、已变化、已停用或同步失败，请先检查来源版本",
        )
    return doc, version


def sources_available(db, org_id, refs, *, require_approved=True):
    for ref in refs:
        version = db.get(KnowledgeVersion, UUID(ref["version_id"]))
        if (
            not version
            or version.org_id != org_id
            or version.sha256 != ref["sha256"]
            or version.state
            not in ({"approved"} if require_approved else {"pending", "approved"})
        ):
            return False
        doc = db.get(KnowledgeDocument, version.document_id)
        if (
            not doc
            or doc.org_id != org_id
            or not doc.enabled
            or doc.last_error
            or doc.current_sha256 != version.sha256
        ):
            return False
    return True


def publication_for(db, row):
    pub = (
        db.get(KnowledgePublication, row.current_publication_id)
        if row.current_publication_id
        else None
    )
    return (
        pub
        if pub and pub.org_id == row.org_id and pub.collection_id == row.id
        else None
    )


def can_query(identity, pub, department=None):
    if department and (
        not identity.can_read(department) or department not in pub.departments
    ):
        return False
    return identity.member.role == "owner" or bool(
        pub and any(identity.can_read(d) for d in pub.departments)
    )


def view(db, identity, row):
    manage = identity.member.role == "owner"
    pub = publication_for(db, row)
    available = bool(pub and sources_available(db, row.org_id, pub.source_refs))
    if not manage and (not available or not can_query(identity, pub)):
        return None
    job = (
        db.scalar(
            select(KnowledgeSummaryJob)
            .where(KnowledgeSummaryJob.collection_id == row.id)
            .order_by(KnowledgeSummaryJob.created_at.desc())
            .limit(1)
        )
        if manage
        else None
    )
    return CollectionView(
        id=row.id,
        name=row.name if manage else pub.title,
        description=row.description if manage else "",
        product_key=row.product_key if manage else pub.product_key,
        draft_content=row.draft_content if manage else None,
        revision=row.revision if manage else pub.version,
        updated_at=row.updated_at if manage else pub.created_at,
        can_manage=manage,
        latest_summary=SummaryJobView(
            id=job.id,
            state=job.state,
            error_code=job.error_code,
            model=job.provider_info["model"],
            usage=job.usage,
            created_at=job.created_at,
        )
        if job
        else None,
        draft_text=row.draft_text if manage else None,
        source_refs=row.source_refs if manage else None,
        publication=PublicationView(
            **{k: getattr(pub, k) for k in PublicationView.model_fields}
        )
        if pub
        else None,
        publication_available=available,
    )


@router.get("", response_model=CollectionsView)
def collections(identity=Depends(current_identity), db=Depends(db_session)):
    items = []
    for row in db.scalars(
        select(KnowledgeCollection)
        .where(KnowledgeCollection.org_id == identity.member.org_id)
        .order_by(KnowledgeCollection.updated_at.desc())
        .limit(200)
    ):
        item = view(db, identity, row)
        if item:
            items.append(item)
    try:
        model = (
            model_configuration(identity.member.org_id)
            if identity.member.role == "owner"
            else None
        )
    except KnowledgeModelError:
        model = None
    return CollectionsView(
        can_manage=identity.member.role == "owner",
        items=items,
        model_ready=bool(model),
        model_name=model["model"] if model else None,
    )


@router.get("/search", response_model=CollectionResults)
def search(
    request: Request,
    q: str = Query(min_length=2, max_length=120),
    department: Department | None = None,
    product_key: str = Query(default="", max_length=80),
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    term = q.strip().casefold()
    if len(term) < 2:
        fail(422, "COLLECTION_QUERY_INVALID", "请输入至少两个非空白字符")
    hits = []
    for row in db.scalars(
        select(KnowledgeCollection)
        .where(KnowledgeCollection.org_id == identity.member.org_id)
        .order_by(KnowledgeCollection.updated_at.desc())
        .limit(200)
    ):
        pub = publication_for(db, row)
        if (
            not pub
            or not can_query(identity, pub, department)
            or (product_key and pub.product_key != product_key)
            or not sources_available(db, row.org_id, pub.source_refs)
        ):
            continue
        location = pub.text.casefold().find(term)
        if (
            location >= 0
            or term in pub.title.casefold()
            or term in pub.product_key.casefold()
        ):
            start = max(0, location - 150)
            hits.append(
                CollectionHit(
                    collection_id=row.id,
                    publication_id=pub.id,
                    version=pub.version,
                    title=pub.title,
                    product_key=pub.product_key,
                    text=pub.text[start : start + 1000],
                    source_refs=pub.source_refs,
                )
            )
            if len(hits) >= 10:
                break
    audit(
        db,
        identity,
        "knowledge.collection.search",
        "collections",
        request.state.request_id,
        hits=len(hits),
    )
    return CollectionResults(items=hits)


@router.post("", response_model=CollectionView)
def create(
    body: NewCollection,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = KnowledgeCollection(
        org_id=identity.member.org_id,
        product_key=body.product_key,
        name=body.name,
        description=body.description,
        created_by=identity.user.id,
    )
    db.add(row)
    db.flush()
    audit(db, identity, "knowledge.collection.create", row.id, request.state.request_id)
    return view(db, identity, row)


@router.get("/{collection_id}", response_model=CollectionView)
def detail(
    collection_id: UUID, identity=Depends(current_identity), db=Depends(db_session)
):
    item = view(
        db, identity, find_collection(db, identity.member.org_id, collection_id)
    )
    if not item:
        fail(404, "COLLECTION_NOT_FOUND", "知识合集不存在或不可访问")
    return item


@router.patch("/{collection_id}", response_model=CollectionView)
def edit(
    collection_id: UUID,
    body: EditCollection,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = find_collection(db, identity.member.org_id, collection_id, lock=True)
    check_revision(row, body.expected_revision)
    row.name, row.description, row.draft_text = (
        body.name,
        body.description,
        body.draft_text,
    )
    if "product_key" in body.model_fields_set:
        row.product_key = body.product_key
    row.draft_content = None
    bump(row)
    audit(db, identity, "knowledge.collection.edit", row.id, request.state.request_id)
    return view(db, identity, row)


@router.patch("/{collection_id}/standard", response_model=CollectionView)
def edit_standard(
    collection_id: UUID,
    body: StandardEdit,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = find_collection(db, identity.member.org_id, collection_id, lock=True)
    check_revision(row, body.expected_revision)
    row.name, row.description, row.product_key = (
        body.name,
        body.description,
        body.product_key,
    )
    row.draft_content = body.content.model_dump()
    row.draft_text = render_content(row.draft_content)
    bump(row)
    audit(db, identity, "knowledge.standard.edit", row.id, request.state.request_id)
    return view(db, identity, row)


@router.post("/{collection_id}/assemble", response_model=CollectionView)
def assemble(
    collection_id: UUID,
    body: AssembleRequest,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = find_collection(db, identity.member.org_id, collection_id, lock=True)
    check_revision(row, body.expected_revision)
    if len(set(body.source_version_ids)) != len(body.source_version_ids):
        fail(422, "COLLECTION_DUPLICATE_SOURCE", "请勿重复选择同一资料版本")
    refs, sections = [], [f"# {row.name}\n\n以下为来源原文汇编草稿，请人工整理后发布。"]
    for index, version_id in enumerate(body.source_version_ids, 1):
        doc, version = approved_source(db, row.org_id, version_id)
        refs.append(
            {
                "version_id": str(version.id),
                "sha256": version.sha256,
                "title": version.content["title"],
                "source_url": doc.source_url,
                "product_key": doc.product_key,
                "source_revision": version.source_revision,
            }
        )
        sections.append(
            f"## 资料 {index} {version.content['title']}\n\n{version.content['text']}"
        )
    text = "\n\n".join(sections)
    if len(text) > 80000:
        fail(422, "COLLECTION_TOO_LARGE", "原文汇编超过 80000 字符，请分批整理")
    row.draft_text, row.source_refs = text, refs
    row.draft_content = None
    products = {ref["product_key"] for ref in refs}
    if not row.product_key and len(products) == 1:
        row.product_key = next(iter(products))
    bump(row)
    audit(
        db,
        identity,
        "knowledge.collection.assemble",
        row.id,
        request.state.request_id,
        source_count=len(refs),
    )
    return view(db, identity, row)


@router.post("/{collection_id}/publish", response_model=CollectionView)
def publish(
    collection_id: UUID,
    body: PublishRequest,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = find_collection(db, identity.member.org_id, collection_id, lock=True)
    check_revision(row, body.expected_revision)
    if not row.draft_text.strip():
        fail(422, "COLLECTION_EMPTY", "请先保存知识正文")
    if not sources_available(db, row.org_id, row.source_refs):
        fail(409, "COLLECTION_SOURCE_UNAVAILABLE", "来源已变化或不可用，请重新整理")
    version = (
        db.scalar(
            select(func.max(KnowledgePublication.version)).where(
                KnowledgePublication.collection_id == row.id
            )
        )
        or 0
    ) + 1
    pub = KnowledgePublication(
        org_id=row.org_id,
        collection_id=row.id,
        version=version,
        title=row.name,
        product_key=row.product_key,
        content=row.draft_content,
        text=row.draft_text,
        source_refs=row.source_refs,
        departments=sorted(set(body.departments)),
        published_by=identity.user.id,
    )
    db.add(pub)
    db.flush()
    row.current_publication_id = pub.id
    bump(row)
    audit(
        db,
        identity,
        "knowledge.collection.publish",
        row.id,
        request.state.request_id,
        version=version,
        departments=pub.departments,
    )
    return view(db, identity, row)


@router.post("/{collection_id}/unpublish", response_model=CollectionView)
def unpublish(
    collection_id: UUID,
    body: RevisionRequest,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = find_collection(db, identity.member.org_id, collection_id, lock=True)
    check_revision(row, body.expected_revision)
    row.current_publication_id = None
    bump(row)
    audit(
        db, identity, "knowledge.collection.unpublish", row.id, request.state.request_id
    )
    return view(db, identity, row)


@router.post("/{collection_id}/summarize", response_model=CollectionView)
def summarize(
    collection_id: UUID,
    body: SummaryRequest,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    owner(identity)
    row = find_collection(db, identity.member.org_id, collection_id, lock=True)
    check_revision(row, body.expected_revision)
    if not row.draft_text.strip() or not sources_available(
        db, row.org_id, row.source_refs, require_approved=False
    ):
        fail(409, "COLLECTION_SOURCE_UNAVAILABLE", "请先准备可用资料或保存草稿")
    try:
        config = model_configuration(row.org_id)
    except KnowledgeModelError as exc:
        fail(422, str(exc), "知识整理模型尚未正确配置")
    active = db.scalar(
        select(KnowledgeSummaryJob).where(
            KnowledgeSummaryJob.collection_id == row.id,
            KnowledgeSummaryJob.state.in_(["queued", "running"]),
        )
    )
    if not active:
        db.add(
            KnowledgeSummaryJob(
                org_id=row.org_id,
                collection_id=row.id,
                requested_by=identity.user.id,
                input_revision=row.revision,
                input_text=row.draft_text,
                input_title=row.name,
                output_format=body.output_format,
                provider_info={
                    "model": config["model"],
                    "base_url": config["base_url"],
                },
            )
        )
        db.flush()
        audit(
            db,
            identity,
            "knowledge.collection.summarize",
            row.id,
            request.state.request_id,
            model=config["model"],
        )
    return view(db, identity, row)


def claim_summary():
    with transaction() as db:
        job = db.scalar(
            select(KnowledgeSummaryJob)
            .where(
                or_(
                    KnowledgeSummaryJob.state == "queued",
                    and_(
                        KnowledgeSummaryJob.state == "running",
                        KnowledgeSummaryJob.lease_until < now(),
                    ),
                )
            )
            .order_by(KnowledgeSummaryJob.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not job:
            return None
        if job.state == "running":
            # The provider may already have billed/completed the interrupted call.
            # Never automatically submit it again.
            job.state, job.error_code, job.finished_at = (
                "failed",
                "KNOWLEDGE_MODEL_INTERRUPTED_CHECK_BEFORE_RETRY",
                now(),
            )
            return None
        job.state, job.lease_token, job.lease_until = (
            "running",
            uuid4().hex,
            now() + timedelta(seconds=45),
        )
        return job.id, job.lease_token


def summary_permitted(db, job, row):
    user = db.get(User, job.requested_by)
    member = db.scalar(
        select(Membership).where(
            Membership.user_id == job.requested_by, Membership.org_id == job.org_id
        )
    )
    return bool(
        user
        and not user.disabled
        and member
        and member.role == "owner"
        and row
        and row.org_id == job.org_id
        and row.revision == job.input_revision
        and sources_available(db, job.org_id, row.source_refs, require_approved=False)
    )


def process_summary(claim, heartbeat=lambda: None):
    import threading

    job_id, token = claim
    stop, lost = threading.Event(), threading.Event()

    def renew():
        heartbeat()
        with transaction() as db:
            job = db.scalar(
                select(KnowledgeSummaryJob)
                .where(KnowledgeSummaryJob.id == job_id)
                .with_for_update()
            )
            row = db.get(KnowledgeCollection, job.collection_id)
            if (
                job.state != "running"
                or job.lease_token != token
                or job.lease_until <= now()
                or not summary_permitted(db, job, row)
            ):
                raise KnowledgeModelError("KNOWLEDGE_MODEL_INPUT_CHANGED")
            job.lease_until = now() + timedelta(seconds=45)

    def keep_alive():
        while not stop.wait(8):
            try:
                renew()
            except Exception:
                lost.set()
                return

    error, output, usage = None, None, {}
    thread = None
    try:
        renew()
        with transaction() as db:
            job = db.get(KnowledgeSummaryJob, job_id)
            config = model_configuration(job.org_id)
            if {k: config[k] for k in ("model", "base_url")} != job.provider_info:
                raise KnowledgeModelError("KNOWLEDGE_MODEL_CONFIGURATION_CHANGED")
            input_text, input_title, output_format = (
                job.input_text,
                job.input_title,
                job.output_format,
            )
        thread = threading.Thread(target=keep_alive, daemon=True)
        thread.start()
        if output_format == "product":
            output, usage = generate_draft(
                config,
                input_text,
                title=input_title,
                structured=True,
                max_output_tokens=7000,
            )
            try:
                normalized = ProductContent.model_validate_json(output).model_dump()
                output = render_content(normalized)
                if not output.strip():
                    raise ValueError("Empty standard")
            except ValueError:
                raise KnowledgeModelError("KNOWLEDGE_MODEL_STANDARD_INVALID") from None
        else:
            normalized = None
            output, usage = generate_draft(config, input_text, title=input_title)
    except Exception as exc:
        error = (
            str(exc)
            if isinstance(exc, KnowledgeModelError)
            else "KNOWLEDGE_MODEL_EXECUTION_FAILED"
        )
    finally:
        stop.set()
        if thread:
            thread.join(timeout=10)
    with transaction() as db:
        candidate = db.get(KnowledgeSummaryJob, job_id)
        row = db.scalar(
            select(KnowledgeCollection)
            .where(KnowledgeCollection.id == candidate.collection_id)
            .with_for_update()
        )
        job = db.scalar(
            select(KnowledgeSummaryJob)
            .where(KnowledgeSummaryJob.id == job_id)
            .with_for_update()
        )
        if (
            job.state != "running"
            or job.lease_token != token
            or job.lease_until <= now()
        ):
            return
        if lost.is_set() or not summary_permitted(db, job, row):
            error = "KNOWLEDGE_MODEL_INPUT_CHANGED"
        job.usage = usage
        if error:
            job.state, job.error_code = "failed", error
        else:
            row.draft_text = output
            row.draft_content = normalized
            bump(row)
            job.state = "succeeded"
        job.finished_at, job.lease_token, job.lease_until = now(), None, None
