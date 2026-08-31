import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    redis_url: str
    storage_dir: Path


def get_settings() -> Settings:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        database_url = (
            f"postgresql+asyncpg://{os.getenv('POSTGRES_USER', 'postgres')}:"
            f"{os.getenv('POSTGRES_PASSWORD', 'postgres')}"
            f"@{os.getenv('POSTGRES_HOST', 'localhost')}:{os.getenv('PGPORT', '5432')}"
            f"/{os.getenv('POSTGRES_DB', 'files')}"
        )

    return Settings(
        database_url=database_url,
        redis_url=os.getenv("REDIS_URL", "redis://backend-redis:6379/0"),
        storage_dir=Path(
            os.getenv(
                "STORAGE_DIR",
                Path(__file__).resolve().parent.parent / "storage" / "files",
            )
        ),
    )


settings = get_settings()
