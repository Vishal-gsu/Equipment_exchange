"""Apply database migrations. Run from the backend directory."""

from app.db import alembic_config


def main() -> None:
    from alembic import command

    from app.config import get_settings
    from app.db import engine, ensure_schema

    ensure_schema(engine)
    if get_settings().database_url.startswith("sqlite"):
        return
    engine.dispose()
    command.upgrade(alembic_config(), "head")


if __name__ == "__main__":
    main()
