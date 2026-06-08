"""
Builds the ChromaDB vector store from the raw corpus.
Loads .txt files from data/raw/, parses filename metadata, chunks with
RecursiveCharacterTextSplitter (1024 chars / 128 overlap), embeds with
all-MiniLM-L6-v2, and persists to chroma_db/.
"""

import re
from pathlib import Path

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
CHROMA_DIR = Path(__file__).parent.parent / "chroma_db"
COLLECTION_NAME = "upstart_rag"

CHUNK_SIZE = 1024
CHUNK_OVERLAP = 128

# 10-Q filing month → reporting quarter (calendar-year fiscal year)
_FILING_MONTH_TO_QUARTER = {2: "Q4", 5: "Q1", 8: "Q2", 11: "Q3"}


def parse_metadata(filename: str) -> dict:
    """Extract structured metadata from filename convention."""
    name = Path(filename).stem  # e.g. edgar_upst_2025_10q_2025-11-04

    if "10k" in name:
        doc_type = "10k"
    elif "10q" in name:
        doc_type = "10q"
    elif "earnings_press" in name:
        doc_type = "earnings_press"
    elif "8k" in name:
        doc_type = "8k"
    elif "transcript" in name:
        doc_type = "transcript"
    elif "reddit" in name:
        doc_type = "community"
    else:
        doc_type = "other"

    year_match = re.search(r"(\d{4})", name)
    year = int(year_match.group(1)) if year_match else 0

    # Prefer explicit q-label in filename; fall back to deriving from filing date month
    quarter_match = re.search(r"_(q[1-4])_?", name, re.I)
    if quarter_match:
        quarter = quarter_match.group(1).upper()
    elif doc_type == "10q":
        date_match = re.search(r"\d{4}-(\d{2})-\d{2}", name)
        if date_match:
            month = int(date_match.group(1))
            quarter = _FILING_MONTH_TO_QUARTER.get(month, "")
        else:
            quarter = ""
    else:
        quarter = ""

    return {
        "source": filename,
        "doc_type": doc_type,
        "year": year,
        "quarter": quarter,
    }


def load_documents() -> list[dict]:
    docs = []
    for path in sorted(RAW_DIR.glob("*.txt")):
        text = path.read_text(encoding="utf-8", errors="ignore").strip()
        if len(text) < 100:
            continue
        meta = parse_metadata(path.name)
        docs.append({"text": text, "metadata": meta, "filename": path.name})
    return docs


def chunk_documents(docs: list[dict]) -> list[dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = []
    for doc in docs:
        splits = splitter.split_text(doc["text"])
        for i, chunk_text in enumerate(splits):
            if len(chunk_text.strip()) < 50:
                continue
            meta = {**doc["metadata"], "chunk_index": i}
            chunks.append({"text": chunk_text, "metadata": meta})
    return chunks


def build_vector_store(chunks: list[dict]) -> None:
    print(f"Loading embedding model...")
    model = SentenceTransformer("all-MiniLM-L6-v2")

    print(f"Connecting to ChromaDB at {CHROMA_DIR}...")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    try:
        client.delete_collection(COLLECTION_NAME)
        print("  Deleted existing collection.")
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    print(f"Embedding {len(chunks)} chunks...")
    batch_size = 64
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        texts = [c["text"] for c in batch]
        embeddings = model.encode(texts, show_progress_bar=False).tolist()

        collection.add(
            ids=[f"chunk_{i + j}" for j in range(len(batch))],
            documents=texts,
            embeddings=embeddings,
            metadatas=[c["metadata"] for c in batch],
        )
        print(f"  {min(i + batch_size, len(chunks))}/{len(chunks)} chunks stored")

    print(f"\nDone. Collection '{COLLECTION_NAME}' has {collection.count()} chunks.")


def inspect_sample_chunks(chunks: list[dict], n: int = 5) -> None:
    print(f"\n--- Sample chunks (first {n}) ---")
    for chunk in chunks[:n]:
        meta = chunk["metadata"]
        print(f"\n[{meta['source']} | {meta['doc_type']} | {meta['year']} {meta['quarter']} | chunk {meta['chunk_index']}]")
        print(chunk["text"][:200].replace("\n", " "))
        print(f"  ({len(chunk['text'])} chars)")


if __name__ == "__main__":
    print("=== Upstart RAG Pipeline Build ===\n")

    print("Loading documents...")
    docs = load_documents()
    print(f"  Loaded {len(docs)} documents")

    print("\nChunking documents...")
    chunks = chunk_documents(docs)
    print(f"  Created {len(chunks)} chunks")

    print("\nBuilding vector store...")
    build_vector_store(chunks)
