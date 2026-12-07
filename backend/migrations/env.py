import os

from alembic import context
from dotenv import load_dotenv

from backend.db import Base, connect
from backend.settings import ROOT


load_dotenv(ROOT / ".env")
url = os.environ.get("MIGRATION_DATABASE_URL") or os.environ.get("DATABASE_URL")
if not url:
    raise RuntimeError("Set MIGRATION_DATABASE_URL or DATABASE_URL.")
engine = connect(url)
if context.is_offline_mode():
    context.configure(dialect_name=engine.dialect.name, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
