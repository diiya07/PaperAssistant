"""Chinese and Japanese support: detection, sentence splitting, word counts and tokenizing.

These languages are written without spaces, so the English rules (split on spaces, split on ". ") do not work.
  * Tokenizing uses `jieba` (Chinese) or `fugashi` + a dictionary such as `unidic-lite` (Japanese) when they are
    installed (requirements-optional.txt). Without them the code falls back to simple rules that still work:
    Japanese kanji/katakana runs as words, Chinese character pairs. Nothing breaks when they are missing.
  * "Words" for length targets and reading time are counted as about two characters per word.
  * Sections, key information and readability are English-based and stay limited for these languages.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import List, Optional, Sequence, Tuple

_KANA = re.compile(r"[\u3040-\u309f\u30a0-\u30ff\u31f0-\u31ff\uff66-\uff9f]")
_HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_CJK = re.compile(r"[\u3040-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff66-\uff9f]")
_CJK_RUN = re.compile(r"[\u3040-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff66-\uff9f]+")
_HIRAGANA = re.compile(r"[\u3040-\u309f]")
_JA_CHUNK = re.compile(r"[\u30a0-\u30ff\u31f0-\u31ff\uff66-\uff9f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u30fc]+")
_ENDERS = "\u3002\uff01\uff1f!?\u2026"                    # 。！？!?…
_CLOSERS = "\u300d\u300f\uff09)\u201d\u2019\"'\u3011\u3015"        # 」』）)”’"'】〕
SAMPLE_CHARS = 20000
CJK_SHARE = 0.3
MAX_RUN = 5000                                            # longest run given to a tokenizer at once

ZH_STOP_CHARS = frozenset("\u7684\u4e86\u662f\u5728\u548c\u4e0e\u53ca\u7b49\u4e3a\u5bf9\u4e5f\u5c31\u90fd\u800c\u8be5\u672c\u8fd9\u90a3\u5176\u6216\u53c8\u4ece\u5230\u628a\u88ab\u5c06\u8981\u4f1a\u80fd\u53ef\u4ee5\u4e2d\u4e0a\u4e0b\u4e0d\u6709\u6bd4\u53ca\u4e4b\u4e8e\u4ee5\u5e76\u4e14\u5219\u5373\u4e3a\u662f")
ZH_STOP_WORDS = frozenset({"\u6211\u4eec", "\u4ed6\u4eec", "\u53ef\u4ee5", "\u901a\u8fc7", "\u8fdb\u884c", "\u4f7f\u7528", "\u4ee5\u53ca", "\u4e00\u4e2a", "\u4e00\u79cd",
                           "\u56e0\u6b64", "\u6240\u4ee5", "\u5176\u4e2d", "\u8fd9\u4e2a", "\u8fd9\u79cd", "\u7814\u7a76", "\u65b9\u6cd5", "\u672c\u6587", "\u4e3b\u8981", "\u4ee5\u53ca"})
JA_STOP_WORDS = frozenset({"\u3053\u3068", "\u3082\u306e", "\u3053\u308c", "\u3053\u306e", "\u305d\u306e", "\u3088\u3046", "\u305f\u3081", "\u672c\u7814\u7a76", "\u672c\u8ad6\u6587", "\u7814\u7a76", "\u65b9\u6cd5"})
_JA_KEEP_POS = {"\u540d\u8a5e", "\u52d5\u8a5e", "\u5f62\u5bb9\u8a5e", "\u526f\u8a5e"}                 # 名詞 動詞 形容詞 副詞

_loaded: dict = {}


# ------------------------------------------------------------------ detection and counting
def has_cjk(text: str) -> bool:
    return bool(_CJK.search(text or ""))


def cjk_share(text: str) -> float:
    """Share of letters/digits that are Chinese or Japanese characters, from the first part of the text."""
    sample = (text or "")[:SAMPLE_CHARS]
    cjk = len(_CJK.findall(sample))
    if not cjk:
        return 0.0
    other = sum(1 for c in sample if c.isalnum()) - cjk
    return cjk / max(1, cjk + max(0, other))


def is_cjk_text(text: str, threshold: float = CJK_SHARE) -> bool:
    return cjk_share(text) >= threshold


def language(text: str) -> str:
    """'ja', 'zh' or 'other'. Japanese is recognised by kana, which Chinese does not use."""
    if not is_cjk_text(text):
        return "other"
    sample = (text or "")[:SAMPLE_CHARS]
    kana, han = len(_KANA.findall(sample)), len(_HAN.findall(sample))
    return "ja" if kana >= 0.1 * max(1, kana + han) else "zh"


def word_count(text: str) -> int:
    """Words in the usual sense, with Chinese/Japanese characters counted as one word per two characters.
    Identical to len(text.split()) for text without such characters."""
    if not text:
        return 0
    if not _CJK.search(text):
        return len(text.split())
    n_cjk = len(_CJK.findall(text))
    return len(_CJK.sub(" ", text).split()) + math.ceil(n_cjk / 2)


# ------------------------------------------------------------------ sentences
def split_sentences(text: str) -> List[str]:
    """Split Chinese/Japanese text into sentences after 。！？ (and !? ), keeping closing quotes with the sentence.
    Hard line breaks inside a paragraph are joined without adding a space."""
    paragraphs = re.split(r"\n\s*\n", text or "")
    out: List[str] = []
    for para in paragraphs:
        joined = ""
        for line in (ln.strip() for ln in para.split("\n")):
            if not line:
                continue
            if joined and (_CJK.search(joined[-1]) or joined[-1] in _ENDERS + _CLOSERS) and _CJK.search(line[0]):
                joined += line
            else:
                joined += (" " if joined else "") + line
        cur: List[str] = []
        i, n = 0, len(joined)
        while i < n:
            ch = joined[i]
            cur.append(ch)
            i += 1
            ascii_end = ch in "!?" and (i >= n or joined[i].isspace() or _CJK.search(joined[i]))
            if ch in "\u3002\uff01\uff1f\u2026" or ascii_end:
                while i < n and joined[i] in _CLOSERS + _ENDERS:
                    cur.append(joined[i])
                    i += 1
                s = "".join(cur).strip()
                if s:
                    out.append(s)
                cur = []
        tail = "".join(cur).strip()
        if tail:
            out.append(tail)
    return out


# ------------------------------------------------------------------ tokenizers (optional packages)
def _jieba():
    if "jieba" not in _loaded:
        try:
            import jieba
            jieba.setLogLevel(60)
            _loaded["jieba"] = jieba
        except Exception:
            _loaded["jieba"] = None
    return _loaded["jieba"]


def _tagger():
    if "fugashi" not in _loaded:
        try:
            import fugashi
            _loaded["fugashi"] = fugashi.Tagger()           # raises when no dictionary (unidic-lite) is installed
        except Exception:
            _loaded["fugashi"] = None
    return _loaded["fugashi"]


def reset_tokenizers() -> None:
    """Forget which optional tokenizers were found (used by tests and after installing a package)."""
    _loaded.clear()


def tokenizer_name(lang: str) -> str:
    if lang == "zh":
        return "jieba" if _jieba() else "character pairs"
    if lang == "ja":
        return "fugashi" if _tagger() else "kanji and katakana runs"
    return "none"


def install_hint(lang: str) -> str:
    if lang == "zh" and not _jieba():
        return "For better Chinese keywords run: pip install jieba"
    if lang == "ja" and not _tagger():
        return "For better Japanese keywords run: pip install fugashi unidic-lite"
    return ""


def _zh_tokens(run: str) -> List[str]:
    jb = _jieba()
    if jb is not None:
        return [t for t in jb.lcut(run) if len(t) >= 2 and _CJK.search(t) and t not in ZH_STOP_WORDS
                and not (set(t) & ZH_STOP_CHARS and len(t) == 2 and t[0] in ZH_STOP_CHARS)]
    toks: List[str] = []
    for chunk in re.split("[" + "".join(ZH_STOP_CHARS) + "]+", run):        # function characters break words apart
        toks.extend(chunk[i:i + 2] for i in range(len(chunk) - 1))
    return [t for t in toks if t not in ZH_STOP_WORDS]


def _ja_tokens(run: str) -> List[str]:
    tg = _tagger()
    if tg is not None:
        out = []
        for w in tg(run):
            pos = getattr(getattr(w, "feature", None), "pos1", "")
            if pos in _JA_KEEP_POS and len(w.surface) >= 2 and w.surface not in JA_STOP_WORDS:
                out.append(w.surface)
        return out
    return [c for c in _JA_CHUNK.findall(run) if len(c) >= 2 and c not in JA_STOP_WORDS and not _HIRAGANA.fullmatch(c)]


def tokenize_cjk(text: str) -> List[str]:
    """Word-like tokens from the Chinese/Japanese parts of `text` (Latin words are handled by the caller)."""
    ja = bool(_KANA.search(text or ""))
    out: List[str] = []
    for run in _CJK_RUN.findall(text or ""):
        for start in range(0, len(run), MAX_RUN):
            piece = run[start:start + MAX_RUN]
            out.extend(_ja_tokens(piece) if ja else _zh_tokens(piece))
    return out


# ------------------------------------------------------------------ keywords
def _merge_chains(counts: Counter, tokens: Sequence[str]) -> Counter:
    """Character-pair fallback: join overlapping pairs that always occur together (same count), such as
    神经 + 经网 + 网络 -> 神经网络. Pairs with different counts are left alone rather than guessed at."""
    out: Counter = Counter({t: counts[t] for t in tokens if len(t) != 2})
    groups: dict = {}
    for t in tokens:
        if len(t) == 2:
            groups.setdefault(counts[t], []).append(t)
    for count, group in groups.items():
        group.sort()
        following: dict = {}
        for t in group:
            following.setdefault(t[0], []).append(t)
        seconds = Counter(t[1] for t in group)
        used: set = set()
        for t in group:
            if t in used or (seconds[t[0]] - (1 if t[1] == t[0] else 0)) > 0:      # only start a chain at its beginning
                continue
            chain, cur = t, t
            used.add(t)
            while len(chain) < 6:
                nxt = [u for u in following.get(cur[1], []) if u not in used]
                if not nxt:
                    break
                cur = nxt[0]
                used.add(cur)
                chain += cur[1]
            out[chain] = count
        for t in group:                                           # pairs in cycles or left over stay as they are
            if t not in used:
                out[t] = count
    return out


def keywords(sentences: Sequence[str], top: int = 10) -> List[Tuple[str, int]]:
    counts: Counter = Counter()
    for s in sentences:
        counts.update(tokenize_cjk(s))
    frequent = [t for t, c in counts.items() if c >= 2]
    lang_is_pairs = bool(frequent) and all(len(t) == 2 for t in frequent) and not _jieba() and not _tagger()
    final = _merge_chains(counts, frequent) if lang_is_pairs else Counter({t: counts[t] for t in frequent})
    ranked = sorted(final.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    return ranked[:top]


def note(text: str) -> Optional[str]:
    """A short message for the person when the paper is Chinese or Japanese, else None."""
    lang = language(text)
    if lang == "other":
        return None
    name = "Chinese" if lang == "zh" else "Japanese"
    msg = (f"{name} text detected. Summaries and keywords use {tokenizer_name(lang)}; sections, key information "
           "and readability are limited for this language.")
    hint = install_hint(lang)
    return msg + (" " + hint + "." if hint else "")
