"""Optional abstractive summary with a LOCAL model (off by default, never sent to any service).

An abstractive summary is written by a model, not copied from the paper, so it can paraphrase loosely or state things
the paper does not say. The UI therefore always shows the extractive summary next to it and labels this one.

  * Needs the optional packages `transformers` and `torch` (see requirements-optional.txt). If they are missing,
    `is_available()` is False and the caller shows the install command; the rest of the app is unaffected.
  * The first use downloads the model from the Hugging Face Hub into the usual cache folder (a large download).
    Loading has its own time limit (LIMITS.abstractive_load_seconds); writing has a shorter one.
    Only the model is downloaded; the paper text never leaves the computer.
  * The model name comes from ABSTRACTIVE_MODEL and must look like "organisation/name" (no local paths).
    `trust_remote_code` is never enabled.
  * Input is cut to a fixed size, generation has a time limit, and the output is cleaned and capped.
"""
from __future__ import annotations

import importlib.util
import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass
from typing import Callable, Optional

from core.config import LIMITS
from core.security import get_logger, get_secret, strip_control_chars

log = get_logger()

DEFAULT_MODEL = "sshleifer/distilbart-cnn-12-6"
_MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{0,60}/[A-Za-z0-9][A-Za-z0-9._\-]{0,80}$")
MIN_INPUT_CHARS = 200
MIN_WORDS = 30
MAX_OUTPUT_CHARS = 3000
_MODELS: dict = {}                      # loaded (tokenizer, model) per model name, kept for the process


class AbstractiveError(Exception):
    """Raised with a user-safe message."""


class AbstractiveUnavailable(AbstractiveError):
    """The optional packages are not installed."""


@dataclass(frozen=True)
class AbstractiveResult:
    text: str
    model: str
    input_chars: int
    truncated: bool


def _has(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def is_available() -> bool:
    return _has("transformers") and _has("torch")


def install_hint() -> str:
    return ("The AI-written summary needs two optional packages. Run: pip install -r requirements-optional.txt "
            "and restart the app. (They are large downloads.)")


def model_name() -> str:
    name = (get_secret("ABSTRACTIVE_MODEL") or DEFAULT_MODEL).strip()
    if not _MODEL_RE.match(name):
        raise AbstractiveError("ABSTRACTIVE_MODEL must look like organisation/model-name.")
    return name


def _load_model(name: str):
    """Download (first use only) and load the model. Imported lazily so the app starts without torch or transformers."""
    if name not in _MODELS:
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        tok = AutoTokenizer.from_pretrained(name)
        mdl = AutoModelForSeq2SeqLM.from_pretrained(name)
        mdl.eval()
        _MODELS[name] = (tok, mdl)
    return _MODELS[name]


def _generate_local(text: str, max_words: int, name: str) -> str:
    """Write the summary with an already loaded model."""
    import torch

    tok, mdl = _load_model(name)
    inputs = tok(text, return_tensors="pt", truncation=True, max_length=1024)
    with torch.no_grad():
        ids = mdl.generate(**inputs, max_new_tokens=int(max_words * 1.5), num_beams=4, no_repeat_ngram_size=3,
                           early_stopping=True)
    return tok.decode(ids[0], skip_special_tokens=True)


def _run_limited(fn, args: tuple, seconds: float, slow_message: str, failed_message: str):
    """Run fn in a worker thread with a time limit. The thread cannot be killed, so on timeout it is left to finish
    in the background (a model download then simply continues and is reused on the next try)."""
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        return pool.submit(fn, *args).result(timeout=seconds)
    except FutureTimeout:
        raise AbstractiveError(slow_message)
    except AbstractiveError:
        raise
    except Exception as exc:                          # log the type only: messages can contain text from the paper
        log.error("abstractive summary failed: %s", type(exc).__name__)
        raise AbstractiveError(failed_message)
    finally:
        pool.shutdown(wait=False)


def _cut(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    head = text[:limit]
    end = max(head.rfind(". "), head.rfind("? "), head.rfind("! "))
    return head[: end + 1] if end > limit // 2 else head


def abstractive_summary(source_text: str, max_words: Optional[int] = None,
                        generate: Optional[Callable[[str, int, str], str]] = None) -> AbstractiveResult:
    """An AI-written summary of about max_words words. `generate` is for tests; by default the local model runs."""
    text = re.sub(r"\s+", " ", strip_control_chars(source_text or "")).strip()
    if len(text) < MIN_INPUT_CHARS:
        raise AbstractiveError("There is not enough text to write an AI summary from.")
    if generate is None and not is_available():
        raise AbstractiveUnavailable(install_hint())
    name = model_name()
    words = max(MIN_WORDS, min(int(max_words or 120), LIMITS.abstractive_max_words))
    used = _cut(text, LIMITS.abstractive_max_input_chars)
    if generate is None and name not in _MODELS:     # the real model: loading has its own, longer time limit
        _run_limited(_load_model, (name,), LIMITS.abstractive_load_seconds,
                     "Downloading or loading the model is taking a long time. It keeps going in the background, "
                     "so try again in a few minutes.",
                     "The model could not be loaded. Check your internet connection and the ABSTRACTIVE_MODEL setting. "
                     "The rest of the app is not affected.")
    raw = _run_limited(generate or _generate_local, (used, words, name), LIMITS.abstractive_seconds,
                       "Writing the summary took too long on this computer. Try a shorter length.",
                       "The AI summary could not be created. The rest of the app is not affected.")
    out = re.sub(r"\s+", " ", strip_control_chars(raw or "")).strip()[:MAX_OUTPUT_CHARS]
    if not out:
        raise AbstractiveError("The model returned no summary.")
    return AbstractiveResult(out, name, len(used), len(used) < len(text))
