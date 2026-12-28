import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "links",
        sa.Column("id", sa.String(48), primary_key=True),
        sa.Column("ciphertext", sa.LargeBinary, nullable=False),
        sa.Column("host", sa.String(253), nullable=False),
        sa.Column("scheme", sa.String(5), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("opens", sa.Integer, nullable=False),
    )
    op.create_index("ix_links_host", "links", ["host"])
    op.create_index("ix_links_expires_at", "links", ["expires_at"])
    op.create_table(
        "domain_rules",
        sa.Column("host", sa.String(253), primary_key=True),
        sa.Column("action", sa.String(5), nullable=False),
    )
    op.create_table(
        "audit",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("event", sa.String(32), nullable=False),
        sa.Column("subject", sa.String(253), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("audit")
    op.drop_table("domain_rules")
    op.drop_table("links")
