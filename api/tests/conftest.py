import os

import pytest

# Force cloud backend + dummy keys so tests never hit Ollama/Chroma or real APIs.
os.environ["RAG_BACKEND"] = "cloud"
os.environ.setdefault("OPENAI_API_KEY", "test-openai-key")
os.environ.setdefault("PINECONE_API_KEY", "test-pinecone-key")


@pytest.fixture(autouse=True)
def clear_settings_cache():
    from healthcare_chatbot.config.settings import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def clear_vectorstore_cache():
    from healthcare_chatbot.retrieval.vectorstore import clear_vectorstore_cache

    clear_vectorstore_cache()
    yield
    clear_vectorstore_cache()
