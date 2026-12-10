# Security notes

## Threat model

| Threat | Mitigation | Where / how it is tested |
|---|---|---|
| Fake or renamed files (`.exe` as `.pdf`) | Extension allowlist plus magic-byte check | `tests/test_validators.py` |
| Zip bombs, macros, path tricks in DOCX | Entry count, size and ratio caps; real decompressed-size check; macros rejected | `test_validators.py` |
| Oversized or slow inputs | 10 MB upload cap, 80 pages, 400k characters, 30 s PDF time budget, candidate-sentence cap | `tests/test_hardening.py` |
| Algorithmic DoS | PageRank in plain NumPy (a graph library took 16 s and 2 GB on a worst-case paper); worst-case text patterns timed | `test_hardening.py` |
| XSS / remote-image tracking via paper text | Every paper-derived string goes through `escape_markdown`; unsafe HTML allowed only in two audited places | `test_nlp.py`, `test_hardening.py` (static checks) |
| PDF library reading local files via markup | All text escaped before ReportLab; cell sizes capped | `tests/test_export.py` |
| Prompt injection in a paper | Paper text is fenced and labelled untrusted; our tags stripped from it; stateless calls; output escaped | `tests/test_qa.py` |
| API abuse / cost | Per-session and process-wide rate limits, output cap, timeout, no retries | `test_qa.py` |
| Key leakage | `.env` git-ignored; key never logged or shown; log redaction; repo scan test | `test_security.py`, `test_hardening.py` |
| App reachable from other devices on your network | Streamlit is bound to `localhost` in config (Docker overrides this on purpose behind a proxy) | config test |
| Stack traces leaking internals | `showErrorDetails = "none"`; user-safe error messages | config test |
| Markup or invalid characters in the Word export | Every string passes `export_docx.clean()` (XML-valid characters only, length caps); no hyperlinks, fields or images are created from paper text | `tests/test_export_docx.py` |
| Field injection through citations (RIS tags, BibTeX braces, code-fence breakout) | Citation parts are cleaned to single lines, backticks removed, BibTeX special characters escaped, author count capped | `tests/test_citations.py` |
| Fake source labels in Q&A (the model citing `[99]`) | Only excerpt numbers that exist are accepted; the UI says labels do not prove an answer is right | `tests/test_qa_sources.py` |
| Hostile text in the Q&A history download | Every value goes through `md_safe` (no links, images or HTML) | `tests/test_qa_export.py` |
| UI code under `ui/tabs/` escaping rules | The static rules of `test_hardening.py` are applied to every file under `ui/`; a stub-Streamlit run feeds a hostile paper through every tab | `tests/test_ui_hardening.py`, `tests/test_ui_smoke.py` |
| Custom summary length abuse | Length clamped to 50-800, non-numbers rejected, at most 8 custom lengths cached per paper | `tests/test_custom_summary.py` |
| OCR subprocess (command injection, hangs, temp files) | No shell; fixed argument list; language checked against a strict pattern; per-page and total time limits; page, image-size and character caps; minimal environment; pages go to `tesseract stdin stdout` as bytes, so no file is written (checked in `tests/test_ocr.py` with real Tesseract) | `tests/test_ocr.py` |
| Prompt injection through earlier chat turns | History is a separate `<chat_history>` block that is untrusted and never a source of facts; capped by turns, characters per answer and total; our tags and old `[n]` markers are stripped from every part. A test found that the old tag filter missed `<chat_history>`; it is fixed in `core/qa.py` | `tests/test_chat.py`, `tests/test_ui_chat.py` |
| Model download for the abstractive summary | Model name must be `organisation/name` (no local paths or URLs); `trust_remote_code` is never enabled; input, time and output are capped; only the model is downloaded, never the paper | `tests/test_abstractive.py` |
| Plotly labels (it renders a little HTML) | Charts only use static labels (P1, P2, ...) and HTML-escaped metric names | `tests/test_chart_data.py` |
| Reading view, references, gap hints showing paper text | All shown through `escape_markdown` / `md_highlight` / `md_safe`; regexes are linear and tested on 400,000-character hostile inputs | `tests/test_reading.py`, `tests/test_references.py`, `tests/test_gap_hints.py` |
| Papers persisting | In-memory only, never written to disk; "Clear session data" button | design |

## Not covered (be honest in your report)

- **No authentication.** Anyone who can reach the app can use it and spend your Gemini quota.
  The process-wide limit (120 questions/hour) caps the damage, but for any public deployment put
  access control in front (reverse-proxy basic auth, Cloudflare Access, or Streamlit Cloud's viewer allowlist).
- **Native PDF parser.** PyMuPDF wraps a C library that parses hostile files. Keep it updated and,
  when deployed, run the app in a container as a non-root user (see `Dockerfile`).
- **Prompt injection cannot be fully eliminated.** The mitigations reduce the risk; answers may still be wrong.
  The UI shows the excerpts used so users can verify.
- **Data sent to Google.** Q&A sends the question and a few excerpts to the Gemini API. The UI says so and asks for consent.
- **Q&A prompt change (v14).** The system instruction now asks the model to write excerpt numbers such as `[2]`.
  This adds no new input path, but the model's compliance is not guaranteed, so source labels are hints only.
- **UI tests use a stand-in for Streamlit** (`tests/ui_stub.py`). They prove the code runs and escapes text; they do not
  prove layout or widget behaviour in a browser.
- **Follow-up chat sends more to Gemini** than a single question: the last 4 turns (at most 2,400 characters). The consent
  checkbox text says so, and chat can be switched off.
- **Abstractive summary dependencies are large** (torch, transformers) and the model weights come from a third party
  (Hugging Face Hub). They are optional, off by default, and not installed in the core install.
- **Session-only rate limits** can be bypassed by opening new sessions; the global limit is the backstop
  (it resets when the process restarts).

## Release checklist

1. `bash scripts/make_lock.sh` to create `requirements.lock` (exact pins, built in a clean virtualenv), install the dev tools with `python -m pip install -r requirements-dev.txt`, then `bash scripts/check.sh` (tests + `pip-audit`). Docker uses the lock automatically.
2. Run `pytest` in the real environment so `tests/test_pdf_real.py` (needs PyMuPDF) is not skipped.
3. Serve over HTTPS (`deploy/Caddyfile`), keep Streamlit bound to localhost behind the proxy.
4. Set secrets through environment variables or your host's secret store, never in files in the repo.
5. If a key is ever exposed, revoke it in Google AI Studio immediately and create a new one.


## Threat model for the v16 input paths

Every way new data can enter the app, who controls it, what could go wrong, and what stops it. "Test" names the file that
checks the rule. Residual risks are listed honestly at the end of each block.

### 1. Import from arXiv / DOI / URL (`core/fetch.py`)  - the app makes a network request on behalf of a person
Attacker: anyone who can type into the import box (and, on a shared server, anyone who can reach the app).

| Threat | Control | Test |
|---|---|---|
| SSRF: reach internal services or cloud metadata (127.0.0.1, 10.x, 169.254.169.254, IPv6, IPv4-mapped IPv6) | Exact-host allowlist; IP literals refused; the name is resolved here and EVERY address must be public (`ipaddress.is_global`); the connection is then made to that checked address | `test_fetch.py` (address table, mixed DNS answers, never connects) |
| DNS rebinding (a second lookup returns a private address) | The connection is pinned to the already-checked address; the certificate is still verified for the host name | `test_connection_is_pinned_to_the_checked_address` |
| Look-alike hosts (`arxiv.org.evil.com`, `evilarxiv.org`, `sub.arxiv.org`, `arxiv.org@evil.com`, Cyrillic homographs) | Exact match on an ASCII host after parsing; user-info and non-443 ports refused | `test_rejected_forms_each_rule` |
| Redirect to another host, to http, to an IP, or in a loop | Redirects followed by hand (max 3); each target re-validated from scratch; only same host, or doi.org to an allowlisted host | `test_redirects_*` |
| Downgrade to plain http | Only https is accepted, at the start and on every redirect | same |
| Cookies / credentials | None sent or stored; fixed minimal headers (checked) | `test_request_is_a_plain_get_without_cookies_or_credentials` |
| Huge or endless download, slow-loris | Byte cap (same as an upload) checked from Content-Length and while streaming; total and per-operation time limits | `test_size_limit_*`, `test_time_limit_*` |
| Decompression bomb | `Accept-Encoding: identity`; any content encoding is refused | `test_non_pdf_content_is_rejected` |
| Server returns HTML or something else | Content type and `%PDF` magic checked, then the normal upload validation | same |
| Using the server as a download proxy | Per-session (10/h) and global (120/h) limits; invalid input does not use the allowance | `test_rate_limits_*` |
| Administrator widens the allowlist badly | `FETCH_EXTRA_HOSTS` entries are checked as plain DNS names (no IPs, no wildcards, no localhost) | `test_extra_hosts_setting_is_validated` |

Residual: allowlisted sites are trusted to serve what they serve (the PDF still goes through the normal checks). Certificate
validation relies on the system trust store. DNS answers are checked at connection time, not re-checked later in the
same connection (that is the point of pinning). A DOI that redirects to a publisher that is not on the list is refused.

### 2. Saved-analysis file (`core/session_io.py`)  - a file the person uploads, possibly from someone else
| Threat | Control | Test |
|---|---|---|
| Code execution via deserialisation | JSON only; no pickle, yaml, eval, exec or dynamic imports (checked by an AST test) | `test_nothing_in_the_loader_can_execute_code` |
| Crash or odd behaviour from wrong types, unknown or missing fields | Type-driven loader built from the real dataclasses; exact types; bool is not a number; no NaN or infinity | `test_every_kind_of_wrong_type_is_a_clean_rejection` |
| Crash from names the UI looks up (`SECTION_LABELS[c]`) | Section names must be known names; hashes 64 hex; ranges for numbers | `test_references_years_and_known_names_are_checked`, UI tests |
| Memory or CPU exhaustion (huge file, deep nesting, big numbers, long lists) | File size cap, node budget, list and string caps, recursion and big-number errors caught | `test_json_level_attacks`, `test_size_node_and_list_limits` |
| Stored XSS / markdown injection from text inside the file | Loaded text is shown through the same escaping as analysed text (UI test loads a hostile file) | `test_ui_a_file_full_of_hostile_text_*` |
| Privacy: the file holds the full paper text | Opt-in download; the UI says so; nothing is saved unless the person downloads it | UI wording |

Residual: the file is not signed, so a person can edit their own results (they only affect their own session).

### 3. Saved history on the server (`core/history_store.py`)  - the only server-side storage of user data
| Threat | Control | Test |
|---|---|---|
| Reading or deleting another user's entries (IDOR) | Every query is parameterised and filtered by the verified user id; ids are validated | `test_users_cannot_see_load_or_delete_each_others_entries` |
| SQL injection | Parameterised queries only; user id must be 32 hex characters; entry id must be a positive integer | `test_user_ids_and_entry_ids_are_validated_against_injection` |
| Poisoned database content | Loading uses the same strict validation as an uploaded file | `test_database_content_is_treated_as_untrusted_when_loaded` |
| Unbounded storage | Per-user entry count, entry size and total size; refuses instead of deleting; 30-day retention | `test_limits_*`, `test_entries_expire_*` |
| Saving without consent | Tick-box plus button; never automatic; nothing is saved without a login | `test_history_panel_save_requires_consent_*` |
| Data left on disk | Delete one / delete all; `secure_delete`; owner-only file permissions | `test_file_is_owner_only_*` |

Residual: the database is NOT encrypted by the app. Use an encrypted volume, control backups, and write a retention and
privacy notice for your users. Entries contain full paper text, which may be confidential.

### 4. Accounts (`core/auth.py`, `ui/account.py`)  - only for a deployed server
| Threat | Control | Test |
|---|---|---|
| Hand-written login flaws | There is none: OpenID Connect (Streamlit's st.login) or a reverse proxy does the sign-in | design |
| Forged identity header in proxy mode | Header trusted only with the shared secret (16+ characters, constant-time comparison); proxy mode refuses to start without it | `test_proxy_*`, `test_secret_comparison_is_constant_time` |
| Direct access bypassing the proxy | The proxy must strip client-supplied headers and the app must not be reachable except through it (see deploy/auth/README.md) | template, operator duty |
| Fail open on misconfiguration | Any configuration error or unexpected error stops the app with a message; "off" is the only mode that skips login | `test_bad_configuration_closes_the_app_*`, `test_unexpected_errors_in_the_check_*` |
| `is_logged_in` spoofed by a truthy value | Must be exactly `True`; subject and display values validated | `test_oidc_identity_only_for_a_verified_login` |
| Identity text injected into the page | Display names are cleaned, shortened and escaped | `test_oidc_signed_in_runs_the_app_and_shows_an_escaped_name_*` |

Residual: the OIDC and proxy paths were tested with stand-ins, not with a real identity provider or proxy. Session
cookies, logout and token expiry are Streamlit's and your proxy's responsibility.

### 5. Chinese / Japanese text (`core/cjk.py`, `core/validators.py`, `core/pdf_fonts.py`)
| Threat | Control | Test |
|---|---|---|
| Slow tokenizing or sentence splitting on hostile text | Linear scans, runs given to tokenizers in bounded pieces; 400,000-character inputs tested | `test_hostile_and_huge_cjk_input_is_bounded` |
| Wrong text encoding silently producing garbage | Strict decode of GBK/Shift-JIS/Big5 only when most bytes are non-ASCII and the result reads as that language | `test_older_chinese_and_japanese_text_encodings_are_detected` |
| Font path abuse via `PDF_CJK_FONT` | Must end in .ttf or .ttc and is only opened by the PDF library; it is an administrator setting, not user input | `test_font_override_must_be_a_ttf_or_ttc_*` |
| Optional tokenizer packages (jieba, fugashi) | Optional, imported lazily, failures fall back to built-in rules | `test_with_jieba_installed_*` |

### 6. Other additions
- **Multi-paper Q&A** (`core/multi_qa.py`): excerpts only go to Gemini after the consent checkbox, with the same rate limits.
  File names are untrusted and are never put in the prompt (neutral "Paper 1" labels), and tags are stripped from all text
  (`tests/test_multi_qa.py`).
- **Feedback** (`core/feedback.py`): session memory only, no paper text, spreadsheet-formula-safe CSV, bounded to 500 entries
  (`tests/test_feedback.py`).

### Not covered / out of scope
Denial of service by many sessions (use your proxy's limits), malware inside PDFs beyond what the PDF library does,
side channels, and the security of Google's, Hugging Face's, or an identity provider's services.


## Threat model for v17 additions

### 7. Crossref lookup (`core/crossref.py`, `core/fetch.py::fetch_json`)  - a second outgoing network path
| Threat | Control | Test |
|---|---|---|
| Data leaves the computer | Only a DOI, or the first 120 characters of the title plus the first author's family name, is sent to api.crossref.org, and only after the person presses a button. The paper text and file are never sent. The panel says so | `test_ui_doi_is_prefilled_and_nothing_is_sent_until_a_button_is_pressed` |
| SSRF or another host through the lookup | Same shared download code as PDF import: exact host `api.crossref.org` (a separate allowlist; it cannot be used for PDFs and the PDF list cannot be used for lookups), HTTPS, port 443, pinned public address, redirects only on the same host, no cookies | `tests/test_fetch_json.py` |
| Hostile or malformed answer | Only a JSON object up to 1 MB is accepted (content type, size, time and NaN/depth checks); every field is read with strict type checks, cleaned and length-limited; odd records are skipped, never raised on | `test_odd_or_missing_fields_never_raise`, `test_hostile_strings_are_cleaned_and_bounded` |
| Wrong paper applied by a title search | Nothing is applied automatically: candidates are shown with a title-match score and the person presses "Use these details"; the panel warns that a search can return a different paper | `test_ui_lookup_shows_a_candidate_and_applies_it_only_after_confirmation` |
| Injection into citation files (RIS tags, BibTeX braces, fences) | Journal, volume, issue, pages and DOI go through `clean_extra` (valid patterns only, otherwise dropped); every style is built from single-line cleaned strings | `tests/test_bibliography.py`, `test_partial_details_and_hostile_details_cannot_inject_fields` |
| Page injection from Crossref text | Candidates are shown through `escape_markdown` | `test_ui_hostile_crossref_answer_is_escaped_in_the_page` |
| Abuse as a request relay | 20 lookups per session per hour and 200 per server per hour, separate from PDF import limits | `test_lookup_limits_are_separate_from_pdf_import_limits` |
| Header injection through `CONTACT_EMAIL` | The optional contact address is added to the User-Agent only if it matches a strict e-mail pattern | `test_contact_address_is_added_to_the_user_agent_only_when_valid` |

Residual: Crossref (a third party) learns that a DOI or title was looked up from this server's address. Crossref data can itself be wrong
or incomplete. The shared download code was refactored for this feature; its 20 earlier PDF tests pass unchanged.

### 8. Continuous integration and browser tests (`.github/workflows/ci.yml`, `tests/e2e/`)
| Threat | Control |
|---|---|
| Untrusted pull-request code gaining secrets or write access | Workflow uses `pull_request` (not `pull_request_target`), `permissions: contents: read`, and no secrets |
| Compromised third-party action | Actions are pinned to version tags (checkout, setup-python, upload-artifact). **Not** pinned to commit SHAs: pin them, and enable Dependabot, for a stricter setup |
| Test server reachable from outside | The browser tests start Streamlit bound to 127.0.0.1 on a free port, with the Gemini key, login and history settings removed from its environment |
| Real XSS in the running app | `test_hostile_upload_cannot_run_script_or_inject_elements` uploads hostile text in a real browser and checks that no script runs and no injected element or link reaches the page |

The workflow and the browser tests have not been executed by the author (no GitHub Actions or browser available while writing them).


## Threat model for v18 additions
All of these run on the computer with no new network access.

| Feature | Threat | Control | Test |
|---|---|---|---|
| Literature matrix (Excel) | Formula injection: a paper's text such as `=HYPERLINK(...)` becomes a live formula when the sheet is opened | Every cell is stored as text and the sheet XML is checked to contain no formula element; a real spreadsheet program (LibreOffice) is used in a test to confirm that nothing is evaluated; the CSV uses the same formula-safe helper as the other CSV files; control characters Excel cannot store are removed | `tests/test_lit_matrix.py` |
| Summary card | Markup injection through paper text in the page, Markdown or Word file | Everything is shown through `escape_markdown` / `md_safe` / Word-safe cleaning, and every value is length-limited | `tests/test_summary_card.py`, hostile-upload UI test |
| Answer check | Giving false confidence, or being fooled by crafted answers | It only measures word, number and quote overlap with the excerpts and says in the page that it cannot judge truth; sentence count and size are limited; the output is escaped | `tests/test_answer_check.py` |
| Cross-paper search | Regex or CPU abuse from hostile queries; hostile file names in results | The search matches plain words (no pattern language), results are capped per paper and in total, names are escaped | `tests/test_search_many.py` |
| Duplicate detection | CPU or memory abuse with huge papers | Text is cut at 200,000 words, only the first 20 papers are compared, results are cached per set of loaded papers | `tests/test_duplicates.py` |
| Section scope and suggestions | A paper's names reaching a question and then Gemini | Names are shortened and reduced to plain characters; the person chooses whether to send a question; section scope only narrows what is sent | `tests/test_suggest.py` |
