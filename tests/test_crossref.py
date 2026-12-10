"""Crossref details: finding DOIs, strict parsing of an untrusted answer, lookups, and the confirm-before-apply UI."""
import sys, pathlib, json, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from datetime import date
from urllib.parse import parse_qs, urlsplit
from core import crossref, fetch
from core.citations import format_citation
from core.config import LIMITS
from core.crossref import (BASE, Candidate, Work, fields_for, find_doi, lookup_doi, parse_work, search_works, title_similarity)
from core.fetch import FetchError, check_url, fetch_json
from core.key_info import KeyInfo
from core.security import RateLimiter
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.test_fetch import Net, PUBLIC, Resp, err, patched
from tests.ui_stub import FakeUpload, installed, run_app

ITEM = {"title": ["Deep Learning for Early Plant Disease Detection"], "author": [{"given": "Anita", "family": "Sharma"}, {"given": "Rahul", "family": "Verma"}],
        "issued": {"date-parts": [[2023, 5, 1]]}, "container-title": ["Journal of Agri AI"], "volume": "4", "issue": "2", "page": "10-20",
        "DOI": "10.1234/abc.5", "type": "journal-article"}


def setup_function(_=None):
    fetch._global_json_limiter = RateLimiter(LIMITS.crossref_global_per_hour, 3600)


def recorder(answer):
    calls = []

    def fake(url, session_limiter=None, **kw):
        calls.append(url)
        if isinstance(answer, Exception):
            raise answer
        return answer
    fake.calls = calls
    return fake


# ------------------------------------------------------------------ finding a DOI
def test_find_doi_in_title_page_text():
    cases = {"Received 3 May. DOI: 10.1016/j.cell.2020.01.001. Accepted": "10.1016/j.cell.2020.01.001",
             "see https://doi.org/10.1234/abc.5)": "10.1234/abc.5", "doi 10.1234/abc.5,": "10.1234/abc.5", "https://dx.doi.org/10.5555/xyz-1;": "10.5555/xyz-1",
             "first 10.1111/aaa then 10.2222/bbb": "10.1111/aaa"}
    for text, want in cases.items():
        assert find_doi(text) == want, text
    for none in ("no doi here", "10.1234/", "10.12/abc", "", None, "version 10.5 of the tool", "x" * 50000):
        assert find_doi(none) is None, none
    assert find_doi("a" * 7000 + " 10.1234/late") is None                       # only the first part of the text is searched


# ------------------------------------------------------------------ parsing an untrusted record
def test_parse_a_normal_record_and_fields_for_the_citation_form():
    w = parse_work(ITEM)
    assert w == Work("Deep Learning for Early Plant Disease Detection", ["Anita Sharma", "Rahul Verma"], 2023, "Journal of Agri AI", "4", "2",
                     "10-20", "10.1234/abc.5", "journal-article")
    assert fields_for(w) == ("Deep Learning for Early Plant Disease Detection", "Anita Sharma; Rahul Verma", "2023",
                             {"journal": "Journal of Agri AI", "volume": "4", "issue": "2", "pages": "10-20", "doi": "10.1234/abc.5"})
    assert "https://doi.org/10.1234/abc.5" in format_citation(KeyInfo(title=w.title, authors=w.authors, year=w.year), "f", "APA", w.extra())


def test_odd_or_missing_fields_never_raise():
    for bad in (None, 5, "x", [], [ITEM], {}, {"title": []}, {"title": [5]}, {"title": "text"}, {"DOI": 5}):
        assert parse_work(bad) is None, bad
    w = parse_work({"title": ["x"], "author": "Anita", "issued": "2023", "container-title": "J", "volume": 4, "issue": None, "page": ["1"]})
    assert w == Work("x", [], None, "", "", "", "", "", "")
    for parts in ([[None]], [["2023"]], [[True]], [[1800]], [[3000]], "bad", [], [[]], [{}], None):
        assert parse_work({"title": ["x"], "issued": {"date-parts": parts}}).year is None, parts
    assert parse_work({"title": ["x"], "issued": {"date-parts": [[date.today().year]]}}).year == date.today().year
    assert parse_work({"title": ["x"], "issued": {"date-parts": [[2020]]}, "author": [None, 5, "x", {"given": 3}, {"name": "ACME Lab"}]}).authors == ["ACME Lab"]
    assert parse_work({"DOI": "10.1234/x"}).title == ""                                # a DOI alone is usable
    assert len(parse_work({"title": ["x"], "author": [{"given": "A", "family": f"F{i}"} for i in range(500)]}).authors) == crossref.MAX_AUTHORS


def test_hostile_strings_are_cleaned_and_bounded():
    evil = {"title": ["<img src=x onerror=alert(1)>\x00\n" + "T" * 1000], "container-title": ["J`\n```x" + "y" * 1000],
            "author": [{"given": "A\x00", "family": "B\n" + "c" * 500}], "volume": "1\n2", "page": "../../etc", "DOI": "10.1234/x\nDO  - 10.9/evil"}
    w = parse_work(evil)
    assert len(w.title) <= 300 and "\x00" not in w.title and "\n" not in w.title and w.title.startswith("<img")      # plain text; the UI escapes it
    assert "`" not in w.journal and "\n" not in w.journal and len(w.journal) <= 200 and "\n" not in w.authors[0]
    x = w.extra()
    assert "\n" not in x.get("volume", "") and "pages" not in x and "doi" not in x       # line breaks flattened; invalid details dropped, not repaired
    ris = format_citation(KeyInfo(title=w.title, authors=w.authors, year=2020), "f", "RIS", w.extra()).split("\n")
    assert ris.count("ER  - ") == 1 and not any(l.startswith("DO  -") for l in ris)


def test_title_similarity():
    assert title_similarity("Attention is all you need", "Attention Is All You Need") == 1.0
    assert 0.3 < title_similarity("Deep learning for plant disease", "Deep learning for crop yield") < 0.8
    assert title_similarity("", "x") == 0.0 and title_similarity("abc", "xyz") == 0.0 and title_similarity(None, None) == 0.0


# ------------------------------------------------------------------ lookups
def test_lookup_doi_builds_a_safe_url_and_returns_a_candidate():
    fake = recorder({"message": ITEM})
    c = lookup_doi("10.1234/abc.5", fake)
    assert isinstance(c, Candidate) and c.score == 1.0 and c.work.journal == "Journal of Agri AI"
    assert fake.calls == [BASE + "/10.1234/abc.5"] and check_url(fake.calls[0], fetch.API_HOSTS)
    fake2 = recorder({"message": ITEM})
    lookup_doi("10.1234/a(b);c:d", fake2)
    assert fake2.calls[0] == BASE + "/10.1234/a(b);c:d"


def test_lookup_doi_refuses_bad_input_without_any_request():
    fake = recorder({"message": ITEM})
    for bad in ("", "abc", "10.12/x", "https://doi.org/10.1234/x", "10.1234/x y", "10.1234/x\ny", "10.1234/../x%00", "10.1234/<b>", None, "10.1234/" + "a" * 300):
        assert "does not look like a DOI" in err(lookup_doi, bad, fake), bad
    assert fake.calls == []


def test_lookup_doi_unusable_and_failing_answers():
    for answer in ({}, {"message": None}, {"message": []}, {"message": {"title": []}}, {"status": "ok"}):
        assert "no usable record" in err(lookup_doi, "10.1234/x", recorder(answer))
    assert "status 404" in err(lookup_doi, "10.1234/x", recorder(FetchError("The site did not return the file (status 404).")))


def test_search_builds_a_bounded_query_and_ranks_by_title_match():
    answer = {"message": {"items": [{"title": ["Totally different topic"], "DOI": "10.1/a"}, ITEM, {"title": ["Deep learning plant"], "DOI": "10.1/b"}, ITEM]}}
    fake = recorder(answer)
    got = search_works("Deep Learning for Early Plant Disease Detection", "Sharma", fake)
    q = parse_qs(urlsplit(fake.calls[0]).query)
    assert q["query.bibliographic"] == ["Deep Learning for Early Plant Disease Detection Sharma"] and q["rows"] == ["3"] and "DOI" in q["select"][0]
    assert len(got) == 3 and got[0].work.doi == "10.1234/abc.5" and got[0].score == 1.0 and got[0].score >= got[1].score >= got[2].score
    assert check_url(fake.calls[0], fetch.API_HOSTS)


def test_search_is_limited_and_survives_odd_answers():
    for short in ("", "abc", "       ", None):
        assert "too short" in err(search_works, short, "", recorder({}))
    for answer in ({}, {"message": []}, {"message": {"items": "x"}}, {"message": {"items": [None, 5, {}, {"title": []}]}}):
        assert search_works("A long enough title here", "", recorder(answer)) == []
    cjk = "\u5377\u79ef\u795e\u7ecf\u7f51\u7edc" * 30 + " plant"
    fake = recorder({"message": {"items": []}})
    search_works(cjk, "\u5f20" * 40, fake)
    assert len(fake.calls[0]) <= 500 and check_url(fake.calls[0], fetch.API_HOSTS)          # non-ASCII text is shortened to fit the URL limit
    assert len(parse_qs(urlsplit(fake.calls[0]).query)["query.bibliographic"][0]) >= 8


def test_whole_path_through_the_hardened_download_code():
    body = json.dumps({"message": ITEM}).encode()
    net = Net({("api.crossref.org", "/works/10.1234/abc.5"): lambda: Resp(200, {"Content-Type": "application/json"}, body)})
    c = lookup_doi("10.1234/abc.5", lambda url, session_limiter=None: fetch_json(url, PUBLIC, net.connector, session_limiter=session_limiter))
    assert c.work.title.startswith("Deep Learning") and net.log[0][:3] == ("api.crossref.org", "GET", "/works/10.1234/abc.5")
    private = lambda url, session_limiter=None: fetch_json(url, lambda h: ["10.0.0.1"], net.connector)
    assert "not allowed" in err(lookup_doi, "10.1234/abc.5", private)


# ------------------------------------------------------------------ UI
TEXT = "Journal of Agri AI 2023. DOI: 10.1234/abc.5\n" + SAMPLE
SHA = validate_upload("p.txt", TEXT.encode()).sha256


def run(fetch_fn, setup=lambda st: None, again=None):
    with patched(crossref, fetch_json=fetch_fn):
        with installed() as st:
            st.uploads = [FakeUpload("p.txt", TEXT.encode())]
            setup(st)
            assert run_app(ROOT, st) is None
            if again:
                st.clicked.clear()
                st.calls.clear()
                again(st)
                with installed(st):
                    assert run_app(ROOT, st) is None
            return st


def captions(st):
    return " ".join(a[0] for a, _ in st.called("caption")).replace("\\", "")


def test_ui_doi_is_prefilled_and_nothing_is_sent_until_a_button_is_pressed():
    fake = recorder({"message": ITEM})
    st = run(fake)
    field = [k for a, k in st.called("text_input") if a[0] == "DOI"][0]
    assert any(a[0] == "Complete the details from Crossref (optional)" for a, _ in st.called("expander"))
    assert fake.calls == [] and "api.crossref.org" in captions(st)
    assert [1 for a, k in st.called("button") if a[0] == "Look up this DOI"] and [1 for a, k in st.called("button") if a[0] == "Search by title"]


def test_ui_lookup_shows_a_candidate_and_applies_it_only_after_confirmation():
    fake = recorder({"message": ITEM})
    st = run(fake, lambda st: st.clicked.add(f"cr_lookup_{SHA}"), lambda st: None)
    assert fake.calls == [BASE + "/10.1234/abc.5"]
    results = st.session_state[f"cr_results_{SHA}"]
    assert len(results) == 1 and f"cite_extra_{SHA}" not in st.session_state                  # shown, not applied
    assert "title match 100%" in captions(st) and "Journal of Agri AI" in captions(st)
    assert not any("Journal of Agri AI, 4(2)" in a[0] for a, _ in st.called("code"))
    st.clicked.add(f"cr_use_{SHA}_0")
    st.calls.clear()
    with installed(st):
        run_app(ROOT, st)
    st.clicked.clear()
    st.calls.clear()
    with installed(st):
        run_app(ROOT, st)
    assert st.session_state[f"cite_extra_{SHA}"]["doi"] == "10.1234/abc.5" and st.session_state[f"cite_title_{SHA}"].startswith("Deep Learning")
    code = " ".join(a[0] for a, _ in st.called("code"))
    assert "Journal of Agri AI, 4(2), 10-20. https://doi.org/10.1234/abc.5" in code
    md = [k["data"] for a, k in st.called("download_button") if a[0] == "Report (Markdown)"][0]
    assert "Journal of Agri AI" in md
    assert "Details added to the citation" in captions(st) and [1 for a, k in st.called("button") if a[0] == "Remove the added details"]
    st.clicked.add(f"cr_remove_{SHA}")
    st.calls.clear()
    with installed(st):
        run_app(ROOT, st)
    assert f"cite_extra_{SHA}" not in st.session_state


def test_ui_title_search_candidates_show_the_match_score():
    answer = {"message": {"items": [ITEM, {"title": ["A different paper entirely"], "DOI": "10.1/z", "author": [{"given": "Q", "family": "R"}]}]}}
    fake = recorder(answer)
    st = run(fake, lambda st: st.clicked.add(f"cr_search_{SHA}"), lambda st: None)
    assert len(fake.calls) == 1 and "query.bibliographic" in fake.calls[0]
    assert len([1 for a, k in st.called("button") if a[0] == "Use these details"]) == len(st.session_state[f"cr_results_{SHA}"])
    assert re.search(r"title match \d+%", captions(st))


def test_ui_failures_are_plain_messages_and_nothing_leaks():
    for exc, level, needle in ((FetchError("The site did not return the file (status 404)."), "warning", "status 404"),
                               (RuntimeError("secret internal detail"), "error", "The lookup failed")):
        st = run(recorder(exc), lambda st: st.clicked.add(f"cr_lookup_{SHA}"), lambda st: None)
        shown = " ".join(a[0] for a, _ in st.called(level))
        assert needle in shown.replace("\\", "") and "secret" not in shown
        assert not st.session_state.get(f"cr_results_{SHA}")
    st = run(recorder({"message": {"title": []}}), lambda st: st.clicked.add(f"cr_lookup_{SHA}"), lambda st: None)
    assert "no usable record" in " ".join(a[0] for a, _ in st.called("warning")).replace("\\", "")
    st = run(recorder({"message": {"items": []}}), lambda st: st.clicked.add(f"cr_search_{SHA}"), lambda st: None)
    assert "No matching record" in " ".join(a[0] for a, _ in st.called("info")).replace("\\", "")


def test_ui_hostile_crossref_answer_is_escaped_in_the_page():
    evil = {**ITEM, "title": ["<img src=x onerror=alert(1)> [x](http://evil.example)"], "container-title": ["**bold** <b>j</b>"],
            "author": [{"given": "<i>A</i>", "family": "![p](http://evil.example/p.png)"}]}
    st = run(recorder({"message": evil}), lambda st: st.clicked.add(f"cr_lookup_{SHA}"), lambda st: None)
    shown = [a[0] for a, _ in st.called("caption") if "img" in a[0]]
    assert shown
    for t in shown:
        assert not re.search(r"(?<!\\)<img", t) and not re.search(r"(?<!\\)\]\(", t) and not re.search(r"(?<!\\)!\[", t)


def test_ui_lookup_rate_limit_is_shared_for_the_session():
    fake = recorder({"message": ITEM})

    def limited(url, session_limiter=None, **kw):
        assert isinstance(session_limiter, RateLimiter) and session_limiter.max_calls == LIMITS.crossref_session_per_hour
        return fake(url, session_limiter)
    run(limited, lambda st: st.clicked.add(f"cr_lookup_{SHA}"), lambda st: None)
    assert len(fake.calls) == 1
