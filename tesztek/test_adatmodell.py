"""Az adatmodell mezői egyeznek-e a jóváhagyott adatszerkezettel (forras/adatszerkezet.md, v12)."""

import re
from pathlib import Path

from asszisztens.adatmodell import ESET_MEZOK, VALLALKOZAS_MEZOK

ADATSZERKEZET = (Path(__file__).resolve().parent.parent / "forras" / "adatszerkezet.md").read_text(encoding="utf-8")


def _tablazat_kulcsai(szakasz_kezdete: str, szakasz_vege: str) -> set[str]:
    resz = ADATSZERKEZET.split(szakasz_kezdete, 1)[1].split(szakasz_vege, 1)[0]
    return set(re.findall(r"^\|[^|]*\| `([a-z_0-9]+)` \|", resz, flags=re.M))


def test_vallalkozas_ugyfelmezoi():
    kulcsok = _tablazat_kulcsai("### Ügyféltől származó mezők\n", "### Ügyvédi réteg")
    listak = {"dokumentumok", "ugyfel_jogi_kerdesei", "javitasi_keresek"}
    munkamenet = {"munkamenet_allapota", "osszefoglalo_megerositve", "utolso_mentes", "emlekezteto_1_datuma",
                  "emlekezteto_2_datuma", "utolso_tevekenyseg", "hozzaferes_megszunese"}
    assert kulcsok - listak - munkamenet == set(VALLALKOZAS_MEZOK)


def test_eset_ugyfelmezoi():
    kulcsok = _tablazat_kulcsai("### Ügyféltől származó mezők (a kérdések", "### Ügyvédi réteg")
    nem_mezo = {"eset_id", "ugy_azonosito", "hasznalat_allapota", "dokumentumok"}
    assert kulcsok - nem_mezo == set(ESET_MEZOK)
