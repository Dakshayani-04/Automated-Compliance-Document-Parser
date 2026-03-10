"""Configuration management for the Compliance Document Parser."""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI Configuration
    openai_api_key: str
    embedding_model: str = "text-embedding-ada-002"
    llm_model: str = "gpt-4-turbo-preview"
    temperature: float = 0.1
    
    # Alternative: Google Gemini
    google_api_key: Optional[str] = None
    
    # Paths
    vector_db_path: str = "./data/vectordb"
    upload_dir: str = "./uploads"
    reports_dir: str = "./reports"
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Chunking Configuration
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # RAG Configuration
    top_k_results: int = 5
    similarity_threshold: float = 0.7
    
    class Config:
        env_file = ".env"
        case_sensitive = False


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()


def ensure_directories():
    """Ensure required directories exist."""
    settings = get_settings()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.vector_db_path).mkdir(parents=True, exist_ok=True)
    Path(settings.reports_dir).mkdir(parents=True, exist_ok=True)
