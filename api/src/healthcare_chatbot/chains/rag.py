"""LCEL-style RAG: retrieve once, then prompt | chat model | string output.

Mirrors LangChain Pattern A (parallel context + question) by retrieving first,
then invoking a chain with `{context}` and `{question}` populated explicitly.
"""

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from healthcare_chatbot.config import Settings, get_settings
from healthcare_chatbot.providers.llm import get_chat_model
from healthcare_chatbot.retrieval.format_docs import format_docs

RAG_SYSTEM = """You are assisting with a **learning demo** using **synthetic patient records only**.

Rules:
- Answer using **only** the provided context. If the context does not contain the answer, say so.
- Do not invent clinical facts beyond the context.
- This is **not medical advice**. This system is **not** HIPAA-compliant or for real patient care.

Context:
{context}
"""


def build_chat_llm(settings: Settings | None = None) -> BaseChatModel:
    resolved = settings or get_settings()
    return get_chat_model(resolved)


def build_rag_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages(
        [
            ("system", RAG_SYSTEM),
            ("human", "{question}"),
        ]
    )


def build_generation_chain(settings: Settings | None = None) -> Runnable:
    """Returns prompt | llm | StrOutputParser() expecting `context` and `question` variables."""
    llm = build_chat_llm(settings)
    prompt = build_rag_prompt()
    return prompt | llm | StrOutputParser()


def run_rag(
    question: str,
    retriever,
    settings: Settings | None = None,
) -> tuple[str, list[Document]]:
    """Retrieve relevant chunks, format context, run generation; return answer and source docs."""
    docs: list[Document] = retriever.invoke(question)
    context = format_docs(docs)
    chain = build_generation_chain(settings)
    answer: str = chain.invoke({"context": context, "question": question})
    return answer, docs
