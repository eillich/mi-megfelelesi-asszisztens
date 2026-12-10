"""A Word-letöltés (v1.1, D9): a tennivalólista és a munkaanyag tartalma a docx-ben is teljes."""

from __future__ import annotations

import io
import re
from pathlib import Path

import pytest
from docx import Document

from asszisztens.docx_kimenet import markdown_docx

MINTAK = sorted((Path(__file__).resolve().parent.parent / "eredmenyek" / "elo-probak-2026-12-06" / "v1").glob("*.md"))


def _szoveg(adat: bytes) -> str:
    doc = Document(io.BytesIO(adat))
    reszek = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        reszek += [c.text for sor in t.rows for c in sor.cells]
    return "\n".join(reszek)


def _szavak(md: str) -> list[str]:
    return [w for w in re.findall(r"[\wÀ-ž–]+", re.sub(r"[*`#>|]", " ", md)) if w]


def test_alapelemek():
    md = ("# Cím\n\n*Dőlt bevezető.*\n\n- **Ügyfél:** Minta Kft.\n- tétel\n  *Tipp: a számlából.*\n\n"
          "| # | Program |\n|---|---|\n| 1 | ChatGPT |\n\n> idézet\n\n1. első\n")
    doc = Document(io.BytesIO(markdown_docx(md, "Próba")))
    assert doc.paragraphs[0].style.name == "Heading 1" and doc.paragraphs[0].text == "Cím"
    ugyfel = next(p for p in doc.paragraphs if p.text.startswith("Ügyfél"))
    assert ugyfel.style.name == "List Bullet" and ugyfel.runs[0].bold
    tetel = next(p for p in doc.paragraphs if p.text.startswith("tétel"))
    assert "Tipp: a számlából." in tetel.text                         # a behúzott folytatósor a tétel alatt
    assert doc.tables[0].cell(1, 1).text == "ChatGPT" and doc.tables[0].cell(0, 1).paragraphs[0].runs[0].bold
    assert doc.core_properties.title == "Próba"
    assert "*" not in _szoveg(markdown_docx(md)) and "|" not in _szoveg(markdown_docx(md))


@pytest.mark.parametrize("fajl", MINTAK, ids=lambda p: p.name)
def test_a_valos_kimenetek_szovege_teljes(fajl):
    md = fajl.read_text(encoding="utf-8")
    kesz = _szoveg(markdown_docx(md))
    hianyzik = [w for w in _szavak(md) if w not in kesz]
    assert not hianyzik, hianyzik[:10]
