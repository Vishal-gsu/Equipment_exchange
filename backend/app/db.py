from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import BACKEND_ROOT, get_settings


class Base(DeclarativeBase):
    pass


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    if url.startswith("sqlite:///") and ":memory:" not in url:
        raw = url[len("sqlite:///") :]
        path = Path(raw)
        if not path.is_absolute():
            path = (BACKEND_ROOT / path).resolve()
        return "sqlite:///" + path.as_posix()
    return url


def make_engine(url: str) -> Engine:
    url = normalize_database_url(url)
    if url.startswith("sqlite"):
        kwargs: dict = {"connect_args": {"check_same_thread": False, "timeout": 30}}
        if url in {"sqlite://", "sqlite:///:memory:"}:
            kwargs["poolclass"] = StaticPool
            url = "sqlite://"
        engine = create_engine(url, **kwargs)

        @event.listens_for(engine, "connect")
        def _foreign_keys(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
    )


def _memory(url: str) -> bool:
    return url in {"sqlite://", "sqlite:///:memory:"}


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _column_names(bind: Engine | Connection, table: str) -> set[str]:
    inspector = inspect(bind)
    if table not in inspector.get_table_names():
        return set()
    return {column["name"] for column in inspector.get_columns(table)}


def _run(bind: Engine | Connection, statements: list[str]) -> None:
    if isinstance(bind, Connection):
        for statement in statements:
            bind.execute(text(statement))
        return
    with bind.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def ensure_schema(bind: Engine | Connection | None = None) -> None:
    """Create missing tables and add columns introduced after the first SQLite file."""
    from app import models  # noqa: F401

    target = engine if bind is None else bind
    Base.metadata.create_all(bind=target)
    statements: list[str] = []
    users = _column_names(target, "users")
    if users:
        if "password_hash" not in users:
            statements.append("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255)")
        if "is_active" not in users:
            statements.append("ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE")
        if "created_at" not in users:
            statements.append("ALTER TABLE users ADD COLUMN created_at DATETIME")
    institutes = _column_names(target, "institutes")
    if institutes and "created_at" not in institutes:
        statements.append("ALTER TABLE institutes ADD COLUMN created_at DATETIME")
    equipment_columns = _column_names(target, "equipment")
    if equipment_columns and "offered" not in equipment_columns:
        statements.append(f"ALTER TABLE equipment ADD COLUMN offered BOOLEAN NOT NULL DEFAULT {_sql_bool(target, True)}")
    part_columns = _column_names(target, "equipment_parts")
    if part_columns and "offered" not in part_columns:
        statements.append(
            f"ALTER TABLE equipment_parts ADD COLUMN offered BOOLEAN NOT NULL DEFAULT {_sql_bool(target, True)}"
        )
    if equipment_columns and "catalog_model_id" not in equipment_columns:
        statements.append("ALTER TABLE equipment ADD COLUMN catalog_model_id INTEGER")
    if equipment_columns and "record_kind" not in equipment_columns:
        statements.append("ALTER TABLE equipment ADD COLUMN record_kind VARCHAR(16) NOT NULL DEFAULT 'offer'")
    if part_columns and "catalog_part_id" not in part_columns:
        statements.append("ALTER TABLE equipment_parts ADD COLUMN catalog_part_id INTEGER")
    if part_columns and "price_inr" not in part_columns:
        statements.append("ALTER TABLE equipment_parts ADD COLUMN price_inr NUMERIC(12, 2)")
    need_columns = _column_names(target, "part_needs")
    if need_columns and "catalog_part_id" not in need_columns:
        statements.append("ALTER TABLE part_needs ADD COLUMN catalog_part_id INTEGER")
    inquiry_columns = _column_names(target, "inquiries")
    if inquiry_columns and "removed_at" not in inquiry_columns:
        statements.append("ALTER TABLE inquiries ADD COLUMN removed_at DATETIME")
    file_columns = _column_names(target, "equipment_files")
    if file_columns and "extracted_text" not in file_columns:
        statements.append("ALTER TABLE equipment_files ADD COLUMN extracted_text TEXT NOT NULL DEFAULT ''")
    if statements:
        _run(target, statements)
    if "record_kind" in _column_names(target, "equipment"):
        offered = "FALSE" if target.dialect.name == "postgresql" else "0"
        _run(
            target,
            [
                "UPDATE equipment SET record_kind = 'need' "
                f"WHERE record_kind = 'offer' AND offered = {offered} "
                "AND id IN (SELECT equipment_id FROM part_needs)"
            ],
        )
    _ensure_indexes(target)


def _sql_bool(bind: Engine | Connection, value: bool) -> str:
    if bind.dialect.name == "postgresql":
        return "TRUE" if value else "FALSE"
    return "1" if value else "0"


def _existing_index_names(bind: Engine | Connection, table_name: str) -> set[str]:
    dialect = bind.dialect.name
    if dialect == "sqlite":
        statement = text("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = :table")
    elif dialect == "postgresql":
        statement = text("SELECT indexname FROM pg_indexes WHERE tablename = :table")
    else:
        return {item["name"] for item in inspect(bind).get_indexes(table_name) if item.get("name")}
    if isinstance(bind, Connection):
        rows = bind.execute(statement, {"table": table_name})
        return {row[0] for row in rows if row[0]}
    with bind.connect() as connection:
        rows = connection.execute(statement, {"table": table_name})
        return {row[0] for row in rows if row[0]}


def _ensure_indexes(bind: Engine | Connection) -> None:
    """create_all does not add indexes to a table that already exists.

    SQLite's inspector skips expression indexes, so names are read from the catalog.
    """
    present_tables = set(inspect(bind).get_table_names())
    for table in Base.metadata.sorted_tables:
        if table.name not in present_tables:
            continue
        present = _existing_index_names(bind, table.name)
        for index in table.indexes:
            if index.name and index.name not in present:
                index.create(bind=bind)


def alembic_config():
    from alembic.config import Config

    path = BACKEND_ROOT / "alembic.ini"
    config = Config(str(path))
    url = normalize_database_url(get_settings().database_url).replace("%", "%%")
    config.set_main_option("sqlalchemy.url", url)
    return config


def init_db() -> None:
    from app.config import validate_production

    settings = get_settings()
    validate_production(settings)
    # Apply the model on our own connection. Doing that inside Alembic's
    # transaction deadlocks SQLite, which allows one writer at a time.
    ensure_schema(engine)
    if _memory(settings.database_url) or settings.database_url.startswith("sqlite") or not settings.auto_migrate:
        return
    engine.dispose()
    from alembic import command

    command.upgrade(alembic_config(), "head")
