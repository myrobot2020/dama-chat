import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Base directory for the 'lang' server
BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    # App Info
    APP_NAME: str = "damachat-lang"
    BUILD_ID: str = "2026-05-15-lang-ecosystem-alpha"

    # Environment & Provider
    DAMA_RUNTIME: str = os.environ.get("DAMA_RUNTIME", "local").lower()
    DAMA_LLM: str = os.environ.get("DAMA_LLM", "ollama").lower()

    # Paths (Looking at project root for data by default)
    DATA_DIR: Path = Path(os.environ.get("DAMA_DATA_DIR", BASE_DIR)).resolve()

    # Sutta Storage Paths
    AN1_JSON: Path = DATA_DIR / "an1.json"
    AN2_JSON: Path = DATA_DIR / "an2.json"
    AN3_JSON: Path = DATA_DIR / "an3.json"

    # Vector DB Paths
    CHROMA_AN1_DIR: Path = DATA_DIR / "rag_index_an1"
    CHROMA_AN2_DIR: Path = DATA_DIR / "rag_index_an2"
    CHROMA_AN3_DIR: Path = DATA_DIR / "rag_index_an3"

    # Ollama Config
    OLLAMA_BASE_URL: str = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.environ.get("OLLAMA_MODEL", "mistral:instruct")

    # Vertex Config
    GOOGLE_CLOUD_PROJECT: str = os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    GOOGLE_CLOUD_REGION: str = os.environ.get("GOOGLE_CLOUD_REGION", "us-central1")

    # Conversation History
    CONVERSATIONS_DIR: Path = DATA_DIR / "global_chat_history"

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()
