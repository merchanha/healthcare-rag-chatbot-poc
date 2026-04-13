"""ElevenLabs: speech-to-text (mic) and text-to-speech (reply audio)."""

from __future__ import annotations

import asyncio
import json
from functools import lru_cache

import httpx
from elevenlabs import ElevenLabs
from elevenlabs.core.api_error import ApiError
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from healthcare_chatbot.config import Settings
from healthcare_chatbot.routes.deps import require_elevenlabs_config

router = APIRouter(prefix="/voice", tags=["voice"])

MAX_AUDIO_BYTES = 10 * 1024 * 1024


class SpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


class TranscribeResponse(BaseModel):
    text: str


def _transcription_to_text(result: object) -> str:
    if hasattr(result, "text") and getattr(result, "text", None):
        return str(result.text).strip()
    transcripts = getattr(result, "transcripts", None)
    if transcripts:
        parts = [str(getattr(t, "text", "") or "").strip() for t in transcripts]
        return " ".join(p for p in parts if p).strip()
    return ""


def _api_error_message(exc: ApiError) -> str:
    """Human-readable ElevenLabs error (status + JSON/text body, not header dump)."""
    parts: list[str] = []
    if exc.status_code is not None:
        parts.append(f"status={exc.status_code}")
    body = exc.body
    if body is None:
        return ", ".join(parts) if parts else "ElevenLabs request failed"
    if isinstance(body, str):
        parts.append(body[:1200])
    else:
        try:
            parts.append(json.dumps(body)[:1200])
        except (TypeError, ValueError):
            parts.append(str(body)[:1200])
    return " ".join(parts)


@lru_cache(maxsize=4)
def _elevenlabs_client_cached(api_key: str) -> ElevenLabs:
    # trust_env=False: do not honor HTTP_PROXY / HTTPS_PROXY, which can send traffic to a local
    # server (uvicorn in error headers) instead of api.elevenlabs.io.
    httpx_client = httpx.Client(timeout=240.0, follow_redirects=True, trust_env=False)
    return ElevenLabs(api_key=api_key, httpx_client=httpx_client)


def _elevenlabs_client(settings: Settings) -> ElevenLabs:
    return _elevenlabs_client_cached(settings.elevenlabs_api_key)


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(
    file: UploadFile = File(...),
    settings: Settings = Depends(require_elevenlabs_config),
) -> TranscribeResponse:
    """Upload recorded audio; returns transcript text for the chat input."""
    content = await file.read()
    if len(content) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"error": "audio_too_large", "message": "Max upload is 10 MB."},
        )
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "empty_audio", "message": "No audio data received."},
        )

    filename = file.filename or "audio.webm"

    def _run_stt() -> str:
        client = _elevenlabs_client(settings)
        result = client.speech_to_text.convert(
            model_id=settings.elevenlabs_stt_model_id,
            file=(filename, content),
        )
        return _transcription_to_text(result)

    try:
        text = await asyncio.to_thread(_run_stt)
    except ApiError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": "stt_failed", "message": _api_error_message(e)},
        ) from e
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "no_transcript", "message": "Could not transcribe audio."},
        )
    return TranscribeResponse(text=text)


@router.post("/speak")
def speak(
    body: SpeakRequest,
    settings: Settings = Depends(require_elevenlabs_config),
) -> Response:
    """Text to speech (MP3). Buffered so failures return JSON instead of a broken stream."""
    try:
        client = _elevenlabs_client(settings)
        stream = client.text_to_speech.convert(
            voice_id=settings.elevenlabs_voice_id,
            text=body.text,
            model_id=settings.elevenlabs_tts_model_id,
            output_format="mp3_44100_128",
        )
        audio = b"".join(stream)
    except ApiError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": "tts_failed", "message": _api_error_message(e)},
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": "tts_failed", "message": str(e)[:800]},
        ) from e
    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-cache"},
    )


@router.get("/elevenlabs-voices")
async def list_elevenlabs_voices(
    settings: Settings = Depends(require_elevenlabs_config),
) -> JSONResponse:
    """Voices visible to this API key (`voice_id`, `name`, `category`).

    On the free plan, TTS via API often rejects **Voice Library** voices (402). Use a voice you
    created (e.g. Voice Design / clone) — look for categories like ``cloned`` / ``generated`` —
    or upgrade. Set ``ELEVENLABS_VOICE_ID`` to the chosen ``voice_id``.
    """

    def _run() -> list[dict[str, str | None]]:
        client = _elevenlabs_client(settings)
        resp = client.voices.get_all(show_legacy=True)
        out: list[dict[str, str | None]] = []
        for v in resp.voices:
            cat = getattr(v, "category", None)
            out.append(
                {
                    "voice_id": v.voice_id,
                    "name": v.name,
                    "category": str(cat) if cat is not None else None,
                }
            )
        return out

    try:
        data = await asyncio.to_thread(_run)
    except ApiError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": "voices_list_failed", "message": _api_error_message(e)},
        ) from e
    return JSONResponse(content=data)


@router.get("/elevenlabs-agents")
async def list_elevenlabs_agents(
    settings: Settings = Depends(require_elevenlabs_config),
    page_size: int = Query(default=30, ge=1, le=100),
    cursor: str | None = None,
    search: str | None = None,
) -> JSONResponse:
    """List [ElevenLabs conversational agents](https://elevenlabs.io/docs) for this API key.

    This uses the REST API (`conversational_ai.agents.list`), not MCP. MCP servers are configured
    *inside* the ElevenLabs dashboard so those cloud agents can call your tools — see
    https://elevenlabs.io/docs/eleven-agents/customization/tools/mcp
    """

    def _run() -> dict[str, object]:
        client = _elevenlabs_client(settings)
        page = client.conversational_ai.agents.list(
            page_size=page_size,
            cursor=cursor,
            search=search,
        )
        return page.model_dump(mode="json")

    try:
        data = await asyncio.to_thread(_run)
    except ApiError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": "agents_list_failed", "message": _api_error_message(e)},
        ) from e
    return JSONResponse(content=data)
