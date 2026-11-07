"""A munkamenet szabályai: mentés minden válasz után, lezárás, pótlás, határidők.

Források: claude/folyamat.md (v4), claude/adatszerkezet.md (v12), claude/kerdesek.md (v7).

- Minden válasz azonnal mentődik; a folytatás az utolsó megválaszolt kérdés után indul.
- Lezáratlan munkamenet: ha az utolsó mentés óta 5 munkanap eltelt, a munkamenet
  `lezaratlan` lesz, és az első emlékeztető esedékes. Ha az ügyfél további 5 munkanapig
  sem tér vissza, második emlékeztető; a hozzáférés ezután 7 nappal megszűnik.
- Lezárt munkamenetnél a hozzáférés az utolsó tevékenységtől (zárás vagy pótlás)
  számított 7. napon szűnik meg.
- Pótláskor csak a tennivalólistán szereplő (nem_tudja, dokumentumra_var) mezők
  válaszolhatók meg; a lezárt válasz javítása javítási kérésként rögzül.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from .adatmodell import (
    DOKUMENTUM_ALLAPOTOK,
    ESET_MEZOK,
    MEZO_ALLAPOTOK,
    TENNIVALO_ALLAPOTOK,
    VALLALKOZAS_MEZOK,
    Dokumentum,
    Eset,
    JavitasiKeres,
    JogiKerdes,
    Mezo,
    Ugy,
    ertek_ellenorzese,
    iso,
)
from .munkanaptar import Munkanaptar, alapertelmezett
from .tarolo import Tarolo

LEZARATLAN_MUNKANAP = 5
MASODIK_EMLEKEZTETO_MUNKANAP = 5
HOZZAFERES_NAP = 7


class LezartKerdes(Exception):
    """Lezárt munkamenetben csak a tennivalólistán szereplő kérdés válaszolható meg."""


class NincsHozzaferes(Exception):
    pass


@dataclass(frozen=True)
class Esemeny:
    """Az időzítés eredménye, amelyre a rendszernek reagálnia kell (pl. emlékeztető küldése)."""

    tipus: str  # lezaratlan_munkaanyag_es_elso_emlekezteto / masodik_emlekezteto / hozzaferes_megszunt
    datum: date


class Munkamenetkezelo:
    def __init__(self, tarolo: Tarolo, naptar: Munkanaptar | None = None):
        self.tarolo = tarolo
        self.naptar = naptar or alapertelmezett()

    # --- ügy létrehozása (az iroda) ---------------------------------------------

    def uj_ugy(self, ugy_azonosito: str, vallalkozas_neve: str, felmeres_datuma: date) -> Ugy:
        if self.tarolo.letezik(ugy_azonosito):
            raise ValueError(f"Már létezik ügy ezzel az azonosítóval: {ugy_azonosito}")
        ugy = Ugy(ugy_azonosito=ugy_azonosito, felmeres_datuma=iso(felmeres_datuma),
                  vallalkozas_neve=vallalkozas_neve)
        self._naplo(ugy, "ugy_letrehozva", felmeres_datuma)
        self.tarolo.mentes(ugy)
        return ugy

    # --- esetek ---------------------------------------------------------------

    def uj_eset(self, ugy: Ugy, eszkoz_neve: str, ugyfel_valasza: str, most: datetime,
                hasznalat_allapota: str = "jelenlegi", feltarasi_terulet: str | None = None,
                kerdes_id: str | None = None) -> Eset:
        if hasznalat_allapota not in ("jelenlegi", "tervezett"):
            raise ValueError(hasznalat_allapota)
        sorszam = 1 + max((int(e.eset_id[1:]) for e in ugy.esetek), default=0)
        for naplo in ugy.munkamenet.esemenynaplo:  # törölt eset azonosítója sem ismétlődhet
            if naplo["esemeny"].startswith("eset_torolve:"):
                sorszam = max(sorszam, int(naplo["esemeny"].split(":")[1][1:]) + 1)
        eset = Eset(eset_id=f"E{sorszam}", hasznalat_allapota=hasznalat_allapota,
                    feltarasi_terulet=feltarasi_terulet)
        eset.mezok["eszkoz_neve"] = Mezo(eszkoz_neve, ugyfel_valasza, "megvalaszolt")
        ugy.esetek.append(eset)
        if ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas"):
            # a pótlásban felvett eset (Éva döntése, 2026-11-07): a mezői a pótlásban kitölthetők
            self._naplo(ugy, f"eset_felveve_potlasban:{eset.eset_id}", most)
        self._mentes(ugy, most, kerdes_id)
        return eset

    @staticmethod
    def potlasban_felvett_esetek(ugy: Ugy) -> set[str]:
        return {n["esemeny"].split(":")[1] for n in ugy.munkamenet.esemenynaplo
                if n["esemeny"].startswith("eset_felveve_potlasban:")}

    # --- válaszok ---------------------------------------------------------------

    def valasz(self, ugy: Ugy, mezo: str, ertek: Any, ugyfel_valasza: str, most: datetime,
               eset_id: str | None = None, allapot: str = "megvalaszolt",
               kerdes_id: str | None = None) -> None:
        """Egy válasz rögzítése és azonnali mentése."""
        if allapot not in MEZO_ALLAPOTOK:
            raise ValueError(allapot)
        self._hozzaferes_ellenorzese(ugy, most)
        mezok, keszlet = self._mezok(ugy, eset_id)
        ertek_ellenorzese(mezo, ertek, keszlet)
        if ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas"):
            potlasban_felvett = eset_id is not None and eset_id in self.potlasban_felvett_esetek(ugy)
            if mezok[mezo].allapot not in TENNIVALO_ALLAPOTOK and not potlasban_felvett:
                raise LezartKerdes(
                    f"A(z) {mezo} mező le van zárva; javítás csak javítási kérésként rögzíthető."
                )
            ugy.munkamenet.munkamenet_allapota = "potlas"
        elif ugy.munkamenet.munkamenet_allapota == "lezaratlan":
            self._visszateres(ugy, most)
        mezok[mezo] = Mezo(ertek, ugyfel_valasza, allapot)
        self._mentes(ugy, most, kerdes_id)

    def lepes(self, ugy: Ugy, kulcs: str, rekord: dict, most: datetime,
              kerdes_id: str | None = None) -> None:
        """Egy lépés rögzítése a lépésnaplóban, azonnali mentéssel (a vezérlő hívja minden válasz után)."""
        self._hozzaferes_ellenorzese(ugy, most)
        allapot = ugy.munkamenet.munkamenet_allapota
        if allapot == "lezaratlan":
            self._visszateres(ugy, most)
        elif allapot == "lezarva" and not kulcs.startswith("zaras/"):
            ugy.munkamenet.munkamenet_allapota = "potlas"
        ugy.lepesek[kulcs] = {**rekord, "idopont": iso(most)}
        self._mentes(ugy, most, kerdes_id)

    def eset_torlese(self, ugy: Ugy, eset_id: str, most: datetime) -> None:
        """Az esetlista megerősítésekor (2.11) az ügyfél törölhet egy felvett programot (pl. kétszer
        írta fel). Az eset és a hozzá tartozó lépések törlődnek; az eseménynapló megőrzi a törlést."""
        eset = ugy.eset(eset_id)
        ugy.esetek.remove(eset)
        for kulcs in [k for k in ugy.lepesek if k.startswith(f"{eset_id}/")]:
            del ugy.lepesek[kulcs]
        for r in ugy.lepesek.values():
            if eset_id in r.get("esetek", []):
                r["esetek"] = [e for e in r["esetek"] if e != eset_id]
        for kulcs in [k for k in ugy.ertelmezes if k.startswith(f"{eset_id}/")]:
            del ugy.ertelmezes[kulcs]
        self._naplo(ugy, f"eset_torolve:{eset_id}:{eset.mezok['eszkoz_neve'].ertek}", most)
        self._mentes(ugy, most, None)

    def lepes_torlese(self, ugy: Ugy, kulcs: str) -> None:
        """Egy lépés újranyitása a lezárás előtt (pl. az összefoglaló kiegészítés után újra elhangzik)."""
        ugy.lepesek.pop(kulcs, None)
        self.tarolo.mentes(ugy)

    def ertelmezes_beallitasa(self, ugy: Ugy, kulcs: str, ertek: Any) -> None:
        """Értelmezett tény beállítása (3. mérföldkő: tesztelői panel). Nem ügyfélválasz, ezért
        az utolsó mentés időpontja (az 5 munkanap kezdete) nem változik."""
        if ertek is None:
            ugy.ertelmezes.pop(kulcs, None)
        else:
            ugy.ertelmezes[kulcs] = ertek
        self.tarolo.mentes(ugy)

    def nem_tudja(self, ugy: Ugy, mezo: str, ugyfel_valasza: str, most: datetime,
                  eset_id: str | None = None, kerdes_id: str | None = None) -> None:
        self.valasz(ugy, mezo, None, ugyfel_valasza, most, eset_id, "nem_tudja", kerdes_id)

    def levezetett_ertek(self, ugy: Ugy, mezo: str, ertek: Any, lepes: int, indok: str,
                         most: datetime, eset_id: str) -> None:
        """A 3. modul rövid útja: a korábbi válaszokból egyértelműen következő érték."""
        szoveg = f"[levezetve a(z) {lepes}. lépés válaszából: {indok}]"
        self.valasz(ugy, mezo, ertek, szoveg, most, eset_id, "megvalaszolt")

    def zaras_elotti_javitas(self, ugy: Ugy, mezo: str, ertek: Any, javitas_szovege: str,
                             most: datetime, eset_id: str | None = None) -> None:
        """Az összefoglaló javítása a zárás előtt: a mező frissül, az eredeti válasz is megmarad."""
        if ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas"):
            raise LezartKerdes("A zárás után a javítás javítási kérésként rögzül.")
        mezok, keszlet = self._mezok(ugy, eset_id)
        ertek_ellenorzese(mezo, ertek, keszlet)
        eredeti = mezok[mezo].ugyfel_valasza or ""
        mezok[mezo] = Mezo(ertek, f"eredeti: {eredeti}; javítás a zárásnál: {javitas_szovege}", "megvalaszolt")
        self._mentes(ugy, most, None)

    def javitasi_keres(self, ugy: Ugy, mezo: str, szoveg: str, most: datetime,
                       eset_id: str | None = None) -> None:
        """Pótláskor egy lezárt válaszhoz fűzött javítás; az eredeti válasz nem íródik felül."""
        self._mezok(ugy, eset_id)  # a mező és az eset létezésének ellenőrzése
        ugy.javitasi_keresek.append(JavitasiKeres(szoveg, mezo, eset_id, iso(most)))
        self._mentes(ugy, most, None)

    def jogi_kerdes(self, ugy: Ugy, kerdes: str, most: datetime, eset_id: str | None = None) -> None:
        ugy.ugyfel_jogi_kerdesei.append(JogiKerdes(kerdes, eset_id, iso(most)))
        self._mentes(ugy, most, None)

    def dokumentum(self, ugy: Ugy, megnevezes: str, allapot: str, most: datetime,
                   eset_id: str | None = None) -> None:
        if allapot not in DOKUMENTUM_ALLAPOTOK:
            raise ValueError(allapot)
        lista = ugy.eset(eset_id).dokumentumok if eset_id else ugy.dokumentumok
        for d in lista:
            if d.megnevezes == megnevezes:
                d.allapot = allapot
                break
        else:
            lista.append(Dokumentum(megnevezes, allapot))
        self._mentes(ugy, most, None)

    def osszefoglalo_megerositese(self, ugy: Ugy, megerositve: bool, most: datetime) -> None:
        ugy.munkamenet.osszefoglalo_megerositve = megerositve
        self._mentes(ugy, most, None)

    # --- lezárás és pótlás ----------------------------------------------------------

    def lezaras(self, ugy: Ugy, most: datetime) -> None:
        mm = ugy.munkamenet
        mm.munkamenet_allapota = "lezarva"
        mm.utolso_tevekenyseg = iso(most.date())
        mm.hozzaferes_megszunese = iso(most.date() + timedelta(days=HOZZAFERES_NAP))
        mm.emlekezteto_1_datuma = mm.emlekezteto_2_datuma = None
        self._naplo(ugy, "lezarva", most)
        self._mentes(ugy, most, None)

    def potlas_vege(self, ugy: Ugy, most: datetime) -> None:
        mm = ugy.munkamenet
        if mm.munkamenet_allapota not in ("potlas", "lezarva"):
            raise ValueError("Pótlás csak lezárt munkamenetben van.")
        mm.munkamenet_allapota = "lezarva"
        mm.utolso_tevekenyseg = iso(most.date())
        mm.hozzaferes_megszunese = iso(most.date() + timedelta(days=HOZZAFERES_NAP))
        self._naplo(ugy, "potlas_vege", most)
        self._mentes(ugy, most, None)

    # --- határidők ----------------------------------------------------------------

    def hozzaferes_ervenyes(self, ugy: Ugy, ma: date) -> bool:
        """A hozzáférés a megszűnés napján már nem él (a megszűnés napja: a 7. nap)."""
        megszunes = ugy.munkamenet.hozzaferes_megszunese
        return megszunes is None or ma < date.fromisoformat(megszunes)

    def idozites(self, ugy: Ugy, ma: date) -> list[Esemeny]:
        """Az esedékes állapotváltások végrehajtása. Többször is hívható: ami már megtörtént, nem ismétlődik."""
        mm = ugy.munkamenet
        esemenyek: list[Esemeny] = []
        if mm.munkamenet_allapota == "folyamatban" and mm.utolso_mentes:
            esedekes = self.naptar.munkanap_hozzaadasa(
                datetime.fromisoformat(mm.utolso_mentes).date(), LEZARATLAN_MUNKANAP)
            if ma >= esedekes:
                mm.munkamenet_allapota = "lezaratlan"
                mm.emlekezteto_1_datuma = iso(esedekes)
                esemenyek.append(Esemeny("lezaratlan_munkaanyag_es_elso_emlekezteto", esedekes))
                self._naplo(ugy, "lezaratlan", esedekes)
        if mm.munkamenet_allapota == "lezaratlan" and mm.emlekezteto_1_datuma and not mm.emlekezteto_2_datuma:
            esedekes = self.naptar.munkanap_hozzaadasa(
                date.fromisoformat(mm.emlekezteto_1_datuma), MASODIK_EMLEKEZTETO_MUNKANAP)
            if ma >= esedekes:
                mm.emlekezteto_2_datuma = iso(esedekes)
                mm.hozzaferes_megszunese = iso(esedekes + timedelta(days=HOZZAFERES_NAP))
                esemenyek.append(Esemeny("masodik_emlekezteto", esedekes))
                self._naplo(ugy, "masodik_emlekezteto", esedekes)
        if mm.hozzaferes_megszunese and not self.hozzaferes_ervenyes(ugy, ma):
            if not any(e["esemeny"] == "hozzaferes_megszunt" for e in mm.esemenynaplo):
                megszunes = date.fromisoformat(mm.hozzaferes_megszunese)
                esemenyek.append(Esemeny("hozzaferes_megszunt", megszunes))
                self._naplo(ugy, "hozzaferes_megszunt", megszunes)
        if esemenyek:
            self.tarolo.mentes(ugy)
        return esemenyek

    # --- belső segédek --------------------------------------------------------------

    def _mezok(self, ugy: Ugy, eset_id: str | None):
        if eset_id is None:
            return ugy.mezok, VALLALKOZAS_MEZOK
        return ugy.eset(eset_id).mezok, ESET_MEZOK

    def _hozzaferes_ellenorzese(self, ugy: Ugy, most: datetime) -> None:
        if not self.hozzaferes_ervenyes(ugy, most.date()):
            raise NincsHozzaferes(f"A hozzáférés megszűnt: {ugy.munkamenet.hozzaferes_megszunese}")

    def _visszateres(self, ugy: Ugy, most: datetime) -> None:
        """Lezáratlan munkamenetből visszatérő ügyfél: ismét folyamatban, az 5 munkanap újraindul."""
        mm = ugy.munkamenet
        mm.munkamenet_allapota = "folyamatban"
        mm.emlekezteto_1_datuma = mm.emlekezteto_2_datuma = mm.hozzaferes_megszunese = None
        self._naplo(ugy, "visszateres", most)

    def _mentes(self, ugy: Ugy, most: datetime, kerdes_id: str | None) -> None:
        mm = ugy.munkamenet
        mm.utolso_mentes = iso(most)
        if kerdes_id:
            mm.utolso_kerdes = kerdes_id
            mm.utolso_modul = int(kerdes_id.split(".")[0])
        self.tarolo.mentes(ugy)

    @staticmethod
    def _naplo(ugy: Ugy, esemeny: str, idopont: date | datetime) -> None:
        ugy.munkamenet.esemenynaplo.append({"esemeny": esemeny, "idopont": iso(idopont)})
