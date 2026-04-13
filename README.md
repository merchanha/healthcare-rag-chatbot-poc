# Healthcare RAG chatbot (learning prototype)

Synthetic patient records only — **not** HIPAA-compliant or production-ready. For education and portfolio use.

## Prerequisites

- Python 3.11+
- Node.js 20+
- **Either** a [Pinecone](https://www.pinecone.io/) account + [OpenAI](https://platform.openai.com/) key with quota (**`RAG_BACKEND=cloud`**), **or** [Ollama](https://ollama.com) installed locally (**`RAG_BACKEND=local`**, no Pinecone/OpenAI required for the vector path)

### OpenAI + Pinecone (`RAG_BACKEND=cloud`)

- OpenAI key with **available quota** (embeddings + chat are used).
- Create a Pinecone index: **dimension 1536**, **metric cosine** (matches `text-embedding-3-small`).

If you see **“No active indexes found”**, create an index in the [Pinecone console](https://app.pinecone.io/) and set `PINECONE_INDEX_NAME` to match.

### Ollama + Chroma (`RAG_BACKEND=local`)

- Run `ollama serve`, then e.g. `ollama pull llama3.2` and `ollama pull nomic-embed-text`
- Vectors are stored under `CHROMA_PERSIST_DIRECTORY` (default `.chroma_data`, gitignored)

## Quick start

1. Copy environment template and fill in secrets:

   ```bash
   cp .env.example .env
   ```

   Set **`RAG_BACKEND=cloud`** or **`RAG_BACKEND=local`** and the matching variables for that mode (see `.env.example`).

2. **API** — install, ingest, run:

   ```bash
   cd api
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -e ".[dev]"
   healthcare-chatbot-ingest --fixtures-dir tests/fixtures/patients
   uvicorn healthcare_chatbot.main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Client** (separate terminal):

   ```bash
   cd client
   npm install
   npm run dev
   ```

Open the Vite URL (usually `http://localhost:5173`) and chat against the API.

## Project layout

| Path | Role |
|------|------|
| [`api/`](api/) | FastAPI + LangChain RAG + provider factories |
| [`api/src/healthcare_chatbot/providers/`](api/src/healthcare_chatbot/providers/) | Embeddings + LLM selection by `RAG_BACKEND` |
| [`client/`](client/) | React (Vite) chat UI |
| [`docs/`](docs/) | Architecture / foundation notes |

## Re-ingesting documents

- **Pinecone:** Re-running without clearing can duplicate vectors; use console cleanup or a new index name.
- **Chroma:** Same `CHROMA_COLLECTION_NAME` + path will grow; delete `.chroma_data` for a clean local re-index.

## License

MIT (or adjust as needed).
