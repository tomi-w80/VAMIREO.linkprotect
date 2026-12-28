"""Free roles, settings, mail queue, notifications, URL decisions, statistics and append-only audit."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)
REVIEWER = ["link.read", "link.inspect", "link.decide", "rule.read", "rule.write", "stats.read", "link.audit"]
WORK_EVENTS = (
    "'review_requested','released','link_inspected','link_approve','link_deny',"
    "'approve','deny','rule_allow','rule_deny','rule_remove'"
)


def upgrade():
    roles = op.create_table(
        "roles",
        sa.Column("id", sa.String(48), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("description", sa.String(300), nullable=False),
        sa.Column("area", sa.String(8), nullable=False),
        sa.Column("builtin", sa.Boolean(), nullable=False),
        sa.Column("permissions", sa.JSON(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
    )
    op.bulk_insert(
        roles,
        [
            {
                "id": "none",
                "name": "Keine Rechte",
                "description": "Ausgangszustand neuer Konten: eigene Anfragen, Info und Handbuch.",
                "area": "work",
                "builtin": True,
                "permissions": [],
                "revision": 1,
            },
            {
                "id": "sys_admin",
                "name": "Systemadministration",
                "description": "Alle Sys-Rechte, keine fachlichen Rechte. Nur für lokale Konten.",
                "area": "sys",
                "builtin": True,
                "permissions": [],
                "revision": 1,
            },
            {
                "id": "reviewer",
                "name": "Linkprüfung",
                "description": "Links prüfen, freigeben und sperren, Regeln pflegen, Statistik ansehen.",
                "area": "work",
                "builtin": True,
                "permissions": REVIEWER,
                "revision": 1,
            },
        ],
    )
    op.alter_column("users", "role", type_=sa.String(48), existing_type=sa.String(24), existing_nullable=False)
    # Unknown values fall back to an account without rights.
    op.execute("UPDATE users SET role = 'none' WHERE role NOT IN ('none', 'sys_admin', 'reviewer')")
    op.create_foreign_key("users_role_fkey", "users", "roles", ["role"], ["id"])
    op.create_index("ix_users_role", "users", ["role"])
    op.add_column("users", sa.Column("email", sa.String(254), nullable=False, server_default=""))
    op.add_column("users", sa.Column("avatar", sa.LargeBinary(), nullable=True))
    op.add_column("users", sa.Column("avatar_version", sa.String(16), nullable=True))
    op.add_column("users", sa.Column("mail_prefs", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column("users", sa.Column("last_login_at", TS, nullable=True))

    op.add_column("links", sa.Column("url_hash", sa.String(64), nullable=True))
    op.add_column("links", sa.Column("requested_at", TS, nullable=True))
    op.create_index("ix_links_url_hash", "links", ["url_hash"])

    op.add_column("domain_rules", sa.Column("note", sa.String(300), nullable=False, server_default=""))
    op.add_column("domain_rules", sa.Column("expires_at", TS, nullable=True))
    op.add_column("domain_rules", sa.Column("created_by", sa.String(48), nullable=True))
    op.add_column("domain_rules", sa.Column("created_at", TS, nullable=False, server_default=sa.func.now()))

    op.create_table(
        "url_decisions",
        sa.Column("url_hash", sa.String(64), primary_key=True),
        sa.Column("host", sa.String(253), nullable=False),
        sa.Column("action", sa.String(5), nullable=False),
        sa.Column("note", sa.String(300), nullable=False),
        sa.Column("expires_at", TS, nullable=True),
        sa.Column("decided_by", sa.String(48), nullable=True),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_index("ix_url_decisions_host", "url_decisions", ["host"])
    op.create_table(
        "daily_stats",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("metric", sa.String(24), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False),
    )
    op.create_table(
        "link_requests",
        sa.Column("link_id", sa.String(48), sa.ForeignKey("links.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("user_id", sa.String(48), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_index("ix_link_requests_user_id", "link_requests", ["user_id"])
    op.create_table(
        "settings",
        sa.Column("key", sa.String(48), primary_key=True),
        sa.Column("value", sa.JSON(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.String(48), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("text", sa.String(300), nullable=False),
        sa.Column("target", sa.String(200), nullable=False),
        sa.Column("created_at", TS, nullable=False),
        sa.Column("read_at", TS, nullable=True),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_table(
        "smtp_config",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("host", sa.String(253), nullable=False),
        sa.Column("port", sa.Integer(), nullable=False),
        sa.Column("security", sa.String(12), nullable=False),
        sa.Column("username", sa.String(254), nullable=False),
        sa.Column("password_enc", sa.LargeBinary(), nullable=True),
        sa.Column("from_address", sa.String(254), nullable=False),
        sa.Column("from_name", sa.String(120), nullable=False),
        sa.Column("reply_to", sa.String(254), nullable=False),
        sa.Column("ca_certificates_pem", sa.Text(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
    )
    op.create_table(
        "mail_templates",
        sa.Column("key", sa.String(32), primary_key=True),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("updated_at", TS, nullable=False),
    )
    op.create_table(
        "mail_messages",
        sa.Column("id", sa.String(48), primary_key=True),
        sa.Column("idempotency_key", sa.String(120), nullable=True, unique=True),
        sa.Column("template_key", sa.String(32), nullable=False),
        sa.Column("recipient", sa.String(254), nullable=False),
        sa.Column("user_id", sa.String(48), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("subject", sa.String(300), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("related_object", sa.String(64), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", TS, nullable=True),
        sa.Column("lease_until", TS, nullable=True),
        sa.Column("last_error", sa.String(300), nullable=False),
        sa.Column("message_id", sa.String(320), nullable=False),
        sa.Column("created_at", TS, nullable=False),
        sa.Column("sent_at", TS, nullable=True),
    )
    op.create_index("ix_mail_messages_status", "mail_messages", ["status"])
    op.create_index("ix_mail_messages_created_at", "mail_messages", ["created_at"])

    op.add_column("audit", sa.Column("area", sa.String(8), nullable=False, server_default="sys"))
    op.add_column("audit", sa.Column("details", sa.JSON(), nullable=True))
    op.execute(f"UPDATE audit SET area = 'work' WHERE event IN ({WORK_EVENTS})")  # noqa: S608 - constants
    op.create_index("ix_audit_created_at", "audit", ["created_at"])
    # Append-only from here on; only the retention job sets the transaction-local flag.
    op.execute("""
CREATE OR REPLACE FUNCTION audit_append_only() RETURNS trigger AS $fn$
BEGIN
  IF TG_OP = 'DELETE' AND current_setting('linkprotect.audit_retention', true) = 'on' THEN
    RETURN OLD;
  END IF;
  RAISE EXCEPTION 'audit is append-only';
END;
$fn$ LANGUAGE plpgsql
""")
    op.execute(
        "CREATE TRIGGER audit_no_change BEFORE UPDATE OR DELETE ON audit"
        " FOR EACH ROW EXECUTE FUNCTION audit_append_only()"
    )
    op.execute(
        "CREATE TRIGGER audit_no_truncate BEFORE TRUNCATE ON audit"
        " FOR EACH STATEMENT EXECUTE FUNCTION audit_append_only()"
    )


def downgrade():
    op.execute("DROP TRIGGER audit_no_truncate ON audit")
    op.execute("DROP TRIGGER audit_no_change ON audit")
    op.execute("DROP FUNCTION audit_append_only()")
    op.drop_index("ix_audit_created_at", "audit")
    op.drop_column("audit", "details")
    op.drop_column("audit", "area")
    for table in (
        "mail_messages",
        "mail_templates",
        "smtp_config",
        "notifications",
        "settings",
        "link_requests",
        "daily_stats",
        "url_decisions",
    ):
        op.drop_table(table)
    for column in ("created_at", "created_by", "expires_at", "note"):
        op.drop_column("domain_rules", column)
    op.drop_index("ix_links_url_hash", "links")
    op.drop_column("links", "requested_at")
    op.drop_column("links", "url_hash")
    for column in ("last_login_at", "mail_prefs", "avatar_version", "avatar", "email"):
        op.drop_column("users", column)
    op.drop_index("ix_users_role", "users")
    op.drop_constraint("users_role_fkey", "users", type_="foreignkey")
    # Free roles do not exist in 0.2.0; those accounts lose their rights instead of gaining any.
    op.execute("UPDATE users SET role = 'none' WHERE role NOT IN ('none', 'sys_admin', 'reviewer')")
    op.alter_column("users", "role", type_=sa.String(24), existing_type=sa.String(48), existing_nullable=False)
    op.drop_table("roles")
