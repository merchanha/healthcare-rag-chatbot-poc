from fastapi import Depends, HTTPException, status

from healthcare_chatbot.config import Settings, get_settings


def require_backend_config(settings: Settings = Depends(get_settings)) -> Settings:
    """Fail fast when required secrets for the selected backend are missing."""
    if settings.rag_backend == "local":
        return settings
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "openai_not_configured",
                "message": "OPENAI_API_KEY is not set (required when RAG_BACKEND=cloud).",
            },
        )
    if not settings.pinecone_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "pinecone_not_configured",
                "message": "PINECONE_API_KEY is not set (required when RAG_BACKEND=cloud).",
            },
        )
    return settings


def require_elevenlabs_config(settings: Settings = Depends(get_settings)) -> Settings:
    """Voice routes need an ElevenLabs API key (STT + TTS)."""
    if not settings.elevenlabs_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "elevenlabs_not_configured",
                "message": "ELEVENLABS_API_KEY is not set.",
            },
        )
    return settings
