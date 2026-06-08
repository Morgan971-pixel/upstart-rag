"""
Retrieval-augmented generation pipeline for Upstart Holdings.
Provides cosine-similarity retrieval over a ChromaDB collection and
grounded answer generation via the Groq API.
"""

import os
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from groq import Groq
from sentence_transformers import SentenceTransformer

load_dotenv(Path(__file__).parent.parent / ".env")

CHROMA_DIR = Path(__file__).parent.parent / "chroma_db"
COLLECTION_NAME = "upstart_rag"
TOP_K = 5
REFUSAL_DISTANCE = 0.45  # cosine distance above this = out of scope

_model: SentenceTransformer | None = None
_collection = None
_groq_client: Groq | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def _get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        _collection = client.get_collection(COLLECTION_NAME)
    return _collection


def _get_groq() -> Groq:
    global _groq_client
    if _groq_client is None:
        _groq_client = Groq(api_key=os.environ["GROQ_API_KEY"])
    return _groq_client


def retrieve(question: str, top_k: int = TOP_K) -> list[dict]:
    """Return top-k chunks with text, metadata, and distance score."""
    model = _get_model()
    embedding = model.encode([question])[0].tolist()
    collection = _get_collection()

    results = collection.query(
        query_embeddings=[embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    chunks = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        chunks.append({"text": doc, "metadata": meta, "distance": dist})
    return chunks


SYSTEM_PROMPT = """You are a research assistant for Upstart Holdings (UPST).
Answer questions using ONLY the provided document excerpts.
For every claim you make, cite the source document in brackets like [source: filename].

IMPORTANT: In Upstart's domain, the word "model" is ambiguous:
- In investor/technology contexts, "model" refers to Upstart's AI/ML algorithm that predicts credit risk.
- In traditional lending contexts, "credit model" or "risk model" refers to conventional scoring frameworks (e.g., FICO).
When answering questions about Upstart's "model," use context clues to determine which meaning applies and be explicit about which one you mean.

If the context does not contain enough information to answer confidently, say:
"I don't have enough information in the available documents to answer this reliably."
Do not guess or hallucinate information not present in the context."""


def build_context(chunks: list[dict]) -> str:
    parts = []
    for i, chunk in enumerate(chunks, 1):
        meta = chunk["metadata"]
        label = f"{meta.get('source', 'unknown')} ({meta.get('doc_type', '')} {meta.get('year', '')} {meta.get('quarter', '')})"
        parts.append(f"[Excerpt {i} — {label}]\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


def query(question: str) -> dict:
    """
    Run the full RAG pipeline for a question.
    Returns: {answer, sources, chunks, closest_distance}
    """
    chunks = retrieve(question)

    if not chunks:
        return {
            "answer": "I don't have enough information in the available documents to answer this reliably.",
            "sources": [],
            "chunks": [],
            "closest_distance": 1.0,
        }

    # Refusal: reject if best match is too far, or mean distance is too high
    mean_dist = sum(c["distance"] for c in chunks) / len(chunks)
    if chunks[0]["distance"] > REFUSAL_DISTANCE or mean_dist > REFUSAL_DISTANCE * 1.3:
        return {
            "answer": "I don't have enough information in the available documents to answer this reliably.",
            "sources": [],
            "chunks": chunks,
            "closest_distance": chunks[0]["distance"],
        }

    context = build_context(chunks)
    client = _get_groq()

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {question}",
            },
        ],
        temperature=0.1,
        max_tokens=1024,
    )

    answer = response.choices[0].message.content
    # dict.fromkeys preserves insertion order and deduplicates
    sources = list(dict.fromkeys(c["metadata"].get("source", "") for c in chunks))

    return {
        "answer": answer,
        "sources": sources,
        "chunks": chunks,
        "closest_distance": chunks[0]["distance"],
    }
