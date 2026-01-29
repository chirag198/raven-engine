"""Configuration management for RAVEN Engine.

Organizes settings by domain: Redis, Services, LLM, Security, etc.
Loaded from .env file or environment variables.
"""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class RedisConfig(BaseSettings):
    """Redis connection and cache settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    host: str = Field(default="localhost", validation_alias="REDIS_HOST")
    port: int = Field(default=6379, validation_alias="REDIS_PORT")
    db: int = Field(default=0, validation_alias="REDIS_DB")
    user: str = Field(default="", validation_alias="REDIS_USER")
    password: str = Field(default="", validation_alias="REDIS_PASSWORD")
    use_ssl: bool = Field(default=False, validation_alias="REDIS_USE_SSL")
    ssl_cert_reqs: str = Field(
        default="required", validation_alias="REDIS_SSL_CERT_REQS"
    )

    @property
    def connection_url(self) -> str:
        """Build Redis connection URL."""
        protocol = "rediss" if self.use_ssl else "redis"
        auth = f"{self.user}:{self.password}@" if self.user else ""
        return f"{protocol}://{auth}{self.host}:{self.port}/{self.db}"


class ServiceURLsConfig(BaseSettings):
    """Internal service endpoints."""

    model_config = SettingsConfigDict(env_file=".env")

    scanner_gateway: str = Field(default="http://localhost:8100", validation_alias="SCANNER_GATEWAY_URL")
    backend_api: str = Field(default="http://localhost:8000", validation_alias="BACKEND_API_URL")
    pinger: str = Field(default="http://localhost:8050", validation_alias="PINGER_URL")
    code_scan: str = Field(default="http://localhost:5001", validation_alias="CODE_SCAN_URL")


class ServiceURLsConfig(BaseSettings):
    """Internal service endpoints."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class LLMConfig(BaseSettings):
    """Language model and LangChain settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Provider selection: "ollama", "openai", "azure", or "auto" (tries in priority order)
    provider: str = Field(
        default="auto",
        validation_alias="LLM_PROVIDER",
        description="LLM provider: 'ollama', 'openai', 'azure', or 'auto'",
    )
    model: str = Field(default="mistral", validation_alias="LLM_MODEL")
    langchain_api_key: str = Field(default="", validation_alias="LANGCHAIN_API_KEY")
    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    azure_openai_api_key: str = Field(default="", validation_alias="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: str = Field(default="", validation_alias="AZURE_OPENAI_ENDPOINT")
    use_ollama: bool = Field(default=True, validation_alias="USE_OLLAMA")
    ollama_endpoint: str = Field(default="http://localhost:11434", validation_alias="OLLAMA_ENDPOINT")

    @field_validator("model")
    @classmethod
    def validate_model(cls, v: str) -> str:
        """Validate that a model is specified."""
        if not v:
            raise ValueError("LLM model must be specified")
        return v


class SecurityConfig(BaseSettings):
    """Authentication and security settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    auth_token: str = Field(default="", validation_alias="AUTH_TOKEN")
    secret_key: str = Field(default="", validation_alias="SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        """Validate secret key length."""
        if v and len(v) < 16:
            raise ValueError("SECRET_KEY must be at least 16 characters")
        return v


class AppConfig(BaseSettings):
    """FastAPI / Uvicorn application settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    host: str = Field(default="0.0.0.0", validation_alias="UVICORN_HOST")
    port: int = Field(default=8000, validation_alias="UVICORN_PORT")
    reload: bool = Field(default=False, validation_alias="UVICORN_RELOAD")
    debug: bool = Field(default=False, validation_alias="DEBUG")


class LoggingConfig(BaseSettings):
    """Logging and output settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    python_unbuffered: str = Field(
        default="1", validation_alias="PYTHONUNBUFFERED"
    )
    python_dont_write_bytecode: str = Field(
        default="1", validation_alias="PYTHONDONTWRITEBYTECODE"
    )

    @field_validator("level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v.upper()


class DockerConfig(BaseSettings):
    """Docker build and runtime settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    default_platform: str = Field(
        default="linux/amd64", validation_alias="DOCKER_DEFAULT_PLATFORM"
    )


class DevelopmentConfig(BaseSettings):
    """Development and testing settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    enable_mock_requests: bool = Field(
        default=False, validation_alias="ENABLE_MOCK_REQUESTS"
    )
    use_mock_requests: bool = Field(
        default=False, validation_alias="USE_MOCK_REQUESTS"
    )


class Settings(BaseSettings):
    """Main composite configuration class.

    Combines all domain-specific configs. Access sub-configs via properties.

    Example:
        config = Settings()
        redis_url = config.redis.connection_url
        llm_model = config.llm.model
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    redis: RedisConfig = Field(default_factory=lambda: RedisConfig())
    services: ServiceURLsConfig = Field(default_factory=lambda: ServiceURLsConfig())
    llm: LLMConfig = Field(default_factory=lambda: LLMConfig())
    security: SecurityConfig = Field(default_factory=lambda: SecurityConfig())
    app: AppConfig = Field(default_factory=lambda: AppConfig())
    logging: LoggingConfig = Field(default_factory=lambda: LoggingConfig())
    docker: DockerConfig = Field(default_factory=lambda: DockerConfig())
    development: DevelopmentConfig = Field(default_factory=lambda: DevelopmentConfig())
