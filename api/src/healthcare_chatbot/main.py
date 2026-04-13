"""FastAPI application entrypoint."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from healthcare_chatbot.config import get_settings
from healthcare_chatbot.routes.chat import router as chat_router
from healthcare_chatbot.routes.health import router as health_router
from healthcare_chatbot.routes.voice import router as voice_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Healthcare RAG Chatbot",
        description="Learning prototype over synthetic patient data. Not HIPAA-compliant.",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "error": "validation_error",
                "message": "Invalid request body.",
                "detail": exc.errors(),
            },
        )

    app.include_router(health_router)
    app.include_router(chat_router)
    app.include_router(voice_router)
    return app


app = create_app()
