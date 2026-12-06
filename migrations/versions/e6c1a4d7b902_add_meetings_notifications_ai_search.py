"""Add meetings, notifications and AI assistant persistence."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e6c1a4d7b902"
down_revision: Union[str, Sequence[str], None] = "d9e1a4b7c230"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("resource_type", sa.String(length=100), nullable=True),
        sa.Column("resource_id", sa.Integer(), nullable=True),
        sa.Column("is_read", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id", "organization_id"], ["users.id", "users.organization_id"], name="fk_notifications_user_organization"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notifications_recipient_created", "notifications", ["organization_id", "user_id", "created_at"])

    op.create_table(
        "meetings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("host_user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="scheduled", nullable=False),
        sa.Column("meeting_link", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["host_user_id", "organization_id"], ["users.id", "users.organization_id"], name="fk_meetings_host_organization"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("status IN ('scheduled','waiting','active','completed','cancelled')", name="ck_meetings_status"),
    )
    op.create_index("ix_meetings_organization_status", "meetings", ["organization_id", "status", "starts_at"])

    op.create_table(
        "meeting_participants",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("meeting_id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=20), server_default="participant", nullable=False),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("blocked_rejoin", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("left_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["meeting_id"], ["meetings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id", "organization_id"], ["users.id", "users.organization_id"], name="fk_meeting_participants_user_organization"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("role IN ('host','co_host','participant')", name="ck_meeting_participants_role"),
    )
    op.create_index("uq_meeting_participant", "meeting_participants", ["meeting_id", "user_id"], unique=True)

    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id", "organization_id"], ["users.id", "users.organization_id"], name="fk_ai_conversations_user_organization"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "ai_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["ai_conversations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("role IN ('user','assistant','system')", name="ck_ai_messages_role"),
    )
    op.create_table(
        "ai_knowledge_sources",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.execute(
        sa.text(
            """
            INSERT INTO permissions (name, description, is_active, created_at)
            SELECT seeded.name, seeded.description, TRUE, NOW()
            FROM (
                SELECT 'MEETING_CREATE' AS name, 'Create and schedule meetings' AS description
                UNION ALL SELECT 'MEETING_START', 'Start meetings'
                UNION ALL SELECT 'MEETING_END', 'End meetings'
                UNION ALL SELECT 'MEETING_REMOVE_PARTICIPANT', 'Remove meeting participants'
                UNION ALL SELECT 'NOTIFICATION_VIEW', 'View notifications'
                UNION ALL SELECT 'AI_ASSISTANT_USE', 'Use the NexaWork Assistant'
                UNION ALL SELECT 'AUDIT_LOG_VIEW', 'View audit logs'
            ) AS seeded
            WHERE NOT EXISTS (SELECT 1 FROM permissions WHERE permissions.name = seeded.name)
            """
        )
    )


def downgrade() -> None:
    op.drop_table("ai_knowledge_sources")
    op.drop_table("ai_messages")
    op.drop_table("ai_conversations")
    op.drop_index("uq_meeting_participant", table_name="meeting_participants")
    op.drop_table("meeting_participants")
    op.drop_index("ix_meetings_organization_status", table_name="meetings")
    op.drop_table("meetings")
    op.drop_index("ix_notifications_recipient_created", table_name="notifications")
    op.drop_table("notifications")
