from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from healthcare_chatbot.config import Settings


def get_chat_model(settings: Settings) -> BaseChatModel:
    """Chat model selected by `rag_backend` (cloud=OpenAI, local=Ollama)."""
    if settings.rag_backend == "local":
        return ChatOllama(
            model=settings.ollama_chat_model,
            base_url=settings.ollama_base_url,
            temperature=0.2,
        )
    return ChatOpenAI(
        model=settings.openai_chat_model,
        api_key=settings.openai_api_key,
        temperature=0.2,
    )
