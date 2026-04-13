"""Provider factories: swap embeddings / LLM / vector store via Settings (RAG_BACKEND)."""

from healthcare_chatbot.providers.embeddings import get_embeddings
from healthcare_chatbot.providers.llm import get_chat_model

__all__ = ["get_chat_model", "get_embeddings"]
