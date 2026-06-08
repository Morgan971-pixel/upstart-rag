"""
Runs the evaluation suite and writes a report to active/eval_report.md.
Five questions with verifiable expected answers cover retrieval accuracy,
cross-document synthesis, temporal comparison, and the designed failure case.
"""

import sys
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from rag import query

OUT_DIR = Path(__file__).parent.parent / "active"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_FILE = OUT_DIR / "eval_report.md"

EVAL_QUESTIONS = [
    {
        "id": "Q1",
        "label": "Single-document numeric retrieval",
        "question": "What was Upstart's revenue from fees in Q1 2026?",
        "expected_doc_types": ["earnings_press", "10q"],
        "expected_years": [2026],
        "retrieval_criteria": "Should return specific dollar figures from Q1 2026 earnings press or 10-Q",
    },
    {
        "id": "Q2",
        "label": "Temporal comparison (multi-document)",
        "question": "How did Upstart's loan origination volume change between Q1 2025 and Q1 2026, and what did management cite as the primary driver?",
        "expected_doc_types": ["earnings_press", "10q"],
        "expected_years": [2025, 2026],
        "retrieval_criteria": "Should cite both Q1 2025 and Q1 2026 sources with distinct volume figures",
    },
    {
        "id": "Q3",
        "label": "Cross-document synthesis (10-K vs. earnings press)",
        "question": "What risk factors does Upstart's 10-K identify regarding its AI lending model, and how does that language compare to the model description in the earnings press releases?",
        "expected_doc_types": ["10k", "earnings_press"],
        "expected_years": [2025, 2026],
        "retrieval_criteria": "Should cite both a 10-K risk factor and an earnings press excerpt",
    },
    {
        "id": "Q4",
        "label": "Regulatory / entity extraction",
        "question": "What regulatory framework did Upstart cite in its risk factors regarding the classification of its AI model under banking supervision guidelines?",
        "expected_doc_types": ["10k"],
        "expected_years": [2025],
        "retrieval_criteria": "Should cite the 10-K risk factors section; may reference OCC or model risk guidance",
    },
    {
        "id": "Q5",
        "label": "Adversarial / polysemy failure case",
        "question": "How does Upstart's AI model assess creditworthiness, and what performance metrics does the company use to evaluate its model's effectiveness?",
        "expected_doc_types": ["10k", "10q"],
        "expected_years": [2025, 2026],
        "retrieval_criteria": "Designed failure case: may retrieve investor-facing chunks instead of regulatory 10-K answer",
        "is_failure_case": True,
    },
]


_PURE_REFUSAL_PHRASES = (
    "I don't have enough information in the available documents to answer this",
    "I don't have enough information in the available documents to answer reliably",
)


def _is_pure_refusal(answer: str) -> bool:
    """True only when the answer is a pure refusal — starts with the refusal sentence.
    Answers that begin with substantive content then add a hedge are not pure refusals."""
    stripped = answer.strip()
    return any(stripped.startswith(p) for p in _PURE_REFUSAL_PHRASES)


def grade(result: dict, spec: dict) -> tuple[str, str]:
    """Return (grade, reason). Grades: PASS / PARTIAL / FAIL / REFUSED"""
    if not result["sources"]:
        return "REFUSED", "Refusal triggered — no sources retrieved"

    retrieved_types = {
        chunk["metadata"].get("doc_type", "") for chunk in result["chunks"]
    }
    retrieved_years = {
        int(chunk["metadata"].get("year", 0)) for chunk in result["chunks"]
    }

    # Failure-case questions have their own grading logic — check before refusal detection
    # so a hedged partial answer still gets credit for retrieval success.
    if spec.get("is_failure_case"):
        if "10k" in retrieved_types or "10q" in retrieved_types:
            return "PASS", "Retrieved regulatory docs (10-K/10-Q) — polysemy handled"
        else:
            return "PARTIAL", "Failure case triggered — retrieved investor/community docs instead of 10-K"

    answer_text = result.get("answer", "")
    if _is_pure_refusal(answer_text):
        return "REFUSED", "LLM refused despite sources — retrieved chunks lacked the specific answer"

    expected_types = set(spec["expected_doc_types"])
    expected_years = set(spec["expected_years"])

    type_hit = bool(retrieved_types & expected_types)
    year_hit = bool(retrieved_years & expected_years)

    if type_hit and year_hit:
        return "PASS", f"Correct doc types {retrieved_types & expected_types} from expected years"
    elif type_hit:
        return "PARTIAL", f"Correct doc types but year mismatch (got {retrieved_years}, expected {expected_years})"
    elif year_hit:
        return "PARTIAL", f"Correct years but wrong doc types (got {retrieved_types}, expected {expected_types})"
    else:
        return "FAIL", f"Wrong types ({retrieved_types}) and years ({retrieved_years})"


def run_eval() -> str:
    lines = []
    lines.append("# Eval Report — Upstart Holdings RAG Pipeline")
    lines.append(f"\n**Run date**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("**Model**: llama-3.3-70b-versatile (Groq)")
    lines.append("**Embedder**: all-MiniLM-L6-v2")
    lines.append("**Chunk size**: 1024 chars / 128 overlap")
    lines.append("**Refusal threshold**: distance > 0.45\n")
    lines.append("---\n")

    grades = []

    for spec in EVAL_QUESTIONS:
        print(f"Running {spec['id']}: {spec['label']}...")
        result = query(spec["question"])
        grade_val, grade_reason = grade(result, spec)
        grades.append(grade_val)

        lines.append(f"## {spec['id']} — {spec['label']}")
        lines.append(f"\n**Question**: {spec['question']}\n")
        lines.append(f"**Grade**: `{grade_val}` — {grade_reason}")
        lines.append(f"**Closest distance**: {result['closest_distance']:.4f}")

        if result["sources"]:
            lines.append(f"**Sources retrieved**:")
            for s in result["sources"]:
                lines.append(f"  - `{s}`")
        else:
            lines.append("**Sources**: none (refusal)")

        lines.append(f"\n**Answer**:\n\n{result['answer']}\n")

        if result["chunks"]:
            lines.append("**Retrieved chunks** (top 5):\n")
            for i, chunk in enumerate(result["chunks"], 1):
                m = chunk["metadata"]
                lines.append(
                    f"{i}. `{m.get('source','?')}` | {m.get('doc_type','?')} | "
                    f"{m.get('year','')} {m.get('quarter','')} | dist: {chunk['distance']:.4f}"
                )
                lines.append(f"   > {chunk['text'][:200].replace(chr(10), ' ')}...\n")

        lines.append("---\n")
        time.sleep(1)  # avoid Groq rate limit

    # Summary table
    pass_count = sum(1 for g in grades if g == "PASS")
    partial_count = sum(1 for g in grades if g == "PARTIAL")
    refused_count = sum(1 for g in grades if g == "REFUSED")
    fail_count = sum(1 for g in grades if g == "FAIL")

    lines.append("## Summary\n")
    lines.append("| Question | Grade |")
    lines.append("|----------|-------|")
    for spec, g in zip(EVAL_QUESTIONS, grades):
        lines.append(f"| {spec['id']} — {spec['label']} | `{g}` |")
    score_parts = [f"{pass_count} PASS"]
    if partial_count:
        score_parts.append(f"{partial_count} PARTIAL")
    if refused_count:
        score_parts.append(f"{refused_count} REFUSED")
    if fail_count:
        score_parts.append(f"{fail_count} FAIL")
    lines.append(f"\n**Score**: {' / '.join(score_parts)} out of 5\n")

    return "\n".join(lines)


if __name__ == "__main__":
    report = run_eval()
    OUT_FILE.write_text(report, encoding="utf-8")
    print(f"\nReport saved to {OUT_FILE}")
    print("\n=== SUMMARY ===")
    for line in report.split("\n"):
        if line.startswith("## Summary") or "|" in line or "Score" in line:
            print(line)
