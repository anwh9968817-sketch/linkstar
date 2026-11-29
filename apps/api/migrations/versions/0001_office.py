"""M0/M1 foundation: sessions, organization, durable tasks and artifacts.

Revision ID: 0001
"""

from alembic import op
from sqlalchemy import text

revision = "0001"
down_revision = None


def upgrade():
    # Freeze table definitions in this revision: future model changes need a new migration.
    from app.migration_schema_v1 import metadata

    metadata.create_all(op.get_bind())
    op.execute(
        text("""
      CREATE FUNCTION reject_config_update() RETURNS trigger LANGUAGE plpgsql AS $$
      BEGIN RAISE EXCEPTION 'Agent configuration versions are immutable'; END $$;
      CREATE TRIGGER immutable_agent_config BEFORE UPDATE ON agent_config_versions
      FOR EACH ROW EXECUTE FUNCTION reject_config_update();
    """)
    )


def downgrade():
    op.execute("DROP FUNCTION reject_config_update() CASCADE")
    from app.migration_schema_v1 import metadata

    metadata.drop_all(op.get_bind())
