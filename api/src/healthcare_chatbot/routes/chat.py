"""Chat endpoints: JSON and SSE streaming."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from healthcare_chatbot.chains.rag import build_chat_llm, build_rag_prompt, run_rag
from healthcare_chatbot.config import Settings
from healthcare_chatbot.retrieval.format_docs import format_docs
from healthcare_chatbot.retrieval.vectorstore import get_retriever
from healthcare_chatbot.routes.deps import require_backend_config
from healthcare_chatbot.routes.schemas import ChatRequest, ChatResponse, SourceItem

router = APIRouter(prefix="/chat", tags=["chat"])


def _sources_from_docs(docs) -> list[SourceItem]:
    out: list[SourceItem] = []
    for doc in docs:
        text = doc.page_content.strip()
        snippet = text[:500] + ("…" if len(text) > 500 else "")
        meta = {k: str(v) for k, v in doc.metadata.items()}
        out.append(SourceItem(snippet=snippet, metadata=meta))
    return out


@router.post("", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    settings: Settings = Depends(require_backend_config),
) -> ChatResponse:
    retriever = get_retriever(settings)
    answer, docs = run_rag(body.message, retriever, settings)
    return ChatResponse(answer=answer, sources=_sources_from_docs(docs))


@router.post("/stream")
async def chat_stream(
    body: ChatRequest,
    settings: Settings = Depends(require_backend_config),
) -> StreamingResponse:
    retriever = get_retriever(settings)
    prompt = build_rag_prompt()
    llm = build_chat_llm(settings)

    async def event_stream() -> AsyncIterator[str]:
        docs = await asyncio.to_thread(retriever.invoke, body.message)
        sources = _sources_from_docs(docs)
        payload = json.dumps({"type": "sources", "sources": [s.model_dump() for s in sources]})
        yield f"data: {payload}\n\n"
        context = format_docs(docs)
        messages = prompt.format_messages(context=context, question=body.message)
        async for chunk in llm.astream(messages):
            token = getattr(chunk, "content", None) or ""
            if token:
                yield f"data: {json.dumps({'type': 'delta', 'delta': token})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
