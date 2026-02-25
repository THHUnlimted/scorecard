"""Alembic environment configuration.

Imports all ORM models so autogenerate can detect schema changes.
Uses DATABASE_URL from .env when available.
"""

import os
from logging.config import fileConfig

import sqlalchemy_continuum
from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

# Initialize continuum before model import
sqlalchemy_continuum.make_versioned(user_cls=None)

# Import Base and all models so Alembic sees them
from app.models import Base  # noqa: E402
from sqlalchemy.orm import configure_mappers  # noqa: E402

configure_mappers()

load_dotenv()

config = context.config

# Override sqlalchemy.url from env var if set
db_url = os.getenv("DATABASE_URL")
if db_url:
    config.set_main_option("sqlalchemy.url", db_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode — generates SQL without a live DB."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live database."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
