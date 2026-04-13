from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class SourceItem(BaseModel):
    snippet: str
    metadata: dict


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceItem]


class ErrorResponse(BaseModel):
    error: str
    message: str
