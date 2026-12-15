"""Shared SQLAlchemy database configuration for SQLite and PostgreSQL."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from sqlalchemy import create_engine, MetaData, Table, Column, String, Integer, Text, ForeignKey, event, inspect, text

_default_db = Path(__file__).resolve().parents[1] / "sentinelx.db"
database_url = os.getenv("DATABASE_URL")
if not database_url:
    configured_path = Path(os.getenv("SENTINELX_DB", str(_default_db)))
    if configured_path.is_absolute():
        database_url = "sqlite:///" + configured_path.as_posix()
    else:
        database_url = "sqlite:///" + configured_path.as_posix()

connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=not database_url.startswith("sqlite"))
metadata = MetaData()

alerts = Table(
    "alerts", metadata,
    Column("id", String(64), primary_key=True),
    Column("created_at", String(64), nullable=False, index=True),
    Column("payload", Text, nullable=False),
)
users = Table(
    "users", metadata,
    Column("id", String(64), primary_key=True),
    Column("username", String(80), unique=True, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("role", String(20), nullable=False),
    Column("is_active", Integer, nullable=False, default=1),
    Column("created_at", String(64), nullable=False),
)
incidents = Table(
    "incidents", metadata,
    Column("id", String(64), primary_key=True),
    Column("title", String(160), nullable=False),
    Column("description", Text, nullable=False),
    Column("status", String(24), nullable=False),
    Column("severity", String(16), nullable=False),
    Column("assigned_to", String(64), ForeignKey("users.id")),
    Column("alert_ids", Text, nullable=False),
    Column("created_by", String(64), ForeignKey("users.id"), nullable=False),
    Column("created_at", String(64), nullable=False),
    Column("updated_at", String(64), nullable=False),
)
incident_notes = Table(
    "incident_notes", metadata,
    Column("id", String(64), primary_key=True),
    Column("incident_id", String(64), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(64), ForeignKey("users.id"), nullable=False),
    Column("note", Text, nullable=False),
    Column("created_at", String(64), nullable=False),
)
datasets = Table(
    "datasets", metadata,
    Column("id", String(64), primary_key=True),
    Column("filename", String(255), nullable=False),
    Column("rows_total", Integer, nullable=False),
    Column("rows_valid", Integer, nullable=False),
    Column("status", String(32), nullable=False),
    Column("label_counts", Text, nullable=False),
    Column("uploaded_by", String(64), ForeignKey("users.id"), nullable=False),
    Column("created_at", String(64), nullable=False),
    Column("stored_name", String(80)),
)
audit_logs = Table(
    "audit_logs", metadata,
    Column("id", String(64), primary_key=True),
    Column("user_id", String(64), ForeignKey("users.id")),
    Column("action", String(120), nullable=False),
    Column("resource_type", String(80), nullable=False),
    Column("resource_id", String(64)),
    Column("details", Text, nullable=False),
    Column("created_at", String(64), nullable=False),
)

if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

metadata.create_all(engine)

# Lightweight migration for SQLite files created by earlier SentinelX versions.
if "stored_name" not in {column["name"] for column in inspect(engine).get_columns("datasets")}:
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE datasets ADD COLUMN stored_name VARCHAR(80)"))
