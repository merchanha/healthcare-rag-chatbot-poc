"""CLI: ingest fixture patient documents into Pinecone or Chroma (see RAG_BACKEND)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import RateLimitError

from healthcare_chatbot.config import Settings
from healthcare_chatbot.ingestion.loaders import load_patient_documents
from healthcare_chatbot.providers.embeddings import get_embeddings


def _ingest_cloud(settings: Settings, splits: list[Document]) -> None:
    embeddings = get_embeddings(settings)
    try:
        PineconeVectorStore.from_documents(
            splits,
            embeddings,
            index_name=settings.pinecone_index_name,
            pinecone_api_key=settings.pinecone_api_key,
        )
    except RateLimitError as e:
        print(
            "OpenAI embeddings failed (HTTP 429).\n"
            "  • If the error says insufficient_quota: add billing / credits in the "
            "OpenAI dashboard (https://platform.openai.com/account/billing).\n"
            "  • Free-tier or expired trial keys often hit this during embed_documents.\n"
            "  • Confirm OPENAI_API_KEY is the key you intend to use.\n"
            "  • Or set RAG_BACKEND=local and use Ollama + Chroma (see README).\n"
            f"Original error: {e}",
            file=sys.stderr,
        )
        sys.exit(1)
    except ValueError as e:
        err = str(e).lower()
        if "index" in err or "pinecone" in err:
            print(
                "Pinecone error — common fixes:\n"
                "  1. In the Pinecone console, create an index before ingesting.\n"
                "     Use dimension 1536 and cosine (for text-embedding-3-small).\n"
                "  2. Set PINECONE_INDEX_NAME in .env to that index name exactly.\n"
                "  3. Use an API key from the same Pinecone project as the index.\n"
                f"Original error: {e}",
                file=sys.stderr,
            )
            sys.exit(1)
        raise


def _ingest_local(settings: Settings, splits: list[Document]) -> None:
    embeddings = get_embeddings(settings)
    path = Path(settings.chroma_persist_directory)
    path.mkdir(parents=True, exist_ok=True)
    Chroma.from_documents(
        splits,
        embedding=embeddings,
        persist_directory=str(path.resolve()),
        collection_name=settings.chroma_collection_name,
    )


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Load fixtures, chunk, embed, upsert to Pinecone (cloud) or Chroma (local).",
    )
    parser.add_argument(
        "--fixtures-dir",
        type=Path,
        default=Path("tests/fixtures/patients"),
        help="Directory containing patient .md files (default: tests/fixtures/patients)",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=500,
        help="Character chunk size for RecursiveCharacterTextSplitter",
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=80,
        help="Overlap between chunks",
    )
    args = parser.parse_args()
    settings = Settings()

    if settings.rag_backend == "cloud":
        if not settings.openai_api_key:
            print("Error: OPENAI_API_KEY is not set (or set RAG_BACKEND=local).", file=sys.stderr)
            sys.exit(1)
        if not settings.pinecone_api_key:
            print(
                "Error: PINECONE_API_KEY is not set (or set RAG_BACKEND=local).",
                file=sys.stderr,
            )
            sys.exit(1)
    else:
        print(
            "Using local backend (Ollama embeddings + Chroma). "
            "Ensure `ollama serve` is running and models are pulled.",
            file=sys.stderr,
        )

    fixtures_dir = args.fixtures_dir
    if not fixtures_dir.is_dir():
        print(f"Error: fixtures directory not found: {fixtures_dir}", file=sys.stderr)
        sys.exit(1)

    documents = load_patient_documents(fixtures_dir)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        add_start_index=True,
    )
    splits = splitter.split_documents(documents)

    for i, doc in enumerate(splits):
        pid = doc.metadata.get("patient_id", "unknown")
        doc.metadata["chunk_index"] = i
        doc.id = f"{pid}-{i}"

    if settings.rag_backend == "cloud":
        _ingest_cloud(settings, splits)
        target = f"Pinecone index '{settings.pinecone_index_name}'"
    else:
        _ingest_local(settings, splits)
        target = (
            f"Chroma at '{Path(settings.chroma_persist_directory).resolve()}' "
            f"(collection '{settings.chroma_collection_name}')"
        )

    n_chunks, n_docs = len(splits), len(documents)
    print(f"Ingested {n_chunks} chunk(s) from {n_docs} document(s) into {target}.")


if __name__ == "__main__":
    main()
