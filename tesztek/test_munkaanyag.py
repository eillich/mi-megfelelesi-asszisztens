"""Az ügyvédi munkaanyag és a jelzéskatalógus (5. mérföldkő, Éva döntése, 2026-11-19)."""
from __future__ import annotations

from datetime import date

from asszisztens.adatmodell import Mezo
from asszisztens.munkaanyag import eset_jelzesei, munkaanyag, szerepjavaslat, vallalkozas_jelzesei
from asszisztens.munkamenet import Munkamenetkezelo
from asszisztens.munkanaptar import Munkanaptar
from asszisztens.tarolo import JsonTarolo
from asszisztens.vezerlo import Vezerlo

from test_beszelgetes import MOST, Futtato


def _alap(tmp_path):
    k = Munkamenetkezelo(JsonTarolo(tmp_path), Munkanaptar())
    v = Vezerlo(k)
    return k, v, k.uj_ugy("T-M01", "Teszt Kft.", date(2026, 11, 19))


def _jel(v, ugy, eset):
    return {j.azon for j in eset_jelzesei(v, ugy, eset)}


def test_hr_dontes_es_kozvetlen_kommunikacio(tmp_path):
    k, v, ugy = _alap(tmp_path)
    hr = k.uj_eset(ugy, "Szűrő", "jelentkezők szűrése", MOST, feltarasi_terulet="2.6")
    chat = k.uj_eset(ugy, "Csevegő", "ügyfélszolgálat", MOST, feltarasi_terulet="2.4")
    chat.mezok["kozvetlen_interakcio"] = Mezo("igen", "igen", "megvalaszolt")
    level = k.uj_eset(ugy, "ChatGPT", "levélírás", MOST, feltarasi_terulet="2.2")
    assert _jel(v, ugy, hr) == {"J1"}
    assert _jel(v, ugy, chat) == {"J4"}
    assert _jel(v, ugy, level) == set()                       # tartalomkészítés: nincs fölösleges jelzés


def test_valosaghu_kep_es_sajat_fejlesztes_szerepe(tmp_path):
    k, v, ugy = _alap(tmp_path)
    kep = k.uj_eset(ugy, "Képgenerátor", "hirdetésképek", MOST, feltarasi_terulet="2.3")
    kep.mezok["generalt_tartalom"] = Mezo(["kep"], "kép", "megvalaszolt")
    kep.mezok["kimenet_felhasznalasa"] = Mezo(["nyilvanos"], "nyilvánosan", "megvalaszolt")
    sajat = k.uj_eset(ugy, "Saját bot", "honlapi csevegő", MOST, feltarasi_terulet="2.4")
    sajat.mezok["hozzaferes_modja"] = Mezo("sajat_fejlesztes_api", "mi fejlesztettük", "megvalaszolt")
    assert _jel(v, ugy, kep) == {"J5"}
    assert szerepjavaslat(sajat, eset_jelzesei(v, ugy, sajat))[0].startswith("szolgáltató")
    assert szerepjavaslat(kep, eset_jelzesei(v, ugy, kep))[0] == "alkalmazó"


def test_vallalkozasszintu_mi_jartassag(tmp_path):
    k, v, ugy = _alap(tmp_path)
    assert vallalkozas_jelzesei(ugy) == []                     # nincs jelenlegi eset
    k.uj_eset(ugy, "ChatGPT", "levélírás", MOST, feltarasi_terulet="2.2")
    assert "korábbi intézkedés nincs" in vallalkozas_jelzesei(ugy)[0].szoveg
    ugy.mezok["korabbi_intezkedes"] = Mezo("volt egy oktatás", "volt egy oktatás", "megvalaszolt")
    assert "elégségessége vizsgálandó" in vallalkozas_jelzesei(ugy)[0].szoveg


def test_munkaanyag_teljes_beszelgetes_utan(tmp_path):
    f = Futtato(tmp_path)
    f.amig(lambda k: not k.vege)
    szoveg = munkaanyag(f.v, f.ugy)
    for resz in ("# Ügyvédi munkaanyag – T-B01", "## 1. Összkép", "## 2. MI-nyilvántartás", "## 3. Esetlapok",
                 "## 5. Nyitott kérdések és iratok", "## 6. A tanácsadás napirendje",
                 "## 7. Ügyvédi minősítés (kitöltésre)", "4. cikk"):
        assert resz in szoveg, resz
    assert "[levezetve" not in szoveg.split("## 3. Esetlapok")[0]   # az összképben nincs technikai jelölés


def test_menet_kozben_felvett_eset_terulet_nelkul(tmp_path):
    """T10-B élő próba, 2026-12-06: a záró kérdésnél (3.12) felvett esetnek nincs feltárási területe,
    és a munkaanyag TypeError-ral leállt."""
    k, v, ugy = _alap(tmp_path)
    k.uj_eset(ugy, "ChatGPT", "levélírás", MOST, feltarasi_terulet="2.2")
    k.uj_eset(ugy, "TalentRank", "[menet közben, 3.12] TalentRank", MOST, kerdes_id="3.12")
    szoveg = munkaanyag(v, ugy)
    assert "terület: menet közben" in szoveg


def test_mi_jartassag_nemleges_mondatnal_nincs_intezkedes(tmp_path):
    """Élő próbák, 2026-12-06: a „Nem, még semmit.” mondatot a kód meglévő intézkedésnek vette."""
    k, v, ugy = _alap(tmp_path)
    k.uj_eset(ugy, "ChatGPT", "levélírás", MOST, feltarasi_terulet="2.2")
    for valasz in ("Nem, még semmit.", "Nem történt intézkedés", "Nincs ilyen.", "Még semmit"):
        ugy.mezok["korabbi_intezkedes"] = Mezo(valasz, valasz, "megvalaszolt")
        assert "korábbi intézkedés nincs" in vallalkozas_jelzesei(ugy)[0].szoveg, valasz
    ugy.mezok["korabbi_intezkedes"] = Mezo("Nemrég tartottunk egy oktatást.", "Nemrég tartottunk egy oktatást.",
                                           "megvalaszolt")
    assert "elégségessége vizsgálandó" in vallalkozas_jelzesei(ugy)[0].szoveg


def test_osszefoglalo_nem_kerdezett_csomag_jel_nelkul(tmp_path):
    """T10-A2: az összefoglalóban „TalentRank (–)” állt; a nem kérdezett csomag nem jelenik meg."""
    k, v, ugy = _alap(tmp_path)
    k.uj_eset(ugy, "TalentRank", "jelentkezők rangsorolása", MOST, feltarasi_terulet="2.6")
    szoveg = v.osszefoglalo(ugy)
    assert "**1. TalentRank – " in szoveg and "(–)" not in szoveg
