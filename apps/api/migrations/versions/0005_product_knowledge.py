"""Structured product standards and scoped read-only API credentials."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("knowledge_collections", "knowledge_publications"):
        op.add_column(
            table,
            sa.Column("product_key", sa.String(), nullable=False, server_default=""),
        )
        op.create_index(f"ix_{table}_product_key", table, ["product_key"])
    op.add_column(
        "knowledge_collections",
        sa.Column("draft_content", postgresql.JSONB(), nullable=True),
    )
    op.add_column(
        "knowledge_publications",
        sa.Column("content", postgresql.JSONB(), nullable=True),
    )
    op.add_column(
        "knowledge_summary_jobs",
        sa.Column("output_format", sa.String(), nullable=False, server_default="text"),
    )
    op.create_table(
        "knowledge_api_keys",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "org_id", sa.Uuid(), sa.ForeignKey("organizations.id"), nullable=False
        ),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("token_hash", sa.String(), nullable=False, unique=True),
        sa.Column("prefix", sa.String(), nullable=False),
        sa.Column("department_scopes", postgresql.JSONB(), nullable=False),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_knowledge_api_keys_org_id", "knowledge_api_keys", ["org_id"])


def downgrade():
    op.drop_table("knowledge_api_keys")
    op.drop_column("knowledge_summary_jobs", "output_format")
    op.drop_column("knowledge_publications", "content")
    op.drop_column("knowledge_collections", "draft_content")
    for table in ("knowledge_collections", "knowledge_publications"):
        op.drop_index(f"ix_{table}_product_key", table_name=table)
        op.drop_column(table, "product_key")
