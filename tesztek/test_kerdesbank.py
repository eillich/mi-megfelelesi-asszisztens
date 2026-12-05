"""A kérdésbank ellenőrzése: az adatfájl szó szerint egyezik-e a jóváhagyott szöveggel.

Futtatás a kódtár gyökeréből:  python -m pytest
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
import yaml

GYOKER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GYOKER))
sys.path.insert(0, str(GYOKER / "eszkozok"))

import kerdesbank_atalakito as atalakito  # noqa: E402
from asszisztens.kerdesbank import betolt  # noqa: E402

FORRAS = (GYOKER / "forras" / "kerdesek.md").read_text(encoding="utf-8")
ADATSZERKEZET = (GYOKER / "forras" / "adatszerkezet.md").read_text(encoding="utf-8")
ADAT = yaml.safe_load((GYOKER / "kerdesbank" / "kerdesbank.yaml").read_text(encoding="utf-8"))

# a kérdésbank része: az első sortól a „Felvetések és döntések” fejezetig,
# a kérdésleírás mezőit magyarázó táblázat nélkül
_TORZS = FORRAS.split("## Felvetések és döntések")[0]
_TORZS = re.sub(r"## A kérdések leírásának mezői.*?(?=\n## )", "", _TORZS, flags=re.S)

# azonosítók és a szerkezetből képzett címkék: ezek nem a jóváhagyott szöveg részei
NEM_SZOVEG_KULCSOK = {"id", "modul", "szakasz", "mezokulcs", "cim", "cimke"}


def _szovegek(obj, kulcs=None):
    """Az adatfájl összes szöveges értéke (az azonosítók és mezőkulcs-listák nélkül)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in NEM_SZOVEG_KULCSOK or k == "meta":
                continue
            yield from _szovegek(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from _szovegek(v, kulcs)
    elif isinstance(obj, str):
        yield obj


OSSZES_SZOVEG = list(_szovegek({k: v for k, v in ADAT.items() if k != "meta"}))
OSSZEFUZOTT = "\n".join(OSSZES_SZOVEG)


def test_az_adatfajl_a_forrasbol_generalt_es_kezzel_nem_modositott():
    sorok = (GYOKER / "forras" / "kerdesek.md").read_text(encoding="utf-8").splitlines(keepends=True)
    friss = atalakito.feldolgoz(sorok)
    assert friss == ADAT, (
        "A kerdesbank.yaml eltér attól, ami a forrásból generálható. "
        "Futtasd: python eszkozok/kerdesbank_atalakito.py"
    )


def test_az_adatfajl_minden_szovegsora_szo_szerint_szerepel_a_forrasban():
    hianyzo = []
    for szoveg in OSSZES_SZOVEG:
        for sor in szoveg.splitlines():
            if sor.strip() and sor not in FORRAS:
                hianyzo.append(sor)
    assert not hianyzo, "Nem a jóváhagyott forrásból származó szöveg:\n" + "\n".join(hianyzo)


def test_a_forras_minden_idezett_szovege_szerepel_az_adatfajlban():
    idezetek = re.findall(r"„([^„”]*)”", _TORZS)
    hianyzo = [i for i in idezetek if i not in OSSZEFUZOTT]
    assert not hianyzo, "Az adatfájlból kimaradt idézett szöveg:\n" + "\n".join(hianyzo)


def test_a_forras_minden_rogzitett_szovegblokkja_szerepel_az_adatfajlban():
    blokksorok = [
        re.sub(r"^\s*> ?", "", s)
        for s in _TORZS.splitlines()
        if s.lstrip().startswith(">")
    ]
    szovegek = "\n".join(s["szoveg"] for s in ADAT["szovegek"])
    hianyzo = [s for s in blokksorok if s.strip() and s not in szovegek]
    assert not hianyzo, "Az adatfájlból kimaradt rögzített szöveg:\n" + "\n".join(hianyzo)


def test_a_forras_minden_kerdese_kerdeskent_szerepel():
    forras_kerdesei = re.findall(r"^- \*\*Kérdés:\*\* „(.*)”$", _TORZS, flags=re.M)
    # a táblázatok kérdésoszlopa (ahol a fejléc „Kérdés”-sel kezdődik)
    tablazat_kerdesei = []
    for tabla in re.findall(r"(?:^\|.*\n)+", _TORZS, flags=re.M):
        sorok = [[c.strip() for c in s.strip().strip("|").split("|")] for s in tabla.strip().splitlines()]
        oszlop = next((n for n, c in enumerate(sorok[0]) if c.startswith("Kérdés")), None)
        if oszlop is not None:
            tablazat_kerdesei += [s[oszlop].strip("„”") for s in sorok[2:]]
    adat_kerdesei = {k["kerdes"] for k in ADAT["kerdesek"]}
    hianyzo = [k for k in forras_kerdesei + tablazat_kerdesei if k not in adat_kerdesei]
    assert not hianyzo, "Kérdésként nem szereplő kérdés:\n" + "\n".join(hianyzo)
    assert len(ADAT["kerdesek"]) == 54  # 3.12, 3.13 (2026-11-19)


def test_a_kerdesazonositok_egyediek():
    azonositok = [k["id"] for k in ADAT["kerdesek"]]
    assert len(azonositok) == len(set(azonositok))
    szoveg_azonositok = [s["id"] for s in ADAT["szovegek"]]
    assert len(szoveg_azonositok) == len(set(szoveg_azonositok))


def test_minden_mezokulcs_szerepel_az_adatszerkezetben():
    ismert = set(re.findall(r"`([a-z_0-9]+)`", ADATSZERKEZET))
    ismeretlen = {
        (k["id"], m)
        for k in ADAT["kerdesek"]
        for m in k.get("mezokulcs", [])
        if m not in ismert
    }
    assert not ismeretlen, f"Az adatszerkezetben (v12) nem szereplő mezőkulcs: {sorted(ismeretlen)}"


@pytest.mark.parametrize("modul", [1, 2, 3, 4, 5])
def test_minden_modulnak_vannak_kerdesei(modul):
    assert betolt().modul_kerdesei(modul)


def test_a_rovid_ut_ot_szabalya_es_mezoi():
    # az 5. lépés szabálya Éva döntése (2026-11-07, v13)
    assert [r["mezokulcs"] for r in ADAT["rovid_ut"]] == [
        "sajat_nev_alatt",
        "sajat_nev_alatt",
        "kozvetlen_interakcio",
        "szemelyekrol_szolo_dontes",
        "generalt_tartalom",
    ]


def test_a_betolto_azonosito_szerint_ad_vissza():
    kb = betolt()
    assert kb.kerdes("3.6").kerdes.startswith("Ki dönt végül")
    assert kb.szoveg("nyitas").szoveg.startswith("Üdvözlöm!")
    with pytest.raises(KeyError):
        kb.kerdes("9.9")


def test_a_nyitoszoveg_a_vegen_az_osszefoglalora_hiv():
    """Éva döntése (2026-12-05, kérdésbank v22): a nyitás jelzi, hogy a végén összefoglalót és tennivalólistát kap."""
    from asszisztens.kerdesbank import betolt

    szoveg = betolt().szoveg("nyitas").szoveg
    assert ("A beszélgetés végén összefoglalót és tennivalólistát kap: ebből látja, mire kell még válaszolnia, "
            "és hová küldje az iratokat. Kérem, olvassa el, mielőtt bezárja az oldalt.") in szoveg
    assert "20–40 percig" in szoveg   # Éva döntése (2026-12-05): az időtartam marad
