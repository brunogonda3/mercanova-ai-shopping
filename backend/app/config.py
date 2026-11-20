"""Configuración central. Todo se lee de variables de entorno (ver .env.example)."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str = os.getenv("DB_PATH", "data/mercanova.db")
    dataset_path: str = os.getenv("DATASET_PATH", "data/MercaNova_dataset.xlsx")

    # LLM: "ollama" (local, igual que en clase) o "groq" (nube, plan gratuito)
    llm_provider: str = os.getenv("LLM_PROVIDER", "groq")
    llm_model: str = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0"))
    agent_max_steps: int = int(os.getenv("AGENT_MAX_STEPS", "6"))

    # Búsqueda semántica (mismo modelo de embeddings que el ejemplo de clase)
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    enable_embeddings: bool = os.getenv("ENABLE_EMBEDDINGS", "true").lower() == "true"

    # Voz a texto (faster-whisper, local)
    whisper_model: str = os.getenv("WHISPER_MODEL", "base")

    # Checkout: minutos de validez de una compra preparada antes de confirmarla
    checkout_ttl_minutes: int = int(os.getenv("CHECKOUT_TTL_MINUTES", "15"))


settings = Settings()
