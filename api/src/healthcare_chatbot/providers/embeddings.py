from langchain_core.embeddings import Embeddings
from langchain_ollama import OllamaEmbeddings
from langchain_openai import OpenAIEmbeddings

from healthcare_chatbot.config import Settings


def get_embeddings(settings: Settings) -> Embeddings:
    """Embeddings backend selected by `rag_backend` (cloud=OpenAI, local=Ollama)."""
    if settings.rag_backend == "local":
        return OllamaEmbeddings(
            model=settings.ollama_embedding_model,
            base_url=settings.ollama_base_url,
        )
    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        api_key=settings.openai_api_key,
    )
