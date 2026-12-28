"""Optional Windows sign-in, session revision and ticket replay protection."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("user_sessions", sa.Column("kerberos_revision", sa.Integer(), nullable=True))
    op.create_table(
        "kerberos_config",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("realm", sa.String(253), nullable=False),
        sa.Column("auto_login", sa.Boolean(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
    )
    op.execute("INSERT INTO kerberos_config (id,enabled,realm,auto_login,revision) VALUES (1,false,'',false,1)")
    op.create_table(
        "kerberos_replay",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_kerberos_replay_seen_at", "kerberos_replay", ["seen_at"])


def downgrade():
    op.drop_table("kerberos_replay")
    op.drop_table("kerberos_config")
    op.drop_column("user_sessions", "kerberos_revision")
