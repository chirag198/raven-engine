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

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    scanner_gateway: str = Field(default="http://localhost:8100", validation_alias="SCANNER_GATEWAY_URL")
    backend_api: str = Field(default="http://localhost:8000", validation_alias="BACKEND_API_URL")
    pinger: str = Field(default="http://localhost:8050", validation_alias="PINGER_URL")
    code_scan: str = Field(default="http://localhost:5001", validation_alias="CODE_SCAN_URL")


class LLMConfig(BaseSettings):
    """Language model and LangChain settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Provider selection: "ollama", "openai", "azure", "dial", or "auto" (tries in priority order)
    provider: str = Field(
        default="auto",
        validation_alias="LLM_PROVIDER",
        description="LLM provider: 'ollama', 'openai', 'azure', 'dial', or 'auto'",
    )
    model: str = Field(default="mistral", validation_alias="LLM_MODEL")
    langchain_api_key: str = Field(default="", validation_alias="LANGCHAIN_API_KEY")
    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    azure_openai_api_key: str = Field(default="", validation_alias="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: str = Field(default="", validation_alias="AZURE_OPENAI_ENDPOINT")
    use_ollama: bool = Field(default=True, validation_alias="USE_OLLAMA")
    ollama_endpoint: str = Field(default="http://localhost:11434", validation_alias="OLLAMA_ENDPOINT")

    # EPAM DIAL configuration (Azure OpenAI-compatible)
    dial_api_key: str = Field(default="", validation_alias="DIAL_API_KEY")
    dial_endpoint: str = Field(
        default="https://ai-proxy.lab.epam.com",
        validation_alias="DIAL_ENDPOINT"
    )
    dial_deployment: str = Field(default="", validation_alias="DIAL_DEPLOYMENT")
    dial_api_version: str = Field(
        default="2024-02-01",
        validation_alias="DIAL_API_VERSION"
    )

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
    dev_mode: bool = Field(
        default=False,
        validation_alias="DEV_MODE",
        description="Enable dev mode (auto-generate UUIDs for local testing)"
    )


class MitigationPaths(BaseSettings):
    """Mitigation workflow paths (from settings.yaml, consolidated here)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    source_language: str = Field(
        default="python",
        validation_alias="SOURCE_LANGUAGE",
        description="Source language for mitigation (python, etc.)"
    )
    mitigation_input_path: str = Field(
        default="input/vulnerable_project",
        validation_alias="MITIGATION_INPUT_PATH",
        description="Path to vulnerable source code"
    )
    sarif_report_path: str = Field(
        default="input/vulnerabilities_report.sarif",
        validation_alias="SARIF_REPORT_PATH",
        description="Path to SARIF vulnerability report"
    )
    mitigation_output_path: str = Field(
        default="output",
        validation_alias="MITIGATION_OUTPUT_PATH",
        description="Path for mitigation output files"
    )


class TimeoutConfig(BaseSettings):
    """Timeout settings for scan and mitigation operations.

    Each scan type and mitigation has its own timeout value.
    If timeout is reached without output, the operation fails.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Scan timeouts (in seconds)
    system_scan_timeout: int = Field(
        default=620,
        validation_alias="SYSTEM_SCAN_TIMEOUT",
        description="Timeout for system/nmap scans in seconds (default: 620s = ~10 min)"
    )
    web_scan_timeout: int = Field(
        default=300,
        validation_alias="WEB_SCAN_TIMEOUT",
        description="Timeout for web vulnerability scans in seconds (default: 300s = 5 min)"
    )
    code_scan_timeout: int = Field(
        default=900,
        validation_alias="CODE_SCAN_TIMEOUT",
        description="Timeout for code/CodeQL scans in seconds (default: 900s = 15 min)"
    )
    api_scan_timeout: int = Field(
        default=120,
        validation_alias="API_SCAN_TIMEOUT",
        description="Timeout for API vulnerability scans in seconds (default: 120s = 2 min)"
    )

    # Mitigation timeout
    mitigation_timeout: int = Field(
        default=600,
        validation_alias="MITIGATION_TIMEOUT",
        description="Timeout for mitigation operations in seconds (default: 600s = 10 min)"
    )

    @field_validator("system_scan_timeout", "web_scan_timeout", "code_scan_timeout", "api_scan_timeout", "mitigation_timeout")
    @classmethod
    def validate_positive_timeout(cls, v: int) -> int:
        """Ensure timeout values are positive."""
        if v <= 0:
            raise ValueError("Timeout must be a positive integer")
        return v


class ToolRegistry(BaseSettings):
    """Tool registry for scanners and mitigators (config-based tools)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # System scanning tools
    nmap_enabled: bool = Field(
        default=True,
        validation_alias="NMAP_ENABLED",
        description="Enable Nmap for system scanning"
    )
    nmap_path: str = Field(
        default="nmap",
        validation_alias="NMAP_PATH",
        description="Path to nmap executable"
    )

    # Web scanning tools
    nikto_enabled: bool = Field(
        default=True,
        validation_alias="NIKTO_ENABLED",
        description="Enable Nikto for web scanning"
    )
    nikto_path: str = Field(
        default="nikto",
        validation_alias="NIKTO_PATH",
        description="Path to nikto script"
    )

    # Code scanning tools - SonarQube/SonarCloud
    sonarqube_enabled: bool = Field(
        default=False,
        validation_alias="SONARQUBE_ENABLED",
        description="Enable SonarQube for code analysis"
    )
    sonarqube_endpoint: str = Field(
        default="https://sonarcloud.io",
        validation_alias="SONARQUBE_ENDPOINT",
        description="SonarQube/SonarCloud server endpoint"
    )
    sonarqube_token: str = Field(
        default="",
        validation_alias="SONARQUBE_TOKEN",
        description="SonarQube authentication token"
    )
    sonarqube_organization: str = Field(
        default="",
        validation_alias="SONARQUBE_ORGANIZATION",
        description="SonarCloud organization key (required for SonarCloud)"
    )
    sonarqube_project_key: str = Field(
        default="",
        validation_alias="SONARQUBE_PROJECT_KEY",
        description="Default SonarQube project key"
    )

    # Job queuing
    job_queue_prefix: str = Field(
        default="raven:jobs",
        validation_alias="JOB_QUEUE_PREFIX",
        description="Redis key prefix for job queues"
    )
    job_result_ttl_seconds: int = Field(
        default=3600,
        validation_alias="JOB_RESULT_TTL",
        description="How long to keep job results in Redis"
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
    mitigation: MitigationPaths = Field(default_factory=lambda: MitigationPaths())
    tools: ToolRegistry = Field(default_factory=lambda: ToolRegistry())
    timeouts: TimeoutConfig = Field(default_factory=lambda: TimeoutConfig())
