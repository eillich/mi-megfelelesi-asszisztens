"""A kérdésbank betöltése a kód számára.

A kérdések szövegét a program nem írja át: minden kérdés, magyarázó példa és tipp
a jóváhagyott kérdésbankból (forras/kerdesek.md) származik, a kerdesbank/kerdesbank.yaml
adatfájlon keresztül.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

ADATFAJL = Path(__file__).resolve().parent.parent / "kerdesbank" / "kerdesbank.yaml"


@dataclass(frozen=True)
class Kerdes:
    id: str
    modul: int
    szakasz: str
    cim: str
    kerdes: str
    mezokulcs: tuple[str, ...] = ()
    valaszlehetosegek: str | None = None
    ha_nem_erti: str | None = None
    pontositas: str | None = None
    feltetel: str | None = None
    tipp: str | None = None
    egyeb: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Szoveg:
    id: str
    modul: int | None
    szakasz: str
    cimke: str
    szoveg: str


@dataclass(frozen=True)
class Kerdesbank:
    kerdesek: tuple[Kerdes, ...]
    szovegek: tuple[Szoveg, ...]
    rovid_ut: tuple[dict, ...]
    szabalyok: tuple[dict, ...]

    def kerdes(self, azonosito: str) -> Kerdes:
        for k in self.kerdesek:
            if k.id == azonosito:
                return k
        raise KeyError(f"Nincs ilyen kérdés a kérdésbankban: {azonosito}")

    def szoveg(self, azonosito: str) -> Szoveg:
        for s in self.szovegek:
            if s.id == azonosito:
                return s
        raise KeyError(f"Nincs ilyen rögzített szöveg a kérdésbankban: {azonosito}")

    def modul_kerdesei(self, modul: int) -> list[Kerdes]:
        return [k for k in self.kerdesek if k.modul == modul]


_KERDES_MEZOK = {"id", "modul", "szakasz", "cim", "kerdes", "mezokulcs", "valaszlehetosegek",
                 "ha_nem_erti", "pontositas", "feltetel", "tipp"}


@lru_cache(maxsize=1)
def betolt(utvonal: Path = ADATFAJL) -> Kerdesbank:
    adat = yaml.safe_load(utvonal.read_text(encoding="utf-8"))
    kerdesek = tuple(
        Kerdes(
            id=k["id"],
            modul=k["modul"],
            szakasz=k["szakasz"],
            cim=k["cim"],
            kerdes=k["kerdes"],
            mezokulcs=tuple(k.get("mezokulcs", ())),
            valaszlehetosegek=k.get("valaszlehetosegek"),
            ha_nem_erti=k.get("ha_nem_erti"),
            pontositas=k.get("pontositas"),
            feltetel=k.get("feltetel"),
            tipp=k.get("tipp"),
            egyeb={kulcs: ertek for kulcs, ertek in k.items() if kulcs not in _KERDES_MEZOK},
        )
        for k in adat["kerdesek"]
    )
    szovegek = tuple(Szoveg(**s) for s in adat["szovegek"])
    return Kerdesbank(
        kerdesek=kerdesek,
        szovegek=szovegek,
        rovid_ut=tuple(adat["rovid_ut"]),
        szabalyok=tuple(adat["szabalyok"]),
    )
