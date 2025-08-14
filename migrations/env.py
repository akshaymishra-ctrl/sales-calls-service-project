from __future__ import annotations
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
import asyncio
from sqlalchemy.ext.asyncio import AsyncEngine

# Interpret the config file for Python logging.
config = context.config
fileConfig(config.config_file_name)

target_metadata = None

def get_url():
    return os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./dev.db")

def run_migrations_offline():
    context.configure(url=get_url(), literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()

async def run_migrations_online():
    connectable = AsyncEngine(
        engine_from_config(
            {"sqlalchemy.url": get_url()},
            prefix="sqlalchemy.",
            poolclass=pool.NullPool,
            future=True,
        )
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

async def do_run_migrations(connection):
    from app.models import Base  # import models to get metadata
    global target_metadata
    target_metadata = Base.metadata
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
