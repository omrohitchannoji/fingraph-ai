from functools import lru_cache
from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'postgresql+psycopg://localhost/graphrag'
    aws_region: str = 'us-east-1'
    bedrock_model_id: str = ''
    bedrock_enrichment: bool = False
    embedding_mode: str = 'lexical'
    embedding_model: str = 'sentence-transformers/all-MiniLM-L6-v2'
    spacy_model: str = 'en_core_web_sm'
    index_dir: Path = Path('runtime/index')
    admin_token: str = ''
    cors_origins: list[str] = ['http://localhost:5173']
    max_agent_steps: int = Field(default=8, ge=1, le=16)
    agent_timeout: int = Field(default=120, ge=10, le=300)
    max_snapshot_records: int = Field(default=10000, ge=1, le=100000)
    demo_mode: bool = True

    @field_validator('database_url')
    @classmethod
    def postgres_only(cls, value):
        if not value.startswith('postgresql+psycopg://'):
            raise ValueError('DATABASE_URL must use postgresql+psycopg://')
        return value

    @field_validator('embedding_mode')
    @classmethod
    def valid_mode(cls, value):
        if value not in ('lexical', 'semantic'):
            raise ValueError('EMBEDDING_MODE must be lexical or semantic')
        return value


@lru_cache
def settings():
    return Settings()
