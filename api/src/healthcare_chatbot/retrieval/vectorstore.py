from __future__ import annotations

from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.vectorstores import VectorStore
from langchain_pinecone import PineconeVectorStore

from healthcare_chatbot.config import Settings, get_settings
from healthcare_chatbot.providers.embeddings import get_embeddings

_vs: VectorStore | None = None
_vs_key: str | None = None


def _cache_key(settings: Settings) -> str:
    if settings.rag_backend == "local":
        return (
            f"local:{settings.chroma_persist_directory}:"
            f"{settings.chroma_collection_name}:{settings.ollama_embedding_model}"
        )
    return f"cloud:{settings.pinecone_index_name}:{settings.openai_embedding_model}"


def _build_vectorstore(settings: Settings) -> VectorStore:
    embeddings = get_embeddings(settings)
    if settings.rag_backend == "local":
        path = Path(settings.chroma_persist_directory)
        path.mkdir(parents=True, exist_ok=True)
        return Chroma(
            collection_name=settings.chroma_collection_name,
            persist_directory=str(path.resolve()),
            embedding_function=embeddings,
        )
    return PineconeVectorStore(
        index_name=settings.pinecone_index_name,
        embedding=embeddings,
        pinecone_api_key=settings.pinecone_api_key,
    )


def clear_vectorstore_cache() -> None:
    """Reset cached store (e.g. tests or after env change in same process)."""
    global _vs, _vs_key
    _vs = None
    _vs_key = None


def get_vectorstore() -> VectorStore:
    """Vector store for the configured backend (Pinecone or Chroma)."""
    global _vs, _vs_key
    resolved = get_settings()
    key = _cache_key(resolved)
    if _vs is None or _vs_key != key:
        _vs = _build_vectorstore(resolved)
        _vs_key = key
    return _vs


def get_retriever(settings: Settings | None = None):
    """Retriever with top-k similarity search."""
    resolved = settings or get_settings()
    vs = get_vectorstore()
    return vs.as_retriever(search_kwargs={"k": resolved.retrieval_k})
