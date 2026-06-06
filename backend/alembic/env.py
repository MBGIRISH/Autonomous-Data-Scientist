"""Alembic migration environment — supports both sync (offline) and async (online) modes."""

import os
import sys
from logging.config import fileConfig
from pathlib import Path

# Make sure app package is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alembic import context
from sqlalchemy import create_engine, pool

# Trigger model registration so metadata picks up all tables
from app.db.base import Base  # noqa: F401
import app.models.user  # noqa: F401
import app.models.project  # noqa: F401
import app.models.dataset  # noqa: F401
import app.models.experiment  # noqa: F401
import app.models.ml_model  # noqa: F401
import app.models.report  # noqa: F401
import app.models.chat  # noqa: F401

config = context.config

# Build sync URL from environment variables (avoids importing settings which needs .env)
def _build_sync_url() -> str:
    user = os.environ.get("POSTGRES_USER", "postgres")
    password = os.environ.get("POSTGRES_PASSWORD", "postgres123")
    host = os.environ.get("POSTGRES_SERVER", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5432")
    db = os.environ.get("POSTGRES_DB", "autonomous_ds")
    return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}"


if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = _build_sync_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    url = _build_sync_url()
    connectable = create_engine(url, poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
