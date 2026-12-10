"""Backward-compatible entry point. The citation logic now lives in core/citations.py (7 styles).

Existing imports such as `from core.cite import apa, bibtex, parse_year, with_overrides` keep working.
"""
from core.citations import (MAX_AUTHORS, apa, bibtex, parse_authors, parse_year,  # noqa: F401
                            with_overrides)

__all__ = ["MAX_AUTHORS", "apa", "bibtex", "parse_authors", "parse_year", "with_overrides"]
