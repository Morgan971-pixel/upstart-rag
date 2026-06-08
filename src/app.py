"""
Gradio web interface for the Upstart Holdings RAG pipeline.
"""

import sys
import html
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gradio as gr
from rag import query

TITLE = "UPST Research Assistant"
SUBTITLE = "RAG pipeline over Upstart Holdings SEC filings, earnings releases, and investor community content. 69 docs / 6,728 chunks — full IPO history."

EXAMPLES = [
    "How does Upstart measure the credit performance of its AI model?",
    "What risk factors does Upstart identify if its AI models underperform expectations?",
    "What does Upstart say about retaining loans on its balance sheet for research and development?",
    "How does the language about Upstart's AI model differ between the 10-K risk factors and the earnings press releases?",
    "How does Upstart's AI model assess creditworthiness, and what performance metrics does the company use to evaluate its model's effectiveness?",
]

DOC_TYPE_COLORS = {
    "10k":            "#38bdf8",
    "10q":            "#34d399",
    "earnings_press": "#fb923c",
    "transcript":     "#a78bfa",
    "community":      "#4ade80",
    "other":          "#475569",
}
DOC_TYPE_LABELS = {
    "10k": "10-K", "10q": "10-Q", "earnings_press": "Earnings",
    "transcript": "Transcript", "community": "Community", "other": "Other",
}

# ── theme ────────────────────────────────────────────────────────────────────

THEME = gr.themes.Base(
    primary_hue="sky",
    secondary_hue="slate",
    neutral_hue="slate",
    radius_size=gr.themes.sizes.radius_sm,
    font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui"],
    font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"],
).set(
    # backgrounds
    body_background_fill="#0f172a",
    body_background_fill_dark="#0f172a",
    block_background_fill="#1e293b",
    block_background_fill_dark="#1e293b",
    input_background_fill="#1e293b",
    input_background_fill_dark="#1e293b",
    # borders
    border_color_primary="#334155",
    border_color_primary_dark="#334155",
    block_border_width="1px",
    # text
    body_text_color="#cbd5e1",
    body_text_color_dark="#cbd5e1",
    body_text_color_subdued="#64748b",
    body_text_color_subdued_dark="#64748b",
    block_label_text_color="#64748b",
    block_label_text_color_dark="#64748b",
    block_title_text_color="#94a3b8",
    block_title_text_color_dark="#94a3b8",
    # buttons
    button_primary_background_fill="#0ea5e9",
    button_primary_background_fill_dark="#0ea5e9",
    button_primary_background_fill_hover="#0284c7",
    button_primary_background_fill_hover_dark="#0284c7",
    button_primary_text_color="#ffffff",
    button_primary_text_color_dark="#ffffff",
    button_secondary_background_fill="#1e293b",
    button_secondary_background_fill_dark="#1e293b",
    button_secondary_border_color="#334155",
    button_secondary_border_color_dark="#334155",
    button_secondary_text_color="#94a3b8",
    button_secondary_text_color_dark="#94a3b8",
    # inputs
    input_border_color="#334155",
    input_border_color_dark="#334155",
    input_border_color_focus="#38bdf8",
    input_border_color_focus_dark="#38bdf8",
    input_shadow_focus="0 0 0 2px rgba(56,189,248,0.15)",
    input_shadow_focus_dark="0 0 0 2px rgba(56,189,248,0.15)",
    input_placeholder_color="#475569",
    input_placeholder_color_dark="#475569",
)

# ── CSS ──────────────────────────────────────────────────────────────────────

CSS = """
/* ── root ─────────────────────────────────────── */
footer { display: none !important; }
.gradio-container { max-width: 1280px !important; margin: 0 auto !important; padding: 24px 20px !important; }

/* ── header ────────────────────────────────────── */
.app-title {
    font-size: 1.35rem !important;
    font-weight: 700 !important;
    color: #f1f5f9 !important;
    letter-spacing: -0.02em !important;
    margin-bottom: 2px !important;
}
.app-title span { color: #38bdf8; }
.app-subtitle { font-size: 0.78rem !important; color: #475569 !important; margin-bottom: 16px !important; line-height: 1.5 !important; }

/* ── input group ────────────────────────────────── */
.search-group {
    background: #1e293b !important;
    border: 1px solid #334155 !important;
    border-radius: 8px !important;
    padding: 12px !important;
    margin-bottom: 12px !important;
}
.search-group textarea {
    background: #0f172a !important;
    border: 1px solid #334155 !important;
    color: #e2e8f0 !important;
    font-size: 0.93rem !important;
    resize: none !important;
    border-radius: 6px !important;
}
.search-group textarea:focus {
    border-color: #38bdf8 !important;
    box-shadow: 0 0 0 2px rgba(56,189,248,0.12) !important;
}
.search-group label > span { display: none !important; }

/* ── answer ─────────────────────────────────────── */
.answer-wrap label > span {
    font-size: 0.68rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
    color: #475569 !important;
    font-weight: 600 !important;
}
.answer-wrap textarea {
    background: #0f172a !important;
    color: #cbd5e1 !important;
    font-size: 0.88rem !important;
    line-height: 1.8 !important;
    border: 1px solid #1e293b !important;
    border-left: 2px solid #38bdf8 !important;
    border-radius: 0 6px 6px 0 !important;
    padding: 14px 16px !important;
}

/* ── accordion ──────────────────────────────────── */
.gr-accordion {
    background: #1e293b !important;
    border: 1px solid #2d3f55 !important;
    border-radius: 6px !important;
    margin-top: 8px !important;
}
.gr-accordion .label-wrap span { color: #475569 !important; font-size: 0.75rem !important; text-transform: uppercase !important; letter-spacing: 0.06em !important; }

/* ── example buttons ────────────────────────────── */
.examples-panel table { width: 100%; border-collapse: collapse; }
.examples-panel table td { padding: 2px 3px; }
.examples-panel table button {
    background: #0f172a !important;
    color: #64748b !important;
    border: 1px solid #1e293b !important;
    border-radius: 4px !important;
    padding: 6px 10px !important;
    font-size: 0.76rem !important;
    text-align: left !important;
    white-space: normal !important;
    line-height: 1.45 !important;
    width: 100% !important;
    transition: all 0.12s ease !important;
}
.examples-panel table button:hover {
    background: #1e293b !important;
    border-color: #334155 !important;
    color: #94a3b8 !important;
}

/* ── sources column ─────────────────────────────── */
.sources-col {
    border-left: 1px solid #1e293b !important;
    padding-left: 16px !important;
}
.sources-header {
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #475569;
    margin-bottom: 10px;
    padding-bottom: 8px;
    border-bottom: 1px solid #1e293b;
}
.sources-scroll {
    max-height: 540px;
    overflow-y: auto;
    scrollbar-width: thin;
    scrollbar-color: #334155 transparent;
}

/* ── source card ─────────────────────────────────── */
.sc {
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 6px;
    padding: 10px 12px;
    margin-bottom: 6px;
    font-size: 0.78rem;
    transition: border-color 0.12s;
}
.sc:hover { border-color: #334155; }
.sc-row { display: flex; align-items: center; gap: 6px; margin-bottom: 5px; flex-wrap: wrap; }
.sc-num { font-size: 0.65rem; font-weight: 700; color: #475569; background: #1e293b; padding: 1px 7px; border-radius: 999px; }
.sc-badge { display: inline-block; padding: 1px 7px; border-radius: 3px; font-size: 0.62rem; font-weight: 700; color: #0f172a; text-transform: uppercase; letter-spacing: 0.4px; }
.sc-file { font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 0.65rem; color: #334155; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0; }
.sc-meta { display: flex; gap: 12px; color: #334155; font-size: 0.7rem; margin-bottom: 5px; }
.sc-meta b { color: #475569; }
.sc-dist-ok  { color: #34d399 !important; }
.sc-dist-mid { color: #fbbf24 !important; }
.sc-dist-far { color: #f87171 !important; }
.sc-text { font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 0.68rem; color: #334155; background: #050c18; border: 1px solid #1a2740; border-radius: 4px; padding: 7px 9px; line-height: 1.55; }

/* ── empty state ─────────────────────────────────── */
.empty-sources { color: #334155; font-size: 0.78rem; padding: 20px 0; text-align: center; font-style: italic; }

/* ── primary button ──────────────────────────────── */
button.gr-button-primary, button[variant="primary"] {
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.02em !important;
    height: 36px !important;
}
"""

# ── helpers ──────────────────────────────────────────────────────────────────

def _dist_class(dist: float) -> str:
    if dist < 0.25:
        return "sc-dist-ok"
    if dist < 0.38:
        return "sc-dist-mid"
    return "sc-dist-far"


def _badge(doc_type: str) -> str:
    color = DOC_TYPE_COLORS.get(doc_type, DOC_TYPE_COLORS["other"])
    label = DOC_TYPE_LABELS.get(doc_type, "Other")
    return f'<span class="sc-badge" style="background:{color}">{label}</span>'


def _sources_html(chunks: list) -> str:
    if not chunks:
        return "<div class='empty-sources'>Run a query to see retrieved sources.</div>"
    parts = ['<div class="sources-scroll">']
    for i, chunk in enumerate(chunks, 1):
        meta   = chunk["metadata"]
        dtype  = meta.get("doc_type", "other")
        year   = str(meta.get("year", ""))
        qtr    = meta.get("quarter", "")
        period = f"{year} {qtr}".strip() or "—"
        src    = html.escape(meta.get("source", "?"))
        dist   = chunk["distance"]
        dc     = _dist_class(dist)
        text   = html.escape(chunk["text"][:280].replace("\n", " ").strip())
        parts.append(
            f'<div class="sc">'
            f'<div class="sc-row"><span class="sc-num">#{i}</span>{_badge(dtype)}'
            f'<span class="sc-file">{src}</span></div>'
            f'<div class="sc-meta">'
            f'<span>Period: <b>{html.escape(period)}</b></span>'
            f'<span>Dist: <b class="{dc}">{dist:.3f}</b></span>'
            f'</div>'
            f'<div class="sc-text">{text}…</div>'
            f'</div>'
        )
    parts.append('</div>')
    return "\n".join(parts)


def run_query(question: str):
    if not question.strip():
        return "Ask a question above.", _sources_html([])
    try:
        result = query(question.strip())
    except Exception as e:
        return f"Pipeline error: {e}", _sources_html([])
    return result["answer"], _sources_html(result.get("chunks", []))


# ── layout ───────────────────────────────────────────────────────────────────

JS = "() => { document.body.classList.add('dark'); }"

with gr.Blocks(title=TITLE, js=JS) as demo:

    gr.HTML(f"""
    <div class="app-title">UPST <span>Research</span> Assistant</div>
    <div class="app-subtitle">{SUBTITLE}</div>
    """)

    with gr.Row(equal_height=False):

        # ── left: input + answer ────────────────────────────────────────────
        with gr.Column(scale=3, min_width=380):

            with gr.Group(elem_classes=["search-group"]):
                question_input = gr.Textbox(
                    label="Question",
                    placeholder="Ask about Upstart's AI model, financials, risk factors, earnings…",
                    lines=2,
                    max_lines=6,
                )
                with gr.Row():
                    submit_btn = gr.Button("Search", variant="primary", scale=5)
                    clear_btn  = gr.Button("Clear", scale=1)

            answer_output = gr.Textbox(
                label="Answer",
                value="Results will appear here.",
                lines=10,
                max_lines=24,
                interactive=False,
                elem_classes=["answer-wrap"],
            )

            with gr.Accordion("Example questions", open=False, elem_classes=["examples-panel"]):
                gr.Examples(
                    examples=[[q] for q in EXAMPLES],
                    inputs=question_input,
                    outputs=[answer_output],
                    fn=lambda q: run_query(q)[0],
                    run_on_click=True,
                    label=None,
                )

        # ── right: sources panel ────────────────────────────────────────────
        with gr.Column(scale=2, min_width=280, elem_classes=["sources-col"]):
            gr.HTML('<div class="sources-header">Retrieved Sources</div>')
            sources_output = gr.HTML(
                value="<div class='empty-sources'>Run a query to see retrieved sources.</div>"
            )

    # ── events ──────────────────────────────────────────────────────────────
    submit_btn.click(fn=run_query, inputs=question_input, outputs=[answer_output, sources_output])
    question_input.submit(fn=run_query, inputs=question_input, outputs=[answer_output, sources_output])
    clear_btn.click(
        fn=lambda: ("Results will appear here.", "<div class='empty-sources'>Run a query to see retrieved sources.</div>", ""),
        outputs=[answer_output, sources_output, question_input],
    )


if __name__ == "__main__":
    demo.launch(share=False, theme=THEME, css=CSS)
