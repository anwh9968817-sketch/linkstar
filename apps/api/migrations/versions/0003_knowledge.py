"""Read-only document registry, immutable snapshots and durable sync jobs."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def common():
    return [
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "org_id", sa.Uuid(), sa.ForeignKey("organizations.id"), nullable=False
        ),
    ]


def upgrade():
    op.create_table(
        "knowledge_documents",
        *common(),
        sa.Column("source_url", sa.String(), nullable=False),
        sa.Column("product_key", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.String()),
        sa.Column("current_sha256", sa.String()),
        sa.UniqueConstraint("org_id", "source_url"),
    )
    op.create_table(
        "knowledge_versions",
        *common(),
        sa.Column(
            "document_id",
            sa.Uuid(),
            sa.ForeignKey("knowledge_documents.id"),
            nullable=False,
        ),
        sa.Column("source_revision", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("content", postgresql.JSONB(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("reviewed_by", sa.Uuid(), sa.ForeignKey("users.id")),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("document_id", "sha256"),
    )
    op.create_table(
        "knowledge_sync_jobs",
        *common(),
        sa.Column(
            "document_id",
            sa.Uuid(),
            sa.ForeignKey("knowledge_documents.id"),
            nullable=False,
        ),
        sa.Column("requested_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("lease_token", sa.String()),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("error_code", sa.String()),
        sa.Column("version_id", sa.Uuid(), sa.ForeignKey("knowledge_versions.id")),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    for name in ("knowledge_documents", "knowledge_versions", "knowledge_sync_jobs"):
        op.create_index(f"ix_{name}_org_id", name, ["org_id"])
    op.create_index("ix_knowledge_sync_jobs_state", "knowledge_sync_jobs", ["state"])


def downgrade():
    for name in ("knowledge_sync_jobs", "knowledge_versions", "knowledge_documents"):
        op.drop_table(name)
