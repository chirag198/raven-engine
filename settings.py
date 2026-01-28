from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    # Redis Configs
    redis_host: str = Field(validation_alias='REDIS_HOST')
    redis_port: str = Field(validation_alias='REDIS_PORT')
    redis_db: str = Field(validation_alias='REDIS_DB')
    redis_user: str = Field(validation_alias='REDIS_USER')
    redis_passwd: str = Field(validation_alias='REDIS_PASSWORD')
    redis_use_ssl: str = Field(validation_alias='REDIS_USE_SSL')
    redis_ssl_cert_reqs: str = Field(validation_alias='REDIS_SSL_CERT_REQS')

    # Service URLs
    scanner_gateway_url: str = Field(default="http://scanner-gateway:8100", validation_alias='SCANNER_GATEWAY_URL')
    backend_api_url: str = Field(default="http://backend-api:8000", validation_alias='BACKEND_API_URL')
    pinger_url: str = Field(default="http://pinger:8050", validation_alias='PINGER_URL')
    code_scan_url: str = Field(default="http://code-scan:5001", validation_alias='CODE_SCAN_URL')

    # Python & Logging
    pythonunbuffered: str = Field(default="1", validation_alias='PYTHONUNBUFFERED')
    pythondontwritebytecode: str = Field(default="1", validation_alias='PYTHONDONTWRITEBYTECODE')
    log_level: str = Field(default="INFO", validation_alias='LOG_LEVEL')
    pythonpath: str = Field(default="/app", validation_alias='PYTHONPATH')

    # FastAPI / Uvicorn
    uvicorn_host: str = Field(default="0.0.0.0", validation_alias='UVICORN_HOST')
    uvicorn_port: int = Field(default=8000, validation_alias='UVICORN_PORT')
    uvicorn_reload: bool = Field(default=False, validation_alias='UVICORN_RELOAD')

    # LangChain / LLM
    langchain_api_key: str = Field(default="", validation_alias='LANGCHAIN_API_KEY')
    openai_api_key: str = Field(default="", validation_alias='OPENAI_API_KEY')
    azure_openai_api_key: str = Field(default="", validation_alias='AZURE_OPENAI_API_KEY')
    azure_openai_endpoint: str = Field(default="", validation_alias='AZURE_OPENAI_ENDPOINT')
    llm_model: str = Field(default="gpt-4", validation_alias='LLM_MODEL')

    # Security & Auth
    auth_token: str = Field(default="VALID_TOKEN", validation_alias='AUTH_TOKEN')
    secret_key: str = Field(default="your-secret-key-here", validation_alias='SECRET_KEY')
    jwt_algorithm: str = Field(default="HS256", validation_alias='JWT_ALGORITHM')

    # Docker Build
    docker_default_platform: str = Field(default="linux/amd64", validation_alias='DOCKER_DEFAULT_PLATFORM')

    # Development Flags
    debug: bool = Field(default=False, validation_alias='DEBUG')
    enable_mock_requests: bool = Field(default=False, validation_alias='ENABLE_MOCK_REQUESTS')
    use_mock_requests: bool = Field(default=False, validation_alias='USE_MOCK_REQUESTS')
