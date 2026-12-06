from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

# A small per-instance pool is safer for horizontally scaled serverless functions.
# Keep schema changes out of application startup; run reviewed Alembic migrations
# once per release before promoting the deployment.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=1,
    max_overflow=0,
    pool_timeout=10,
    pool_recycle=300,
)


@event.listens_for(engine, "connect")
def set_postgres_session_timezone(dbapi_connection, connection_record):
    """Keep PostgreSQL NOW() and naive TIMESTAMP values on a UTC convention."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("SET TIME ZONE 'UTC'")
    finally:
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
