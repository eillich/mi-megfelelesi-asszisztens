"""Áttekintő táblázat a kérdésbankról, ellenőrzéshez.

Futtatás a kódtár gyökeréből:

    python eszkozok/attekintes.py

Kimenet: dokumentacio/kerdesbank_attekintes.md (a GitHubon táblázatként jelenik meg).
"""

from __future__ import annotations

import sys
from pathlib import Path

GYOKER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GYOKER))

from asszisztens.kerdesbank import betolt  # noqa: E402

KIMENET = GYOKER / "dokumentacio" / "kerdesbank_attekintes.md"

MODULNEVEK = {
    1: "1. modul – A vállalkozás",
    2: "2. modul – Feltérképezés",
    3: "3. modul – Esetmélyítés",
    4: "4. modul – Intézkedések és dokumentumok",
    5: "5. modul – Zárás",
}


def cella(szoveg: str | None) -> str:
    if not szoveg:
        return "–"
    return szoveg.replace("|", "\\|").replace("\n", "<br>")


def main() -> int:
    kb = betolt()
    sorok = [
        "# A kérdésbank áttekintése",
        "",
        "Generált fájl (`eszkozok/attekintes.py`) a `kerdesbank/kerdesbank.yaml` alapján, "
        "a jóváhagyott forrás: `forras/kerdesek.md`. Ellenőrzéshez készült; a szöveget a forrásban kell módosítani.",
        "",
        f"Összesen {len(kb.kerdesek)} kérdés és {len(kb.szovegek)} rögzített szöveg.",
        "",
    ]
    for modul, nev in MODULNEVEK.items():
        sorok += [f"## {nev}", "", "| Azonosító | Kérdés | Mezőkulcs | Feltétel | Tipp |", "|---|---|---|---|---|"]
        for k in kb.modul_kerdesei(modul):
            sorok.append(
                f"| {k.id} | {cella(k.kerdes)} | {cella(', '.join(k.mezokulcs))} | "
                f"{cella(k.feltetel)} | {cella(k.tipp)} |"
            )
        sorok.append("")
    sorok += ["## Rögzített szövegek", "", "| Azonosító | Hol hangzik el | Szöveg |", "|---|---|---|"]
    for s in kb.szovegek:
        sorok.append(f"| {s.id} | {cella(s.cimke)} | {cella(s.szoveg)} |")
    sorok.append("")
    KIMENET.parent.mkdir(parents=True, exist_ok=True)
    KIMENET.write_text("\n".join(sorok), encoding="utf-8")
    print(f"{KIMENET.relative_to(GYOKER)} elkészült")
    return 0


if __name__ == "__main__":
    sys.exit(main())
