from unittest.mock import patch

from fastapi.testclient import TestClient
from langchain_core.documents import Document

from healthcare_chatbot.main import app

client = TestClient(app)


@patch("healthcare_chatbot.routes.chat.get_retriever")
@patch("healthcare_chatbot.routes.chat.run_rag")
def test_chat_returns_answer_and_sources(mock_run, _mock_retriever):
    mock_run.return_value = (
        "John Doe has a peanut allergy (synthetic).",
        [
            Document(
                page_content="Allergies: peanut",
                metadata={"patient_id": "p-001", "patient_name": "John Doe", "source": "x"},
            )
        ],
    )
    response = client.post("/chat", json={"message": "What allergy does John Doe have?"})
    assert response.status_code == 200
    data = response.json()
    assert "peanut" in data["answer"].lower()
    assert len(data["sources"]) == 1
    assert data["sources"][0]["metadata"]["patient_id"] == "p-001"


def test_chat_validation_empty():
    response = client.post("/chat", json={"message": ""})
    assert response.status_code == 422
