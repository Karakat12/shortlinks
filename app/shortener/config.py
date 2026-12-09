"""Конфигурация тек орта айнымалыларынан және құпия файлдарынан оқылады."""
import os
from dataclasses import dataclass


def _read_secret(name: str, default: str = "") -> str:
    """Алдымен <NAME>_FILE (Docker/K8s secret файлы), содан кейін <NAME>."""
    path = os.getenv(f"{name}_FILE")
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    return os.getenv(name, default)


@dataclass(frozen=True)
class Settings:
    db_host: str = os.getenv("DB_HOST", "postgres")
    db_port: int = int(os.getenv("DB_PORT", "5432"))
    db_name: str = os.getenv("DB_NAME", "shortlinks")
    db_user: str = os.getenv("DB_USER", "shortlinks")
    db_password: str = _read_secret("DB_PASSWORD")
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    cache_ttl: int = int(os.getenv("CACHE_TTL_SECONDS", "300"))
    public_base_url: str = os.getenv("PUBLIC_BASE_URL", "http://localhost:8080")

    @property
    def dsn(self) -> str:
        return (f"host={self.db_host} port={self.db_port} dbname={self.db_name} "
                f"user={self.db_user} password={self.db_password} connect_timeout=3")
