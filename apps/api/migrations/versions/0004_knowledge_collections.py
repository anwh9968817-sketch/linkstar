"""Local knowledge drafts and immutable department-scoped publications."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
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
        "knowledge_collections",
        *common(),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("draft_text", sa.String(), nullable=False),
        sa.Column("source_refs", postgresql.JSONB(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("current_publication_id", sa.Uuid()),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "knowledge_publications",
        *common(),
        sa.Column(
            "collection_id",
            sa.Uuid(),
            sa.ForeignKey("knowledge_collections.id"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("text", sa.String(), nullable=False),
        sa.Column("source_refs", postgresql.JSONB(), nullable=False),
        sa.Column("departments", postgresql.JSONB(), nullable=False),
        sa.Column("published_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.UniqueConstraint("collection_id", "version"),
    )
    op.create_foreign_key(
        "fk_collection_current_publication",
        "knowledge_collections",
        "knowledge_publications",
        ["current_publication_id"],
        ["id"],
    )
    for table in ("knowledge_collections", "knowledge_publications"):
        op.create_index(f"ix_{table}_org_id", table, ["org_id"])
    op.create_table(
        "knowledge_summary_jobs",
        *common(),
        sa.Column(
            "collection_id",
            sa.Uuid(),
            sa.ForeignKey("knowledge_collections.id"),
            nullable=False,
        ),
        sa.Column("requested_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("input_revision", sa.Integer(), nullable=False),
        sa.Column("input_text", sa.String(), nullable=False),
        sa.Column("input_title", sa.String(), nullable=False),
        sa.Column("provider_info", postgresql.JSONB(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("lease_token", sa.String()),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("error_code", sa.String()),
        sa.Column("usage", postgresql.JSONB(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_index(
        "ix_knowledge_summary_jobs_org_id", "knowledge_summary_jobs", ["org_id"]
    )
    op.create_index(
        "ix_knowledge_summary_jobs_state", "knowledge_summary_jobs", ["state"]
    )


def downgrade():
    op.drop_table("knowledge_summary_jobs")
    op.drop_constraint(
        "fk_collection_current_publication", "knowledge_collections", type_="foreignkey"
    )
    op.drop_table("knowledge_publications")
    op.drop_table("knowledge_collections")
