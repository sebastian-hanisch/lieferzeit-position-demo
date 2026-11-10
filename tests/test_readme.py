"""README und App: derselbe Annahmen-Text, dieselbe Messreihen-Tabelle, jede in der README genannte Testfunktion existiert, Größe der Datendatei."""

import re
import subprocess
import sys
from pathlib import Path

import lzp_evaluation as ev
import lzp_texts as T

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_assumptions_text_of_the_app_is_in_the_readme_verbatim():
    assert T.ASSUMPTIONS_MARKDOWN.strip() in README


def test_readme_contains_the_table_generated_from_the_stored_series():
    assert ev.lost_table_markdown() in README


def test_every_test_function_named_in_the_readme_exists():
    sources = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "tests").glob("test_*.py"))
    named = set(re.findall(r"`(test_[a-z0-9_]+)`", README))
    assert len(named) >= 15
    missing = sorted(n for n in named if f"def {n}(" not in sources)
    assert not missing, missing


def test_data_file_is_small_and_the_readme_names_its_size():
    size = (ROOT / "lzp_data.json").stat().st_size
    assert size < 3 * 1024 * 1024
    assert f"{round(size / 1024):d} KB" in README


def test_readme_has_no_todo_and_no_scaffold_marks():
    body = README
    assert "TO" + "DO" not in body and "@@" not in README and "ORAKEL-STUB" not in README


def test_readme_test_count_matches_the_suite():
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(ROOT / "tests")],
                         capture_output=True, text=True, cwd=ROOT, timeout=300).stdout
    m = re.search(r"(\d+) tests? collected", out) or re.search(r"^(\d+) tests", out, re.M)
    total = int(m.group(1)) if m else int(re.findall(r"(\d+) tests", out)[-1])
    found = re.findall(r"(\d[\d.]*) Tests", README)
    assert any(int(v.replace(".", "")) == total for v in found), (total, found)
