"""Shared state handed to every tab: the chosen paper, the corrected citation data and the chosen citation style."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Tuple

import streamlit as st

from core.citations import clean_extra, normalize_style, with_overrides
from core.key_info import KeyInfo
from core.pipeline import PaperAnalysis


@dataclass
class TabContext:
    a: PaperAnalysis
    analyses: Dict[str, PaperAnalysis]
    cited_ki: KeyInfo            # detected title/authors/year with the person's corrections applied
    citation_style: str          # one of core.citations.STYLES
    log: object                  # logger that redacts secrets
    cited_extra: dict = field(default_factory=dict)      # journal, volume, issue, pages, doi (e.g. from Crossref)
    show_all: bool = False       # True when "All papers" overview is selected in a multi-paper workspace


def cited_info(a: PaperAnalysis) -> Tuple[KeyInfo, dict]:
    """A paper's citation data with the person's corrections and any looked-up details applied."""
    ki = with_overrides(a.key_info,
                        st.session_state.get(f"cite_title_{a.sha256}"),
                        st.session_state.get(f"cite_authors_{a.sha256}"),
                        st.session_state.get(f"cite_year_{a.sha256}"))
    return ki, clean_extra(st.session_state.get(f"cite_extra_{a.sha256}"))


def build_context(analyses: Dict[str, PaperAnalysis], sha: str, log, show_all: bool = False) -> TabContext:
    """Widget values are already in session_state at the start of a rerun, so corrections typed in the Insights tab
    reach the exports in the Summary tab on the same run."""
    a = analyses[sha]
    cited, extra = cited_info(a)
    return TabContext(a, analyses, cited, normalize_style(st.session_state.get("cite_style")), log, extra, show_all)
