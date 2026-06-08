# Project 1 Reflection: The Unofficial Guide to Upstart Holdings

**Course**: Codepath AI 201
**Project**: RAG Pipeline
**Domain**: Upstart Holdings (UPST)

---

## What I Built

A RAG system that answers questions about Upstart Holdings using SEC filings and investor community content. The pipeline runs in five stages: ingestion from SEC EDGAR, chunking with metadata extraction, embedding into ChromaDB, retrieval by cosine similarity, and grounded generation via Groq. The corpus is 26 documents and 1,852 chunks covering 10-K and 10-Q filings, earnings press releases, IR transcript pages, and Reddit threads from r/wallstreetbets, r/stocks, and r/investing.

---

## What I Learned

**Chunk size is a correctness constraint, not a formatting preference.** I started at 512 characters to match the `all-MiniLM-L6-v2` token limit. Inspecting actual retrieved chunks showed financial table rows split mid-row: a chunk would have "$32,333" with no column header. Moving to 1024 characters kept labels and values together. Five minutes of inspection would have caught this before any debugging.

**ChromaDB cosine distance ranges from 0 to 2, not 0 to 1.** It stores `1 - cosine_similarity`, and cosine similarity goes from -1 to 1. I set the refusal threshold at 0.65 without checking this, which accepted matches with actual similarity around 0.35. Tightening to 0.45 fixed the refusals. Always verify what range a metric uses before writing thresholds.

**Retrieval success and answer quality are not the same thing.** My first grader checked whether the correct document types were retrieved and reported 5/5 PASS. Reading the actual answers showed three LLM refusals. The retriever found the right documents, but the specific numbers were not in those chunks. After fixing the grader to check answer content, the honest score was 3 PASS, 2 REFUSED. That gap is where RAG pipelines fail silently.

**Dense retrieval cannot distinguish register.** The polysemy failure case was a query about AI model performance metrics. `all-MiniLM-L6-v2` trained mostly on web and NLI data cannot tell apart "model performance" in the ML sense (AUC, precision) from the financial sense (loan loss rates). The embedding averages across both. The retriever happened to surface the right 10-Q Credit Performance section at distance 0.1952, but that was luck. The actual fix is metadata filtering by `doc_type` at query time, which I planned but never implemented.

**Boilerplate ruins retrieval.** The "About Upstart" paragraph appears identically at the end of every press release and IR page. Because it mentions AI models and the lending marketplace, it matches almost any question about the AI model. Four of five retrieved chunks for certain queries were this same paragraph from four different files, all at distance 0.3325. Deduplication at ingestion time fixes this. Adjusting the threshold does not.

**iXBRL filings are not readable text.** SEC EDGAR filings in iXBRL format embed financial statements inside XML rendering instructions with hidden elements and thousands of characters of XBRL metadata before any content. I had to strip `display:none` elements with BeautifulSoup and slice from "PART I" to skip the preamble. Even after that, some quarterly report chunks open mid-sentence.

**Refusal is the most trustworthy output.** I initially treated refusals as failures. After the evaluation they looked more like the system working correctly. Q2 and Q4 refused because the retrieved chunks did not contain what those questions asked for. A system that answered anyway would have been hallucinating. The grounding prompt doing its job looks like a refusal.

---

## What I Would Do Differently

Implement the metadata `where` filter that I described in the planning doc and README but never wrote. A `where={"doc_type": {"$in": ["10k", "10q"]}}` filter on regulatory questions would have actually fixed the polysemy failure rather than just documenting it.

Deduplicate boilerplate at ingestion. Stripping the "About Upstart" footer from every press release before chunking is a small change in `collect.py` with a large impact on retrieval quality.

Write an evaluation grader that checks answers, not just retrieved document types. An LLM judge asking "does this answer address the question given these chunks?" would have caught the three refusals immediately and forced better iteration on the chunking design.

---

## AI Tool Usage

All code was written by Claude via Claude Code. The specific changes I made after reviewing the generated output:

- **collect.py**: Fixed exhibit URL construction from string concatenation to `urljoin(index_url, href)`. Added per-filing `try/except` so one failed EDGAR fetch does not abort the run.
- **pipeline.py**: The quarter regex `_(q[1-4])_?` did not match EDGAR filenames like `edgar_upst_2025_10q_2025-11-04`. Added a filing-month-to-quarter lookup table as a fallback. Increased chunk size from 512 to 1024 after inspecting sample chunks.
- **rag.py**: Tightened refusal threshold from 0.65 to 0.45 after checking the ChromaDB distance range. Added a mean-distance check across all top-k chunks. Added the polysemy disambiguation clause to the system prompt. Switched source deduplication from `set()` to `dict.fromkeys()` to preserve insertion order.
- **eval.py**: Rewrote `grade()` after finding it measured retrieval metadata instead of answer quality. Added LLM refusal detection by checking answer text, and restructured failure-case grading to run before the refusal check.

AI generated the structure faster than I could have written it. Every real bug came from the gap between what the prompt described and what the actual data, API responses, and library versions required. The code does not know what the EDGAR files look like or that Gradio moved parameters between versions. That gap is where the review work happened.
