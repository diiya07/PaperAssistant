"""Dialog for building a single PDF from only the content the person selects."""
from __future__ import annotations

import streamlit as st

from core.balanced import balanced_summary
from core.brief import build_brief
from core.citations import format_citation
from core.compare import compare_papers
from core.config import LIMITS
from core.custom_summary import ensure_summary
from core.export import build_selected_pdf
from core.export_docx import build_selected_docx
from core.lit_matrix import build_matrix
from core.pipeline import PaperAnalysis
from core.polish import tidy, tidy_sentence
from core.preprocess import split_sentences
from core.security import safe_filename
from core.summary_card import build_card
from ui.tabs.context import cited_info

CONTENT_OPTIONS = (
    "Full summary", "Executive brief", "Key information", "Section summaries",
    "Contributions", "Research gaps", "Insights and references", "Citation",
    "Q&A history", "Extracted paper text", "Paper comparison",
)


def open_dialog(analyses: dict, log) -> None:
    _render_dialog(analyses, log)


def _close_dialog() -> None:
    st.session_state["show_download_pack"] = False


@st.dialog("Download selected content", on_dismiss=_close_dialog)
def _render_dialog(analyses: dict, log) -> None:
    keys = list(analyses)
    selected_keys = st.multiselect(
        "Papers to include", keys, default=keys,
        format_func=lambda key: analyses[key].name, key="pack_papers",
    )
    choices = list(CONTENT_OPTIONS)
    local_summaries = st.session_state.get("abstractive_summaries", {})
    if selected_keys and all(key in local_summaries for key in selected_keys):
        choices.insert(1, "Local AI summary")
    if len(selected_keys) < 2:
        choices.remove("Paper comparison")
    if "pack_content" in st.session_state:
        st.session_state.pack_content = [item for item in st.session_state.pack_content if item in choices]
    content = st.multiselect(
        "Content to include", choices, key="pack_content",
        placeholder="Choose one or more sections",
    )
    if "Full summary" in content:
        summary_len = st.selectbox("Summary length", list(LIMITS.summary_lengths), index=1, key="pack_summary_len")
    else:
        summary_len = 250

    if "Paper comparison" in content and len(selected_keys) < 2:
        st.info("Choose at least two papers to include their comparison.")
    fmt = st.radio("File format", ["Word (.docx)", "PDF"], horizontal=True, key="pack_format")
    st.caption("Only what you select", help="The file contains only the papers and content you select. It has no cover page, date, or extra footer.")
    is_word = fmt.startswith("Word")
    if st.button("Create Word file" if is_word else "Create PDF", type="primary", use_container_width=True,
                 disabled=not selected_keys or not content):
        try:
            entries = _collect_entries(analyses, selected_keys, content, summary_len)
            data = build_selected_docx(entries) if is_word else build_selected_pdf(entries)
            stem = "selected_papers" if len(selected_keys) > 1 else f"{safe_filename(analyses[selected_keys[0]].name)}_selected"
            st.download_button(
                "Download Word file" if is_word else "Download PDF", data=data,
                file_name=f"{stem}.docx" if is_word else f"{stem}.pdf",
                mime=("application/vnd.openxmlformats-officedocument.wordprocessingml.document" if is_word else "application/pdf"),
                use_container_width=True, key="download_selected_docx" if is_word else "download_selected_pdf",
            )
        except Exception as exc:
            log.error("selected export failed: %s", type(exc).__name__)
            st.error("The file could not be created. Check the selections and try again.")
    if st.button("Close", key="close_download_pack", use_container_width=True):
        _close_dialog()
        st.rerun()


def _collect_entries(analyses: dict, selected_keys: list[str], content: list[str], summary_len: int) -> list[dict]:
    entries = []
    for sha in selected_keys:
        paper: PaperAnalysis = analyses[sha]
        ki = paper.key_info
        sections = []
        if "Full summary" in content:
            view = st.session_state.get("summary_view", "Paragraph")
            if view == "By section":
                parts = balanced_summary(paper, summary_len)
                text = "\n".join(f"{part.heading}: {' '.join(tidy_sentence(s) for s in part.sentences)}" for part in parts)
                if not text:
                    text = tidy(ensure_summary(paper, summary_len))
                sections.append({"heading": f"Full summary ({summary_len} words - By section)", "body": text})
            elif view == "Bullets":
                raw = ensure_summary(paper, summary_len)
                sections.append({"heading": f"Full summary ({summary_len} words - Bullets)",
                                 "body": [tidy_sentence(s) for s in split_sentences(raw)]})
            else:
                sections.append({"heading": f"Full summary ({summary_len} words)", "body": tidy(ensure_summary(paper, summary_len))})
        if "Local AI summary" in content:
            local_text = st.session_state.get("abstractive_summaries", {}).get(sha)
            if local_text:
                sections.append({"heading": "Local AI summary", "body": local_text})
        if "Executive brief" in content:
            brief = build_brief(paper)
            body = []
            if brief.overview:
                body.append(brief.overview)
            body.extend(f"{item.label}: {item.text}" for item in brief.takeaways)
            body.extend(f"{label}: {value}" for label, value in brief.numbers)
            body.extend(f"Caveat: {item}" for item in brief.caveats)
            sections.append({"heading": "Executive brief", "body": body or ["No concise brief was detected."]})
        if "Key information" in content:
            card = build_card(paper)
            fields = [f"{row.label}: {row.text}" for row in card.rows if row.label != "Contributions"]
            sections.append({"heading": "Key information", "body": fields or ["No key information was detected."]})
        if "Section summaries" in content:
            by_section = []
            for key, text in paper.section_summaries.items():
                if text:
                    by_section.append(f"{key.replace('_', ' ').title()}: {text}")
            sections.append({"heading": "Section summaries", "body": by_section or ["No section summaries were detected."]})
        if "Contributions" in content:
            sections.append({"heading": "Contributions", "body": [item.text for item in paper.contributions] or ["No contributions were detected."]})
        if "Research gaps" in content:
            gaps = [f"Limitations: {item}" for item in paper.gaps.limitations]
            gaps += [f"Future work: {item}" for item in paper.gaps.future_work]
            gaps += [f"Possible gap to check: {item.text} ({item.evidence})" for item in paper.gap_hints]
            sections.append({"heading": "Research gaps", "body": gaps or ["No limitations or future work were detected."]})
        if "Insights and references" in content:
            insights = paper.insights
            lines = [
                f"Readability: {insights.reading_label}",
                "Key terms by frequency: " + (", ".join(f"{term} ({count})" for term, count in insights.keywords) or "none detected"),
                "Abbreviations: " + (", ".join(f"{short} = {long}" for short, long in insights.abbreviations) or "none detected"),
                f"References detected: {paper.references.count if paper.references else 0}",
            ]
            if paper.references and paper.references.years:
                lines.append("Reference years and counts: " + ", ".join(f"{year}: {count}" for year, count in paper.references.years.items()))
            sections.append({"heading": "Insights and references", "body": lines})
        if "Citation" in content:
            cited, extra = cited_info(paper)
            sections.append({"heading": "Citation", "body": format_citation(cited, paper.name, st.session_state.get("cite_style"), extra)})
        if "Q&A history" in content:
            history = st.session_state.get("qa_history", {}).get(sha, [])
            lines = []
            for item in reversed(history):
                lines.append(f"Question: {item.question}\nAnswer: {item.answer}")
                if item.legend:
                    lines.append("Papers: " + item.legend)
                if item.sources:
                    lines.append("Source excerpts: " + "\n".join(
                        f"[{source.number}] {source.section}: {source.text}" for source in item.sources
                    ))
            sections.append({"heading": "Q&A history", "body": lines or ["No questions were asked for this paper."]})
        if "Extracted paper text" in content:
            sections.append({"heading": "Extracted paper text", "body": paper.text})
        if sections:
            entries.append({"title": paper.name, "sections": sections})

    if "Q&A history" in content:
        all_history = st.session_state.get("qa_history", {}).get("__all_papers__", [])
        if all_history:
            entries.append({"title": "All papers Q&A", "sections": [{
                "heading": "Q&A history",
                "body": [
                    f"Question: {item.question}\nAnswer: {item.answer}" +
                    (f"\nPapers: {item.legend}" if item.legend else "") +
                    ("\nSource excerpts:\n" + "\n".join(
                        f"[{source.number}] {source.section}: {source.text}" for source in item.sources
                    ) if item.sources else "")
                    for item in reversed(all_history)
                ],
            }]})

    if "Paper comparison" in content:
        papers = [analyses[key] for key in selected_keys]
        comparison = compare_papers(papers)
        matrix = build_matrix(papers)
        detail_lines = []
        for label, detail in zip(comparison.labels, comparison.details):
            facts = ([f"Problem: {detail['problem']}"] if detail["problem"] else [])
            facts += [f"Finding: {item}" for item in detail["findings"]]
            facts += [f"Limitation: {item}" for item in detail["limitations"]]
            detail_lines.append(f"{label}: " + ("; ".join(facts) if facts else "no details were detected"))
        blocks = [
            {"heading": "Papers included", "body": [
                f"{label} ({name})" if label != name else name for label, name in zip(comparison.labels, comparison.names)
            ]},
            {"heading": "Paper comparison table", "body": [
                " | ".join(f"{col}: {val}" for col, val in zip(matrix.columns, row) if val)
                for row in matrix.rows
            ]},
            {"heading": "Paper overview", "body": [
                f"{row['Aspect']}: " + " | ".join(f"{label}: {row[label]}" for label in comparison.labels)
                for row in comparison.overview
            ]},
            {"heading": "Problems, findings, and limitations", "body": detail_lines},
            {"heading": "Topic overlap", "body": [
                f"{comparison.labels[i]} and {comparison.labels[j]}: {score:.0%} vocabulary overlap"
                for i, j, score in ((i, j, comparison.similarity[i][j])
                                    for i in range(len(comparison.labels)) for j in range(i + 1, len(comparison.labels)))
            ]},
            {"heading": "Shared and differing study details", "body": [
                *[
                    f"{aspect} shared by all: {', '.join(overlap.shared_all)}"
                    for aspect, overlap in comparison.overlap.items() if overlap.shared_all
                ],
                *[
                    f"{aspect} shared by {', '.join(comparison.labels[index] for index in owners)}: {item}"
                    for aspect, overlap in comparison.overlap.items() for item, owners in overlap.partial
                ],
                *[
                    f"{comparison.labels[index]} only: {aspect} {', '.join(items)}"
                    for aspect, overlap in comparison.overlap.items()
                    for index, items in enumerate(overlap.unique) if items
                ],
                *[
                    f"{comparison.labels[index]}: distinctive terms {', '.join(terms)}"
                    for index, terms in enumerate(comparison.distinct_terms) if terms
                ],
            ] or ["No shared or distinct details were detected."]},
            {"heading": "Reported metrics", "body": [
                f"{row['Metric']}: " + " | ".join(f"{label}: {row[label]}" for label in comparison.labels)
                for row in comparison.metric_rows
            ] or ["No numeric metric values were detected."]},
            {"heading": "Key differences", "body": comparison.key_differences or ["No key differences were detected."]},
            {"heading": "Exact metric gaps", "body": comparison.metric_notes or ["No metric is reported by two or more papers in the same unit."]},
            {"heading": "Common themes", "body": comparison.shared_terms or ["No common themes were detected."]},
            {"heading": "Possible research opportunities", "body": comparison.opportunities or ["No automatic suggestions were found."]},
            {"heading": "Future work stated by the authors", "body": [
                f"{comparison.labels[index]}: {text}" for index, text in comparison.future_work
            ] or ["No future-work statements were detected."]},
        ]
        entries.append({"title": "Paper comparison", "sections": blocks})
    return entries
