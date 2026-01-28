"""Application configuration."""

from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "DroidGuard AI"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Authentication
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_HOURS: int = 24

    # LLM
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5-coder:7b"
    LLM_TIMEOUT: int = 120
    LLM_MAX_TOKENS: int = 8192

    # MobSF
    MOBSF_URL: str = "http://localhost:8001"
    MOBSF_API_KEY: Optional[str] = None

    # Rate Limiting
    RATE_LIMIT_DEVICE_COMMANDS_PER_MINUTE: int = 60
    RATE_LIMIT_API_REQUESTS_PER_MINUTE: int = 100
    RATE_LIMIT_LLM_CALLS_PER_MINUTE: int = 20
    RATE_LIMIT_EXPLOITATION_PER_FINDING: int = 3

    # Feature Flags
    RAG_ENABLED: bool = False
    EXPLOITATION_ENABLED: bool = True
    API_TESTING_ENABLED: bool = True
    BINARY_ANALYSIS_ENABLED: bool = False

    # Storage
    APK_STORAGE_PATH: str = "./storage/apks"
    REPORT_STORAGE_PATH: str = "./storage/reports"
    EVIDENCE_STORAGE_PATH: str = "./storage/evidence"
    MAX_UPLOAD_SIZE: int = 524288000  # 500MB

    # RAG - Embeddings
    EMBEDDING_PROVIDER: str = "sentence-transformers"  # or 'ollama'
    EMBEDDING_MODEL: str = "all-mpnet-base-v2"  # or 'nomic-embed-text'

    # RAG - Qdrant
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "droidguard_knowledge"

    # RAG - Knowledge Sources
    HACKERONE_REPORTS_DIR: str = "./data/hackerone_reports"
    OWASP_KNOWLEDGE_DIR: str = "./data/owasp"

    # User Decision Gate
    DECISION_GATE_TIMEOUT: int = 3600  # 1 hour

    # Audit & Logging
    LOG_LEVEL: str = "INFO"
    AUDIT_LOGGING_ENABLED: bool = True

    # Development
    AUTO_RELOAD: bool = True
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # Production
    WORKERS: int = 4
    SSL_CERTFILE: Optional[str] = None
    SSL_KEYFILE: Optional[str] = None

    # CLI Tool Paths (macOS defaults - auto-detected)
    FRIDA_PATH: str = "/Users/pradeepsuvarna/.local/bin/frida"
    JADX_PATH: str = "/opt/homebrew/bin/jadx"
    APKTOOL_PATH: str = "/opt/homebrew/bin/apktool"
    SEMGREP_PATH: str = "/opt/homebrew/bin/semgrep"
    NUCLEI_PATH: str = "/opt/homebrew/bin/nuclei"
    ADB_PATH: str = "/opt/homebrew/bin/adb"
    GHIDRA_PATH: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


# Global settings instance
settings = Settings()
