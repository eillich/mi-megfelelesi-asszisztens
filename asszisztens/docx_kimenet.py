"""A tennivalólista és az ügyvédi munkaanyag Word-fájlként (v1.1, Éva döntése, D9, 2026-12-06: „docx a
tennivalólista és az ügyvédi munkaanyag is”, a közös felületen mindhárom változatban).

A két szöveg a program saját markdownja; az átalakító csak azt a kört kezeli, amelyet ezek használnak: címsor (#–###),
felsorolás (két szóköz behúzással egy szinttel lejjebb, a behúzott folytatósor a tétel alá), számozott sor, táblázat,
idézet (>), vízszintes vonal, félkövér (**…**), dőlt (*…*), kód (`…`). A tartalom nem változik, csak a formátum.
"""

from __future__ import annotations

import io
import re

from docx import Document
from docx.enum.text import WD_BREAK
from docx.shared import Pt

_INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|(?<![\w*])\*(?!\s)[^*]+?(?<!\s)\*(?![\w*]))")
_TABLA_ELVALASZTO = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def _sorkozi(bekezdes, szoveg: str, dolt: bool = False) -> None:
    """A sorközi jelölések (félkövér, dőlt, kód) futamokra bontva."""
    for darab in _INLINE.split(szoveg):
        if not darab:
            continue
        if darab.startswith("**") and darab.endswith("**") and len(darab) > 4:
            futam = bekezdes.add_run(darab[2:-2])
            futam.bold = True
        elif darab.startswith("`") and darab.endswith("`") and len(darab) > 2:
            futam = bekezdes.add_run(darab[1:-1])
            futam.font.name = "Consolas"
        elif darab.startswith("*") and darab.endswith("*") and len(darab) > 2:
            futam = bekezdes.add_run(darab[1:-1])
            futam.italic = True
        else:
            futam = bekezdes.add_run(darab)
        if dolt:
            futam.italic = True


def _cellak(sor: str) -> list[str]:
    sor = sor.strip()
    if sor.startswith("|"):
        sor = sor[1:]
    if sor.endswith("|"):
        sor = sor[:-1]
    return [c.strip() for c in sor.split("|")]


def _tabla(doc, sorok: list[str]) -> None:
    fejlec = _cellak(sorok[0])
    adat = [_cellak(s) for s in sorok[2:]]
    tabla = doc.add_table(rows=1 + len(adat), cols=len(fejlec))
    tabla.style = "Table Grid"
    for j, c in enumerate(fejlec):
        cella = tabla.rows[0].cells[j]
        cella.paragraphs[0].text = ""
        _sorkozi(cella.paragraphs[0], c)
        for f in cella.paragraphs[0].runs:
            f.bold = True
    for i, sor in enumerate(adat, start=1):
        for j in range(len(fejlec)):
            _sorkozi(tabla.rows[i].cells[j].paragraphs[0], sor[j] if j < len(sor) else "")
    for sor in tabla.rows:          # a sok oszlopos táblázat (MI-nyilvántartás) álló lapon is olvasható legyen
        for cella in sor.cells:
            for b in cella.paragraphs:
                for f in b.runs:
                    f.font.size = Pt(9)
    doc.add_paragraph()


def markdown_docx(szoveg: str, cim: str | None = None) -> bytes:
    """A program markdown-szövege Word-dokumentumként (bájtok, letöltéshez)."""
    doc = Document()
    stilus = doc.styles["Normal"]
    stilus.font.name = "Calibri"
    stilus.font.size = Pt(11)
    if cim:
        doc.core_properties.title = cim
    sorok = szoveg.replace("\r\n", "\n").split("\n")
    i = 0
    utolso_tetel = None   # a felsorolás utolsó tétele: a behúzott folytatósor ide kerül
    while i < len(sorok):
        sor = sorok[i]
        csupasz = sor.strip()
        if not csupasz:
            utolso_tetel = None
            i += 1
            continue
        if csupasz.startswith("|") and i + 1 < len(sorok) and _TABLA_ELVALASZTO.match(sorok[i + 1].strip()):
            vege = i + 2
            while vege < len(sorok) and sorok[vege].strip().startswith("|"):
                vege += 1
            _tabla(doc, [s for s in sorok[i:vege]])
            utolso_tetel = None
            i = vege
            continue
        cimsor = re.match(r"^(#{1,6})\s+(.*)$", csupasz)
        felsorolas = re.match(r"^(\s*)[-*+]\s+(.*)$", sor)
        szamozott = re.match(r"^(\s*)\d+[.)]\s+(.*)$", sor)
        if cimsor:
            szint = min(len(cimsor.group(1)), 3)
            b = doc.add_heading(level=szint)
            _sorkozi(b, cimsor.group(2))
            utolso_tetel = None
        elif re.match(r"^(-{3,}|\*{3,}|_{3,})$", csupasz):
            doc.add_paragraph().add_run().add_break(WD_BREAK.LINE)
            utolso_tetel = None
        elif felsorolas and not re.match(r"^\*[^*\s].*\*$", csupasz):
            szint = len(felsorolas.group(1).replace("\t", "  ")) // 2
            b = doc.add_paragraph(style="List Bullet 2" if szint else "List Bullet")
            _sorkozi(b, felsorolas.group(2))
            utolso_tetel = b
        elif szamozott:
            b = doc.add_paragraph(style="List Number")
            _sorkozi(b, szamozott.group(2))
            utolso_tetel = b
        elif sor.startswith((" ", "\t")) and utolso_tetel is not None:
            utolso_tetel.add_run().add_break(WD_BREAK.LINE)
            _sorkozi(utolso_tetel, csupasz)
        elif csupasz.startswith(">"):
            b = doc.add_paragraph(style="Quote")
            _sorkozi(b, csupasz.lstrip("> ").strip(), dolt=True)
            utolso_tetel = None
        else:
            b = doc.add_paragraph()
            _sorkozi(b, csupasz)
            utolso_tetel = None
        i += 1
    ki = io.BytesIO()
    doc.save(ki)
    return ki.getvalue()


DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
