from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

RagBackend = Literal["cloud", "local"]


class Settings(BaseSettings):
    """Load configuration from environment (twelve-factor style)."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    rag_backend: RagBackend = Field(
        default="cloud",
        description="cloud: OpenAI embeddings + Pinecone. local: Ollama + Chroma on disk.",
    )

    openai_api_key: str = Field(default="", description="OpenAI API key (cloud backend)")
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    pinecone_api_key: str = Field(default="", description="Pinecone API key (cloud backend)")
    pinecone_index_name: str = "healthcare-rag-demo"

    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.2"
    ollama_embedding_model: str = "nomic-embed-text"

    chroma_persist_directory: str = ".chroma_data"
    chroma_collection_name: str = "healthcare_rag"

    elevenlabs_api_key: str = ""
    # Free tier cannot use Voice Library voices via API (402). Use a voice from "My voices" in the
    # ElevenLabs app, or upgrade. Default matches official SDK examples (not Rachel/library).
    elevenlabs_voice_id: str = "JBFqnCBsd6RMkjVDRZzb"
    elevenlabs_stt_model_id: str = "scribe_v2"
    elevenlabs_tts_model_id: str = "eleven_flash_v2_5"

    retrieval_k: int = 4

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
