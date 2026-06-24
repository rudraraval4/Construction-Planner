from pydantic_settings import BaseSettings, SettingsConfigDict

# Placeholder secrets shipped in .env.example — must never be used in production.
_INSECURE_SECRETS = {
    "dev-secret-change-me",
    "change-me-in-prod-use-openssl-rand-hex-32",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"  # set to "production" to enforce hardening checks
    log_level: str = "INFO"
    # Observability. Sentry is disabled when the DSN is empty; /metrics is on by default.
    sentry_dsn: str = ""
    sentry_traces_sample_rate: float = 0.1
    metrics_enabled: bool = True
    database_url: str = "sqlite:///./construction_planner.db"
    # Connection pool tuning (ignored for SQLite).
    db_pool_size: int = 5
    db_max_overflow: int = 10
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    # Short-lived access token + long-lived rotating refresh token.
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Cookie behaviour. SameSite=lax + httpOnly is the default; Secure is forced
    # on in production. Override cookie_domain when API and app share a parent domain.
    cookie_domain: str | None = None
    cookie_samesite: str = "lax"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() in ("production", "prod")

    @property
    def cookie_secure(self) -> bool:
        # HTTPS-only cookies in production; dev runs over http://localhost.
        return self.is_production

    def validate_for_environment(self) -> None:
        """Fail fast in production on insecure defaults. No-op in development."""
        if not self.is_production:
            return
        if self.jwt_secret in _INSECURE_SECRETS or len(self.jwt_secret) < 32:
            raise RuntimeError(
                "JWT_SECRET is missing, a placeholder, or too short for production. "
                "Generate one with: openssl rand -hex 32"
            )


settings = Settings()
settings.validate_for_environment()
