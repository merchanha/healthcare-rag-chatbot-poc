# Healthcare RAG client

Vite + React chat UI for the learning prototype API.

## Setup

```bash
npm install
```

Optional: copy `.env.example` to `.env` and set `VITE_API_BASE_URL` if the API is not on `http://localhost:8000`.

## Dev

```bash
npm run dev
```

## Production build

```bash
npm run build
```

The app uses `POST /chat/stream` (SSE) on the configured API base URL.
