from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Application traffic should use Neon's pooled DATABASE_URL when deployed.
    # Alembic uses DATABASE_URL_UNPOOLED for session-safe schema migrations.
    DATABASE_URL: str = "postgresql+psycopg2://royalskye:changeme@localhost:5432/royalskye_pos"
    DATABASE_URL_UNPOOLED: str = ""
    JWT_SECRET: str = "please-change-this-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    CORS_ORIGINS: str = "http://localhost:5173"
    INITIAL_ADMIN_USERNAME: str = "admin"
    INITIAL_ADMIN_PASSWORD: str = ""
    INITIAL_ADMIN_FULL_NAME: str = "Royal Skye Administrator"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    class Config:
        env_file = ".env"


settings = Settings()
