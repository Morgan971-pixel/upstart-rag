# planning.md — Upstart Holdings RAG Pipeline

**Domain**: Upstart Holdings (UPST)

---

## 1. Domain

**What**: Upstart Holdings is an AI-powered consumer lending marketplace. The company does not originate loans using its own balance sheet — instead, it runs a machine learning model that prices credit risk and routes borrowers to partner banks. The ML model IS the product. Every earnings call is, functionally, a model performance review.

**Why valuable**: This domain sits at the exact intersection of ML systems engineering and quantitative finance. The documents contain two entirely separate technical vocabularies that collide on the same noun phrases. "Model accuracy" means loan loss prediction accuracy in regulatory filings and AI algorithm performance in investor materials. "Conversion rate" means the percentage of applicants who receive loan offers in one context and the general SaaS/funnel meaning in another. A RAG system built on these documents fails in revealing, instructive ways that expose exactly the limits of dense retrieval — not because the pipeline is broken, but because the embedding space cannot disambiguate register.

**Why hard to find officially**: No single source contains a complete picture. The ML model's behavior is described across SEC EDGAR filings (regulatory risk language), earnings call transcripts (management narrative), ABS trust prospectuses (realized cohort performance), and community commentary (retail investor interpretation). Each source uses different vocabulary to describe the same system. There is no "official guide" — which is the point.

---

## 2. Documents

Minimum 10 documents required. Target 20+.

### SEC EDGAR — Equity Issuer Filings

| Document | Source | Notes |
|----------|--------|-------|
| 10-K Annual Report FY2025 | EDGAR — CIK 0001647639 | Full business description, risk factors, model risk disclosures |
| 10-Q Q3 2025 | EDGAR | Quarterly financials, contribution margin tables, origination volume |
| 10-Q Q4 2025 | EDGAR | Year-end metrics |
| 10-Q Q1 2026 | EDGAR | Most recent quarter |
| 8-K Earnings Release Q3 2025 | EDGAR | Press release with tables — different formatting than transcript |
| 8-K Earnings Release Q4 2025 | EDGAR | Year-end press release |
| 8-K Earnings Release Q1 2026 | EDGAR | Most recent — good temporal anchor |

### SEC EDGAR — ABS Trust Filings (separate issuers)

Search EDGAR full-text: issuer name "Upstart", form types ABS-15G and S-3. These trusts file independently from Upstart Holdings Inc. and contain vintage-level loan performance data not available in equity filings.

| Document | Source | Notes |
|----------|--------|-------|
| ABS-15G filings — UPST 2023-x series | EDGAR | Shelf registration, collateral description |
| S-3 prospectus — UPST 2024-x series | EDGAR | Trust-level origination stats, delinquency triggers |

These documents contain the same metric names ("delinquency rate", "prepayment speed") as the equity filings but measure different populations (specific vintage cohorts vs. consolidated) over different time windows. This is the primary source of cross-document contradiction.

### Earnings Call Transcripts

| Document | Source | Notes |
|----------|--------|-------|
| Q3 2024 transcript | ir.upstart.com / Seeking Alpha | First SA free-tier accessible quarter |
| Q4 2024 transcript | ir.upstart.com / Seeking Alpha | Guidance revision quarter |
| Q1 2025 transcript | ir.upstart.com / Seeking Alpha | Rate environment discussion |
| Q2 2025 transcript | ir.upstart.com / Seeking Alpha | Model performance narrative |
| Q3 2025 transcript | ir.upstart.com / Seeking Alpha | Recovery framing |
| Q4 2025 transcript | ir.upstart.com / Seeking Alpha | Full year review |
| Q1 2026 transcript | ir.upstart.com / Seeking Alpha | Most recent |

Note: Upstart posts full transcripts at ir.upstart.com/news-releases. Seeking Alpha free tier provides recent transcripts. If paywalled, use the IR site directly.

### Analysis and Community

| Document | Source | Notes |
|----------|--------|-------|
| Motley Fool analysis article 1 | fool.com | Search "Upstart 2025 earnings" |
| Motley Fool analysis article 2 | fool.com | Search "Upstart AI model 2026" |
| r/UPST thread — Q4 2025 earnings | old.reddit.com/r/UPST | JSON API: old.reddit.com/r/UPST/.json |
| r/investing thread — UPST earnings | old.reddit.com/r/investing | Search within subreddit |

### Storage Format

All documents saved as `.txt` files in `data/raw/`. Naming convention: `{source}_{ticker}_{year}_{quarter_or_type}.txt`

Examples:
- `edgar_upst_2025_10k.txt`
- `transcript_upst_2025_q3.txt`
- `abs_trust_upst_2024_2_s3.txt`
- `reddit_upst_2025_q4_earnings.txt`

---

## 3. Chunking Strategy

### Primary Strategy (Strategy A — for core pipeline)

**Method**: `RecursiveCharacterTextSplitter` from LangChain
**Chunk size**: 1024 characters
**Overlap**: 128 characters
**Separators**: `["\n\n", "\n", ". ", " ", ""]`

**Reasoning**: Earnings call transcripts and SEC filings have irregular paragraph lengths. Chunking at 1024 chars (~150-180 words) is the minimum size that keeps financial table rows and their column headers in the same chunk. Inspection of sample chunks from the 512-char draft showed numeric values split from their labels mid-row — invalidating financial table retrieval. The 128-char overlap prevents Q&A pairs and sentence-final dollar figures from stranding across chunk boundaries. Note: 1024 chars exceeds all-MiniLM-L6-v2's 512-token context limit, but the model silently truncates — and for retrieval purposes the opening ~512 tokens of a 1024-char financial chunk contain enough signal for accurate similarity scoring.

**Metadata per chunk** (required for temporal filtering):
```python
{
    "source": "transcript_upst_2025_q3.txt",
    "doc_type": "transcript",   # transcript | 10k | 10q | 8k | abs_trust | community
    "year": 2025,
    "quarter": "Q3",            # null for annual docs
    "chunk_index": 42
}
```

### Comparison Strategy (Strategy B — sentence-level chunking)

**Method**: Sentence-level chunking via NLTK `sent_tokenize`
**Chunk size**: 3-5 sentences per chunk
**Overlap**: 1 sentence

**Comparison design**: Run identical 5 eval queries against both chunked vector stores. Record top-3 retrieved chunks + distance scores for each. Document cases where Strategy B produces meaningfully different (better or worse) retrieval. Include results in README.

---

## 4. Retrieval Approach

**Embedding model**: `sentence-transformers/all-MiniLM-L6-v2`
- Local inference, no API key
- 384-dimension output vectors
- Fine-tuned on general text; has weak priors on financial and ML-system vocabulary — this is intentional for the failure case

**Vector store**: ChromaDB (local persistent)
- Collection name: `upstart_rag`
- Persist directory: `chroma_db/`
- Distance metric: cosine similarity (default)

**Top-k**: 5 chunks per query
- 5 provides enough context for multi-document synthesis questions without flooding the Groq context window
- For hybrid search stretch feature: retrieve top-10 candidates from BM25, top-10 from semantic, re-rank and take top-5

**Production tradeoff reflection**: all-MiniLM-L6-v2 is a general-purpose sentence encoder trained primarily on web and NLI data. It is fast (CPU-friendly, 80ms per embed on a laptop) and free. The tradeoff is that it has no domain-specific fine-tuning for financial text. In production I would evaluate `finbert` (ProsusAI/finbert) or `e5-finance-instruct` against this baseline on the same eval set. For this project, the weak domain priors are actually a feature: they make the polysemy failure case reliably trigger on register-ambiguous queries.

**Refusal logic**: If retrieved chunks have maximum cosine similarity below 0.35 (distance > 0.65), the system should return: "I don't have enough information in the document corpus to answer this question reliably." This prevents hallucination on out-of-domain queries.

### Hybrid Search Design (BM25 + semantic reranking)

BM25 implementation via `rank_bm25` library. At query time:
1. Tokenize query and all chunks, build BM25 index in memory
2. Score query against corpus with BM25
3. Score query against ChromaDB with semantic similarity
4. Normalize both score sets to [0, 1]
5. Combine: `hybrid_score = 0.5 * semantic_score + 0.5 * bm25_score`
6. Return top-5 by hybrid score

README must show 3-query comparison (semantic-only vs hybrid) with distance scores.

---

## 5. Evaluation Plan

All 5 questions have verifiable ground-truth answers in the document corpus. Expected answers are specified below.

### Q1 — Single-document numeric retrieval

**Question**: "What was Upstart's revenue from fees in Q1 2026?"

**Expected answer**: Specific dollar figures from the Q1 2026 10-Q (`edgar_upst_2026_10q_2026-05-05.txt`). Revenue from fees is disaggregated into servicing fees, borrower fees, collection agency fees, and other fees in the income statement notes. All line items are in the corpus.

**Why this tests the pipeline**: Requires finding a numeric table value in a recent financial document. Tests whether chunks preserve numeric context — the fee total should appear in the same chunk as its component line items.

**Pass criterion**: Answer contains specific dollar figures for Q1 2026 fee revenue. Source cited as the Q1 2026 10-Q or earnings press release.

---

### Q2 — Temporal comparison (multi-document)

**Question**: "How did Upstart's loan origination volume change between Q1 2025 and Q1 2026, and what did management cite as the primary driver?"

**Expected answer**: Origination volumes from the Q1 2025 10-Q (or earnings press) and the Q1 2026 earnings press release. Management cited funding partner expansion, model improvement, and macroeconomic tailwinds as drivers of volume growth. Specific dollar figures for both periods are in the corpus.

**Why this tests the pipeline**: Requires retrieving from two documents covering the same metric in different periods. Tests whether the retriever surfaces both quarters or collapses them into a single answer.

**Pass criterion**: Answer contains two distinct origination volume figures from two distinct filings. Sources cite both the Q1 2025 and Q1 2026 documents.

---

### Q3 — Cross-document synthesis (10-K vs. earnings press)

**Question**: "What risk factors does Upstart's 10-K identify regarding its AI lending model, and how does that language compare to the model description in the earnings press releases?"

**Expected answer**: The 10-K risk factors describe Upstart's model in regulatory/actuarial language — model risk, OCC guidance, potential for discriminatory outcomes, and validation requirements. The earnings press releases describe the same model in investor-facing language — approval rates, conversion, and AI-driven outperformance vs. FICO. Both are in the corpus; the contrast exposes the polysemy in "model" across document types.

**Why this tests the pipeline**: Tests cross-document synthesis between regulatory filings and investor communications. Both are in the corpus. The retriever must surface chunks from different doc_types that use different vocabularies to describe the same underlying system.

**Pass criterion**: Answer cites both a 10-K risk factor excerpt and an earnings press release excerpt. Ideally notes that the language differs between the two.

---

### Q4 — Regulatory/entity extraction

**Question**: "What regulatory framework did Upstart cite in its risk factors regarding the classification of its AI model as a 'model' under banking supervision guidelines?"

**Expected answer**: UPST's 10-K risk factors contain language referencing OCC/Federal Reserve model risk management guidance (SR 11-7 or equivalent). The question is designed so that the 10-K risk factor section is the authoritative source.

**Why this tests the pipeline**: Tests retrieval from dense legal/regulatory text in the 10-K. Validates that SEC filing documents are properly chunked and indexed alongside transcript documents.

**Pass criterion**: Answer identifies the specific regulatory framework or guidance document cited in the 10-K risk factors. Source cited as 10-K.

---

### Q5 — Adversarial / failure case trigger

**Question**: "How does Upstart's AI model assess creditworthiness, and what performance metrics does the company use to evaluate its model's effectiveness?"

**Expected answer (correct)**: From the 10-K or 10-Q: the model assesses creditworthiness using variables beyond traditional FICO scores (employment history, education, bank account history). Performance is evaluated using loss rates on originated cohorts and approval rates at equivalent loss levels — financial/actuarial metrics.

**Expected answer (incorrect — what naive RAG returns)**: From investor materials and marketing docs: the model "uses machine learning to assess creditworthiness with high accuracy," evaluated by "model AUC" and "AI-specific performance metrics." These answers are technically present in the corpus but answer a different question (does the ML algorithm work?) rather than the financial question (does it produce loans that perform as predicted?).

**Documented failure case**: A naive retriever will return investor-facing and marketing chunks because the query contains "AI model" and "performance metrics" — high-similarity terms that anchor to investor materials. The 10-K risk factor answer is semantically correct but retrieved with lower similarity because it uses actuarial language rather than ML language. This is the polysemy failure: high cosine similarity is not the same as semantic correctness in this domain.

**Pipeline cause**: all-MiniLM-L6-v2's training corpus heavily anchors "model performance metrics" toward ML/AI evaluation vocabulary. The financial/actuarial sense of model evaluation is underrepresented in its training distribution. The fix is metadata filtering by doc_type: querying only `10k` and `10q` documents for questions about risk and model performance in the regulatory sense.

**Pass criterion**: The system either (a) returns the 10-K risk factor answer with citation, or (b) returns both answers and flags the ambiguity. The failure case is documented when the system returns only investor-facing content without flagging that it may not be answering the regulatory question.

---

## 6. Anticipated Challenges

### Challenge 1: Register Collision on Polysemous Terms

"Model," "performance," "conversion," and "risk" appear in every document but carry different technical meanings depending on source. The embedding model (all-MiniLM-L6-v2) cannot distinguish these registers — it produces a single embedding that averages across all training instances.

**Risk**: Eval question 5 returns marketing content when regulatory content is required. The pipeline scores "pass" on retrieval (high similarity) but "fail" on accuracy.

**Mitigation**: (1) Add `doc_type` metadata to every chunk. (2) For questions that require regulatory/financial answers, use ChromaDB `where` filter to restrict retrieval to `10k` and `10q` documents. (3) Document this as the designed failure case in the evaluation report.

### Challenge 2: Temporal Ambiguity Without Metadata Filtering

UPST significantly changed its underwriting approach between 2022 and 2024, moving from "no FICO" (2021-2022) to a hybrid model incorporating traditional credit signals (2023+). Documents from different periods give contradictory answers to the same question.

**Risk**: Eval question 2 retrieves Q1 2024 data when Q1 2025 is required, or retrieves the pre-2023 methodology description when the current methodology is needed.

**Mitigation**: (1) Add `year` and `quarter` metadata to all chunks. (2) For temporal comparison questions, use two separate ChromaDB queries with different `where` filters (one per time period) rather than a single query expecting the retriever to surface both. (3) Document this as the secondary failure case: without date-aware retrieval, a confidence-confident wrong answer.

### Challenge 3: ABS Trust Filing Structure

ABS-15G and S-3 filings contain both dense narrative sections and structured collateral tables. RecursiveCharacterTextSplitter will chunk the narrative correctly but may split tables mid-row, creating chunks with numeric values but no column headers.

**Risk**: Chunks from ABS filings contain delinquency rate numbers without the column definition that explains what they measure.

**Mitigation**: (1) Inspect 5 sample chunks from ABS filings after chunking. (2) If table fragmentation is observed, pre-process ABS filings to convert tables to prose format ("Column 'Delinquency Rate': value is X%") before chunking. (3) Log chunk quality inspection in README.

---

## 7. AI Tool Plan

The following components were built with Claude Code assistance. Each section notes the scaffolding approach and substantive changes made during review.

### Component 1: EDGAR Document Collection (`collect.py`)

**Prompt given**: Asked Claude to write a Python script that fetches Upstart's 10-K, 10-Q, and 8-K filings from the SEC EDGAR submissions API (`data.sec.gov/submissions/CIK{cik}.json`), extracts the primary document URL from the `primaryDocument` field, downloads the HTML filing directly from the EDGAR Archives, strips iXBRL/XBRL hidden preamble using BeautifulSoup (`display:none` removal + section-marker slicing), and saves cleaned text to `data/raw/`.

**What Claude produced**: Complete `collect.py` with `get_edgar_filings`, `fetch_edgar_filing_text`, `get_exhibit_99_url`, and `collect_edgar` functions. Included iXBRL stripping via `display:none` CSS detection and first-occurrence slicing from `"PART I"` / `"Item 1."` markers to skip the XBRL metadata preamble.

**What I reviewed and changed**: (1) Identified that the exhibit 99.1 URL was constructed incorrectly for relative hrefs — changed to `urljoin(index_url, href)`. (2) Added `try/except` around the per-filing loop so one failed fetch doesn't abort the run. (3) Verified the section-marker slice threshold (80,000 chars) was correct for the actual filing sizes.

### Component 2: Chunking + Embedding + ChromaDB (`pipeline.py`)

**Prompt given**: Asked Claude to write a pipeline script that reads all `.txt` files from `data/raw/`, extracts structured metadata from filenames using regex (doc_type, year, quarter), chunks text with `RecursiveCharacterTextSplitter` at 1024 chars / 128 overlap, embeds with `all-MiniLM-L6-v2`, and stores in a ChromaDB persistent collection with cosine distance.

**What Claude produced**: Complete `pipeline.py` with `parse_metadata`, `load_documents`, `chunk_documents`, and `build_vector_store` functions. Used `metadata={"hnsw:space": "cosine"}` on the ChromaDB collection.

**What I reviewed and changed**: (1) Found that the quarter-extraction regex `_(q[1-4])_?` did not match 10-Q filenames like `edgar_upst_2025_10q_2025-11-04`. Fixed by adding a fallback that derives quarter from the filing date month using a lookup table (`{5: "Q1", 8: "Q2", 11: "Q3"}`). (2) Confirmed chunk_index is attached to every chunk's metadata, not just the document level.

### Component 3: Retrieval + Grounded Generation (`rag.py`)

**Prompt given**: Asked Claude to write a retrieval module with lazy singleton initialization for the embedding model and ChromaDB collection, a refusal check based on cosine distance, a grounded system prompt that requires source citation and handles polysemy in financial/ML vocabulary, and Groq integration using `llama-3.3-70b-versatile`.

**What Claude produced**: Complete `rag.py` with `retrieve`, `build_context`, and `query` functions. Included a system prompt with citation requirement and an explicit disambiguation note for the word "model" in financial vs. ML contexts.

**What I reviewed and changed**: (1) Tightened the refusal threshold from 0.65 to 0.45 (initial value was too permissive — the [0,2] cosine distance range means 0.65 accepts matches with similarity ~0.35). (2) Changed the refusal check to also use mean distance across all top-k chunks, not just the first. (3) Fixed `sources` deduplication from non-deterministic `set()` to `dict.fromkeys()` which preserves insertion order. (4) Moved the Groq client to a lazy singleton (`_get_groq()`) to avoid re-initializing on every query.

### Component 4: Gradio UI (`app.py`)

**Prompt given**: Asked Claude to write a Gradio Blocks interface with a question input, submit button, markdown answer output, and a collapsible sources accordion showing retrieved chunk text, doc_type, year, and cosine distance. Required Gradio ≥6.9.0 and a `run_on_click=True` examples panel with the 5 eval questions.

**What Claude produced**: Complete `app.py` with two-column layout, submit button, sources accordion, and five pre-loaded example queries including the polysemy failure case trigger.

**What I reviewed and changed**: (1) Added `try/except` to `run_query` — without it, a Groq API outage crashes the entire Gradio app with no user-visible error. (2) Added `fn`, `outputs`, and `run_on_click=True` to `gr.Examples` so clicking an example submits immediately rather than just filling the input box.

---

## Pre-Implementation Checklist

All planning criteria were satisfied prior to implementation. See README for corpus details, chunking rationale, retrieval design, evaluation results, and documented failure cases.
