from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .settings import DATABASE_URL


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Entity:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Organization(Entity, Base):
    __tablename__ = "organizations"
    name: Mapped[str] = mapped_column(default="LinkStar")
    timezone: Mapped[str] = mapped_column(default="Asia/Shanghai")
    event_cursor: Mapped[int] = mapped_column(default=0)


class User(Entity, Base):
    __tablename__ = "users"
    login: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str]
    disabled: Mapped[bool] = mapped_column(default=False)


class Scoped:
    org_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), index=True)


class Membership(Entity, Scoped, Base):
    __tablename__ = "memberships"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    role: Mapped[str] = mapped_column(default="viewer")
    department_scopes: Mapped[list] = mapped_column(JSONB, default=list)
    shop_scopes: Mapped[list] = mapped_column(JSONB, default=list)
    project_scopes: Mapped[list] = mapped_column(JSONB, default=list)


class SessionToken(Entity, Base):
    __tablename__ = "sessions"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    token_hash: Mapped[str] = mapped_column(unique=True)
    csrf: Mapped[str]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(default=False)


class LoginAttempt(Base):
    __tablename__ = "login_attempts"
    key: Mapped[str] = mapped_column(primary_key=True)
    count: Mapped[int] = mapped_column(default=0)
    window_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Department(Entity, Scoped, Base):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("org_id", "department_key"),)
    department_key: Mapped[str]
    name: Mapped[str]
    color: Mapped[str]


class Agent(Entity, Scoped, Base):
    __tablename__ = "agents"
    __table_args__ = (UniqueConstraint("org_id", "role_key"),)
    role_key: Mapped[str]
    name: Mapped[str]
    department_key: Mapped[str]
    supervisor_id: Mapped[UUID | None] = mapped_column(ForeignKey("agents.id"))
    enabled: Mapped[bool] = mapped_column(default=True)
    active_config_id: Mapped[UUID | None]


class AgentConfig(Entity, Scoped, Base):
    __tablename__ = "agent_config_versions"
    __table_args__ = (UniqueConstraint("agent_id", "version"),)
    agent_id: Mapped[UUID] = mapped_column(ForeignKey("agents.id"))
    version: Mapped[int] = mapped_column(default=1)
    config: Mapped[dict] = mapped_column(JSONB)
    state: Mapped[str] = mapped_column(default="published")


class Task(Entity, Scoped, Base):
    __tablename__ = "tasks"
    __table_args__ = (
        UniqueConstraint("org_id", "created_by", "dedup_key"),
        Index("ix_task_org_status_updated", "org_id", "status", "updated_at"),
    )
    goal: Mapped[str]
    template_key: Mapped[str]
    department_key: Mapped[str]
    assigned_agent_id: Mapped[UUID] = mapped_column(ForeignKey("agents.id"))
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    input: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(default="queued")
    revision: Mapped[int] = mapped_column(default=1)
    dedup_key: Mapped[str]
    request_hash: Mapped[str]
    config_snapshot_refs: Mapped[dict] = mapped_column(JSONB)
    execution_plan: Mapped[dict] = mapped_column(JSONB, default=dict)
    data_mode: Mapped[str] = mapped_column(default="demo")
    model_mode: Mapped[str] = mapped_column(default="demo")
    blocked_reason: Mapped[str | None]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class PluginState(Entity, Scoped, Base):
    __tablename__ = "plugin_states"
    __table_args__ = (UniqueConstraint("org_id", "plugin_id"),)
    plugin_id: Mapped[str] = mapped_column(String(80))
    enabled: Mapped[bool] = mapped_column(default=True)
    revision: Mapped[int] = mapped_column(default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Run(Entity, Scoped, Base):
    __tablename__ = "runs"
    __table_args__ = (UniqueConstraint("task_id", "attempt"),)
    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"))
    agent_config_id: Mapped[UUID] = mapped_column(
        ForeignKey("agent_config_versions.id")
    )
    attempt: Mapped[int] = mapped_column(default=1)
    status: Mapped[str] = mapped_column(default="queued")
    checkpoint: Mapped[dict] = mapped_column(JSONB, default=dict)
    error: Mapped[dict | None] = mapped_column(JSONB)


class Job(Entity, Scoped, Base):
    __tablename__ = "jobs"
    __table_args__ = (Index("ix_job_status_available", "status", "available_at"),)
    run_id: Mapped[UUID] = mapped_column(ForeignKey("runs.id"), unique=True)
    status: Mapped[str] = mapped_column(default="queued")
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    lease_owner: Mapped[str | None]
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fencing_token: Mapped[int] = mapped_column(default=0)
    attempts: Mapped[int] = mapped_column(default=0)


class TaskEvent(Entity, Scoped, Base):
    __tablename__ = "task_events"
    __table_args__ = (UniqueConstraint("org_id", "org_seq"),)
    org_seq: Mapped[int]
    task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"))
    type: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)


class ToolCallRecord(Entity, Scoped, Base):
    __tablename__ = "tool_calls"
    __table_args__ = (UniqueConstraint("run_id", "call_id"),)
    run_id: Mapped[UUID] = mapped_column(ForeignKey("runs.id"))
    call_id: Mapped[str]
    tool_name: Mapped[str]
    arguments: Mapped[dict] = mapped_column(JSONB)
    result: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str]


class Artifact(Entity, Scoped, Base):
    __tablename__ = "artifacts"
    __table_args__ = (UniqueConstraint("task_id", "kind", "version"),)
    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"))
    kind: Mapped[str]
    title: Mapped[str]
    version: Mapped[int] = mapped_column(default=1)
    status: Mapped[str] = mapped_column(default="in_review")
    content: Mapped[dict] = mapped_column(JSONB)
    source_refs: Mapped[list] = mapped_column(JSONB, default=list)
    validation: Mapped[dict] = mapped_column(JSONB, default=dict)


class FileRecord(Entity, Scoped, Base):
    __tablename__ = "files"
    storage_key: Mapped[str] = mapped_column(unique=True)
    original_name: Mapped[str]
    mime: Mapped[str]
    sha256: Mapped[str]
    size_bytes: Mapped[int]
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"))
    artifact_id: Mapped[UUID | None] = mapped_column(ForeignKey("artifacts.id"))
    data_mode: Mapped[str] = mapped_column(default="demo")


class Approval(Entity, Scoped, Base):
    __tablename__ = "approvals"
    artifact_id: Mapped[UUID] = mapped_column(ForeignKey("artifacts.id"), unique=True)
    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"))
    purpose: Mapped[str] = mapped_column(default="artifact_acceptance")
    payload_hash: Mapped[str]
    state: Mapped[str] = mapped_column(default="pending")
    revision: Mapped[int] = mapped_column(default=1)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    comment: Mapped[str | None]


class AuditEvent(Entity, Scoped, Base):
    __tablename__ = "audit_events"
    actor_id: Mapped[UUID | None]
    action: Mapped[str]
    target_ref: Mapped[str]
    request_id: Mapped[str]
    details: Mapped[dict] = mapped_column(JSONB, default=dict)


class WorkerHeartbeat(Base):
    __tablename__ = "worker_heartbeats"
    id: Mapped[str] = mapped_column(primary_key=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoRecord(Entity, Scoped, Base):
    """Synthetic fixture records; never used as imported/live business records."""

    __tablename__ = "demo_records"
    __table_args__ = (UniqueConstraint("org_id", "kind", "key"),)
    kind: Mapped[str]
    key: Mapped[str]
    content: Mapped[dict] = mapped_column(JSONB)


class KnowledgeDocument(Entity, Scoped, Base):
    __tablename__ = "knowledge_documents"
    __table_args__ = (UniqueConstraint("org_id", "source_url"),)
    source_url: Mapped[str]
    product_key: Mapped[str]
    title: Mapped[str] = mapped_column(default="待同步飞书文档")
    enabled: Mapped[bool] = mapped_column(default=True)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None]
    current_sha256: Mapped[str | None]


class KnowledgeVersion(Entity, Scoped, Base):
    __tablename__ = "knowledge_versions"
    __table_args__ = (UniqueConstraint("document_id", "sha256"),)
    document_id: Mapped[UUID] = mapped_column(ForeignKey("knowledge_documents.id"))
    source_revision: Mapped[int]
    sha256: Mapped[str]
    content: Mapped[dict] = mapped_column(JSONB)
    state: Mapped[str] = mapped_column(default="pending")
    reviewed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class KnowledgeSyncJob(Entity, Scoped, Base):
    __tablename__ = "knowledge_sync_jobs"
    document_id: Mapped[UUID] = mapped_column(ForeignKey("knowledge_documents.id"))
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    state: Mapped[str] = mapped_column(default="queued", index=True)
    attempts: Mapped[int] = mapped_column(default=0)
    lease_token: Mapped[str | None]
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None]
    version_id: Mapped[UUID | None] = mapped_column(ForeignKey("knowledge_versions.id"))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class KnowledgeCollection(Entity, Scoped, Base):
    __tablename__ = "knowledge_collections"
    name: Mapped[str]
    description: Mapped[str] = mapped_column(default="")
    product_key: Mapped[str] = mapped_column(default="", index=True)
    draft_content: Mapped[dict | None] = mapped_column(JSONB)
    draft_text: Mapped[str] = mapped_column(default="")
    source_refs: Mapped[list] = mapped_column(JSONB, default=list)
    revision: Mapped[int] = mapped_column(default=1)
    current_publication_id: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "knowledge_publications.id",
            use_alter=True,
            name="fk_collection_current_publication",
        )
    )
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class KnowledgePublication(Entity, Scoped, Base):
    __tablename__ = "knowledge_publications"
    __table_args__ = (UniqueConstraint("collection_id", "version"),)
    collection_id: Mapped[UUID] = mapped_column(ForeignKey("knowledge_collections.id"))
    version: Mapped[int]
    title: Mapped[str]
    product_key: Mapped[str] = mapped_column(default="", index=True)
    content: Mapped[dict | None] = mapped_column(JSONB)
    text: Mapped[str]
    source_refs: Mapped[list] = mapped_column(JSONB, default=list)
    departments: Mapped[list] = mapped_column(JSONB)
    published_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))


class KnowledgeSummaryJob(Entity, Scoped, Base):
    __tablename__ = "knowledge_summary_jobs"
    collection_id: Mapped[UUID] = mapped_column(ForeignKey("knowledge_collections.id"))
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    input_revision: Mapped[int]
    input_text: Mapped[str]
    input_title: Mapped[str]
    output_format: Mapped[str] = mapped_column(default="text")
    provider_info: Mapped[dict] = mapped_column(JSONB)
    state: Mapped[str] = mapped_column(default="queued", index=True)
    lease_token: Mapped[str | None]
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None]
    usage: Mapped[dict] = mapped_column(JSONB, default=dict)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class KnowledgeApiKey(Entity, Scoped, Base):
    __tablename__ = "knowledge_api_keys"
    name: Mapped[str]
    token_hash: Mapped[str] = mapped_column(unique=True)
    prefix: Mapped[str]
    department_scopes: Mapped[list] = mapped_column(JSONB)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(default=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


if not DATABASE_URL.startswith("postgresql"):
    raise RuntimeError(
        "DATABASE_URL must point to PostgreSQL. Configure .env or run scripts/dev.py setup."
    )
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


@contextmanager
def transaction():
    with SessionLocal.begin() as session:
        yield session
