"""LDAP/AD configuration and immutable directory identity."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("directory_id", sa.String(36), nullable=True))
    op.create_index("ix_users_directory_id", "users", ["directory_id"], unique=True)
    op.add_column("user_sessions", sa.Column("directory_revision", sa.Integer(), nullable=True))
    op.add_column("user_sessions", sa.Column("directory_checked_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "ldap_config",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("host", sa.String(253), nullable=False),
        sa.Column("security", sa.String(12), nullable=False),
        sa.Column("base_dn", sa.String(1024), nullable=False),
        sa.Column("bind_dn", sa.String(1024), nullable=False),
        sa.Column("bind_password_enc", sa.LargeBinary(), nullable=True),
        sa.Column("access_group_dn", sa.String(1024), nullable=False),
        sa.Column("ca_certificates_pem", sa.Text(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
    )
    op.execute(
        "INSERT INTO ldap_config (id,enabled,host,security,base_dn,bind_dn,access_group_dn,ca_certificates_pem,revision) VALUES (1,false,'','ldaps','','','','',1)"
    )


def downgrade():
    op.drop_table("ldap_config")
    op.drop_column("user_sessions", "directory_checked_at")
    op.drop_column("user_sessions", "directory_revision")
    op.drop_index("ix_users_directory_id", table_name="users")
    op.drop_column("users", "directory_id")
