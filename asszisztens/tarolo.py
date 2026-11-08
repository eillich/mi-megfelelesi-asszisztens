"""Az ügyek tárolása.

Most: egy JSON-fájl ügyenként, helyi mappában (fejlesztéshez és a tesztfuttatásokhoz).
A közzétételnél (8. mérföldkő) ugyanezt a felületet egy tartós adatbázis valósítja meg.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Protocol

from .adatmodell import Ugy


class Tarolo(Protocol):
    def mentes(self, ugy: Ugy) -> None: ...
    def betoltes(self, ugy_azonosito: str) -> Ugy: ...
    def letezik(self, ugy_azonosito: str) -> bool: ...
    def ugyek(self) -> list[str]: ...


class JsonTarolo:
    """Ügyenként egy JSON-fájl. A mentés atomi: félbeszakadt írás nem rontja el a korábbi állapotot."""

    def __init__(self, mappa: str | Path):
        self.mappa = Path(mappa)
        self.mappa.mkdir(parents=True, exist_ok=True)

    def _utvonal(self, ugy_azonosito: str) -> Path:
        biztonsagos = "".join(c if c.isalnum() or c in "-_" else "_" for c in ugy_azonosito)
        return self.mappa / f"{biztonsagos}.json"

    def mentes(self, ugy: Ugy) -> None:
        cel = self._utvonal(ugy.ugy_azonosito)
        fd, ideiglenes = tempfile.mkstemp(dir=self.mappa, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(ugy.szotarra(), f, ensure_ascii=False, indent=2)
        os.replace(ideiglenes, cel)

    def betoltes(self, ugy_azonosito: str) -> Ugy:
        adat = json.loads(self._utvonal(ugy_azonosito).read_text(encoding="utf-8"))
        return Ugy.szotarbol(adat)

    def letezik(self, ugy_azonosito: str) -> bool:
        return self._utvonal(ugy_azonosito).exists()

    # --- visszalépés (Éva döntése, 2026-11-08): a válaszok előtti állapotok, külön mappában ---------------

    def _pillanatkep_utvonal(self, ugy_azonosito: str) -> Path:
        mappa = self.mappa / "visszalepes"
        mappa.mkdir(exist_ok=True)
        return mappa / self._utvonal(ugy_azonosito).name

    def pillanatkepek(self, ugy_azonosito: str) -> list[dict]:
        p = self._pillanatkep_utvonal(ugy_azonosito)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []

    def pillanatkepek_mentese(self, ugy_azonosito: str, lista: list[dict]) -> None:
        cel = self._pillanatkep_utvonal(ugy_azonosito)
        fd, ideiglenes = tempfile.mkstemp(dir=cel.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(lista, f, ensure_ascii=False)
        os.replace(ideiglenes, cel)

    def ugyek(self) -> list[str]:
        return sorted(
            json.loads(p.read_text(encoding="utf-8"))["ugy_azonosito"] for p in self.mappa.glob("*.json")
        )
