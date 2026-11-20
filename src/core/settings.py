from pathlib import Path
from secrets import choice
from string import ascii_letters, digits
from typing import Literal
from urllib.parse import quote

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from core.constants import ENCODING, REDIS_CACHE_DB

BASE_DIR = Path(__file__).resolve().parent.parent

ASCII_CHARS = ascii_letters + digits


class Settings(BaseSettings):
    """Application settings."""

    # General settings
    title: str = '🪑 Cafe seat booking API'
    version: str = '0.0.1'
    description: str = (
        'Backend API for browsing cafes; viewing food menus, current promotions; booking tables and more.'
    )
    api_v1_prefix: str = '/api/v1'

    # Security settings
    secret_key: str = ''.join([choice(ASCII_CHARS) for _ in range(16)])
    algorithm: str = 'HS256'
    access_token_expire_seconds: int = 3600

    # CORS settings
    cors_origins: list[str] = ['*']

    # Database connection settings
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_server: str = 'localhost'
    postgres_port: int = 5432

    # Redis connection settings
    redis_host: str = 'localhost'
    redis_port: int = 6379
    redis_db: int = REDIS_CACHE_DB
    redis_password: str | None = None
    redis_max_connections: int = 10

    # RabbitMQ (Celery broker) connection settings
    rabbitmq_user: str = 'guest'
    rabbitmq_password: str = 'guest'
    rabbitmq_host: str = 'localhost'
    rabbitmq_port: int = 5672
    rabbitmq_vhost: str = '/'
    # Media settings
    media_max_bytes: int = Field(default=5 * 1024 * 1024, gt=0)
    """The biggest allowed uploaded file, in bytes (the spec: 5 MB)."""
    media_max_pixels: int = Field(default=25_000_000, gt=0)
    """The biggest allowed ``width * height`` of an uploaded image."""
    media_dir: Path = BASE_DIR / '.media_data'
    """The directory where uploaded images are stored (Images are named by id: ``<id>.jpg``)."""

    # Logging settings
    log_level: Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'] = 'INFO'
    log_dir: Path = BASE_DIR / '.logs'
    log_max_bytes: int = Field(default=5 * 1024 * 1024, gt=0)
    log_backup_count: int = Field(default=5, ge=0)

    # First administrator
    first_admin_username: str = 'admin'
    first_admin_email: str | None = None
    first_admin_password: str | None = None

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / '../infra/.env',
        env_file_encoding=ENCODING,
        extra='ignore',
    )

    @property
    def db_url(self) -> str:
        """Database connection string."""
        return (
            f'postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@'
            f'{self.postgres_server}:{self.postgres_port}/{self.postgres_db}'
        )

    @property
    def broker_url(self) -> str:
        """RabbitMQ connection string (Celery broker)."""
        return (
            f'amqp://{quote(self.rabbitmq_user, safe="")}:{quote(self.rabbitmq_password, safe="")}@'
            f'{self.rabbitmq_host}:{self.rabbitmq_port}/{quote(self.rabbitmq_vhost, safe="")}'
        )

    @property
    def redis_url(self) -> str:
        """Redis connection string."""
        return f'redis://{self.redis_host}:{self.redis_port}/{self.redis_db}'


settings = Settings()
