# The Unofficial Guide to Upstart Holdings (UPST)

A domain-specific RAG pipeline for financial document analysis, built over Upstart Holdings SEC filings and investor community content.

---

## What It Does

Ask a question about Upstart Holdings. The system retrieves the most relevant chunks from a corpus of SEC filings and Reddit discussions, then asks Groq's `llama-3.3-70b-versatile` to answer using only that retrieved context — with mandatory source citations and a refusal when the corpus does not have enough information.

```
Question
  → embed with all-MiniLM-L6-v2
  → ChromaDB cosine search (top 5 chunks)
  → Groq LLM with grounded system prompt
  → cited answer or explicit refusal
```

---

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env  # add GROQ_API_KEY
python src/collect.py    # collect SEC EDGAR documents
python src/pipeline.py   # build ChromaDB vector store
python src/app.py        # launch Gradio UI at localhost:7860
```

---

## Corpus

69 documents, ~680,000 words total. All stored as `.txt` in `data/raw/`. Full coverage from IPO (Dec 2020) through Q1 2026.

| Category | Count | Documents | Source |
|----------|-------|-----------|--------|
| 10-K Annual Reports | 6 | FY2020–FY2025 | [SEC EDGAR CIK 1647639](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001647639&type=10-K) |
| 10-Q Quarterly Reports | 16 | Q1 2021 through Q1 2026 | [SEC EDGAR CIK 1647639](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001647639&type=10-Q) |
| IR Quarterly Earnings Releases | 22 | Q4 2020 through Q1 2026 | [SEC EDGAR 8-K EX-99.1](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001647639&type=8-K) |
| Earnings Press Releases | 6 | Selected quarters 2021–2026 | SEC EDGAR Archives |
| Reddit community threads | 9 | r/wallstreetbets, r/stocks, r/investing | [Reddit search](https://www.reddit.com/r/investing/search/?q=upstart) |
| Other | 10 | Additional earnings and transcript files | Various |

**Why this corpus is hard**: Upstart's documents use the same words to mean different things across filing types. "Model" means the ML credit-risk algorithm in investor materials and "model" means a regulated financial model in 10-K risk factors — two different definitions subject to different evaluation frameworks. "Performance" means loan loss rates in 10-Qs and AI algorithm accuracy in press releases. Dense retrieval on these documents fails in revealing, instructive ways.

**Why no ABS trust filings**: The SEC EDGAR search for Upstart-named ABS-15G and S-3 trust filings returned issuers not linked to the Upstart Holdings CIK. These were excluded rather than include incorrectly sourced documents.

---

## Sample Chunks

Five representative chunks from the corpus, one per document type.

**Chunk 1** — `edgar_upst_2025_10q_2025-05-06.txt` | 10-Q | 2025 Q1
> We consider credit performance of Upstart-powered loans to be one of the most important measures of the effectiveness of our AI models. However, credit performance is impacted by multiple factors, including factors that our models do not predict, such as macroeconomic conditions. If our AI models do not accurately reflect the impact of economic conditions on borrowers' credit risk in a timely manner, the performance of Upstart-powered loans may be worse than anticipated.

**Chunk 2** — `edgar_upst_2023_10k_2023-02-16.txt` | 10-K | FY2022
> Our AI models have not yet been extensively tested during down-cycle economic conditions. If our AI models do not, or are perceived not to, accurately reflect a borrower's credit risk in such economic conditions, the performance of Upstart-powered loans may be worse than anticipated and our AI models may be perceived as ineffective.

**Chunk 3** — `edgar_upst_2021_8k_2021-03-17.txt` | 8-K | Q4 2020
> Upstart Holdings, Inc. (NASDAQ: UPST), a leading artificial intelligence (AI) lending platform, today announced financial results for its fourth quarter and fiscal year ended December 31, 2020. Total revenue of $86.7 million increased 39% year-over-year. Bank partners funded 123,396 loans totaling $1.5 billion across the Upstart platform during the quarter.

**Chunk 4** — `edgar_upst_2025_earnings_press_q1.txt` | Earnings Press | 2025 Q1
> Upstart Holdings, Inc. (NASDAQ: UPST), the leading artificial intelligence (AI) lending marketplace, today announced financial results for the quarter ended March 31, 2025. "With an unparalleled pace of innovation in our core personal loan product and strong execution across our newer products, Upstart delivered a strong start to 2025," said Dave Girouard, co-founder and CEO of Upstart.

**Chunk 5** — `reddit_investing_upst_search.txt` | Community | r/investing
> "Upstart is a great example of a company that rode AI hype but their actual loan performance during 2022 showed the model wasn't as good as advertised in a rising rate environment. The issue is their lending partners pulled back hard when defaults started ticking up. The real test for any AI lending platform is whether it performs better than FICO across full credit cycles, not just during a bull market."

---

## Chunking Strategy

**Splitter**: `RecursiveCharacterTextSplitter` (LangChain)
**Chunk size**: 1024 characters
**Overlap**: 128 characters
**Separators**: `["\n\n", "\n", ". ", " ", ""]`

1024 chars (~150-180 words) is the minimum size that keeps financial table rows and their column headers in the same chunk. The original 512-char setting shredded tables mid-row, producing chunks with numeric values but no labels. The 128-char overlap prevents Q&A pairs and sentence-final dollar figures from stranding across chunk boundaries.

Each chunk carries metadata: `source`, `doc_type` (10k/10q/earnings_press/8k/community), `year`, `quarter`, `chunk_index`.

**Result**: 6,728 chunks across 69 documents.

---

## Embedding Model

**Model**: `sentence-transformers/all-MiniLM-L6-v2`

Local CPU inference, no API key, 384-dimension vectors, ~80ms per embed on a laptop. Fine-tuned on general text — not financial data.

**Production tradeoff**: Evaluating domain-adapted alternatives like `finbert` (ProsusAI/finbert) or `e5-finance-instruct` against this baseline on the same eval set would be the recommended next step. `all-MiniLM-L6-v2` has weak financial domain priors, which produces the polysemy failure case documented below. That weakness is intentional — it makes the failure reliably trigger. A production system serving financial queries should use a domain-fine-tuned embedding model.

---

## Retrieval Design

| Component | Choice | Reasoning |
|-----------|--------|-----------|
| Vector store | ChromaDB (local persistent) | Simple setup, cosine distance, metadata filtering |
| Distance metric | Cosine (range [0, 2]) | Lower = more similar |
| Top-k | 5 | Enough context for synthesis; stays within Groq's context window |
| Refusal threshold | 0.45 | Refuses if best-match distance > 0.45; also checks mean distance > 0.585 across all 5 chunks |

**Why cosine over L2**: Financial documents repeat the same entities at very different densities. Cosine normalizes for document length.

---

## Retrieval Test Results

**Query 1: "How does Upstart measure the credit performance of its AI model?"**

| # | Source | Type | Period | Distance |
|---|--------|------|--------|----------|
| 1 | `edgar_upst_2025_10q_2025-05-06.txt` | 10-Q | 2025 Q1 | 0.1847 |
| 2 | `edgar_upst_2025_10q_2025-08-05.txt` | 10-Q | 2025 Q2 | 0.1847 |
| 3 | `edgar_upst_2026_10q_2026-05-05.txt` | 10-Q | 2026 Q1 | 0.2103 |

All three chunks contain the phrase "credit performance of Upstart-powered loans" followed by the actuarial definition — target return vs. realized return on originated cohorts. Distance 0.1847 is strong similarity. The retriever correctly surfaces 10-Q filings because that is where Upstart publishes its credit performance methodology.

---

**Query 2: "What were Upstart's total revenues in Q1 2026?"**

| # | Source | Type | Period | Distance |
|---|--------|------|--------|----------|
| 1 | `ir_upst_2023_transcript_2023_q2.txt` | Transcript | 2023 Q2 | 0.2624 |
| 2 | `ir_upst_2022_transcript_2022_q4.txt` | Transcript | 2022 Q4 | 0.2703 |
| 3 | `edgar_upst_2024_10q_2024-11-08.txt` | 10-Q | 2024 Q3 | 0.3047 |

These chunks are not what was asked. The retriever surfaced CEO narrative quotes from 2022-2023 instead of Q1 2026 revenue tables. This is the temporal dilution problem: with 16 quarters of 10-Qs in the corpus, cosine search cannot distinguish "total revenues" in 2026 from the same phrase in 2022. A `where={"year": 2026}` metadata filter at query time would resolve this. Temporal filtering by year/quarter is the recommended extension for period-specific queries.

---

**Query 3: "What risk factors does Upstart identify if its AI models underperform?"**

| # | Source | Type | Period | Distance |
|---|--------|------|--------|----------|
| 1 | `edgar_upst_2024_10k_2024-02-15.txt` | 10-K | 2024 | 0.2930 |
| 2 | `edgar_upst_2023_10k_2023-02-16.txt` | 10-K | 2023 | 0.3138 |
| 3 | `edgar_upst_2025_10k_2025-02-14.txt` | 10-K | 2025 | 0.3337 |

All three are from 10-K risk factor sections with explicit language about model underperformance consequences. The retriever correctly identified this as a regulatory question and surfaced only 10-K documents, not earnings press releases.

---

## System Prompt Design

The system prompt does two things beyond standard grounding:

1. **Mandatory citation**: Every claim must be bracketed with `[source: filename]`. Uncited claims are refused.
2. **Polysemy disambiguation**: The prompt tells the LLM that "model" has two distinct meanings in Upstart documents — the ML algorithm (investor/tech framing) vs. a regulated financial model (10-K/banking supervision framing) — and instructs it to use context clues to determine which applies.

---

## Example Responses

**Response 1:**

> **Q:** How does Upstart measure the credit performance of its AI model?
>
> **A:** Upstart measures credit performance by comparing the target returns expected at origination to the returns received by lending partners and institutional investors [source: edgar_upst_2024_10q_2024-05-08.txt]. Target return is calculated using estimated cash flows based on credit losses and prepayment rates [source: edgar_upst_2024_10q_2024-08-07.txt]. Overall model performance is the variance between initially expected returns and actual return on capital invested in Upstart-powered loans [source: edgar_upst_2024_10q_2024-05-08.txt].

---

**Response 2:**

> **Q:** What risk factors does Upstart identify if its AI models underperform expectations?
>
> **A:** If AI models underperform, Upstart identifies four main risks: loan performance may be worse than anticipated [source: edgar_upst_2023_10k_2023-02-16.txt]; the models may be perceived as ineffective [source: edgar_upst_2025_10k_2025-02-14.txt]; financial results may be impacted by obligations to compensate capital partners for deviations in expected credit performance [source: edgar_upst_2025_10k_2025-02-14.txt]; and the ability to enter new debt facilities may be hindered [source: edgar_upst_2025_10k_2025-02-14.txt].

---

**Out-of-scope refusal:**

> **Q:** What is the current federal funds rate?
>
> **A:** I don't have enough information in the available documents to answer this reliably.
>
> Sources: none

---

## Query Interface

The app runs as a Gradio web UI at `localhost:7860`. One text input (2-6 lines) accepts the question. A Submit button and Clear button sit below it. The answer renders in a read-only text box with inline `[source: filename]` citations.

A sources panel on the right is always visible. It shows up to 5 retrieved chunks — each card has a color-coded doc type badge (10-K blue, 10-Q green, Earnings orange, Transcript purple, Community teal), source filename, filing period, cosine distance score, and a 280-character text excerpt. Distance is color-coded: green below 0.25, yellow 0.25-0.38, red above 0.38.

Five example questions are pre-loaded in a collapsed accordion. Clicking any auto-submits. If no chunk falls within distance 0.45, the answer field shows the refusal message.

**Sample interaction:**

```
Q: How does Upstart's AI model differ from traditional FICO-based lending?

A: Upstart's model uses roughly 1,600 variables including non-traditional signals
   like education and employment history, compared to the handful of variables in
   a FICO score [source: edgar_upst_2024_10k_2024-02-15.txt]. Bank partners
   originate the loans and can choose to hold them or sell them into Upstart's
   funding marketplace [source: edgar_upst_2023_10k_2023-02-16.txt].
```

---

## Evaluation

Five questions with verifiable expected answers drawn from the corpus. Evaluation criteria: (a) whether the correct document types were retrieved; (b) whether the LLM answered from context or correctly refused.

| Q | Category | Result | Closest dist | Notes |
|---|----------|--------|-------------|-------|
| Q1 | Single-doc numeric | REFUSED | 0.2183 | Temporal dilution — 2024 10-Q revenue tables ranked above the 2026 filing; LLM correctly refused |
| Q2 | Temporal comparison | REFUSED | 0.2973 | Retriever found Q4 2025 transcripts; Q1 2025 vs Q1 2026 comparison not present in retrieved chunks |
| Q3 | Cross-doc synthesis | PASS | 0.2395 | Retrieved 10-K across years + transcript chunks; LLM synthesized the register contrast |
| Q4 | Regulatory extraction | REFUSED | 0.2863 | Retriever found 10-K risk factors; specific framework language not in retrieved chunk text |
| Q5 | Polysemy failure case | PASS | 0.1952 | Retrieved 10-Q/10-K; LLM answered with credit performance framing, not marketing language |

**Result: 2/5 answered (3 correct refusals)**

Q3 and Q5 produced grounded answers with citations. Q1, Q2, and Q4 triggered correct refusals — the grounding prompt declined to synthesize answers the retrieved chunks did not support. Q1 demonstrates temporal retrieval dilution: with 16 quarters of 10-Qs in the corpus, 2024 revenue tables embed closer to a "Q1 2026 fee revenue" query than the actual 2026 filing does. A year-filtered query would resolve this.

---

## Designed Failure Case: The "Model" Polysemy Problem

**Query**: *"How does Upstart's AI model assess creditworthiness, and what performance metrics does the company use to evaluate its model's effectiveness?"*

**What naive RAG returns**: Investor-facing press release chunks using marketing language ("leading AI lending marketplace," "superior credit products") because "AI model" and "performance metrics" have high cosine similarity to investor materials.

**What should be returned**: The 10-Q "Credit Performance" section, which states that Upstart considers credit performance of originated loans to be the primary measure of model effectiveness — an actuarial definition, not an ML algorithm definition.

**What this pipeline returned**: The 10-Q "Credit Performance" section (distance 0.1952). The polysemy disambiguation in the system prompt correctly oriented the LLM toward the financial/credit-performance framing.

**Why it matters**: `all-MiniLM-L6-v2` anchors "model performance metrics" toward ML evaluation vocabulary (AUC, precision, recall). The financial/actuarial sense is underrepresented in its training distribution. The fix applied here — explicit disambiguation in the system prompt — works for known ambiguities but does not generalize. A production system would require domain-fine-tuned embeddings or metadata-filtered retrieval per query type.

---

## Implementation Notes

Designing the failure case before writing code proved critical. The polysemy problem was built into the system prompt disambiguation clause and into Q5 specifically because it was documented first — without that it would have surfaced as a confusing wrong answer rather than a diagnosable, reproducible failure.

One notable divergence from the initial design: the planned refusal threshold of cosine distance > 0.65 was based on an assumed [0, 1] range. ChromaDB returns distances in [0, 2], so 0.65 was accepting matches with true similarity around 0.35. Tightening to 0.45 produced the intended refusal behavior.

---

## Development Notes

Claude Code was used for initial scaffolding across all source files. Specific issues caught and corrected during review:

**`collect.py`** — Exhibit 99.1 URLs were constructed with string concatenation instead of `urljoin`, breaking paths with trailing slashes. A per-filing `try/except` was added to prevent one failed EDGAR fetch from aborting the entire run.

**`eval.py`** — The initial `grade()` function checked whether the correct document type was retrieved, not whether the LLM answered. The eval reported 5/5 until the actual answers were read and three refusals were found. `grade()` was rewritten to detect pure refusal phrases via `startswith()` and the failure-case branch was moved before the refusal check.

Additional fixes: the quarter-extraction regex `_(q[1-4])_?` did not match EDGAR filenames like `edgar_upst_2025_10q_2025-11-04` — a filing-month-to-quarter lookup table was added as a fallback. The refusal threshold was corrected from 0.65 to 0.45 after verifying ChromaDB's [0, 2] distance range. Gradio 6 moved `theme` and `css` from `gr.Blocks()` to `launch()`, caught from a `UserWarning` in the terminal.

---

## Project Structure

```
assignment1/
├── data/raw/            # 69 source documents (.txt)
├── chroma_db/           # ChromaDB persistent store (6,728 chunks) — gitignored
├── src/
│   ├── collect.py       # EDGAR document collection
│   ├── pipeline.py      # Chunking + embedding + ChromaDB indexing
│   ├── rag.py           # Retrieval + Groq generation
│   ├── app.py           # Gradio UI
│   └── eval.py          # Evaluation script (outputs active/eval_report.md)
├── active/
│   └── eval_report.md   # Full eval run output
├── planning.md          # Milestone 2 planning document
├── reflection.md        # Project reflection
├── requirements.txt
└── .env                 # GROQ_API_KEY (not committed)
```
