"""Central configuration: every limit and constant lives here.

Keeping limits in one file makes the security posture easy to review.
Nothing in this module reads secrets.
"""
from dataclasses import dataclass

APP_NAME = "Intelligent Research Paper Summarization Assistant"

# Theme (mirrors .streamlit/config.toml)
BLACK = "#0a0908"
JET_BLACK = "#22333b"
ALMOND_CREAM = "#eae0d5"
KHAKI_BEIGE = "#c6ac8f"
STONE_BROWN = "#5e503f"


@dataclass(frozen=True)
class Limits:
    # File validation
    allowed_extensions: tuple = (".pdf", ".docx", ".txt")
    max_file_bytes: int = 10 * 1024 * 1024        # 10 MB
    max_files: int = 10                            # upload and comparison limit (1-10 papers)
    max_pdf_pages: int = 80
    max_extract_seconds: int = 30
    max_docx_uncompressed_bytes: int = 50 * 1024 * 1024  # zip-bomb guard
    max_zip_entries: int = 2000
    max_zip_ratio: int = 200                       # per-entry compression ratio guard
    max_extracted_chars: int = 400_000
    min_extracted_chars: int = 200                 # below this = "empty text"

    # Summaries
    summary_lengths: tuple = (100, 250, 500)
    summary_min_words: int = 50                    # custom length slider
    summary_max_words: int = 800
    summary_custom_cache: int = 8                  # custom lengths kept per paper (memory bound)
    section_summary_words: int = 80
    # OCR for scanned PDFs (optional; needs the Tesseract program installed)
    ocr_max_pages: int = 25                        # OCR is slow, so fewer pages than the 80-page text limit
    ocr_max_seconds: int = 90                      # total time budget for one file
    ocr_page_seconds: int = 30                     # time budget for one page
    ocr_dpi: int = 200
    ocr_max_pixels: int = 3000                     # longest side of a rendered page image
    # Follow-up chat (sent to Gemini together with the excerpts)
    chat_turns: int = 4
    chat_history_chars: int = 2400
    chat_answer_chars: int = 400
    # Abstractive summary (optional local model)
    abstractive_max_input_chars: int = 6000
    abstractive_max_words: int = 200
    abstractive_seconds: int = 120                 # writing the summary (model already loaded)
    abstractive_load_seconds: int = 900            # first use: downloading and loading the model
    # Import from arXiv / DOI / URL (strict allowlist; see core/fetch.py)
    fetch_max_bytes: int = 10 * 1024 * 1024        # same as an upload
    fetch_seconds: int = 30                        # total time for one import, including redirects
    fetch_socket_seconds: int = 10                 # one network operation
    fetch_max_redirects: int = 3
    fetch_max_source_chars: int = 300
    crossref_max_bytes: int = 1024 * 1024          # one metadata answer
    crossref_seconds: int = 15
    crossref_session_per_hour: int = 20
    crossref_global_per_hour: int = 200
    fetch_session_per_hour: int = 10               # imports per browser session
    fetch_global_per_hour: int = 120               # imports for the whole server (it must not become a download proxy)
    # Save / load analysis (JSON file the person downloads and re-uploads)
    session_max_bytes: int = 25 * 1024 * 1024
    session_max_nodes: int = 600_000               # total values in one file (memory guard)
    session_max_list: int = 20_000
    session_max_string: int = 20_000               # longest ordinary string; paper text fields are larger
    # Persistent history (deployed server only; off by default; needs a logged-in user)
    history_max_entries: int = 20
    history_max_entry_bytes: int = 15 * 1024 * 1024
    history_max_user_bytes: int = 100 * 1024 * 1024
    history_retention_days: int = 30
    tldr_words: int = 45
    max_candidate_sentences: int = 2500

    # Q&A (Gemini) - enforced in Phase 9
    qa_max_question_chars: int = 500
    qa_max_context_chars: int = 30_000
    qa_max_output_tokens: int = 700
    qa_calls_per_window: int = 8
    qa_window_seconds: int = 300
    qa_timeout_seconds: int = 30
    qa_global_calls_per_hour: int = 120           # process-wide cap protects your API quota
    qa_chunk_chars: int = 1200
    qa_top_chunks: int = 8
    qa_max_answer_chars: int = 4000
    qa_history: int = 10


LIMITS = Limits()
