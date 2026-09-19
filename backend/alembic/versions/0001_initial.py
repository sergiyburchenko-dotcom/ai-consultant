"""Initial migration: create all tables

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-01

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Create ENUM types
    user_role_enum = postgresql.ENUM(
        "student",
        "parent",
        "admin",
        "guest",
        name="user_role",
        create_type=False,
    )
    user_role_enum.create(op.get_bind(), checkfirst=True)

    session_status_enum = postgresql.ENUM(
        "active",
        "paused",
        "completed",
        "abandoned",
        name="session_status",
        create_type=False,
    )
    session_status_enum.create(op.get_bind(), checkfirst=True)

    message_role_enum = postgresql.ENUM(
        "user",
        "assistant",
        "system",
        "agent",
        name="message_role",
        create_type=False,
    )
    message_role_enum.create(op.get_bind(), checkfirst=True)

    agent_type_enum = postgresql.ENUM(
        "orchestrator",
        "faq",
        "admission",
        "faculty",
        "career",
        "documents",
        "general",
        name="agent_type",
        create_type=False,
    )
    agent_type_enum.create(op.get_bind(), checkfirst=True)

    ticket_status_enum = postgresql.ENUM(
        "open",
        "in_progress",
        "resolved",
        "closed",
        name="ticket_status",
        create_type=False,
    )
    ticket_status_enum.create(op.get_bind(), checkfirst=True)

    ticket_priority_enum = postgresql.ENUM(
        "low",
        "medium",
        "high",
        "urgent",
        name="ticket_priority",
        create_type=False,
    )
    ticket_priority_enum.create(op.get_bind(), checkfirst=True)

    # Universities
    op.create_table(
        "universities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, index=True),
        sa.Column("short_name", sa.String(50)),
        sa.Column("description", sa.Text),
        sa.Column("address", sa.Text),
        sa.Column("website", sa.String(255)),
        sa.Column("email", sa.String(255)),
        sa.Column("phone", sa.String(50)),
        sa.Column("logo_url", sa.Text),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("is_active", sa.Boolean, server_default="true", index=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    # Faculties
    op.create_table(
        "faculties",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "university_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("universities.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("short_name", sa.String(50)),
        sa.Column("description", sa.Text),
        sa.Column("dean_name", sa.String(255)),
        sa.Column("dean_email", sa.String(255)),
        sa.Column("dean_phone", sa.String(50)),
        sa.Column("website", sa.String(255)),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("is_active", sa.Boolean, server_default="true", index=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    # Specialties
    op.create_table(
        "specialties",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "faculty_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("faculties.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("code", sa.String(20), nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("degree_level", sa.String(50)),
        sa.Column("duration_years", sa.Integer),
        sa.Column("description", sa.Text),
        sa.Column("career_prospects", sa.Text),
        sa.Column("subjects", postgresql.JSONB, server_default="[]"),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("is_active", sa.Boolean, server_default="true", index=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    # Admission rules
    op.create_table(
        "admission_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "university_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("universities.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "specialty_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("specialties.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("academic_year", sa.String(9), nullable=False, index=True),
        sa.Column("application_start_date", sa.Date),
        sa.Column("application_end_date", sa.Date),
        sa.Column("contract_payment_deadline", sa.Date),
        sa.Column("min_score", sa.Integer),
        sa.Column("budget_places", sa.Integer, server_default="0"),
        sa.Column("contract_places", sa.Integer, server_default="0"),
        sa.Column("tuition_fee_uah", sa.Numeric(10, 2)),
        sa.Column("documents_required", postgresql.JSONB, server_default="[]"),
        sa.Column("submission_channels", postgresql.JSONB, server_default="[]"),
        sa.Column("notes", sa.Text),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("specialty_id", "academic_year", name="uq_specialty_year"),
    )

    # Users
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, index=True),
        sa.Column("full_name", sa.String(255)),
        sa.Column("phone", sa.String(50)),
        sa.Column(
            "role",
            postgresql.ENUM(
                "student", "parent", "admin", "guest", name="user_role", create_type=False
            ),
            server_default="guest",
            nullable=False,
            index=True,
        ),
        sa.Column("language", sa.String(10), server_default="uk"),
        sa.Column("avatar_url", sa.String(512)),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("last_seen_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    # Sessions
    op.create_table(
        "sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            index=True,
        ),
        sa.Column("session_token", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column(
            "status",
            postgresql.ENUM(
                "active",
                "paused",
                "completed",
                "abandoned",
                name="session_status",
                create_type=False,
            ),
            server_default="active",
            nullable=False,
            index=True,
        ),
        sa.Column("user_agent", sa.String(512)),
        sa.Column("ip_address", postgresql.INET),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("total_messages", sa.Integer, server_default="0"),
        sa.Column("total_duration_seconds", sa.Integer, server_default="0"),
        sa.Column("satisfaction_score", sa.Integer),
    )

    # Conversations
    op.create_table(
        "conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("sessions.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            index=True,
        ),
        sa.Column("title", sa.String(255)),
        sa.Column(
            "primary_agent",
            postgresql.ENUM(
                "orchestrator",
                "faq",
                "admission",
                "faculty",
                "career",
                "documents",
                "general",
                name="agent_type",
                create_type=False,
            ),
            nullable=False,
            index=True,
        ),
        sa.Column("agents_involved", postgresql.ARRAY(sa.String), server_default="{}"),
        sa.Column("is_active", sa.Boolean, server_default="true", index=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("message_count", sa.Integer, server_default="0"),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
    )

    # Messages
    op.create_table(
        "messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "conversation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("conversations.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("sessions.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "role",
            postgresql.ENUM(
                "user", "assistant", "system", "agent", name="message_role", create_type=False
            ),
            nullable=False,
            index=True,
        ),
        sa.Column("agent_type", sa.String(50), index=True),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("content_type", sa.String(50), server_default="text"),
        sa.Column("audio_url", sa.String(512)),
        sa.Column("video_url", sa.String(512)),
        sa.Column("attachments", postgresql.JSONB, server_default="[]"),
        sa.Column("sources", postgresql.JSONB, server_default="[]"),
        sa.Column("tool_calls", postgresql.JSONB, server_default="[]"),
        sa.Column("tokens_used", sa.Integer),
        sa.Column("latency_ms", sa.Integer),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
            index=True,
        ),
    )

    # Agent tasks
    op.create_table(
        "agent_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("a2a_task_id", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column(
            "conversation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("conversations.id", ondelete="CASCADE"),
            index=True,
        ),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("sessions.id", ondelete="CASCADE"),
            index=True,
        ),
        sa.Column("from_agent", sa.String(50), nullable=False, index=True),
        sa.Column("to_agent", sa.String(50), nullable=False, index=True),
        sa.Column("status", sa.String(50), server_default="submitted", index=True),
        sa.Column("input_data", postgresql.JSONB, server_default="{}"),
        sa.Column("output_data", postgresql.JSONB, server_default="{}"),
        sa.Column("artifacts", postgresql.JSONB, server_default="[]"),
        sa.Column("error_message", sa.Text),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("duration_ms", sa.Integer),
    )

    # Tickets
    op.create_table(
        "tickets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("sessions.id", ondelete="SET NULL"),
            index=True,
        ),
        sa.Column(
            "conversation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("conversations.id", ondelete="SET NULL"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            index=True,
        ),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column(
            "status",
            postgresql.ENUM(
                "open", "in_progress", "resolved", "closed", name="ticket_status", create_type=False
            ),
            server_default="open",
            nullable=False,
            index=True,
        ),
        sa.Column(
            "priority",
            postgresql.ENUM(
                "low", "medium", "high", "urgent", name="ticket_priority", create_type=False
            ),
            server_default="medium",
            nullable=False,
            index=True,
        ),
        sa.Column("assigned_to", postgresql.UUID(as_uuid=True)),
        sa.Column("agent_type", sa.String(50)),
        sa.Column("category", sa.String(100)),
        sa.Column("tags", postgresql.JSONB, server_default="[]"),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
    )

    # KB documents
    op.create_table(
        "kb_documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("file_path", sa.String(1024), unique=True, nullable=False, index=True),
        sa.Column("title", sa.String(500)),
        sa.Column("category", sa.String(100), index=True),
        sa.Column("subcategory", sa.String(100)),
        sa.Column("language", sa.String(10), server_default="uk"),
        sa.Column("version", sa.String(20), server_default="1.0"),
        sa.Column("file_size_bytes", sa.BigInteger),
        sa.Column("checksum", sa.String(64)),
        sa.Column("chunk_count", sa.Integer, server_default="0"),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("is_active", sa.Boolean, server_default="true", index=True),
        sa.Column("indexed_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    # Analytics events
    op.create_table(
        "analytics_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("event_type", sa.String(100), nullable=False, index=True),
        sa.Column("event_data", postgresql.JSONB, server_default="{}"),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            index=True,
        ),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("sessions.id", ondelete="SET NULL"),
            index=True,
        ),
        sa.Column("agent_type", sa.String(50)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
            index=True,
        ),
    )


def downgrade() -> None:
    op.drop_table("analytics_events")
    op.drop_table("kb_documents")
    op.drop_table("tickets")
    op.drop_table("agent_tasks")
    op.drop_table("messages")
    op.drop_table("conversations")
    op.drop_table("sessions")
    op.drop_table("users")
    op.drop_table("admission_rules")
    op.drop_table("specialties")
    op.drop_table("faculties")
    op.drop_table("universities")
