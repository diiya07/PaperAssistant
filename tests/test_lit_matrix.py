"""Literature matrix: content, CSV and Excel safety (checked with a real spreadsheet program when available)."""
import sys, pathlib, io, csv, shutil, subprocess, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pytest
from dataclasses import replace
from openpyxl import load_workbook
from core.lit_matrix import CELL_CHARS, COLUMNS, MAX_PAPERS, build_matrix, matrix_to_csv, matrix_to_xlsx
from core.pipeline import analyze_document
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B
from tests.ui_stub import FakeUpload, installed, run_app

_A = lambda t, n: analyze_document(validate_upload(n, t.encode()))
A, B = _A(SAMPLE, "a.txt"), _A(PAPER_B, "b.txt")
CLINICAL = (pathlib.Path(__file__).resolve().parents[1] / "samples" / "corpus" / "clinical_trial.txt").read_text(encoding="utf-8")
EVIL = "=HYPERLINK(\"http://evil.example\",\"click\")"


def _evil():
    return replace(A, name=EVIL + ".txt", key_info=replace(A.key_info, datasets=["+cmd|' /C calc'!A0", "@SUM(1+1)"], models=["-2+3"],
                                                           findings=["=1+1\x00\x07\ufffe"], sample="\t=1+1"))


def test_rows_and_columns():
    m = build_matrix([A, B])
    assert m.columns[:2] == ["Paper", "File"] and len(m.rows) == 2 and all(len(r) == len(m.columns) for r in m.rows)
    assert m.rows[0][:2] == ["P1", "a.txt"] and m.rows[1][:2] == ["P2", "b.txt"]
    row = dict(zip(m.columns, m.rows[0]))
    assert "PlantVillage" in row["Datasets"] and row["Year"] == "2023" and "accuracy" in row["Metrics"].lower()
    assert build_matrix([]).rows == [] and build_matrix([]).columns == COLUMNS


def test_cells_are_one_line_and_bounded():
    big = replace(A, key_info=replace(A.key_info, findings=["x\n" * 5000], datasets=["D" * 9000]))
    for r in build_matrix([big]).rows:
        assert all(len(c) <= CELL_CHARS and "\n" not in c for c in r)
    assert len(build_matrix([A] * 500).rows) == MAX_PAPERS


def test_csv_is_formula_safe_and_parses_back():
    m = build_matrix([_evil(), A])
    out = matrix_to_csv(m)
    rows = list(csv.reader(io.StringIO(out)))
    assert rows[0] == m.columns and len(rows) == 3 and all(len(r) == len(m.columns) for r in rows)
    for r in rows[1:]:
        assert not any(c[:1] in ("=", "+", "-", "@") for c in r[1:] if c)
    assert "\x00" not in out


def test_excel_cells_are_all_text_and_survive_hostile_values():
    m = build_matrix([_evil(), A])
    x = matrix_to_xlsx(m)
    wb = load_workbook(io.BytesIO(x))
    ws = wb.active
    assert ws.title == "Paper comparison" and ws.max_row == 3 and ws.max_column == len(m.columns) and ws.freeze_panes == "C2"
    assert [c.value for c in ws[1]] == m.columns
    for row in ws.iter_rows():
        for cell in row:
            assert cell.data_type in ("s", "inlineStr"), (cell.coordinate, cell.data_type)       # text, never a formula
    import zipfile, re
    z = zipfile.ZipFile(io.BytesIO(x))
    sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert not re.search(r"<f[ >/]", sheet) and "t=\"f\"" not in sheet                          # the file contains no formula at all
    assert ws["B2"].value.startswith("=HYPERLINK(")                                          # kept as visible text, not run
    assert all("\x00" not in str(c.value) for row in ws.iter_rows() for c in row)


def test_empty_matrix_makes_a_valid_workbook():
    ws = load_workbook(io.BytesIO(matrix_to_xlsx(build_matrix([])))).active
    assert ws.max_row == 1 and [c.value for c in ws[1]] == COLUMNS


def test_columns_follow_the_selected_papers():
    ml = build_matrix([A, B])
    assert {"Accuracy", "F1"} <= set(ml.columns) and "Sample" in ml.columns       # metrics these papers report
    row = dict(zip(ml.columns, ml.rows[0]))
    assert row["Accuracy"].startswith("96.4%")
    only_a = build_matrix([A])
    assert "P-value" not in only_a.columns
    clin = _A(CLINICAL, "c.txt")
    mixed = build_matrix([A, clin])
    assert {"P-value", "Accuracy"} <= set(mixed.columns)                           # clinical statistics get their own column
    assert dict(zip(mixed.columns, mixed.rows[0]))["P-value"] == ""                # not reported by the ML paper
    assert dict(zip(mixed.columns, mixed.rows[1]))["P-value"] != ""
    assert len(mixed.weights()) == len(mixed.columns) == len(mixed.widths())


def test_a_real_spreadsheet_program_does_not_evaluate_cells():
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        pytest.skip("LibreOffice is not installed")
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "m.xlsx").write_bytes(matrix_to_xlsx(build_matrix([_evil(), A])))
        subprocess.run([soffice, "--headless", "--convert-to", "csv", "--outdir", str(d), str(d / "m.xlsx")],
                       capture_output=True, timeout=120, check=False)
        out = (d / "m.csv").read_text(encoding="utf-8", errors="replace")
    assert "=HYPERLINK(" in out and "evil.example" in out                                   # still literal text in the exported cell
    rows = list(csv.reader(io.StringIO(out)))
    assert rows[1][1].startswith("=HYPERLINK(") and rows[1][4] != "2"                       # "=1+1" was not computed to 2


def test_ui_matrix_and_downloads_in_the_compare_tab():
    with installed() as st:
        st.uploads = [FakeUpload("a.txt", SAMPLE.encode()), FakeUpload("b.txt", PAPER_B.encode())]
        assert run_app(ROOT, st) is None
        assert any("Literature matrix" in t for _, t in st.texts())
        frames = [a[0] for a, k in st.called("dataframe") if a and isinstance(a[0], list) and a[0] and "Datasets" in a[0][0]]
        assert frames and len(frames[0]) == 2
        d = {a[0]: k["data"] for a, k in st.called("download_button")}
        assert d["Matrix (Excel)"][:2] == b"PK" and d["Matrix (CSV)"].startswith("Paper,File,Year")
