# Changelog

## Unreleased
- Responsive layout for phones, tablets, laptops and wide screens; touch targets, safe areas, iOS input zoom,
  scrolling tabs, lighter effects on phones, solid-card fallback without backdrop-filter, system font fallbacks.
- `scripts/run.sh` / `scripts/run.bat` one-command start, with `--lan` to open the app from a phone.

## v18
Added
- At-a-glance summary card with Markdown / Word export (`core/summary_card.py`).
- Literature matrix with Excel / CSV export (`core/lit_matrix.py`); `openpyxl` added to requirements.txt (bounded).
- Answer check for Gemini answers (`core/answer_check.py`).
- Search across all loaded papers (`core/search_many.py`), duplicate / version detection (`core/duplicates.py`,
  `ui/notices.py`), section-scoped questions and locally generated suggestions (`core/suggest.py`).
- 42 new tests (426 passing in the author's environment), including a LibreOffice check that Excel cells are never evaluated.

Changed
- The Ask tab's suggested questions are now tailored to the paper (the fixed list is still used when asking across papers).

## v17.1
- The API-key scanner test no longer reads your private `.env` file (it is gitignored and is where your key belongs; a separate
  test checks it can never be committed) and its failure message now lists file names only. Before, a failure printed the
  file contents and the matched text, which exposed a real key in pasted test output. Added a test for the scanner itself.

## v17
Added
- Real-browser tests (`tests/e2e/test_browser.py`, Playwright) and real-Streamlit tests (`tests/e2e/test_apptest.py`,
  AppTest), skipped unless `RUN_E2E=1`; screenshots of every tab at desktop and phone size.
- GitHub Actions workflow `.github/workflows/ci.yml` (unit tests on Windows and Linux, browser job on Linux).
- Bibliography for all loaded papers (`core/bibliography.py`): alphabetical, numbered (IEEE), unique BibTeX keys, RIS records.
- Crossref lookup (`core/crossref.py`, `ui/tabs/cite_lookup.py`): journal, volume, issue, pages, DOI after the person confirms;
  every citation style, the reports and the bibliography use the details.
- `core/fetch.py`: one shared hardened download routine for PDFs and small JSON answers (`fetch_json`, host `api.crossref.org`).
- 37 new tests (383 passing in the author's environment).

Changed
- `format_citation(..., extra=None)` and the report builders accept optional publication details; output without them is
  unchanged.
- DOI, volume and page patterns use `fullmatch` (a trailing newline can no longer slip through).

## v16 - Phase 3 (advanced / deployment)
Added
- Multi-paper Q&A (`core/multi_qa.py`): fair retrieval across papers, sources labelled with the paper name, file names never
  sent to the model.
- Import from arXiv / DOI / URL (`core/fetch.py`, sidebar): allowlist, HTTPS only, SSRF protection with pinned connections,
  no cookies, size and time limits, rate limits.
- Save / load analysis (`core/session_io.py`): strict JSON loader (no pickle), size and node limits, known-name checks.
- Feedback (`core/feedback.py`): thumbs up/down, session only, CSV download (formula-safe).
- Chinese / Japanese (`core/cjk.py`, `core/pdf_fonts.py`): sentences, tokens, word counts, keywords, notes, embedded-font PDF
  reports, GBK/Shift-JIS/Big5 text files; optional jieba / fugashi.
- Accounts and persistent history for a deployed server (`core/auth.py`, `core/history_store.py`, `ui/account.py`): OIDC or
  trusted-proxy login, fail-closed configuration, per-user SQLite history with quotas and retention. Templates in
  `deploy/auth/`. Off by default.
- `SECURITY.md`: threat model for every new input path.
- Abstractive summary: model download/loading now has its own, longer time limit (the first run used to time out after 120 s
  because the download counted against the writing limit).
- Tests: 346 passing in the author's environment plus optional-dependency tests that skip when a package is missing.

Changed
- `app.py` shows the save/load, history and feedback panels after analysis, so downloads are available on the same run.
- Stale help text about scanned PDFs and Chinese/Japanese was updated.
- `ExtractedDoc`, `PaperAnalysis` unchanged in shape; `QAEntry` has an optional `legend`.

## v15.1
- Tests that need an optional dependency (real Tesseract, real plotly, the real abstractive model) now report as
  SKIPPED when it is missing. Before, they returned early and counted as passed without running anything.

## v15 - Phase 2 (major features)
Added
- OCR for scanned PDFs (`core/ocr.py`): optional Tesseract, in memory, page / time / character limits, install message
  when missing. Used automatically only when a PDF has no text layer. Shown as a note on the paper.
- Follow-up chat (`core/chat.py`): last 4 turns of one paper, session only, in a separate fenced and capped
  `<chat_history>` block; switch and "Start a new conversation" button in the Ask tab.
- References (`core/references.py`): count, year distribution, authors cited more than once (Insights tab).
- Comparison charts (`core/chart_data.py`, `ui/charts.py`): similarity heatmap, metric bars, radar; Plotly if installed,
  native Streamlit charts otherwise.
- Reading tab (`core/reading.py`, `ui/tabs/reading.py`): original text with the summary's sentences in bold.
- Optional abstractive summary (`core/abstractive.py`): local model, off by default, labelled.
- Gap hints (`core/gap_hints.py`): rule-based "possible gaps to check" next to the stated limitations; also in the
  Markdown, PDF and Word reports.
- `requirements-optional.txt` (plotly, transformers, torch with bounds); `.env.example` has OCR_LANG, ABSTRACTIVE_MODEL.
- 73 new tests (244 passing in total).

Fixed
- `<chat_history>` and `<turn>` tags are now stripped from paper text and questions in `core/qa.py` (found by a new test).

Changed
- `PaperAnalysis` has three new optional fields (notes, references, gap_hints); `ExtractedDoc` has `notes`.
- The "no text" error for PDFs keeps its old first sentence and adds OCR install steps.
- Test stub: `checkbox` honours its default value.

## v14 - Phase 1 (quick wins)
Added
- Custom summary length (50-800 words) next to the 100/250/500 presets (`core/custom_summary.py`).
- Section summaries for Abstract, Related work, Discussion, Limitations when present (`core/section_summaries.py`).
  When a Discussion exists, the Results summary no longer repeats it.
- Keywords: phrases of up to three words that never cross commas, brackets or numbers (`core/insights.py`).
- Contributions box (`core/contributions.py`).
- Citations in APA, MLA, IEEE, Harvard, Chicago (author-date), BibTeX, RIS with a style dropdown and download
  (`core/citations.py`; `core/cite.py` re-exports the old API). The chosen style is used in PDF, Word and Markdown reports.
- Word (.docx) export of the paper report and the comparison (`core/export_docx.py`).
- Q&A: excerpt numbers and section labels, "cited" / "closest wording match" flags, Markdown history download
  (`core/qa_sources.py`, `core/qa_export.py`; `core/qa.py` gets an optional `section_text` argument and one more
  prompt rule).
- Quality checklist (`core/quality.py`).
- `app.py` is now wiring only; tabs live in `ui/tabs/`.
- Tests: 74 new (171 passing in total with the original 97), including `tests/ui_stub.py` and a mutation-checked
  hostile-input run of the whole UI.

Changed
- `PaperAnalysis` has four new optional fields (contributions, quality, sentences, section_text).
- Name parsing: "Last, First" and surnames with particles ("van Beethoven") are now handled; ordinary names give
  the same APA and BibTeX output as before.
- Markdown report: with no style given it still writes APA + BibTeX; with a style it writes only that style.

## v14.1 - Windows test fixes
- Tests now read files as UTF-8 explicitly (the corpus samples contain non-ASCII characters; Windows defaults to cp1252).
- The two "unsafe_allow_html only in two files" tests compare paths with `as_posix()`, so they pass with `\` separators.
- `ui/theme.py` reads the Streamlit TOML config as UTF-8 explicitly.
- No test assertion was weakened.
