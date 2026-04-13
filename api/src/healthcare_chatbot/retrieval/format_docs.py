from langchain_core.documents import Document


def format_docs(documents: list[Document]) -> str:
    """Join retrieved chunks into a single context string for the prompt."""
    return "\n\n---\n\n".join(doc.page_content for doc in documents)
