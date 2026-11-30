from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ollama_host: str = "http://localhost:11434"
    ollama_chat_model: str = "gemma4:31b-cloud"
    embedding_dimension: int = Field(default=1024, gt=0)
    pinecone_api_key: str = ""
    pinecone_index_name: str = "ragtwo"
    pinecone_namespace: str = "company-workspace"
    frontend_origin: str = "http://localhost:5173,http://127.0.0.1:5173"
    database_path: Path = Path("./data/documents.sqlite3")
    max_upload_bytes: int = Field(default=20 * 1024 * 1024, gt=0)
    chunk_size: int = Field(default=1200, ge=200, le=8000)
    chunk_overlap: int = Field(default=200, ge=0)
    retrieval_top_k: int = Field(default=8, ge=1, le=20)
    minimum_similarity: float = Field(default=0.25, ge=0.0, le=1.0)


@lru_cache
def get_settings() -> Settings:
    return Settings()