from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, ForeignKey, Integer, String, Text, create_engine, event
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def timestamp() -> int:
    return int(datetime.now(timezone.utc).timestamp())


def identifier() -> str:
    return str(uuid4())


def connect(url: str):
    if url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+psycopg://" + url.split("://", 1)[1]
    kwargs = {"pool_pre_ping": True, "hide_parameters": True}
    if url.startswith("sqlite:"):
        engine = create_engine(url, **kwargs)

        @event.listens_for(engine, "connect")
        def enforce_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys = ON")

        return engine
    return create_engine(url, pool_size=3, max_overflow=2, connect_args={"connect_timeout": 5}, **kwargs)


def insert_for(db, model):
    return (sqlite_insert if db.bind.dialect.name == "sqlite" else postgres_insert)(model)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identifier)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_salt: Mapped[str] = mapped_column(String(32))
    password_hash: Mapped[str] = mapped_column(String(64))
    display_name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[int] = mapped_column(Integer, default=timestamp)
    last_login_at: Mapped[int] = mapped_column(Integer, default=timestamp)
    disabled_at: Mapped[int | None] = mapped_column(Integer)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identifier)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[int] = mapped_column(Integer, default=timestamp)
    revoked_at: Mapped[int | None] = mapped_column(Integer)


class AuthRateBucket(Base):
    __tablename__ = "auth_rate_buckets"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    minute: Mapped[int] = mapped_column(Integer, index=True)
    count: Mapped[int]


class Profile(Base):
    __tablename__ = "profiles"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer)
    facts: Mapped[list] = mapped_column(JSON)
    updated_at: Mapped[int] = mapped_column(Integer, default=timestamp)


class Company(Base):
    __tablename__ = "companies"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identifier)
    source_url: Mapped[str] = mapped_column(String(500), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    website: Mapped[str | None] = mapped_column(String(500))
    location: Mapped[str] = mapped_column(String(200))
    country: Mapped[str] = mapped_column(String(2))
    active: Mapped[bool]
    source_status: Mapped[str] = mapped_column(String(70))
    founded_year: Mapped[int | None]
    accelerator_batch: Mapped[str | None] = mapped_column(String(30))
    sectors: Mapped[list] = mapped_column(JSON)
    retrieved_at: Mapped[str] = mapped_column(String(60))


class Founder(Base):
    __tablename__ = "founders"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identifier)
    source_key: Mapped[str] = mapped_column(String(500), unique=True)
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(200))
    active: Mapped[bool]
    profile_url: Mapped[str | None] = mapped_column(String(500))
    background: Mapped[str | None] = mapped_column(Text)
    retrieved_at: Mapped[str] = mapped_column(String(60))
    company: Mapped[Company] = relationship()


class ImportRun(Base):
    __tablename__ = "import_runs"
    snapshot_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    founder_count: Mapped[int]
    company_count: Mapped[int]
    imported_at: Mapped[int] = mapped_column(Integer, default=timestamp)


class FounderSource(Base):
    __tablename__ = "founder_sources"
    snapshot_hash: Mapped[str] = mapped_column(ForeignKey("import_runs.snapshot_hash"), primary_key=True)
    founder_id: Mapped[str] = mapped_column(ForeignKey("founders.id"), primary_key=True)
    record_id: Mapped[str] = mapped_column(String(100))
    source_url: Mapped[str] = mapped_column(String(500))
    discovery_url: Mapped[str | None] = mapped_column(String(500))
    retrieved_at: Mapped[str] = mapped_column(String(60))
    verification_status: Mapped[str] = mapped_column(String(100))
    raw_record: Mapped[dict] = mapped_column(JSON)


class Draft(Base):
    __tablename__ = "drafts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identifier)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[str] = mapped_column(ForeignKey("founders.id"))
    profile_revision: Mapped[int]
    evidence: Mapped[list] = mapped_column(JSON)
    generator: Mapped[str] = mapped_column(String(50))
    subject: Mapped[str] = mapped_column(String(170))
    body: Mapped[str] = mapped_column(Text)
    revision: Mapped[int]
    created_at: Mapped[int] = mapped_column(Integer, default=timestamp)
    updated_at: Mapped[int] = mapped_column(Integer, default=timestamp)
