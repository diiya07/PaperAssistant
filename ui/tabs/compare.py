"""Compare tab: 2 to 10 papers side by side, with paper comparison table and exports."""
import streamlit as st

from core.compare import compare_papers
from core.config import LIMITS
from core.export import build_comparison_report, build_matrix_pdf
from core.export_xlsx import build_comparison_xlsx
from core.export_docx import build_comparison_docx
from core.lit_matrix import build_matrix, matrix_to_xlsx
from core.security import safe_label
from ui.components import info_card
from ui.tabs.common import download
from ui.tabs.context import TabContext
from ui.views import render_comparison


def render(ctx: TabContext) -> None:
    analyses = ctx.analyses
    keys = list(analyses)
    if len(keys) < 2:
        info_card("Multi-paper comparison",
                  f"Upload and analyze at least 2 papers (up to {LIMITS.max_files}) to compare them.")
        return

    with st.container(border=True):
        st.markdown("##### Comparison studio")
        chosen = st.multiselect("Papers to compare", keys, default=keys[: LIMITS.max_files],
                                max_selections=LIMITS.max_files,
                                format_func=lambda k: safe_label(analyses[k].name))
        if len(chosen) < 2:
            st.info("Select at least two papers.")
            return
        comparison = compare_papers([analyses[k] for k in chosen])
        table = build_matrix([analyses[k] for k in chosen])
        e1, e2, e3 = st.columns(3, vertical_alignment="center")
        with e1:
            def _full_pdf() -> bytes:
                import inspect
                if len(inspect.signature(build_comparison_report).parameters) >= 2:
                    return build_comparison_report(comparison, table)
                return build_comparison_report(comparison)
            with st.container(key="comparison-paper-download"):
                download("Full comparison (PDF)", _full_pdf,
                         "paper_comparison.pdf", "application/pdf", "dl_compare_pdf", ctx.log)
        with e2:
            download("Comparison (Word)", lambda: build_comparison_docx(comparison),
                     "paper_comparison.docx",
                     "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                     "dl_compare_docx", ctx.log)
        with e3:
            download("Comparison (Excel)", lambda: build_comparison_xlsx(comparison),
                     "paper_comparison.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     "dl_compare_xlsx", ctx.log)

    with st.container(border=True):
        st.markdown("##### Paper comparison table")
        st.caption("Papers × study attributes", help="Rows are papers and columns are study attributes. Scan across methods, datasets, findings and limitations. Details may be missing when the paper does not state them clearly.")
        st.dataframe([dict(zip(table.columns, r)) for r in table.rows], hide_index=True, use_container_width=True)
        m0, m1, _ = st.columns([1.3, 1.3, 1.4], vertical_alignment="center")
        with m0:
            download("Comparison table (PDF)", lambda: build_matrix_pdf(table), "paper_comparison_table.pdf", "application/pdf",
                     "dl_comparison_table_pdf", ctx.log)
        with m1:
            download("Comparison table (Excel)", lambda: matrix_to_xlsx(table), "paper_comparison_table.xlsx",
                     "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "dl_comparison_table_xlsx", ctx.log)

    render_comparison(comparison)
