"""Initial schema

Revision ID: 001
Revises:
Create Date: 2025-01-01 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("username", sa.String(100), unique=True, nullable=False),
        sa.Column("full_name", sa.String(255), nullable=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("role", sa.String(50), nullable=False, server_default="data_scientist"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("is_verified", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("avatar_url", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_username", "users", ["username"])

    # Projects
    op.create_table(
        "projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="created"),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("pipeline_config", postgresql.JSONB, nullable=True),
        sa.Column("problem_type", sa.String(100), nullable=True),
        sa.Column("target_column", sa.String(255), nullable=True),
        sa.Column("tags", postgresql.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_projects_owner_id", "projects", ["owner_id"])

    # Datasets
    op.create_table(
        "datasets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("file_path", sa.Text, nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger, nullable=True),
        sa.Column("file_format", sa.String(50), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="uploaded"),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("num_rows", sa.Integer, nullable=True),
        sa.Column("num_columns", sa.Integer, nullable=True),
        sa.Column("column_types", postgresql.JSONB, nullable=True),
        sa.Column("missing_stats", postgresql.JSONB, nullable=True),
        sa.Column("profile_summary", postgresql.JSONB, nullable=True),
        sa.Column("eda_charts", postgresql.JSONB, nullable=True),
        sa.Column("cleaning_log", postgresql.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_datasets_project_id", "datasets", ["project_id"])

    # ML Models
    op.create_table(
        "ml_models",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("experiment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("algorithm", sa.String(100), nullable=False),
        sa.Column("framework", sa.String(100), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="training"),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("hyperparameters", postgresql.JSONB, nullable=True),
        sa.Column("best_hyperparameters", postgresql.JSONB, nullable=True),
        sa.Column("train_metrics", postgresql.JSONB, nullable=True),
        sa.Column("val_metrics", postgresql.JSONB, nullable=True),
        sa.Column("test_metrics", postgresql.JSONB, nullable=True),
        sa.Column("cv_scores", postgresql.JSONB, nullable=True),
        sa.Column("model_path", sa.Text, nullable=True),
        sa.Column("feature_importance", postgresql.JSONB, nullable=True),
        sa.Column("shap_values_path", sa.Text, nullable=True),
        sa.Column("training_time_seconds", sa.Float, nullable=True),
        sa.Column("optuna_study_name", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Experiments
    op.create_table(
        "experiments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("status", sa.String(100), nullable=False, server_default="pending"),
        sa.Column("problem_type", sa.String(100), nullable=True),
        sa.Column("target_column", sa.String(255), nullable=True),
        sa.Column("config", postgresql.JSONB, nullable=True),
        sa.Column("agent_logs", postgresql.JSONB, nullable=True),
        sa.Column("pipeline_state", postgresql.JSONB, nullable=True),
        sa.Column("best_model_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ml_models.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_experiments_project_id", "experiments", ["project_id"])

    # Add FK from ml_models to experiments
    op.create_foreign_key("fk_ml_models_experiment", "ml_models", "experiments", ["experiment_id"], ["id"])

    # Reports
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("experiment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiments.id"), nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("format", sa.String(50), nullable=False, server_default="html"),
        sa.Column("file_path", sa.Text, nullable=True),
        sa.Column("content", sa.Text, nullable=True),
        sa.Column("sections", postgresql.JSONB, nullable=True),
        sa.Column("generated_by", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Chat sessions
    op.create_table(
        "chat_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Chat messages
    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id"), nullable=False),
        sa.Column("role", sa.String(50), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("context_used", postgresql.JSONB, nullable=True),
        sa.Column("token_count", sa.Integer, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chat_messages_session_id", "chat_messages", ["session_id"])


def downgrade() -> None:
    op.drop_table("chat_messages")
    op.drop_table("chat_sessions")
    op.drop_table("reports")
    op.drop_table("experiments")
    op.drop_table("ml_models")
    op.drop_table("datasets")
    op.drop_table("projects")
    op.drop_table("users")
