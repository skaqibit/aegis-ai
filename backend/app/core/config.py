"""Server-owned, immutable settings. Only process environment variables are read."""
import os
from pathlib import Path
import re
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError, model_validator


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    api_key: SecretStr
    scan_key: SecretStr | None = None
    environment: Literal["development", "production"] = "development"
    host: Literal["127.0.0.1"] = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    database: Path = Path("aegis.sqlite3")
    origins: tuple[str, ...] = ("http://127.0.0.1:5173",)
    retention_days: int = Field(default=7, ge=1, le=365)
    max_body_bytes: int = Field(default=65536, ge=256, le=1048576)
    concurrency: int = Field(default=2, ge=1, le=16)
    sessions_enabled: bool = True
    session_idle_seconds: int = Field(default=900, ge=1, le=3600)
    session_absolute_seconds: int = Field(default=14400, ge=1, le=86400)
    session_limit_per_scope: int = Field(default=3, ge=1, le=32)

    @model_validator(mode="after")
    def check_local_settings(self) -> Self:
        if self.session_idle_seconds > self.session_absolute_seconds:
            raise ValueError("Session idle limit exceeds absolute limit")
        for key in (self.api_key, self.scan_key):
            if key is not None and not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", key.get_secret_value()):
                raise ValueError("Invalid credential format")
        if self.api_key == self.scan_key:
            raise ValueError("Separate credentials required")
        if (self.database.anchor.startswith(("\\\\", "//"))
                or self.database.suffix.lower() not in {".sqlite3", ".sqlite", ".db"}
                or not self.database.parent.is_dir() or self.database.is_dir()):
            raise ValueError("Invalid database location")
        for origin in self.origins:
            match = re.fullmatch(r"https?://(?:127\.0\.0\.1|localhost)(?::([1-9][0-9]{0,4}))?", origin)
            if not match or int(match[1] or 1) > 65535:
                raise ValueError("Invalid local origin")
        return self

    @classmethod
    def from_env(cls) -> Self:
        data: dict[str, object] = {name: os.environ[key] for name in cls.model_fields
                                  if (key := "AEGIS_" + name.upper()) in os.environ}
        if not data.get("scan_key"):
            data.pop("scan_key", None)
        if "origins" in data:
            data["origins"] = [s.strip() for s in os.environ["AEGIS_ORIGINS"].split(",") if s.strip()]
        try:
            return cls.model_validate(data)
        except (ValidationError, OSError):
            raise RuntimeError("Invalid AEGIS configuration. Check required settings.") from None
