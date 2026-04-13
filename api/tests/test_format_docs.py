from langchain_core.documents import Document

from healthcare_chatbot.retrieval.format_docs import format_docs


def test_format_docs_joins_with_separator():
    docs = [
        Document(page_content="a", metadata={}),
        Document(page_content="b", metadata={}),
    ]
    out = format_docs(docs)
    assert "---" in out
    assert "a" in out and "b" in out
