# Eval Report — Upstart Holdings RAG Pipeline

**Run date**: 2026-06-08 13:30
**Model**: llama-3.3-70b-versatile (Groq)
**Embedder**: all-MiniLM-L6-v2
**Chunk size**: 1024 chars / 128 overlap
**Refusal threshold**: distance > 0.45

---

## Q1 — Single-document numeric retrieval

**Question**: What was Upstart's revenue from fees in Q1 2026?

**Grade**: `REFUSED` — LLM refused despite sources — retrieved chunks lacked the specific answer
**Closest distance**: 0.2183
**Sources retrieved**:
  - `edgar_upst_2024_10q_2024-05-08.txt`
  - `edgar_upst_2024_10q_2024-08-07.txt`
  - `edgar_upst_2021_10q_2021-11-12.txt`
  - `edgar_upst_2024_10q_2024-11-08.txt`
  - `edgar_upst_2022_10q_2022-05-10.txt`

**Answer**:

I don't have enough information in the available documents to answer this reliably. [No relevant excerpt is provided for Q1 2026]

**Retrieved chunks** (top 5):

1. `edgar_upst_2024_10q_2024-05-08.txt` | 10q | 2024 Q1 | dist: 0.2183
   > 2. Revenue Revenue from Fees, Net The Company disaggregates revenue from fees by type of service for the periods presented as follows: Three Months Ended March 31, 2023 2024 Revenue from fees, net: Pl...

2. `edgar_upst_2024_10q_2024-08-07.txt` | 10q | 2024 Q2 | dist: 0.2295
   > 2. Revenue Revenue from Fees, Net The Company disaggregates revenue from fees by type of service for the periods presented as follows: Three Months Ended June 30, Six Months Ended June 30, 2023 2024 2...

3. `edgar_upst_2021_10q_2021-11-12.txt` | 10q | 2021 Q3 | dist: 0.2430
   > 15 Table of Contents Upstart Holdings, Inc. Notes to Condensed Consolidated Financial Statements (Tabular Amounts in Thousands, Except Share and Per Share Data and Ratios, or as Noted) (Unaudited) 2. ...

4. `edgar_upst_2024_10q_2024-11-08.txt` | 10q | 2024 Q3 | dist: 0.2434
   > 17 Table of Contents Upstart Holdings, Inc. Notes to Condensed Consolidated Financial Statements (Tabular Amounts in Thousands, Except Share and Per Share Data and Ratios, or as Noted) (Unaudited) Thr...

5. `edgar_upst_2022_10q_2022-05-10.txt` | 10q | 2022 Q1 | dist: 0.2476
   > 2. Revenue Revenue from fees, net The Company disaggregates revenue from fees by type of service for the periods presented as follows: Three Months Ended March 31, 2021 2022 Revenue from fees, net: Pl...

---

## Q2 — Temporal comparison (multi-document)

**Question**: How did Upstart's loan origination volume change between Q1 2025 and Q1 2026, and what did management cite as the primary driver?

**Grade**: `REFUSED` — LLM refused despite sources — retrieved chunks lacked the specific answer
**Closest distance**: 0.2973
**Sources retrieved**:
  - `transcript_upst_2025_q4.txt`
  - `ir_upst_2021_transcript_2021_q4.txt`
  - `transcript_upst_2025_q3.txt`

**Answer**:

I don't have enough information in the available documents to answer this reliably. 

The provided excerpts do not contain data on the loan origination volume for Q1 2025 and Q1 2026, nor do they mention the primary driver for any change in loan origination volume between these specific quarters [source: transcript_upst_2025_q4.txt, ir_upst_2021_transcript_2021_q4.txt, transcript_upst_2025_q4.txt, transcript_upst_2025_q3.txt, transcript_upst_2025_q4.txt].

**Retrieved chunks** (top 5):

1. `transcript_upst_2025_q4.txt` | transcript | 2025 Q4 | dist: 0.2973
   > “In 2025, we grew originations 86% and revenues 64% while growing headcount just 18% — a ratio any business would die for. And we re-established Upstart as a strongly profitable business,” said Dave G...

2. `ir_upst_2021_transcript_2021_q4.txt` | transcript | 2021 Q4 | dist: 0.3038
   > “With triple-digit growth and record profits, Q4 was an exceptional finish to a breakout year for Upstart. 2021 will be remembered as the year AI lending came to the forefront, kicking off the most im...

3. `transcript_upst_2025_q4.txt` | transcript | 2025 Q4 | dist: 0.3379
   > View source version on businesswire.com: https://www.businesswire.com/news/home/20260210627474/en/  Investors Sonya Banerjee ir@upstart.com  Press Chantal Rapport press@upstart.com  Source: Upstart Ho...

4. `transcript_upst_2025_q3.txt` | transcript | 2025 Q3 | dist: 0.3447
   > $  	  (0.06  	  )  	     	  $  	  0.52  	     	     	  $  	  (0.54  	  )  	     	  $  	  1.22  	     __________     (1)  	  Transaction Volume, Number of Loans is shown in ones for the periods present...

5. `transcript_upst_2025_q4.txt` | transcript | 2025 Q4 | dist: 0.3550
   > For the 2025-2028 period, Upstart is targeting the following financial results:  Total Revenue: Compound annual growth rate of approximately 35% Terminal Adjusted EBITDA Margin: Approximately 25%.  Pu...

---

## Q3 — Cross-document synthesis (10-K vs. earnings press)

**Question**: What risk factors does Upstart's 10-K identify regarding its AI lending model, and how does that language compare to the model description in the earnings press releases?

**Grade**: `PASS` — Correct doc types {'10k'} from expected years
**Closest distance**: 0.2395
**Sources retrieved**:
  - `edgar_upst_2024_10k_2024-02-15.txt`
  - `edgar_upst_2022_10k_2022-02-18.txt`
  - `edgar_upst_2023_10k_2023-02-16.txt`
  - `edgar_upst_2021_10q_2021-05-14.txt`
  - `transcript_upst_2025_q3.txt`

**Answer**:

According to the provided excerpts, the 10-K filings (specifically [Excerpt 1 — edgar_upst_2024_10k_2024-02-15.txt] and [Excerpt 4 — edgar_upst_2021_10q_2021-05-14.txt]) identify risk factors related to Upstart's AI lending model. The risk factors mentioned include:

1. The AI models have not yet been extensively tested during down-cycle economic conditions, which could lead to inaccurate credit risk assessments [Excerpt 4 — edgar_upst_2021_10q_2021-05-14.txt].
2. The sales and onboarding process of new bank partners could take longer than expected, leading to fluctuations in revenues and results of operations [Excerpt 4 — edgar_upst_2021_10q_2021-05-14.txt].

In contrast, the earnings press release transcript [Excerpt 5 — transcript_upst_2025_q3.txt] describes the AI model in a more positive light, highlighting its ability to approve more borrowers at lower rates while delivering a digital-first experience. This description does not mention the risk factors identified in the 10-K filings.

The 10-K filings also provide more detailed information about the AI models, such as the number of variables used (over 1,600) and the number of repayment events they are trained on (over 58 million) [Excerpt 1 — edgar_upst_2024_10k_2024-02-15.txt]. This level of detail is not present in the earnings press release transcript.

Overall, the language used to describe the AI model in the 10-K filings is more cautious and highlights potential risks, while the earnings press release transcript presents a more positive and promotional view of the model [source: edgar_upst_2024_10k_2024-02-15.txt, edgar_upst_2021_10q_2021-05-14.txt, transcript_upst_2025_q3.txt].

**Retrieved chunks** (top 5):

1. `edgar_upst_2024_10k_2024-02-15.txt` | 10k | 2024  | dist: 0.2395
   > Upstart AI remakes the lending process. We leverage AI to more accurately quantify the true risk of a loan. Our AI models have been continuously upgraded, trained and refined for more than ten years. ...

2. `edgar_upst_2022_10k_2022-02-18.txt` | 10k | 2022  | dist: 0.2768
   > • Servicing —While most bank partners choose to have us service their loans (through a bank-branded servicing portal), each has the option of directly servicing loans itself. Our servicing platform ma...

3. `edgar_upst_2023_10k_2023-02-16.txt` | 10k | 2023  | dist: 0.2774
   > • Access to capital markets —We have built a broad network of institutional investors who provide loan funding to lending partners through purchases of whole loans, pass-through certificates and asset...

4. `edgar_upst_2021_10q_2021-05-14.txt` | 10q | 2021 Q1 | dist: 0.2883
   > • The sales and onboarding process of new bank partners could take longer than expected, leading to fluctuations or variability in expected revenues and results of operations. 63 Table of Contents Ups...

5. `transcript_upst_2025_q3.txt` | transcript | 2025 Q3 | dist: 0.2901
   > About Upstart  Upstart (NASDAQ: UPST) is the leading AI lending marketplace, connecting millions of consumers to more than 100 banks and credit unions that leverage Upstart’s AI models and cloud appli...

---

## Q4 — Regulatory / entity extraction

**Question**: What regulatory framework did Upstart cite in its risk factors regarding the classification of its AI model under banking supervision guidelines?

**Grade**: `REFUSED` — LLM refused despite sources — retrieved chunks lacked the specific answer
**Closest distance**: 0.2863
**Sources retrieved**:
  - `edgar_upst_2021_10q_2021-05-14.txt`
  - `edgar_upst_2022_10k_2022-02-18.txt`
  - `edgar_upst_2024_10k_2024-02-15.txt`
  - `transcript_upst_2025_q3.txt`
  - `transcript_upst_2025_q4.txt`

**Answer**:

I don't have enough information in the available documents to answer this reliably. [No specific regulatory framework is mentioned in the provided excerpts regarding the classification of Upstart's AI model under banking supervision guidelines.]

**Retrieved chunks** (top 5):

1. `edgar_upst_2021_10q_2021-05-14.txt` | 10q | 2021 Q1 | dist: 0.2863
   > • The sales and onboarding process of new bank partners could take longer than expected, leading to fluctuations or variability in expected revenues and results of operations. 63 Table of Contents Ups...

2. `edgar_upst_2022_10k_2022-02-18.txt` | 10k | 2022  | dist: 0.3242
   > • Servicing —While most bank partners choose to have us service their loans (through a bank-branded servicing portal), each has the option of directly servicing loans itself. Our servicing platform ma...

3. `edgar_upst_2024_10k_2024-02-15.txt` | 10k | 2024  | dist: 0.3252
   > Upstart AI remakes the lending process. We leverage AI to more accurately quantify the true risk of a loan. Our AI models have been continuously upgraded, trained and refined for more than ten years. ...

4. `transcript_upst_2025_q3.txt` | transcript | 2025 Q3 | dist: 0.3325
   > About Upstart  Upstart (NASDAQ: UPST) is the leading AI lending marketplace, connecting millions of consumers to more than 100 banks and credit unions that leverage Upstart’s AI models and cloud appli...

5. `transcript_upst_2025_q4.txt` | transcript | 2025 Q4 | dist: 0.3325
   > About Upstart  Upstart (NASDAQ: UPST) is the leading AI lending marketplace, connecting millions of consumers to more than 100 banks and credit unions that leverage Upstart’s AI models and cloud appli...

---

## Q5 — Adversarial / polysemy failure case

**Question**: How does Upstart's AI model assess creditworthiness, and what performance metrics does the company use to evaluate its model's effectiveness?

**Grade**: `PASS` — Retrieved regulatory docs (10-K/10-Q) — polysemy handled
**Closest distance**: 0.1952
**Sources retrieved**:
  - `edgar_upst_2025_10q_2025-05-06.txt`
  - `edgar_upst_2025_10q_2025-08-05.txt`
  - `edgar_upst_2026_10q_2026-05-05.txt`
  - `edgar_upst_2024_10k_2024-02-15.txt`
  - `edgar_upst_2025_10k_2025-02-14.txt`

**Answer**:

Upstart's AI model assesses creditworthiness by leveraging AI to more accurately quantify the true risk of a loan, using over 1,600 variables and trained on more than 58 million repayment events [source: edgar_upst_2024_10k_2024-02-15.txt]. The company's AI models are applied to various aspects of lending, including income and identity fraud, acquisition targeting, loan stacking, time-delimited default and prepayment prediction, and servicing [source: edgar_upst_2024_10k_2024-02-15.txt].

To evaluate the effectiveness of its AI model, Upstart considers credit performance of Upstart-powered loans to be one of the most important measures [source: edgar_upst_2025_10q_2025-05-06.txt, edgar_upst_2025_10q_2025-08-05.txt, edgar_upst_2026_10q_2026-05-05.txt]. However, the company notes that credit performance is impacted by multiple factors, including macroeconomic conditions, which its models do not predict [source: edgar_upst_2025_10q_2025-05-06.txt, edgar_upst_2025_10q_2025-08-05.txt, edgar_upst_2026_10q_2026-05-05.txt]. If the AI models do not accurately reflect the impact of economic conditions on borrowers' credit risk, the performance of Upstart-powered loans may be worse than anticipated [source: edgar_upst_2025_10k_2025-02-14.txt].

**Retrieved chunks** (top 5):

1. `edgar_upst_2025_10q_2025-05-06.txt` | 10q | 2025 Q1 | dist: 0.1952
   > (Tabular Amounts in Thousands, Except Share and Per Share Data and Ratios, or as Noted) Credit Performance We consider credit performance of Upstart-powered loans to be one of the most important measu...

2. `edgar_upst_2025_10q_2025-08-05.txt` | 10q | 2025 Q2 | dist: 0.1952
   > (Tabular Amounts in Thousands, Except Share and Per Share Data and Ratios, or as Noted) Credit Performance We consider credit performance of Upstart-powered loans to be one of the most important measu...

3. `edgar_upst_2026_10q_2026-05-05.txt` | 10q | 2026 Q1 | dist: 0.2055
   > Table of Contents Upstart Holdings, Inc. Management’s Discussion and Analysis of Financial Condition and Results of Operations (Tabular Amounts in Thousands, Except Share and Per Share Data and Ratios...

4. `edgar_upst_2024_10k_2024-02-15.txt` | 10k | 2024  | dist: 0.2670
   > Upstart AI remakes the lending process. We leverage AI to more accurately quantify the true risk of a loan. Our AI models have been continuously upgraded, trained and refined for more than ten years. ...

5. `edgar_upst_2025_10k_2025-02-14.txt` | 10k | 2025  | dist: 0.2684
   > If our AI models do not accurately reflect the impact of economic conditions on borrowers’ credit risk in a timely manner, the performance of Upstart-powered loans may be worse than anticipated and ou...

---

## Summary

| Question | Grade |
|----------|-------|
| Q1 — Single-document numeric retrieval | `REFUSED` |
| Q2 — Temporal comparison (multi-document) | `REFUSED` |
| Q3 — Cross-document synthesis (10-K vs. earnings press) | `PASS` |
| Q4 — Regulatory / entity extraction | `REFUSED` |
| Q5 — Adversarial / polysemy failure case | `PASS` |

**Score**: 2 PASS / 3 REFUSED out of 5
