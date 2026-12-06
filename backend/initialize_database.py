"""Initialize a database outside the web request lifecycle.

Run once for a new database or as an explicit release step after reviewing
pending Alembic migrations. Never call this from FastAPI startup on Vercel.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config

from app import models  # noqa: F401 - register ORM metadata
from app.config import settings
from app.database import Base, engine
from bootstrap_production import main as bootstrap_data


def main() -> None:
    Base.metadata.create_all(bind=engine)

    backend_dir = Path(__file__).resolve().parent
    migration_config = Config(str(backend_dir / "alembic.ini"))
    migration_config.set_main_option(
        "script_location", str(backend_dir / "alembic")
    )
    migration_config.set_main_option(
        "sqlalchemy.url", settings.DATABASE_URL.replace("%", "%%")
    )
    command.upgrade(migration_config, "head")

    bootstrap_data()


if __name__ == "__main__":
    main()
