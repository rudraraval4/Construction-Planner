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
    database_url: str = "sqlite:///./construction_planner.db"
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() in ("production", "prod")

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
