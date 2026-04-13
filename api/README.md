# Healthcare chatbot API

Python service: FastAPI, LangChain RAG, pluggable backends.

## Backends (`RAG_BACKEND`)

| Value | Embeddings | Vector store | Typical use |
|-------|------------|--------------|-------------|
| `cloud` (default) | OpenAI | Pinecone | Production-like, managed vectors |
| `local` | Ollama | Chroma on disk | Free local dev, no API billing |

Switching backends is **configuration-only**: `providers/embeddings.py` and `retrieval/vectorstore.py` choose implementations from [`config/settings.py`](src/healthcare_chatbot/config/settings.py). Chat uses [`providers/llm.py`](src/healthcare_chatbot/providers/llm.py).

**If you change `RAG_BACKEND`**, re-run ingestion so vectors exist in the target store (Pinecone vs Chroma are separate).

### Local (Ollama + Chroma)

1. Install [Ollama](https://ollama.com) and run `ollama serve`.
2. Pull models: `ollama pull llama3.2` and `ollama pull nomic-embed-text` (or match `OLLAMA_*` in `.env`).
3. In `.env`: `RAG_BACKEND=local` (omit or ignore OpenAI/Pinecone keys for the API).
4. Ingest and run as below.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Copy the repo root `.env` (from `.env.example`) so variables load when running from `api/`.

## Ingest fixtures

```bash
healthcare-chatbot-ingest --fixtures-dir tests/fixtures/patients
```

## Voice (ElevenLabs, optional)

Set `ELEVENLABS_API_KEY` and optionally `ELEVENLABS_VOICE_ID` (see [ElevenLabs Voices](https://elevenlabs.io/app/voice-library)).

- `POST /voice/transcribe` — multipart `file` (e.g. WebM from the browser mic)
- `POST /voice/speak` — JSON `{ "text": "..." }` → `audio/mpeg` (TTS)

The React client uses these for mic input and spoken replies after voice turns.

## Run

```bash
uvicorn healthcare_chatbot.main:app --reload --host 0.0.0.0 --port 8000
```

## Tests

```bash
pytest
ruff check src tests
```

## Testing strategy

- **Unit:** `format_docs`, fixture loaders (no network).
- **HTTP:** `GET /health`; `POST /chat` with mocks on `run_rag` and `get_retriever` (see `tests/test_chat_route.py`).
- Tests force `RAG_BACKEND=cloud` with dummy keys in `tests/conftest.py`.
