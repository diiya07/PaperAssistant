"""Chinese / Japanese support: detection, sentences, tokenizers (with and without the optional packages), the whole
pipeline, exports (PDF with an embedded font when one exists), search, encodings, and unchanged English behaviour."""
import sys, pathlib, io, time, types
import pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dataclasses import replace
from core import cjk, pdf_fonts
from core.cjk import (is_cjk_text, keywords, language, note, reset_tokenizers, split_sentences, tokenize_cjk,
                      tokenizer_name, word_count)
from core.custom_summary import ensure_summary
from core.export import build_paper_markdown, build_paper_report
from core.export_docx import build_paper_docx
from core.pipeline import analyze_document
from core.preprocess import clean_text, split_sentences as general_split, tokenize
from core.reading import build_reading_view
from core.search import search_paper
from core.session_io import dumps, loads
from core.validators import ValidationError, decode_text, validate_upload
from tests.sample_paper import SAMPLE
from tests.ui_stub import FakeUpload, installed, run_app

ROOT = pathlib.Path(__file__).resolve().parents[1]
ZH_T = ["\u5377\u79ef\u795e\u7ecf\u7f51\u7edc", "\u652f\u6301\u5411\u91cf\u673a", "\u968f\u673a\u68ee\u6797", "\u8fc1\u79fb\u5b66\u4e60", "\u6570\u636e\u589e\u5f3a", "\u6ce8\u610f\u529b\u673a\u5236", "\u56fe\u50cf\u5206\u5272", "\u76ee\u6807\u68c0\u6d4b"]
ZH_P = ["\u5728\u516c\u5f00\u6570\u636e\u96c6\u4e0a\u53d6\u5f97\u4e86\u8f83\u9ad8\u7684\u51c6\u786e\u7387\u3002", "\u7684\u8bad\u7ec3\u901f\u5ea6\u660e\u663e\u5feb\u4e8e\u4f20\u7edf\u65b9\u6cd5\u3002", "\u5bf9\u5149\u7167\u53d8\u5316\u5177\u6709\u8f83\u5f3a\u7684\u9c81\u68d2\u6027\u3002", "\u9700\u8981\u5927\u91cf\u6807\u6ce8\u6570\u636e\u624d\u80fd\u8fbe\u5230\u7406\u60f3\u6548\u679c\u3002", "\u5728\u666e\u901a\u786c\u4ef6\u4e0a\u4e5f\u80fd\u5feb\u901f\u8fd0\u884c\u3002", "\u5bf9\u5c0f\u76ee\u6807\u7684\u8bc6\u522b\u6548\u679c\u8f83\u5dee\u3002"]
JA_T = ["\u7573\u307f\u8fbc\u307f\u30cb\u30e5\u30fc\u30e9\u30eb\u30cd\u30c3\u30c8\u30ef\u30fc\u30af", "\u30b5\u30dd\u30fc\u30c8\u30d9\u30af\u30bf\u30fc\u30de\u30b7\u30f3", "\u30e9\u30f3\u30c0\u30e0\u30d5\u30a9\u30ec\u30b9\u30c8", "\u8ee2\u79fb\u5b66\u7fd2", "\u30c7\u30fc\u30bf\u62e1\u5f35", "\u6ce8\u610f\u6a5f\u69cb", "\u753b\u50cf\u5206\u5272", "\u7269\u4f53\u691c\u51fa"]
JA_P = ["\u306f\u516c\u958b\u30c7\u30fc\u30bf\u30bb\u30c3\u30c8\u3067\u9ad8\u3044\u7cbe\u5ea6\u3092\u9054\u6210\u3057\u305f\u3002", "\u306e\u5b66\u7fd2\u901f\u5ea6\u306f\u5f93\u6765\u624b\u6cd5\u3088\u308a\u901f\u3044\u3002", "\u306f\u7167\u660e\u306e\u5909\u5316\u306b\u5bfe\u3057\u3066\u9811\u5065\u3067\u3042\u308b\u3002", "\u306f\u5927\u91cf\u306e\u6559\u5e2b\u30c7\u30fc\u30bf\u3092\u5fc5\u8981\u3068\u3059\u308b\u3002", "\u306f\u8a08\u7b97\u30b3\u30b9\u30c8\u304c\u6bd4\u8f03\u7684\u5c0f\u3055\u3044\u3002", "\u306f\u5c0f\u3055\u306a\u753b\u50cf\u3067\u3082\u6709\u52b9\u3067\u3042\u3063\u305f\u3002"]
ZH = "\n".join(["\u6458\u8981", "\u672c\u6587\u63d0\u51fa\u4e86\u4e00\u79cd\u57fa\u4e8e\u5377\u79ef\u795e\u7ecf\u7f51\u7edc\u7684\u690d\u7269\u75c5\u5bb3\u68c0\u6d4b\u65b9\u6cd5\u3002"] +
               [f"\u5b9e\u9a8c\u8868\u660e\uff0c{t}{p}" for t in ZH_T for p in ZH_P])
JA = "\n".join(["\u6982\u8981", "\u672c\u7814\u7a76\u3067\u306f\u3001\u7573\u307f\u8fbc\u307f\u30cb\u30e5\u30fc\u30e9\u30eb\u30cd\u30c3\u30c8\u30ef\u30fc\u30af\u3092\u7528\u3044\u305f\u690d\u7269\u75c5\u5bb3\u306e\u691c\u51fa\u624b\u6cd5\u3092\u63d0\u6848\u3059\u308b\u3002"] +
               [f"\u5b9f\u9a13\u306e\u7d50\u679c\u3001{t}{p}" for t in JA_T for p in JA_P])


class patched:
    def __init__(self, obj, **kw):
        self.obj, self.kw, self.old = obj, kw, {}

    def __enter__(self):
        for k, v in self.kw.items():
            self.old[k] = getattr(self.obj, k)
            setattr(self.obj, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(self.obj, k, v)


class modules:
    """Temporarily set entries of sys.modules (None means 'not installed') and forget cached tokenizers."""
    def __init__(self, **mods):
        self.mods, self.old = mods, {}

    def __enter__(self):
        for k, v in self.mods.items():
            self.old[k] = sys.modules.get(k, "absent")
            sys.modules[k] = v
        reset_tokenizers()

    def __exit__(self, *a):
        for k, v in self.old.items():
            if v == "absent":
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
        reset_tokenizers()


def _analyse(text, name="p.txt"):
    return analyze_document(validate_upload(name, text.encode("utf-8")))


# ------------------------------------------------------------------ detection and counting
def test_language_detection_and_shares():
    assert language(ZH) == "zh" and language(JA) == "ja" and language(SAMPLE) == "other" and language("") == "other"
    assert not is_cjk_text("The author \u5f20\u4f1f wrote this paper about plants and leaves in English. " * 5)
    assert is_cjk_text("\u8fd9\u662f\u4e00\u4e2a\u4e2d\u6587\u53e5\u5b50\u3002") and cjk.cjk_share("") == 0.0
    assert language("\u6f22\u5b57\u306e\u307f\u306e\u6587\u7ae0\u3067\u3059\u304c\u304b\u306a\u3082\u3042\u308a\u307e\u3059\u3002" * 3) == "ja"


def test_word_count_is_identical_for_english_and_about_two_characters_per_word_for_cjk():
    for t in ("", "one two  three", SAMPLE, "a\nb\tc", "x" * 5000):
        assert word_count(t) == len(t.split())
    assert word_count("\u4e2d\u6587\u6587\u672c\u6d4b\u8bd5") == 3 and word_count("Hello \u4e16\u754c world") == 3
    assert word_count("\u65e5\u672c\u8a9e\u306e\u6587\u7ae0") == 3


# ------------------------------------------------------------------ sentences
def test_sentence_splitting_rules():
    assert split_sentences("\u7b2c\u4e00\u53e5\u3002\u7b2c\u4e8c\u53e5\uff01\u7b2c\u4e09\u53e5\uff1f\u7b2c\u56db\u53e5") == ["\u7b2c\u4e00\u53e5\u3002", "\u7b2c\u4e8c\u53e5\uff01", "\u7b2c\u4e09\u53e5\uff1f", "\u7b2c\u56db\u53e5"]
    assert split_sentences("\u4ed6\u8bf4\u201c\u4f60\u597d\u3002\u201d\u7136\u540e\u79bb\u5f00\u4e86\u3002") == ["\u4ed6\u8bf4\u201c\u4f60\u597d\u3002\u201d", "\u7136\u540e\u79bb\u5f00\u4e86\u3002"]     # closing quote stays
    assert split_sentences("\u8fd9\u662f\u4e00\u4e2a\u88ab\u786c\u6362\u884c\n\u5207\u5f00\u7684\u53e5\u5b50\u3002") == ["\u8fd9\u662f\u4e00\u4e2a\u88ab\u786c\u6362\u884c\u5207\u5f00\u7684\u53e5\u5b50\u3002"]   # joined without a space
    assert split_sentences("\u6bb5\u843d\u4e00\u6ca1\u6709\u53e5\u53f7\n\n\u6bb5\u843d\u4e8c\u3002") == ["\u6bb5\u843d\u4e00\u6ca1\u6709\u53e5\u53f7", "\u6bb5\u843d\u4e8c\u3002"]
    assert split_sentences("\u7cbe\u5ea6\u8fbe\u5230 96.5% \u3002\u7ed3\u675f\u3002")[0].startswith("\u7cbe\u5ea6\u8fbe\u5230 96.5%")             # decimal points do not split
    assert split_sentences("") == [] and split_sentences("   \n\n ") == []
    assert split_sentences("\u826f\u3044\u7d50\u679c\u3067\u3059!\u6b21\u306e\u6587\u3002") == ["\u826f\u3044\u7d50\u679c\u3067\u3059!", "\u6b21\u306e\u6587\u3002"]
    t = time.time()
    split_sentences("\u3002" * 200000 + "\u6587" * 300000 + "\n" * 1000)
    assert time.time() - t < 5


def test_general_splitter_dispatches_to_cjk_only_for_cjk_text():
    assert general_split(ZH) == split_sentences(ZH) and len(general_split(ZH)) > 30
    assert general_split("This is one. This is two. And three!") == ["This is one.", "This is two.", "And three!"]


# ------------------------------------------------------------------ tokenizers without the optional packages
def test_fallback_tokenizers_and_keywords():
    with modules(jieba=None, fugashi=None):
        zh = tokenize_cjk("\u6211\u4eec\u4f7f\u7528\u5377\u79ef\u795e\u7ecf\u7f51\u7edc\u68c0\u6d4b\u690d\u7269\u75c5\u5bb3\u3002")
        assert "\u795e\u7ecf" in zh and "\u690d\u7269" in zh and not any(set(t) & cjk.ZH_STOP_CHARS for t in zh)
        ja = tokenize_cjk("\u7573\u307f\u8fbc\u307f\u30cb\u30e5\u30fc\u30e9\u30eb\u30cd\u30c3\u30c8\u30ef\u30fc\u30af\u3092\u7528\u3044\u3066\u690d\u7269\u75c5\u5bb3\u3092\u691c\u51fa\u3059\u308b\u3002")
        assert "\u30cb\u30e5\u30fc\u30e9\u30eb\u30cd\u30c3\u30c8\u30ef\u30fc\u30af" in ja and "\u690d\u7269\u75c5\u5bb3" in ja
        assert tokenizer_name("zh") == "character pairs" and tokenizer_name("ja") == "kanji and katakana runs" and tokenizer_name("other") == "none"
        sents = ["\u6211\u4eec\u4f7f\u7528\u5377\u79ef\u795e\u7ecf\u7f51\u7edc\u68c0\u6d4b\u690d\u7269\u75c5\u5bb3\u3002", "\u5377\u79ef\u795e\u7ecf\u7f51\u7edc\u7684\u8bad\u7ec3\u901f\u5ea6\u8f83\u5feb\u3002",
                 "\u5377\u79ef\u795e\u7ecf\u7f51\u7edc\u4f18\u4e8e\u4f20\u7edf\u65b9\u6cd5\u3002"]
        kw = dict(keywords(sents))
        assert "\u5377\u79ef\u795e\u7ecf\u7f51\u7edc" in kw and kw["\u5377\u79ef\u795e\u7ecf\u7f51\u7edc"] == 3, kw          # pairs that always occur together are joined
        assert all(len(k) <= 6 for k in dict(keywords(split_sentences(ZH))))
        ja_sents = ["\u7573\u307f\u8fbc\u307f\u30cb\u30e5\u30fc\u30e9\u30eb\u30cd\u30c3\u30c8\u30ef\u30fc\u30af\u3092\u7528\u3044\u3066\u691c\u51fa\u3059\u308b\u3002", "\u30cb\u30e5\u30fc\u30e9\u30eb\u30cd\u30c3\u30c8\u30ef\u30fc\u30af\u306e\u5b66\u7fd2\u306f\u901f\u3044\u3002"]
        kj = dict(keywords(ja_sents))
        assert kj.get("\u30cb\u30e5\u30fc\u30e9\u30eb\u30cd\u30c3\u30c8\u30ef\u30fc\u30af") == 2, kj
        assert "pip install jieba" in note(ZH) and "fugashi" in note(JA) and note(SAMPLE) is None
        assert tokenize("Neural \u7f51\u7edc networks work") [:2] == ["neural", "networks"]        # Latin words still tokenised normally


def test_english_tokenizing_is_unchanged():
    import re
    from core.preprocess import STOPWORDS, _TOKEN
    for text in ("The Convolutional neural networks (CNN) work well.", SAMPLE, "Gr\u00fc\u00dfe aus M\u00fcnchen, r\u00e9sum\u00e9 na\u00efve"):
        assert tokenize(text) == [t for t in _TOKEN.findall(text.lower()) if len(t) >= 2 and t not in STOPWORDS]
    assert "neural" in tokenize("The Convolutional neural networks (CNN) work well.")
    assert not cjk.has_cjk(SAMPLE)


def test_hostile_and_huge_cjk_input_is_bounded():
    t = time.time()
    with modules(jieba=None, fugashi=None):
        for text in ("\u4e2d" * 400000, "\u306e" * 200000, "\u4e2d\u6587\x00\x07\u2028" * 50000, "\u3042\u30a2\u4e9c" * 100000):
            tokenize_cjk(text)
            keywords([text[:1000]])
            split_sentences(text)
    assert time.time() - t < 15


# ------------------------------------------------------------------ optional packages "installed" (fake modules)
def test_with_jieba_installed_it_is_used_and_filtered():
    fake = types.ModuleType("jieba")
    fake.lcut = lambda s: ["\u5377\u79ef\u795e\u7ecf\u7f51\u7edc", "\u7684", "\u6211\u4eec", "\u68c0\u6d4b", "\u3002", "A"]
    fake.setLogLevel = lambda n: None
    with modules(jieba=fake):
        assert tokenizer_name("zh") == "jieba"
        assert tokenize_cjk("\u5377\u79ef\u795e\u7ecf\u7f51\u7edc\u7684\u68c0\u6d4b") == ["\u5377\u79ef\u795e\u7ecf\u7f51\u7edc", "\u68c0\u6d4b"]     # one-character tokens and stop words dropped
        assert "jieba" in note(ZH) and "pip install jieba" not in note(ZH)


def test_with_fugashi_installed_it_is_used_and_a_missing_dictionary_falls_back():
    class W:
        def __init__(self, surface, pos):
            self.surface, self.feature = surface, types.SimpleNamespace(pos1=pos)
    fake = types.ModuleType("fugashi")
    fake.Tagger = lambda: (lambda text: [W("\u691c\u51fa", "\u540d\u8a5e"), W("\u3092", "\u52a9\u8a5e"), W("\u3059\u308b", "\u52d5\u8a5e"), W("\u624b\u6cd5", "\u540d\u8a5e"), W("\u7814\u7a76", "\u540d\u8a5e")])
    with modules(fugashi=fake):
        assert tokenizer_name("ja") == "fugashi"
        assert tokenize_cjk("\u691c\u51fa\u3092\u3059\u308b\u624b\u6cd5\u7814\u7a76\u306f\u3042\u308b") == ["\u691c\u51fa", "\u3059\u308b", "\u624b\u6cd5"]    # particles, one-character and stop words dropped

    def no_dictionary():
        raise RuntimeError("no unidic")
    broken = types.ModuleType("fugashi")
    broken.Tagger = no_dictionary
    with modules(fugashi=broken):
        assert tokenizer_name("ja") == "kanji and katakana runs"
        assert "\u690d\u7269\u75c5\u5bb3" in tokenize_cjk("\u690d\u7269\u75c5\u5bb3\u3092\u691c\u51fa\u3059\u308b")


def test_real_tokenizers_when_installed():
    try:
        import jieba  # noqa: F401
    except ImportError:
        pytest.skip("jieba is not installed")
    reset_tokenizers()
    assert tokenizer_name("zh") == "jieba" and "\u795e\u7ecf\u7f51\u7edc" in " ".join(tokenize_cjk("\u6211\u4eec\u4f7f\u7528\u795e\u7ecf\u7f51\u7edc\u68c0\u6d4b"))


# ------------------------------------------------------------------ the whole pipeline
def test_chinese_and_japanese_papers_are_analysed_end_to_end():
    for text, lang in ((ZH, "zh"), (JA, "ja")):
        with modules(jieba=None, fugashi=None):
            a = _analyse(text)
            assert a.word_count > 300 and a.notes and a.notes[-1].startswith(("Chinese text", "Japanese text"))
            assert a.insights.reading_label == "Not available for Chinese or Japanese" and a.insights.keywords
            source = "".join(clean_text(text).split())
            for n in (100, 250, 500):
                s = a.summaries[n]
                assert s and all("".join(part.split()) in source for part in split_sentences(s))        # extractive: copied from the paper
            assert 20 < word_count(a.summaries[250]) <= 300 and word_count(a.summaries[100]) < word_count(a.summaries[500])
            assert ensure_summary(a, 80) and a.insights.tldr
            view = build_reading_view(a, a.summaries[250])
            assert view.summary_found == view.summary_sentences > 0 and view.marked > 0


def test_cjk_analysis_survives_save_and_load_and_search_finds_chinese_words():
    with modules(jieba=None, fugashi=None):
        a = _analyse(ZH)
        assert loads(dumps([a]))[0] == a
        hits = search_paper(a.text, "\u5377\u79ef\u795e\u7ecf\u7f51\u7edc")
        assert hits and any("\u5377\u79ef\u795e\u7ecf\u7f51\u7edc" in "".join(h.parts[i][0] for i in range(len(h.parts))) for h in hits)


def test_markdown_and_word_reports_contain_cjk_text():
    with modules(jieba=None, fugashi=None):
        a = _analyse(ZH)
        assert "\u5377\u79ef\u795e\u7ecf\u7f51\u7edc" in build_paper_markdown(a, 250)
        from docx import Document
        d = Document(io.BytesIO(build_paper_docx(a, 250)))
        assert "\u5377\u79ef\u795e\u7ecf\u7f51\u7edc" in "\n".join(p.text for p in d.paragraphs)


def test_pdf_embeds_a_font_when_one_exists_and_explains_when_none_is_found():
    from pypdf import PdfReader
    with modules(jieba=None, fugashi=None):
        for text, lang in ((ZH, "zh"), (JA, "ja")):
            a = _analyse(text)
            pdf_fonts.reset()
            if pdf_fonts.font_name(lang):
                pdf = build_paper_report(a, 250)
                reader = PdfReader(io.BytesIO(pdf))
                extracted = "".join(p.extract_text() or "" for p in reader.pages)
                assert split_sentences(a.summaries[250])[0][:6] in extracted.replace(" ", "")     # real characters, not '?'
                assert "no CJK font was found" not in extracted
            pdf_fonts.reset()
            with patched(pdf_fonts, _CANDIDATES={"zh": [], "ja": []}):
                pdf_fonts.reset()
                missing = build_paper_report(a, 250)
                txt = " ".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(missing)).pages)
                assert "no CJK font was found" in " ".join(txt.split()) and "?" in txt
            pdf_fonts.reset()


def test_font_override_must_be_a_ttf_or_ttc_and_english_reports_never_look_for_fonts():
    import os
    old = os.environ.get("PDF_CJK_FONT")
    try:
        os.environ["PDF_CJK_FONT"] = "/etc/passwd"
        assert ("/etc/passwd", 0) not in pdf_fonts._candidates("zh")
        os.environ["PDF_CJK_FONT"] = "/tmp/x.ttf"
        assert pdf_fonts._candidates("zh")[0] == ("/tmp/x.ttf", 0)
    finally:
        os.environ.pop("PDF_CJK_FONT", None) if old is None else os.environ.__setitem__("PDF_CJK_FONT", old)
    pdf_fonts.reset()
    with patched(pdf_fonts, font_name=lambda lang: (_ for _ in ()).throw(AssertionError("looked for a font"))):
        assert build_paper_report(_analyse(SAMPLE), 250)[:4] == b"%PDF"


# ------------------------------------------------------------------ English papers are unchanged
def test_english_paper_results_have_no_cjk_side_effects():
    a = _analyse(SAMPLE)
    assert a.word_count == len(clean_text(SAMPLE).split())
    assert not [n for n in a.notes if "detected" in n] and a.insights.reading_label != "Not available for Chinese or Japanese"
    assert a.insights.reading_ease > 0


def test_mixed_english_paper_with_a_few_chinese_names_stays_on_the_english_path():
    mixed = SAMPLE.replace("Anita Sharma", "Anita Sharma (\u5f20\u4f1f)")
    a = _analyse(mixed)
    assert not [n for n in a.notes if "detected" in n] and a.sections_found


# ------------------------------------------------------------------ text file encodings
def test_older_chinese_and_japanese_text_encodings_are_detected():
    zh = "\u672c\u6587\u63d0\u51fa\u4e86\u4e00\u79cd\u57fa\u4e8e\u5377\u79ef\u795e\u7ecf\u7f51\u7edc\u7684\u690d\u7269\u75c5\u5bb3\u68c0\u6d4b\u65b9\u6cd5\u3002\u6211\u4eec\u5728\u516c\u5f00\u6570\u636e\u96c6\u4e0a\u8bad\u7ec3\u4e86\u6a21\u578b\u3002" * 5
    ja = "\u672c\u7814\u7a76\u3067\u306f\u3001\u7573\u307f\u8fbc\u307f\u30cb\u30e5\u30fc\u30e9\u30eb\u30cd\u30c3\u30c8\u30ef\u30fc\u30af\u3092\u7528\u3044\u305f\u690d\u7269\u75c5\u5bb3\u306e\u691c\u51fa\u624b\u6cd5\u3092\u63d0\u6848\u3059\u308b\u3002" * 5
    tw = "\u672c\u6587\u63d0\u51fa\u4e86\u4e00\u7a2e\u57fa\u65bc\u5377\u7a4d\u795e\u7d93\u7db2\u8def\u7684\u690d\u7269\u75c5\u5bb3\u6aa2\u6e2c\u65b9\u6cd5\u3002\u6211\u5011\u5728\u516c\u958b\u8cc7\u6599\u96c6\u4e0a\u8a13\u7df4\u4e86\u6a21\u578b\u3002" * 5
    assert decode_text(zh.encode("gbk")) == zh and decode_text(zh.encode("gb18030")) == zh
    assert decode_text(ja.encode("cp932")) == ja and decode_text(ja.encode("shift_jis")) == ja
    assert decode_text(tw.encode("big5")) == tw and decode_text(zh.encode("utf-8")) == zh
    assert decode_text(zh.encode("utf-16")) == zh


def test_western_text_encodings_are_not_mistaken_for_east_asian_ones():
    western = ("Caf\u00e9 r\u00e9sum\u00e9 na\u00efve \u2014 tr\u00e8s bien, \u00fcber alles. " * 30)
    assert decode_text(western.encode("cp1252")) == western
    assert decode_text(b"plain ascii text " * 50) == "plain ascii text " * 50
    for junk in (bytes(range(128, 256)) * 20, b"\x81\x40" * 100):                 # high-byte noise is not a Chinese paper
        try:
            decode_text(junk)
        except ValidationError:
            pass


# ------------------------------------------------------------------ UI
def test_ui_shows_the_cjk_note_and_hides_the_english_only_readability_score():
    with modules(jieba=None, fugashi=None):
        with installed() as st:
            st.uploads = [FakeUpload("zh.txt", ZH.encode("utf-8"))]
            assert run_app(ROOT, st) is None
            infos = " ".join(a[0] for a, _ in st.called("info")).replace("\\", "")
            assert "Chinese text detected" in infos and "pip install jieba" in infos
            metrics = {a[0]: a[1] for a, k in st.called("metric")}
            assert "Estimated reading time" in metrics and "Readability" not in metrics
            assert len(st.called("tabs")[0][0][0]) == 6
