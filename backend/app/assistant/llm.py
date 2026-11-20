"""Crea el modelo de lenguaje según la configuración (.env)."""
from app.config import settings


class LLMNotConfigured(Exception):
    pass


def build_llm():
    if settings.llm_provider == "groq":
        if not settings.groq_api_key:
            raise LLMNotConfigured("Falta GROQ_API_KEY en el archivo .env.")
        from langchain_groq import ChatGroq

        return ChatGroq(model=settings.llm_model, api_key=settings.groq_api_key,
                        temperature=settings.llm_temperature, max_retries=2)
    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=settings.llm_model, base_url=settings.ollama_base_url,
                          temperature=settings.llm_temperature)
    raise LLMNotConfigured(f"LLM_PROVIDER desconocido: {settings.llm_provider}")
