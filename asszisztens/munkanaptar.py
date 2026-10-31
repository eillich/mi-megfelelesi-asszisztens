"""Munkanapok számítása a lezáratlan munkamenet határidőihez.

Munkanap: hétfőtől péntekig, a magyarországi munkaszüneti napok nélkül
(claude/folyamat.md, v4). A törvényi munkaszüneti napok (Mt. 102. § (1)):
január 1., március 15., nagypéntek, húsvéthétfő, május 1., pünkösdhétfő,
augusztus 20., október 23., november 1., december 25–26. Húsvétvasárnap és
pünkösdvasárnap is munkaszüneti nap, de vasárnapra esik.

Az évente változó elemek (áthelyezett pihenőnapok és munkanapok) a
konfiguracio/munkanaptar.yaml fájlban vannak.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import yaml

KONFIGURACIO = Path(__file__).resolve().parent.parent / "konfiguracio" / "munkanaptar.yaml"

ROGZITETT_UNNEPEK = [(1, 1), (3, 15), (5, 1), (8, 20), (10, 23), (11, 1), (12, 25), (12, 26)]


def husvetvasarnap(ev: int) -> date:
    """Húsvétvasárnap a Gergely-naptár szerint (anonim gregoriánus algoritmus)."""
    a = ev % 19
    b, c = divmod(ev, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    honap, nap = divmod(h + l - 7 * m + 114, 31)
    return date(ev, honap, nap + 1)


def torvenyi_munkaszuneti_napok(ev: int) -> set[date]:
    husvet = husvetvasarnap(ev)
    napok = {date(ev, h, n) for h, n in ROGZITETT_UNNEPEK}
    napok |= {
        husvet - timedelta(days=2),   # nagypéntek
        husvet,                        # húsvétvasárnap
        husvet + timedelta(days=1),   # húsvéthétfő
        husvet + timedelta(days=49),  # pünkösdvasárnap
        husvet + timedelta(days=50),  # pünkösdhétfő
    }
    return napok


@dataclass(frozen=True)
class Munkanaptar:
    tovabbi_munkaszuneti_napok: frozenset[date] = frozenset()
    athelyezett_pihenonapok: frozenset[date] = frozenset()
    athelyezett_munkanapok: frozenset[date] = frozenset()
    athelyezes_figyelembevetele: bool = True
    _ev_gyorsitotar: dict = field(default_factory=dict, compare=False, repr=False)

    def munkaszuneti_nap(self, nap: date) -> bool:
        if nap.year not in self._ev_gyorsitotar:
            self._ev_gyorsitotar[nap.year] = torvenyi_munkaszuneti_napok(nap.year)
        return nap in self._ev_gyorsitotar[nap.year] or nap in self.tovabbi_munkaszuneti_napok

    def munkanap(self, nap: date) -> bool:
        if self.munkaszuneti_nap(nap):
            return False
        if self.athelyezes_figyelembevetele:
            if nap in self.athelyezett_munkanapok:
                return True
            if nap in self.athelyezett_pihenonapok:
                return False
        return nap.weekday() < 5

    def munkanap_hozzaadasa(self, kezdo: date, darab: int) -> date:
        """A kezdőnapot követő `darab`-adik munkanap (a kezdőnap maga nem számít)."""
        nap = kezdo
        szamlalo = 0
        while szamlalo < darab:
            nap += timedelta(days=1)
            if self.munkanap(nap):
                szamlalo += 1
        return nap


def _datumok(lista) -> frozenset[date]:
    return frozenset(d if isinstance(d, date) else date.fromisoformat(str(d)) for d in (lista or []))


@lru_cache(maxsize=1)
def alapertelmezett() -> Munkanaptar:
    adat = yaml.safe_load(KONFIGURACIO.read_text(encoding="utf-8")) or {}
    return Munkanaptar(
        tovabbi_munkaszuneti_napok=_datumok(adat.get("tovabbi_munkaszuneti_napok")),
        athelyezett_pihenonapok=_datumok(adat.get("athelyezett_pihenonapok")),
        athelyezett_munkanapok=_datumok(adat.get("athelyezett_munkanapok")),
        athelyezes_figyelembevetele=bool(adat.get("athelyezes_figyelembevetele", True)),
    )
