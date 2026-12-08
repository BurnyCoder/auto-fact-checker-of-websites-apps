"""Tests for eval/readme_assets.py: README examples, plain-words comparisons and GEN-marker coverage (all $0).

Local context: synthetic rows exercise the pure helpers; the last test reads the committed README.md and
reports/generated/ so a marker without a generated block (a stale or misspelt key) fails CI.
Global context: README.md numbers must come from `uv run python -m eval.report`, never from hand typing.
"""

from __future__ import annotations

import re
from pathlib import Path

from eval import readme_assets as ra

ROOT = Path(__file__).resolve().parents[1]


def test_first_per_label_picks_lowest_numeric_id_in_label_order():
    # "dev-10" < "dev-2" as strings, so this also checks the numeric sort; NEE has one row, Conflicting has none
    rows = [{"id": "dev-10", "gold": "Refuted"}, {"id": "dev-2", "gold": "Refuted"},
            {"id": "dev-7", "gold": "Supported"}, {"id": "dev-30", "gold": "Not Enough Evidence"}]
    picked = ra.first_per_label(rows)
    assert [r["id"] for r in picked] == ["dev-7", "dev-2", "dev-30"]      # factcheck.models.LABELS order
    assert ra.first_per_label(list(reversed(rows))) == picked              # input order does not matter


def test_direction_follows_the_sign_of_the_ci():
    assert ra.direction([0.01, 0.2]) == "better"
    assert ra.direction([-0.2, -0.01]) == "worse"
    assert ra.direction([-0.05, 0.1]) == "no detectable difference"
    assert ra.direction([0.0, 0.1]) == "no detectable difference"          # a CI touching 0 does not exclude it


def test_cut_shortens_and_escapes_for_markdown_tables():
    assert ra.cut("a | b\nc", 50) == "a \\| b c"
    long = ra.cut("word " * 100, 40)
    assert len(long) <= 41 and long.endswith("…")


def test_every_readme_marker_has_a_generated_block():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    opened = re.findall(r"<!-- GEN:(\w+) -->", text)
    closed = re.findall(r"<!-- /GEN:(\w+) -->", text)
    assert opened and sorted(opened) == sorted(closed)
    generated = {p.stem for p in (ROOT / "reports" / "generated").glob("*.md")}
    assert set(opened) <= generated, set(opened) - generated


def test_readme_blocks_match_the_generated_files():
    # eval.report writes each block to reports/generated/<key>.md and into the README in the same run (fill() strips the
    # body), so any difference means a hand edit inside a block or a README not regenerated after results changed
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for key, body in re.findall(r"<!-- GEN:(\w+) -->(.*?)<!-- /GEN:\1 -->", text, flags=re.DOTALL):
        gen = (ROOT / "reports" / "generated" / f"{key}.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        assert body.strip() == gen.strip(), f"README block {key!r} differs from reports/generated/{key}.md"
