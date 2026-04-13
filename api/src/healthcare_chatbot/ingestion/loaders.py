from pathlib import Path

import yaml
from langchain_core.documents import Document


def load_patient_file(path: Path) -> Document:
    """Load a markdown file with YAML frontmatter (patient_id, patient_name, source)."""
    text = path.read_text(encoding="utf-8")
    if not text.strip().startswith("---"):
        msg = f"Expected YAML frontmatter starting with --- in {path}"
        raise ValueError(msg)
    parts = text.split("---", 2)
    if len(parts) < 3:
        msg = f"Invalid frontmatter block in {path}"
        raise ValueError(msg)
    meta = yaml.safe_load(parts[1]) or {}
    body = parts[2].strip()
    patient_id = meta.get("patient_id")
    patient_name = meta.get("patient_name")
    if not patient_id or not patient_name:
        msg = f"patient_id and patient_name required in frontmatter: {path}"
        raise ValueError(msg)
    source = meta.get("source", path.name)
    return Document(
        page_content=body,
        metadata={
            "patient_id": str(patient_id),
            "patient_name": str(patient_name),
            "source": str(source),
        },
    )


def load_patient_documents(fixtures_dir: Path) -> list[Document]:
    """Load all `*.md` patient summaries from a directory."""
    paths = sorted(fixtures_dir.glob("*.md"))
    if not paths:
        msg = f"No .md files found under {fixtures_dir}"
        raise FileNotFoundError(msg)
    return [load_patient_file(p) for p in paths]
