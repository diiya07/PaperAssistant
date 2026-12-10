"""Check what the system detects in YOUR papers.

    python scripts/evaluate_papers.py path/to/folder            # PDF, DOCX and TXT files
    python scripts/evaluate_papers.py path/to/folder --csv report.csv

For each paper it prints the detected structure and fields, and lists what looks missing ("needs attention").
This is how you find failures: when a field is wrong or missing, send me the paper (or a few lines of it) and
the expected value, and the rule gets fixed and added to tests/ as a regression case.
"""
import argparse
import csv
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.export import csv_safe  # noqa: E402
from core.extractors import ExtractionError  # noqa: E402
from core.pipeline import analyze_document  # noqa: E402
from core.validators import ValidationError, validate_upload  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--csv", help="also write a CSV report")
    args = ap.parse_args()
    folder = pathlib.Path(args.folder)
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".pdf", ".docx", ".txt"))
    if not files:
        print("No PDF, DOCX or TXT files found.")
        return 1
    rows, attention = [], 0
    for p in files:
        t = time.time()
        try:
            a = analyze_document(validate_upload(p.name, p.read_bytes()))
        except (ValidationError, ExtractionError) as exc:
            print(f"\n{p.name}\n  ERROR: {exc}")
            rows.append([csv_safe(p.name), "ERROR", csv_safe(str(exc))])
            attention += 1
            continue
        ki = a.key_info
        missing = [name for name, ok in (
            ("section structure", a.has_sections), ("title", ki.title), ("authors", ki.authors), ("year", ki.year),
            ("research problem", ki.problem), ("limitations/future work", a.gaps.source != "none")) if not ok]
        attention += bool(missing)
        print(f"\n{p.name}  ({time.time() - t:.1f}s, {a.word_count:,} words)")
        print(f"  sections : {', '.join(a.sections_found) or 'none'}")
        print(f"  title    : {ki.title}\n  authors  : {', '.join(ki.authors) or '-'}   year: {ki.year or '-'}")
        print(f"  study    : {ki.study_type or '-'}   sample: {ki.sample or '-'}")
        print(f"  datasets : {', '.join(ki.datasets) or '-'}\n  methods  : {', '.join(ki.models) or '-'}")
        print(f"  metrics  : {', '.join(ki.metrics) or '-'}")
        print(f"  summary  : {len(a.summaries[100].split())} words (100-word target)")
        print("  needs attention: " + (", ".join(missing) if missing else "nothing obvious"))
        rows.append([csv_safe(x) for x in (p.name, "ok", a.word_count, " ".join(a.sections_found), ki.title or "",
                                           "; ".join(ki.authors), ki.year or "", ki.study_type or "", ki.sample or "",
                                           "; ".join(ki.datasets), "; ".join(ki.models), "; ".join(ki.metrics),
                                           ", ".join(missing))])
    print(f"\n{len(files)} paper(s) checked, {attention} with items needing attention.")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["file", "status", "words", "sections", "title", "authors", "year", "study_type", "sample",
                        "datasets", "methods", "metrics", "needs_attention"])
            w.writerows(rows)
        print(f"Report written to {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
