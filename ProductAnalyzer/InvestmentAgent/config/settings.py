"""
Configuration management using Pydantic Settings.
Loads settings from environment variables (.env file).
"""

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from typing import Optional
import os


class APIKeys(BaseSettings):
    """API credentials loaded from environment variables."""

    openai_api_key: str = Field(..., alias='OPENAI_API_KEY')
    alpha_vantage_key: str = Field(..., alias='ALPHA_VANTAGE_API_KEY')
    google_sheets_credentials: Optional[str] = Field(None, alias='GOOGLE_SHEETS_CREDS_PATH')

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'
    )


class AppSettings(BaseSettings):
    """Application-wide settings."""

    # Database
    database_path: str = Field(default="data/portfolio.db", alias='DATABASE_PATH')

    # Logging
    log_level: str = Field(default="INFO", alias='LOG_LEVEL')

    # Output directories
    chart_output_dir: str = Field(default="data/charts")
    report_output_dir: str = Field(default="data/reports")

    # Cache settings
    cache_ttl_minutes: int = Field(default=15, alias='CACHE_TTL_MINUTES')

    # LLM Configuration
    llm_model: str = Field(default="gpt-4-turbo", alias='LLM_MODEL')
    llm_temperature: float = Field(default=0.7, alias='LLM_TEMPERATURE')

    # Portfolio Settings
    base_currency: str = Field(default="USD", alias='BASE_CURRENCY')

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'
    )

    @validator('log_level')
    def validate_log_level(cls, v):
        """Validate log level is one of the allowed values."""
        allowed = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in allowed:
            raise ValueError(f'log_level must be one of {allowed}')
        return v.upper()

    @validator('llm_temperature')
    def validate_temperature(cls, v):
        """Validate temperature is in valid range."""
        if not 0.0 <= v <= 2.0:
            raise ValueError('llm_temperature must be between 0.0 and 2.0')
        return v

    @validator('base_currency')
    def validate_currency(cls, v):
        """Validate currency is supported."""
        allowed = ['USD', 'EUR', 'CZK', 'GBP']
        if v.upper() not in allowed:
            raise ValueError(f'base_currency must be one of {allowed}')
        return v.upper()


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent


def ensure_directories():
    """Ensure all required directories exist."""
    root = get_project_root()
    directories = [
        root / "data",
        root / "data" / "reports",
        root / "data" / "reports" / "archive",
        root / "data" / "charts",
        root / "logs",
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)


# Combined Settings Class
class Settings:
    """Combined settings object with all configuration."""

    def __init__(self):
        """Initialize settings."""
        try:
            self.api_keys = APIKeys()
        except Exception as e:
            print(f"Warning: Could not load API keys: {e}")
            self.api_keys = None

        self.app_settings = AppSettings()
        ensure_directories()

    # Database
    @property
    def DATABASE_PATH(self) -> str:
        return self.app_settings.database_path

    # Logging
    @property
    def LOG_LEVEL(self) -> str:
        return self.app_settings.log_level

    # Directories
    @property
    def CHART_OUTPUT_DIR(self) -> str:
        return self.app_settings.chart_output_dir

    @property
    def REPORT_OUTPUT_DIR(self) -> str:
        return self.app_settings.report_output_dir

    # Cache
    @property
    def CACHE_TTL_MINUTES(self) -> int:
        return self.app_settings.cache_ttl_minutes

    # LLM
    @property
    def LLM_MODEL(self) -> str:
        return self.app_settings.llm_model

    @property
    def LLM_TEMPERATURE(self) -> float:
        return self.app_settings.llm_temperature

    # API Keys
    @property
    def OPENAI_API_KEY(self) -> Optional[str]:
        return self.api_keys.openai_api_key if self.api_keys else None

    @property
    def ALPHA_VANTAGE_API_KEY(self) -> Optional[str]:
        return self.api_keys.alpha_vantage_key if self.api_keys else None

    @property
    def GOOGLE_SHEETS_CREDS_PATH(self) -> Optional[str]:
        return self.api_keys.google_sheets_credentials if self.api_keys else None

    # Portfolio
    @property
    def BASE_CURRENCY(self) -> str:
        return self.app_settings.base_currency

    # Lowercase aliases for backwards compatibility
    @property
    def database_path(self) -> str:
        return self.DATABASE_PATH

    @property
    def log_level(self) -> str:
        return self.LOG_LEVEL

    @property
    def cache_ttl_minutes(self) -> int:
        return self.CACHE_TTL_MINUTES

    @property
    def llm_model(self) -> str:
        return self.LLM_MODEL

    @property
    def llm_temperature(self) -> float:
        return self.LLM_TEMPERATURE

    @property
    def base_currency(self) -> str:
        return self.BASE_CURRENCY


# Global settings instance
settings = Settings()
