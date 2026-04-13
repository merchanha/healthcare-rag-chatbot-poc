from pathlib import Path

from healthcare_chatbot.ingestion.loaders import load_patient_documents

FIXTURES = Path(__file__).parent / "fixtures" / "patients"


def test_load_patient_documents_sample():
    docs = load_patient_documents(FIXTURES)
    assert len(docs) >= 1
    d0 = docs[0]
    assert "patient_id" in d0.metadata
    assert "patient_name" in d0.metadata
    assert d0.page_content.strip()
