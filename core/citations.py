"""Citations in APA, MLA, IEEE, Harvard, Chicago (author-date), BibTeX and RIS.

Only title, authors and year are known (they are detected automatically and can be corrected by the person).
Journal, volume, pages and DOI are NOT detected, so every style is a partial reference to complete by hand.
Every output is built from cleaned single-line strings (no control characters, no line breaks, no backticks),
so hostile text cannot add fields or break out of the code block that shows the citation.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import replace
from datetime import date
from typing import Callable, Dict, List, Mapping, Optional, Tuple

from core.key_info import KeyInfo
from core.security import strip_control_chars

STYLES = ("APA", "MLA", "IEEE", "Harvard", "Chicago", "BibTeX", "RIS")
DEFAULT_STYLE = "APA"
# file extension and MIME type of a downloaded citation, per style
STYLE_FILES: Dict[str, Tuple[str, str]] = {
    "BibTeX": ("bib", "application/x-bibtex"),
    "RIS": ("ris", "application/x-research-info-systems"),
}
MAX_AUTHORS = 20            # limit for names the person types
_MAX_FORMAT_AUTHORS = 50    # hard cap while formatting detected names

_BIB_ESC = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%", "&": r"\&", "$": r"\$",
            "#": r"\#", "_": r"\_", "^": r"\^{}", "~": r"\~{}"}
_PARTICLES = frozenset("van von der den de del della di da du la le bin ibn al el dos das do".split())


# ------------------------------------------------------------------ user-supplied metadata
def parse_authors(text: str) -> List[str]:
    """Author names typed by the user: separated by semicolons, or by commas / 'and' when no semicolon is used."""
    text = _clean(text or "", 600)
    if not text:
        return []
    parts = re.split(r";", text) if ";" in text else re.split(r",|\band\b|&", text)
    names = [_clean(x, 80) for x in parts]
    return [n for n in names if n][:MAX_AUTHORS]


def parse_year(text: str) -> Optional[int]:
    """A four-digit year between 1900 and next year, otherwise None."""
    m = re.fullmatch(r"\s*(\d{4})\s*", text or "")
    if not m:
        return None
    year = int(m.group(1))
    return year if 1900 <= year <= date.today().year + 1 else None


def with_overrides(ki: KeyInfo, title: Optional[str] = None, authors: Optional[str] = None,
                   year: Optional[str] = None) -> KeyInfo:
    """Copy of ki with user corrections applied. None keeps the detected value; "" clears it."""
    changes = {}
    if title is not None:
        changes["title"] = _clean(title, 200) or None
    if authors is not None:
        changes["authors"] = parse_authors(authors)
    if year is not None:
        changes["year"] = parse_year(year)
    return replace(ki, **changes)


# ------------------------------------------------------------------ cleaning and names
def _clean(text: str, limit: int = 300) -> str:
    return re.sub(r"\s+", " ", strip_control_chars(text or "")).replace("`", "'").strip()[:limit]


def _bib(text: str) -> str:
    return "".join(_BIB_ESC.get(c, c) for c in _clean(text))


def _initials(given: str) -> str:
    """'Anita Kumari' -> 'A. K.'   'Jean-Paul' -> 'J.-P.'   'A. B.' stays 'A. B.'"""
    out = []
    for tok in given.split():
        if not tok[:1].isalpha():
            continue
        out.append("-".join(p[0].upper() + "." for p in tok.split("-") if p[:1].isalpha()))
    return " ".join(out)


def _split_name(full: str, initials_only: bool = True) -> Tuple[str, str]:
    """(family name, given names or initials). Handles 'Last, First' and particles such as 'van der Berg'."""
    name = _clean(full, 80)
    if not name:
        return "", ""
    if "," in name:
        family, given = (x.strip() for x in name.split(",", 1))
    else:
        parts = name.split()
        i = len(parts) - 1
        while i > 1 and parts[i - 1].lower() in _PARTICLES:     # keep 'van der' with the surname (a given name stays)
            i -= 1
        family, given = " ".join(parts[i:]), " ".join(parts[:i])
    return family, (_initials(given) if initials_only else given)


def _people(ki: KeyInfo) -> List[Tuple[str, str, str]]:
    """[(family, given, initials)] for every usable author."""
    out = []
    for a in (ki.authors or [])[:_MAX_FORMAT_AUTHORS]:
        family, given = _split_name(a, initials_only=False)
        if family:
            out.append((family, given, _initials(given)))
    return out


def _year(ki: KeyInfo) -> str:
    return str(ki.year) if ki.year else "n.d."


def _title(ki: KeyInfo, file_name: str) -> str:
    return _clean(ki.title or file_name, 200).rstrip(".")


def _join_and(items: List[str], oxford: bool, word: str = "and") -> str:
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return f"{items[0]} {word} {items[1]}"
    return ", ".join(items[:-1]) + ("," if oxford else "") + f" {word} " + items[-1]


def _sentence(text: str) -> str:
    """End with one full stop: 'Title' -> 'Title.'   'Why?' and 'n.d.' stay as they are."""
    return text if text[-1:] in ".?!" else text + "."


def _quoted(title: str, mark: str = '"') -> str:
    """Quote a title with the closing punctuation inside the quotes: "Title." / "Why?" """
    inner = title if title[-1:] in "?!" else title + "."
    return f"{mark}{inner}{mark}"


# ------------------------------------------------------------------ optional publication details
_DOI = re.compile(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]{1,200}")
_SMALL = re.compile(r"[A-Za-z0-9][A-Za-z0-9.\-/ ]{0,19}")
_PAGES = re.compile(r"[A-Za-z0-9][A-Za-z0-9.\-]{0,29}")


def clean_extra(extra: Optional[Mapping[str, str]]) -> Dict[str, str]:
    """Keep only valid publication details: journal, volume, issue, pages (as 123-145) and doi. Anything else is dropped,
    so details from a lookup or a form can never add odd text to a citation."""
    out: Dict[str, str] = {}
    if not extra:
        return out
    journal = _clean(str(extra.get("journal") or ""), 200)
    if journal:
        out["journal"] = journal
    for key in ("volume", "issue"):
        v = _clean(str(extra.get(key) or ""), 20)
        if v and _SMALL.fullmatch(v):
            out[key] = v
    pages = _clean(str(extra.get("pages") or ""), 30).replace("\u2013", "-").replace("\u2014", "-").replace(" ", "")
    if pages and _PAGES.fullmatch(pages):
        out["pages"] = pages
    doi = _clean(str(extra.get("doi") or ""), 220)
    if doi and _DOI.fullmatch(doi):
        out["doi"] = doi
    return out


def _vol_issue(x: Dict[str, str]) -> str:
    return (x["volume"] + (f"({x['issue']})" if x.get("issue") else "")) if x.get("volume") else ""


# ------------------------------------------------------------------ styles
def apa(ki: KeyInfo, file_name: str, extra: Optional[Mapping[str, str]] = None) -> str:
    names = [(f, i) for f, _g, i in _people(ki)]
    fmt = [f"{f}, {i}".strip().rstrip(",") for f, i in names]
    if not fmt:
        authors = "Unknown author"
    elif len(fmt) == 1:
        authors = fmt[0]
    else:
        authors = ", ".join(fmt[:-1]) + ", & " + fmt[-1]
    base = f"{authors} ({_year(ki)}). {_sentence(_title(ki, file_name))}"
    x = clean_extra(extra)
    src = ", ".join(p for p in (x.get("journal"), _vol_issue(x), x.get("pages")) if p)
    if src:
        base += f" {src}."
    return base + (f" https://doi.org/{x['doi']}" if x.get("doi") else "")


def mla(ki: KeyInfo, file_name: str, extra: Optional[Mapping[str, str]] = None) -> str:
    people = _people(ki)
    first = [f"{f}, {g}".rstrip(", ") for f, g, _ in people[:1]]
    if len(people) == 1:
        authors = first[0]
    elif len(people) == 2:
        second = f"{people[1][1]} {people[1][0]}".strip()
        authors = f"{first[0]}, and {second}"
    elif people:
        authors = first[0] + ", et al"
    else:
        authors = ""
    head = authors + ". " if authors else ""
    x = clean_extra(extra)
    if not x:
        return f"{head}{_quoted(_title(ki, file_name))} {_sentence(_year(ki))}"
    parts = [p for p in (x.get("journal"), f"vol. {x['volume']}" if x.get("volume") else "",
                         f"no. {x['issue']}" if x.get("issue") else "", _year(ki),
                         f"pp. {x['pages']}" if x.get("pages") else "", f"https://doi.org/{x['doi']}" if x.get("doi") else "") if p]
    return f"{head}{_quoted(_title(ki, file_name))} " + _sentence(", ".join(parts))


def ieee(ki: KeyInfo, file_name: str, extra: Optional[Mapping[str, str]] = None) -> str:
    people = _people(ki)
    names = [f"{i} {f}".strip() for f, _g, i in people]
    if len(names) > 6:
        authors = names[0] + " et al."
    else:
        authors = _join_and(names, oxford=True)
    head = authors + ", " if authors else ""
    x = clean_extra(extra)
    if not x:
        return f'{head}"{_title(ki, file_name)}," {_sentence(_year(ki))}'
    parts = [p for p in (x.get("journal"), f"vol. {x['volume']}" if x.get("volume") else "",
                         f"no. {x['issue']}" if x.get("issue") else "", f"pp. {x['pages']}" if x.get("pages") else "",
                         _year(ki), f"doi: {x['doi']}" if x.get("doi") else "") if p]
    return f'{head}"{_title(ki, file_name)}," ' + _sentence(", ".join(parts))


def harvard(ki: KeyInfo, file_name: str, extra: Optional[Mapping[str, str]] = None) -> str:
    people = _people(ki)
    names = [f"{f}, {i}".strip().rstrip(",") for f, _g, i in people]
    if len(names) >= 4:
        authors = names[0] + " et al."
    else:
        authors = _join_and(names, oxford=False)
    head = authors if authors else "Unknown author"
    x = clean_extra(extra)
    pages = f"pp. {x['pages']}" if x.get("pages") else ""
    src = ", ".join(p for p in (x.get("journal"), _vol_issue(x), pages) if p)
    base = f"{head} ({_year(ki)}) '{_title(ki, file_name)}'" + (f", {src}." if src else ".")
    return base + (f" doi:{x['doi']}" if x.get("doi") else "")


def chicago(ki: KeyInfo, file_name: str, extra: Optional[Mapping[str, str]] = None) -> str:
    """Chicago author-date style."""
    people = _people(ki)
    names = []
    for k, (f, g, _i) in enumerate(people):
        names.append(f"{f}, {g}".rstrip(", ") if k == 0 else f"{g} {f}".strip())
    if len(names) > 10:
        names = names[:7] + ["et al."]
        authors = ", ".join(names)
    elif len(names) == 2:
        authors = f"{names[0]}, and {names[1]}"          # the first name is inverted, so a comma is needed
    else:
        authors = _join_and(names, oxford=True)
    title = _quoted(_title(ki, file_name))
    x = clean_extra(extra)
    src = x.get("journal", "")
    if src and x.get("volume"):
        src += f" {x['volume']}" + (f" ({x['issue']})" if x.get("issue") else "")
    if x.get("pages"):
        src += (": " if src else "") + x["pages"]
    tail = (f" {src}." if src else "") + (f" https://doi.org/{x['doi']}" if x.get("doi") else "")
    if authors:
        return f"{authors.rstrip('.')}. {_sentence(_year(ki))} {title}{tail}"
    return f"{title} {_sentence(_year(ki))}{tail}"


def bibtex(ki: KeyInfo, file_name: str, extra: Optional[Mapping[str, str]] = None) -> str:
    names = [_split_name(a, initials_only=False) for a in (ki.authors or [])[:_MAX_FORMAT_AUTHORS]]
    first_last = next((l for l, _ in names if l), "paper")
    title = _clean(ki.title or file_name, 200)
    first_word = (re.findall(r"[A-Za-z]{3,}", title) or ["paper"])[0]
    ascii_key = lambda t: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower())
    key = (ascii_key(first_last) or "paper") + (str(ki.year) if ki.year else "nd") + (ascii_key(first_word) or "x")
    authors = " and ".join(f"{_bib(l)}, {_bib(i)}".rstrip(", ") for l, i in names if l)
    lines = [f"@article{{{key},", f"  title = {{{_bib(title)}}},"]
    if authors:
        lines.append(f"  author = {{{authors}}},")
    if ki.year:
        lines.append(f"  year = {{{ki.year}}},")
    x = clean_extra(extra)
    if x.get("journal"):
        lines.append(f"  journal = {{{_bib(x['journal'])}}},")
    if x.get("volume"):
        lines.append(f"  volume = {{{_bib(x['volume'])}}},")
    if x.get("issue"):
        lines.append(f"  number = {{{_bib(x['issue'])}}},")
    if x.get("pages"):
        lines.append(f"  pages = {{{_bib(x['pages'].replace('-', '--'))}}},")
    if x.get("doi"):
        lines.append(f"  doi = {{{x['doi']}}},")                      # validated characters only; no escaping wanted here
    lines.append("  note = {" + ("Some details came from an outside lookup; verify before citing" if x
                                  else "Metadata detected automatically; verify before citing") + "}")
    lines.append("}")
    return "\n".join(lines)


def ris(ki: KeyInfo, file_name: str, extra: Optional[Mapping[str, str]] = None) -> str:
    """RIS record. Every value is a single cleaned line, so text cannot inject extra RIS tags."""
    x = clean_extra(extra)
    lines = ["TY  - " + ("JOUR" if x.get("journal") else "GEN"), f"TI  - {_clean(ki.title or file_name, 200)}"]
    for f, g, _i in _people(ki):
        lines.append(f"AU  - {f}, {g}".rstrip(", "))
    if ki.year:
        lines.append(f"PY  - {ki.year}")
    if x.get("journal"):
        lines.append(f"JO  - {x['journal']}")
    if x.get("volume"):
        lines.append(f"VL  - {x['volume']}")
    if x.get("issue"):
        lines.append(f"IS  - {x['issue']}")
    if x.get("pages"):
        first, _, last = x["pages"].partition("-")
        lines.append(f"SP  - {first}")
        if last:
            lines.append(f"EP  - {last}")
    if x.get("doi"):
        lines.append(f"DO  - {x['doi']}")
    lines += ["N1  - " + ("Some details came from an outside lookup; verify before citing" if x
                          else "Metadata detected automatically; verify before citing"), "ER  - "]
    return "\n".join(lines)


_FORMATTERS: Dict[str, Callable[..., str]] = {
    "APA": apa, "MLA": mla, "IEEE": ieee, "Harvard": harvard, "Chicago": chicago, "BibTeX": bibtex, "RIS": ris,
}


def normalize_style(style: Optional[str]) -> str:
    """Unknown or missing style names fall back to APA (the session could hold a stale value)."""
    return style if style in _FORMATTERS else DEFAULT_STYLE


def format_citation(ki: KeyInfo, file_name: str, style: Optional[str] = DEFAULT_STYLE,
                    extra: Optional[Mapping[str, str]] = None) -> str:
    """Citation text. `extra` may hold journal, volume, issue, pages and doi (validated by clean_extra)."""
    return _FORMATTERS[normalize_style(style)](ki, file_name, extra)


def citation_file(style: Optional[str]) -> Tuple[str, str]:
    """(file extension, MIME type) for downloading a citation in this style."""
    return STYLE_FILES.get(normalize_style(style), ("txt", "text/plain"))
