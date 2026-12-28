"""Settings from VDB_* environment variables (values come from the customer portal)."""

from __future__ import annotations

import ssl
from functools import lru_cache
from urllib.parse import quote_plus

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="VDB_", env_file=".env", extra="ignore")

    host: str
    port: int = Field(default=3306, ge=1, le=65535)
    user: str
    password: SecretStr
    database: str
    ssl_ca: str | None = None
    """CA certificate path. When set, TLS is required and the host name is verified."""
    replica_host: str | None = None
    replica_port: int | None = Field(default=None, ge=1, le=65535)
    pool_size: int = Field(default=5, ge=1, le=100)
    max_overflow: int = Field(default=5, ge=0, le=100)
    pool_recycle_s: int = Field(default=300, ge=10)
    connect_timeout_s: int = Field(default=5, ge=1, le=60)

    @property
    def has_replica(self) -> bool:
        return bool(self.replica_host)

    def url(self, *, replica: bool = False) -> str:
        host = self.replica_host if replica and self.replica_host else self.host
        port = (self.replica_port or self.port) if replica and self.replica_host else self.port
        return (
            f"mysql+aiomysql://{quote_plus(self.user)}:"
            f"{quote_plus(self.password.get_secret_value())}@{host}:{port}/"
            f"{quote_plus(self.database)}?charset=utf8mb4"
        )

    def ssl_context(self) -> ssl.SSLContext | None:
        """TLS context trusting only the vDB CA, with host name verification."""
        if not self.ssl_ca:
            return None
        context = ssl.create_default_context(cafile=self.ssl_ca)
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        return context


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
