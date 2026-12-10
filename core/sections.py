"""Rule-based section detection (heading lookup, no ML).

Handles numbered / roman / "Chapter N" headings, ALL-CAPS and Title Case, inline "Abstract:" labels,
sub-headings, keyword lines, and common English / Spanish / French / German / Portuguese heading names.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional, Tuple

from core.config import LIMITS
from core.preprocess import split_sentences, unwrap

_LOOKUP_SRC = {
    "abstract": ["abstract", "executive summary", "resumen", "resume", "resumo", "zusammenfassung"],
    "introduction": ["introduction", "background", "background and motivation", "motivation", "introduction and background",
                     "introduccion", "antecedentes", "contexte", "einleitung", "hintergrund", "introducao"],
    "related_work": ["related work", "related works", "literature review", "background and related work", "previous work",
                     "prior work", "state of the art", "literature review and hypotheses",
                     "literature review and hypothesis development", "theoretical background", "theoretical framework",
                     "review of literature", "review of related literature", "conceptual framework", "related studies",
                     "previous studies", "revision de la literatura", "marco teorico", "etat de l'art",
                     "revue de la litterature", "travaux connexes", "stand der forschung", "verwandte arbeiten",
                     "theoretischer hintergrund", "revisao da literatura", "referencial teorico"],
    "methodology": ["methodology", "methods", "method", "materials and methods", "methods and materials", "approach",
                    "proposed method", "proposed methodology", "proposed approach", "proposed system",
                    "proposed framework", "proposed model", "system design", "system architecture", "model",
                    "model architecture", "experimental setup", "experiment setup", "experimental design",
                    "implementation", "dataset", "datasets", "data", "data collection", "data and methods", "framework",
                    "problem formulation", "preliminaries", "research design", "research methodology", "study design",
                    "research methods", "experimental methods", "experimental procedure", "data and methodology",
                    "methodology and data", "model description", "system model", "materials and procedures",
                    "metodologia", "metodos", "metodo", "materiales y metodos", "diseno de la investigacion",
                    "methodologie", "methodes", "methode", "materiel et methodes", "methodik", "methoden",
                    "methode", "material und methoden", "materiais e metodos",
                    "experimental", "experimental section", "design", "design and implementation", "design and methods",
                    "study area", "materials and procedures", "empirical strategy", "empirical approach",
                    "identification strategy", "data and sample", "sample and data", "data description"],
    "results": ["results", "results and discussion", "experimental results", "experiments", "experiments and results",
                "results and analysis", "evaluation", "findings", "performance evaluation", "performance analysis",
                "analysis", "main results", "findings and discussion", "data analysis and results", "results and findings",
                "analysis and results", "empirical results", "experimental evaluation", "evaluation and results",
                "key results", "resultados", "resultados y discusion", "hallazgos", "resultats", "resultats et discussion",
                "ergebnisse", "ergebnisse und diskussion", "resultados e discussao", "case presentation", "case description", "case report", "case summary",
                "clinical presentation"],
    "discussion": ["discussion", "general discussion", "discussion and implications", "implications", "discusion", "diskussion", "discussao"],
    "conclusion": ["conclusion", "conclusions", "conclusion and future work", "conclusions and future work",
                   "conclusion and future scope", "concluding remarks", "summary and conclusions", "conclusions and outlook",
                   "summary", "conclusions and recommendations", "conclusion and recommendations", "final remarks",
                   "summary and future work", "conclusion and implications", "conclusions and implications",
                   "discussion and conclusion", "discussion and conclusions", "implications and conclusion",
                   "conclusiones", "conclusiones y recomendaciones", "consideraciones finales",
                   "conclusion et perspectives", "fazit", "schlussfolgerung", "schlussfolgerungen",
                   "conclusao", "conclusoes"],
    "limitations": ["limitations", "limitations and future work", "threats to validity", "limitations and future research",
                    "limitations of the study", "study limitations", "limitations and directions for future research",
                    "limitations and implications", "limitaciones", "limites", "limitationen", "einschrankungen",
                    "grenzen", "limitacoes"],
    "future_work": ["future work", "future directions", "future research", "future scope", "future research directions",
                    "directions for future research", "future studies", "recommendations", "open challenges",
                    "open problems", "challenges and future directions", "open challenges and future directions",
                    "future directions and open challenges", "research directions", "outlook",
                    "trabajo futuro", "trabajos futuros", "lineas futuras de investigacion", "perspectives",
                    "travaux futurs", "ausblick", "zukunftige arbeiten", "trabalhos futuros"],
    "references": ["references", "bibliography", "works cited", "literature cited", "references and notes",
                   "referencias", "bibliografia", "referencias bibliograficas", "references bibliographiques",
                   "bibliographie", "literatur", "literaturverzeichnis", "quellenverzeichnis", "referencias bibliograficas"],
    "ignored": ["acknowledgments", "acknowledgements", "acknowledgment", "acknowledgement", "appendix", "appendices",
                "supplementary material", "declaration of competing interest", "conflict of interest",
                "conflicts of interest", "author contributions", "funding", "data availability",
                "data availability statement", "ethics statement", "credit authorship contribution statement",
                "competing interests", "disclosure statement", "agradecimientos", "anexo", "anexos", "apendice",
                "remerciements", "annexe", "annexes", "danksagung", "anhang", "agradecimentos"],
}


def _fold(s: str) -> str:
    """Lowercase and strip accents so 'Introducci\u00f3n' == 'introduccion'."""
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


LOOKUP: Dict[str, str] = {_fold(p): canon for canon, phrases in _LOOKUP_SRC.items() for p in phrases}

CONTENT_SECTIONS = {"abstract", "introduction", "related_work", "methodology", "results",
                    "discussion", "conclusion", "limitations", "future_work"}
EXCLUDED = {"references", "ignored"}
SECTION_LABELS = {
    "abstract": "Abstract", "introduction": "Introduction", "related_work": "Related work",
    "methodology": "Methodology", "results": "Results", "discussion": "Discussion",
    "conclusion": "Conclusion", "limitations": "Limitations", "future_work": "Future work",
}

_CHAPTER = re.compile(r"^(?:chapter|chapitre|cap[i\u00ed]tulo|kapitel)\s+(?:\d+|[IVXivx]+)\s*[:.\-\u2013\u2014]?\s*(?P<title>.*)$", re.I)
_NUMBERED = re.compile(r"^(?P<num>\d+(?:\.\d+)*\.?|[IVX]+\.)\s+(?P<title>[^\W\d_].*)$")
_LETTER_SUB = re.compile(r"^[A-Z]\.\s+[A-Z][^.]{2,60}$")
_KEYWORDS = re.compile(r"^(keywords?|key words|index terms|jel (?:classification|codes?)|ccs concepts|msc|pacs|acm reference format|palabras clave|palavras-chave|mots-cl[e\u00e9]s|"
                       r"schl[u\u00fc]sselw[o\u00f6]rter)\s*[:\-\u2014\u2013]", re.I)
_ABSTRACT_INLINE = re.compile(r"^(?:abstract|summary|resumen|resumo|r[e\u00e9]sum[e\u00e9]|zusammenfassung)"
                              r"\s*[-\u2014\u2013:.]\s*(?P<rest>\S.*)$", re.I)
_APPENDIX = re.compile(r"^(appendix|appendices|anexo|apendice|annexe|anhang)\b")


@dataclass
class Section:
    canon: str
    heading: str
    body: str


@dataclass
class Sections:
    items: List[Section] = field(default_factory=list)

    @property
    def found(self) -> List[str]:
        out: List[str] = []
        for s in self.items:
            if s.canon in CONTENT_SECTIONS and s.canon not in out:
                out.append(s.canon)
        return out

    @property
    def has_structure(self) -> bool:
        return len(self.found) >= 2

    def get(self, canon: str) -> str:
        return "\n".join(s.body for s in self.items if s.canon == canon).strip()

    def front(self) -> str:
        return "\n".join(s.body for s in self.items if s.canon == "front").strip()

    def prose_items(self) -> Iterator[Tuple[str, str]]:
        """(canon, body) for text that should be summarised."""
        for s in self.items:
            if s.canon in EXCLUDED or not s.body.strip():
                continue
            if s.canon == "front" and self.has_structure:
                continue
            yield ("body" if s.canon in ("front", "other") else s.canon), s.body


# Fallback for UNKNOWN top-level numbered headings such as "IV. SIMULATION RESULTS". First match wins.
# Bare "methods"/"approach" are deliberately excluded: in a survey, "Post-hoc Explanation Methods" is a topic.
_FUZZY = [
    ("limitations", re.compile(r"limitation")),
    ("future_work", re.compile(r"future|open (?:challenge|problem)")),
    ("conclusion", re.compile(r"conclu|concluding")),
    ("discussion", re.compile(r"discussion")),
    ("results", re.compile(r"result|finding|evaluation|experiment|simulation|ablation|performance")),
    ("methodology", re.compile(r"methodolog|strategy|procedure|material|\bdata\b|sample|set-?up|design|formulation|"
                               r"system model|implementation")),
    ("related_work", re.compile(r"related|literature|theoretical|hypothes|conceptual")),
    ("introduction", re.compile(r"introduc")),
]


def _fuzzy_canon(key: str) -> Optional[str]:
    for canon, rx in _FUZZY:
        if rx.search(key):
            return canon
    return None


def _parse_heading(line: str) -> Optional[Tuple[str, str]]:
    """Return (canon | 'other' | 'sub', title) or None if the line is not a heading."""
    if len(line) > 80:
        return None
    num, title = None, line
    m = _CHAPTER.match(line)
    if m:
        num, title = "chapter", m.group("title") or ""
    else:
        m = _NUMBERED.match(line)
        if m:
            num, title = m.group("num"), m.group("title")
    key = re.sub(r"\s+", " ", _fold(title.strip().rstrip(":.").strip())).replace("&", "and").replace("\u2019", "'")
    if key in LOOKUP:
        return LOOKUP[key], title
    if _APPENDIX.match(key):
        return "ignored", title
    if num == "chapter":
        return (_fuzzy_canon(key) or "other"), title
    if num is None:
        if _LETTER_SUB.match(line) and len(line.split()) <= 9:
            return "sub", line                                   # e.g. "A. Data Preparation"
        return None
    words = title.split()
    if len(words) > 9 or line.endswith(".") or not title[0].isupper():
        return None
    if sum(c.isdigit() for c in title) > len(title) * 0.2:
        return None
    depth = num.rstrip(".").count(".") + 1
    if depth == 1:
        return (_fuzzy_canon(key) or "other"), title
    return "sub", title


def detect_sections(text: str) -> Sections:
    items: List[Section] = []
    canon, heading, lines = "front", "", []
    seen_refs = False

    def flush() -> None:
        body = "\n".join(lines).strip()
        if body or canon != "front":
            items.append(Section(canon, heading, body))

    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            lines.append("")
            continue
        if _KEYWORDS.match(line):
            continue
        m = _ABSTRACT_INLINE.match(line)
        if m and len(m.group("rest")) > 30:
            flush()
            canon, heading, lines = "abstract", "Abstract", [m.group("rest")]
            continue
        h = _parse_heading(line)
        if h is None:
            lines.append(line)
            continue
        kind, title = h
        if canon == "front" and kind in ("sub", "other"):
            lines.append(line)                                   # title blocks: only real headings end the front
            continue
        if kind == "sub":
            continue                                             # sub-heading: stay in the current section
        if kind == "other" and seen_refs:
            kind = "ignored"                                     # appendices after the reference list
        flush()
        canon, heading, lines = kind, title, []
        seen_refs = seen_refs or kind == "references"
    flush()
    return Sections(items)


def summarize_sections(sections: Sections, words: Optional[int] = None) -> Dict[str, Optional[str]]:
    """Short extractive summary for Introduction, Methodology, Results, Conclusion."""
    from core.summarizer import Sentence, rank_sentences, select

    words = words or LIMITS.section_summary_words
    out: Dict[str, Optional[str]] = {}
    for canon in ("introduction", "methodology", "results", "conclusion"):
        body = sections.get(canon)
        if canon == "conclusion":
            body = "\n".join(filter(None, [body, sections.get("future_work")]))
        if canon == "results":
            body = "\n".join(filter(None, [body, sections.get("discussion")]))
        sents = [Sentence(s, canon) for s in split_sentences(unwrap(body))] if body else []
        if len(unwrap(body).split()) < 40:
            out[canon] = None
            continue
        out[canon] = select(rank_sentences(sents), words) or None
    return out
