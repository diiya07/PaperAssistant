# Intelligent Research Paper Summarization Assistant

Streamlit app that summarizes and analyzes research papers with Python NLP libraries
(scikit-learn, NetworkX, regex). Gemini is reserved for the final Q&A feature only.

## Features
- Upload PDF, DOCX (text and tables) or TXT: analyzed automatically, validated, processed in memory, never saved
- TL;DR plus extractive summaries at 100 / 250 / 500 words or any custom length from 50 to 800 words
- Build one custom PDF by choosing the papers and content blocks to include; no extra cover or footer is added
- Contributions box: sentences where the authors say what they propose or contribute (rule-based, English cues)
- Section-wise summaries (Introduction, Methodology, Results, Conclusion always; Abstract, Related work, Discussion,
  Limitations when the paper has them), key information, research gaps
- Quality checklist: whether an abstract, method, results, limitations and references were found (it reports
  structure, not how good the paper is)
- Insights: reading time, readability, keywords (single words and phrases of up to three words), section chart,
  abbreviation glossary, citations in APA, MLA, IEEE, Harvard, Chicago (author-date), BibTeX and RIS
  (title, authors and year are editable, so you can correct detected metadata before citing)
- Compare 2 to 5 papers using scikit-learn word and phrase overlap (shared/distinct points, reported metrics, opportunities)
- At-a-glance card (problem, method, data, results, limitations) copied from the paper, with Markdown and Word downloads
- Paper comparison table across all loaded papers (data, models, metrics, sample, main finding, limitation, contribution) as
  Excel or CSV
- Answer check: after a Gemini answer, a local check shows which statements have matching words and numbers in the excerpts
  and flags the ones that do not
- Warning when the same paper (or two versions of it) is loaded twice
- Ask only one section of a paper; question suggestions made locally from what was found in the paper
- Bibliography file for all loaded papers (Insights tab) in the chosen citation style, with unique BibTeX keys
- Import from arXiv ID, DOI or an https link on a supported site (sidebar). Strict allowlist, HTTPS only, size and time
  limits, SSRF protection; the PDF stays in memory
- Ask across all loaded papers: the best excerpts from every paper, each source labelled with its paper
- Save and load your analysis as a JSON file (opt-in; the file contains the paper text, so keep it private)
- Thumbs up / down on summaries and answers, kept in the session and downloadable as CSV
- Chinese and Japanese: summaries, keywords, Word/Markdown/PDF reports (optional jieba / fugashi tokenizers; built-in
  fallbacks otherwise). Older GBK, Shift-JIS and Big5 text files are detected
- Workspace data stays in memory for the current session; there is no account or saved-history database connection
- Scanned PDFs: read with OCR when the free Tesseract program is installed (up to 25 pages, 90 seconds); otherwise a
  clear message with install steps. Pages are processed in memory only.
- Reading tab: the paper's own text with the sentences chosen for your summary in bold, in context
- References: how many, which years, which authors are cited more than once (estimated by pattern matching)
- Gaps: the limitations the authors state, plus rule-based "possible gaps to check" (one dataset, small sample,
  no ablation, no statistics, no code or data statement, ...), shown as prompts to look, not findings
- Compare: similarity heatmap, metric bars and a radar chart (Plotly when installed, simple Streamlit charts otherwise)
- Optional AI-written (abstractive) summary with a local model, off by default and always shown next to the
  extractive summary, labelled "may paraphrase or add errors"
- Exports: PDF, Word (.docx) and Markdown reports; PDF, Word and CSV comparison (spreadsheet-formula safe);
  the chosen citation style is used in the reports
- Q&A with Gemini (the only AI API use), with suggested questions and an optional follow-up chat (your last 4
  questions and answers are sent as a separate, size-capped block); every answer shows the excerpts it was based on,
  the section of each excerpt, and a Markdown download of the Q&A history
- Beige/olive theme that follows your system light/dark setting

## Works on phones, tablets and laptops

The layout adapts to the screen: wide monitors, laptops, tablets and phones (columns stack, tabs scroll sideways,
buttons and fields get 44 px touch targets, inputs stay 16 px so iPhones do not zoom, notches are respected, and the
frosted-glass effect and waterfall animation are lightened on phones). Light and dark mode follow the device.

| Device | Browsers |
|---|---|
| Windows, macOS, Linux / Ubuntu | Chrome, Edge, Firefox, Safari, Brave (current and previous release) |
| Android | Chrome, Firefox, Samsung Internet |
| iPhone / iPad | Safari, Chrome, Firefox (all use Safari's engine; iOS/iPadOS 15.4 or newer) |

Start it with one command (creates a virtual environment and installs what it needs):

```bash
bash scripts/run.sh          # macOS, Linux, Ubuntu, WSL    -> http://localhost:8501
scripts\run.bat              # Windows
```

To open it from your phone, run the same command with `--lan` and visit the address it prints from a phone on the same
Wi-Fi (`bash scripts/run.sh --lan` or `scripts\run.bat --lan`). Only do this on a network you trust; the default
(`localhost`) keeps the app private to the computer it runs on. For access from anywhere, deploy it (see `Dockerfile`
and `deploy/`) behind HTTPS.

## Run locally (macOS / Linux)
Keep the virtual environment OUTSIDE the project folder so replacing the project never deletes it.
```bash
# one-time setup
mkdir -p ~/venvs
python3 -m venv ~/venvs/paper_assistant
source ~/venvs/paper_assistant/bin/activate
cd ~/paper_assistant
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
# only if you want to run the tests / release checks:
python -m pip install -r requirements-dev.txt

# every time
source ~/venvs/paper_assistant/bin/activate
cd ~/paper_assistant
python -m streamlit run app.py
```
Stop the app with Ctrl+C (not Ctrl+Z). Open http://localhost:8501. Click "Load sample papers" to try it.
Windows: use `python -m venv %USERPROFILE%\venvs\paper_assistant` and `...\Scripts\activate`.

## How accuracy is measured and improved ("training")
There is no machine-learning model to train: summaries, sections, key info and gaps come from rules. Accuracy
improves by finding failures on varied papers and fixing the rules. The process is built into the project:

- `tests/corpus*.py` hold 24 synthetic papers in different styles (IEEE, ACM, clinical, social science, review,
  maths, essay, thesis, arXiv, messy PDF extraction, letters, Spanish, French, German) with expected results.
  The same files are in `samples/corpus/` so you can upload them.
- The corpus was built in rounds. Papers written AFTER the rules were tuned give an honest estimate:
  round 1 scored 2/7 fully correct before fixes, round 2 (harder) scored 0/5. After general fixes all 24 pass.
  Treat that as "passes its own tests", not as a guarantee on every real paper.
- `python scripts/evaluate_papers.py path/to/your/papers [--csv report.csv]` runs the system on your own
  PDF/DOCX/TXT files and lists what looks missing. Send a failing paper (or the lines that fail) plus the expected
  value, add it to `tests/`, fix the rule, and it can never regress.

Known limits: scanned PDFs (no OCR), Chinese/Japanese text, very unusual layouts, and fields such as
authors or sample size that rely on heuristics. Because those fields can be wrong, the title, authors and year used
for citations are editable in the Insights tab (the Markdown report uses your corrections too).

DOCX files: body text and tables are read in document order. A results table with a header row is turned into one
line per row (for example "ResNet-50: Accuracy 96.4%, F1 0.95.") so metrics in tables are detected and Q&A can find
them. Headers, footers, footnotes and text boxes are skipped on purpose (page furniture). Tables inside PDFs are
read as plain text by PyMuPDF and are not restructured.

## Theme
Light theme built from the ColorHunt palette (#3368A0 #66A3BF #C8DFDB #F2EFE7): cream page, deep-blue buttons and
accents, soft blue-grey mint for the sidebar, banner and borders, and a dark navy for readable text.
To follow your computer's light/dark setting instead:
`cp .streamlit/config.system-theme.toml .streamlit/config.toml` and restart.
`tests/test_theme.py` keeps every text pairing at WCAG AA contrast in both modes.

## Optional features
```bash
pip install -r requirements-optional.txt     # plotly charts + local abstractive summary (torch is large)
```
- **OCR** needs the Tesseract *program*, not a Python package (Windows: https://github.com/UB-Mannheim/tesseract/wiki,
  macOS: `brew install tesseract`, Ubuntu: `sudo apt install tesseract-ocr`). Set `OCR_LANG` in `.env` for other
  languages (the language data must be installed). Pages are drawn in memory with PyMuPDF and piped to
  `tesseract stdin stdout`, so nothing is written to disk by the app.
- **Abstractive summary**: the first use downloads a large model into the Hugging Face cache; the paper
  text never leaves your computer. Change the model with `ABSTRACTIVE_MODEL`.
- Each feature shows a plain message when its package is missing; the rest of the app keeps working.

## Known limits (v18)
- The answer check measures matching words, numbers and quotes. It cannot tell whether a statement is true, and a statement that
  combines or rewords excerpts can be flagged although it is right.
- The card and the matrix only contain what the analysis detected, so papers without clear sections or key details show
  "Not found" or empty cells.
- Duplicate detection compares text overlap; a translated copy or a heavily rewritten version is not recognised.

## Earlier limits (v17)
- The real-browser tests and the GitHub Actions workflow were written but not run by the author.

## Earlier limits (v16)
- Chinese/Japanese: sections, key information, contributions, gap hints and the readability score are English-based and stay
  limited. Without jieba the Chinese keywords are character pairs (noisier). The PDF report needs a TrueType CJK font on the
  computer (or PDF_CJK_FONT); without one it says so and shows '?'. The Word and Markdown reports are not affected.
  Comparison PDFs do not support these languages yet.
- URL import only works for the sites on the list and for direct PDF links; most publisher DOIs lead to a page that is not
  on the list, and the app then asks you to upload the PDF instead.
- A saved-analysis file contains the full paper text. It is not encrypted or signed.

## Earlier limits (v15)
- OCR is slower and less accurate than a real text layer (typically a few seconds per page) and is limited to the first
  25 pages and 90 seconds; two-column layouts and low-quality scans can come out in the wrong order.
- Reference statistics are estimates from pattern matching. Merged or split entries (two-column PDFs) change the counts.
- Gap hints are absence checks on extracted text. They can be wrong (the extraction can miss things) and are only
  produced for experimental, method and survey papers.
- Radar and bar charts only include metrics that are scores between 0 and 1 (or 0% to 100%).
- The abstractive summary can paraphrase loosely or state things the paper does not say.
- Follow-up chat sends earlier questions and answers to Gemini (last 4 turns, 2,400 characters at most).
- Citations contain only title, authors and year. Journal, volume, pages and DOI are not detected; add them by hand.
- Chicago is the author-date form. MLA and Chicago assume a journal-article style title in quotes.
- Contributions are found with English phrases ("we propose", "our contributions are ...") and can miss other wording.
- The checklist depends on headings: a paper without standard headings shows gaps even if the content exists.
- Q&A source labels: "cited" means the model wrote that excerpt's number; "closest wording match" is a local word-overlap
  score. Neither proves the answer is correct.
- A custom summary length re-ranks sentences on demand (about a second on long papers) and keeps at most 8 custom
  lengths per paper in memory.

## Test
Real-browser and real-Streamlit tests (optional; skipped unless `RUN_E2E=1`):
```powershell
pip install -r requirements-e2e.txt
python -m playwright install chromium
$env:RUN_E2E = "1"; python -m pytest tests/e2e -v -rs
```
They save screenshots of every tab (desktop and phone size) to `tests/e2e/screenshots/`. A GitHub Actions workflow
(`.github/workflows/ci.yml`) runs the unit tests on Windows and Linux and the browser tests on Linux.

Windows PowerShell sets an environment variable like this (the `VAR=1 command` form only works in bash):
```powershell
$env:RUN_SLOW_TESTS = "1"; python -m pytest tests/test_abstractive.py -v
```
```bash
python -m pip install -r requirements-dev.txt
pytest -q
```

## Reproducible installs (pin exact versions)
`requirements.txt` holds bounded ranges (lower bound = features used, upper bound = the major version tested).
For exact, repeatable installs create a lock file once the app works on your machine (needs internet):
```bash
bash scripts/make_lock.sh        # builds requirements.lock in a clean throw-away virtualenv
bash scripts/check.sh            # tests + pip-audit against the lock
```
Docker and `scripts/check.sh` use `requirements.lock` automatically when it exists. Re-run `make_lock.sh` when you
change `requirements.txt` or want newer versions, and commit the lock file.

## Status
- [x] 1 Setup + security foundation
- [x] 2 Upload + validation (magic bytes, size, zip-bomb, macros, path-safe names)
- [x] 3 Extraction + cleaning (PyMuPDF, python-docx, TXT)
- [x] 4 Extractive summaries (100 / 250 / 500 words)
- [x] 5 Section-wise summaries + key info
- [x] 6 Research gaps (authors' stated limitations / future work)
- [x] 7 Multi-paper comparison (similarity, overview, shared/distinct, metric table, opportunities)
- [x] 8 PDF export (report per paper + comparison, markup-injection safe)
- [x] 9 Gemini Q&A (only AI API use; local retrieval, fenced prompts, rate-limited)
- [x] 10 Hardening (resource guards, hostile-input tests, deployment templates). See SECURITY.md
- [x] 11 v13 fixes: DOCX tables read, bounded dependencies + lock script, editable citation metadata
- [x] 16 v18: summary card, paper comparison table (Excel), answer check, duplicate detection, section scope, suggestions
- [x] 15 v17: real-browser tests and CI, bibliography for all papers, Crossref details
- [x] 14 v16 phase 3: multi-paper Q&A, URL import, save/load analysis, feedback, Chinese/Japanese, accounts and history
- [x] 13 v15 phase 2: OCR, follow-up chat, references, comparison charts, reading view, abstractive summary (optional),
  gap hints
- [x] 12 v14 phase 1: custom length, more section summaries, phrase keywords, contributions, 7 citation styles,
  Word export, Q&A sources + history download, quality checklist, app.py split into `ui/tabs/`

## Security notes
- Secrets only via `.env` / Streamlit secrets; `.env` is git-ignored.
- Files are processed in memory, never stored. Session data lives in `st.session_state` only.
- All paper-derived text is escaped before display (`escape_markdown`), so papers cannot
  inject links, remote images, LaTeX or HTML.
- XSRF protection on, error details hidden, usage stats off.

## Enabling Q&A
1. Create a key in Google AI Studio and put it in `.env` as `GEMINI_API_KEY=...` (never commit `.env`).
   Safest on macOS/Linux (the key is not echoed or stored in shell history), run inside the project folder:
   ```bash
   read -s "KEY?Paste your Gemini key, then press Enter: "; echo
   printf 'GEMINI_API_KEY=%s\nGEMINI_MODEL=gemini-3.5-flash-lite\n' "$KEY" > .env
   unset KEY; chmod 600 .env
   ```
   (zsh syntax, the macOS default. Avoid TextEdit: it saves Rich Text or adds `.txt`.)
   The sidebar's "Setup status" and the Q&A tab show a checklist if the key is not found.
2. Optionally set `GEMINI_MODEL`. Google retires model names often; if Q&A reports the model is
   unavailable, choose a current name from AI Studio.
3. Restart the app. Only your question plus a few locally selected excerpts are sent to Gemini.

## Before you present or deploy
Read `SECURITY.md`, then run `bash scripts/check.sh` inside the virtualenv.
