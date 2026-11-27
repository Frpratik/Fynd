import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL", "sqlite+pysqlite:///./multi_tenant.db"
    )
    secret_key: str = os.getenv("SECRET_KEY", "")
    access_token_expire_minutes: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )
    upload_dir: Path = Path(os.getenv("UPLOAD_DIR", str(PROJECT_ROOT / "uploads")))


settings = Settings()
