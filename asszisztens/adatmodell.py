"""Az adatszerkezet (forras/adatszerkezet.md, v12) kódbeli megfelelője.

Két szint: az ügy (a vállalkozás szülőrekordja, munkamenet-adatokkal) és az
MI-használati esetek. Az ügyféltől származó mezők szerkezete mindkét szinten:
{ertek, ugyfel_valasza (szó szerint), allapot}.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any

# --- a mezők állapota és a dokumentumok állapota -------------------------------

MEZO_ALLAPOTOK = ("megvalaszolt", "nem_tudja", "nem_kerdeztuk", "dokumentumra_var")
DOKUMENTUM_ALLAPOTOK = ("atadando", "nincs", "nem_tudja", "atadva")
MUNKAMENET_ALLAPOTOK = ("folyamatban", "lezaratlan", "lezarva", "potlas")

# a tennivalólistára kerülő állapotok (a dontesi_szempontok kivételével)
TENNIVALO_ALLAPOTOK = ("nem_tudja", "dokumentumra_var")
NEM_TENNIVALO_MEZOK = {"dontesi_szempontok", "megkereses_oka", "fo_tevekenyseg", "ugyfelkor",
                       "tanacsadas_formaja"}

# --- mezők és zárt értékkészletek (None: szabad szöveg) ------------------------
# Többértékű mezőnél a lista minden eleme az értékkészletből való.

VALLALKOZAS_MEZOK: dict[str, tuple[str, ...] | None] = {
    "vallalkozas_formaja": ("egyeni_vallalkozo", "gazdasagi_tarsasag", "egyeb"),
    "letszam_sav": ("1", "2-9", "10-49", "50-249", "250+"),
    "arbevetel_sav": ("2_millio_euro_alatt", "2-10_millio_euro", "10-50_millio_euro", "50_millio_euro_felett"),
    "kapcsolt_vallalkozas": ("igen", "nem"),
    "fo_tevekenyseg": None,
    "ugyfelkor": ("vallalkozasok", "maganszemelyek", "kozszfera"),
    "korabbi_intezkedes": None,
    # Éva döntése (2026-11-19): két általános kérdés a mélyítés után (3.12, 3.13), szó szerint
    "emberekrol_dontes": None,
    "automatizalt_mukodes": None,
    "megkereses_oka": None,
    "tanacsadas_formaja": ("online", "szemelyes", "mindegy"),
}

ESET_MEZOK: dict[str, tuple[str, ...] | None] = {
    # A. Azonosítás
    "eszkoz_neve": None,
    "eszkoz_szallitoja": None,
    "hozzaferes_modja": ("ingyenes_fiok", "egyeni_elofizetes", "ceges_elofizetes", "vallalati_szerzodes",
                         "mas_szoftverbe_epitett", "sajat_fejlesztes_api"),
    "elofizetesi_konstrukcio": None,
    "elofizetes_kezdete": None,   # Éva döntése, 2026-11-08 (2.E)
    "fejleszto": None,
    "alapmodell_szolgaltato": None,
    # B. Felhasználás
    "felhasznalasi_cel": None,
    "felhasznalok": None,
    "kimenet_felhasznalasa": ("belso", "ugyfelnek", "nyilvanos"),
    "emberi_ellenorzes": ("magatol_ervenyesul", "munkatars_dont_el_is_ter", "munkatars_dont_nem_ter_el", "vegyes"),
    "szemelyekrol_szolo_dontes": ("igen", "reszben", "nem"),
    "elemzes_alapja": ("hang", "kep_video", "szoveg", "megadott_adatok", "egyeb"),
    "dontesi_szempontok": None,
    # C. Érintettek, adatok
    "erintett_szemelyek": ("munkavallalok", "allaspalyazok", "ugyfelek", "nyilvanossag"),
    "szemelyes_adat": None,
    # D. Szerepjelek
    "sajat_nev_alatt": ("ceg_neven", "gyarto_neven", "mindketto", "kivulallo_nem_talalkozik",
                        "csak_kesz_tartalommal_talalkozik"),
    "kozvetlen_interakcio": ("igen", "nem"),
    "generalt_tartalom": ("szoveg", "kep", "hang", "video", "egyik_sem"),
    # F. Tervezett használat
    "bevezetes_allapota": ("otlet", "merlegeles", "ajanlatkeres", "eldontve"),
    "tervezett_idopont": None,
}

TOBBERTEKU_MEZOK = {"ugyfelkor", "kimenet_felhasznalasa", "elemzes_alapja", "erintett_szemelyek",
                    "generalt_tartalom"}

# tervezett esetnél csak ezek a mezők kérdezettek (rövidített mélyítés)
TERVEZETT_ESET_MEZOK = {"eszkoz_neve", "felhasznalasi_cel", "felhasznalok", "erintett_szemelyek",
                        "bevezetes_allapota", "tervezett_idopont"}


class ErvenytelenErtek(ValueError):
    pass


def ertek_ellenorzese(mezo: str, ertek: Any, ertekkeszlet: dict[str, tuple[str, ...] | None]) -> None:
    if mezo not in ertekkeszlet:
        raise ErvenytelenErtek(f"Ismeretlen mező: {mezo}")
    keszlet = ertekkeszlet[mezo]
    if keszlet is None or ertek is None:
        return
    elemek = ertek if mezo in TOBBERTEKU_MEZOK else [ertek]
    if mezo in TOBBERTEKU_MEZOK and not isinstance(ertek, list):
        raise ErvenytelenErtek(f"A(z) {mezo} mező több értéket vár (lista).")
    rossz = [e for e in elemek if e not in keszlet]
    if rossz:
        raise ErvenytelenErtek(f"A(z) {mezo} mező értéke nem az értékkészletből való: {rossz}")


# --- az adatszerkezet elemei -----------------------------------------------------


@dataclass
class Mezo:
    ertek: Any = None
    ugyfel_valasza: str | None = None
    allapot: str = "nem_kerdeztuk"


@dataclass
class Dokumentum:
    megnevezes: str
    allapot: str  # DOKUMENTUM_ALLAPOTOK


@dataclass
class JogiKerdes:
    kerdes: str  # szó szerint
    eset_id: str | None = None
    idopont: str | None = None


@dataclass
class JavitasiKeres:
    szoveg: str  # szó szerint
    mezo: str
    eset_id: str | None = None
    idopont: str | None = None


@dataclass
class Munkamenet:
    munkamenet_allapota: str = "folyamatban"
    utolso_modul: int | None = None
    utolso_kerdes: str | None = None
    osszefoglalo_megerositve: bool | None = None
    utolso_mentes: str | None = None          # ISO időpont
    emlekezteto_1_datuma: str | None = None   # ISO dátum
    emlekezteto_2_datuma: str | None = None
    utolso_tevekenyseg: str | None = None
    hozzaferes_megszunese: str | None = None
    esemenynaplo: list[dict] = field(default_factory=list)  # technikai: állapotváltások időrendben


@dataclass
class Eset:
    eset_id: str
    hasznalat_allapota: str = "jelenlegi"   # jelenlegi / tervezett
    feltarasi_terulet: str | None = None    # technikai: hol került elő (2.1–2.10); az esetek sorrendjéhez
    mezok: dict[str, Mezo] = field(default_factory=lambda: {m: Mezo() for m in ESET_MEZOK})
    dokumentumok: list[Dokumentum] = field(default_factory=list)
    # ügyvédi réteg (az ügyfél nem látja)
    jelzesek: list[dict] = field(default_factory=list)
    szerep_javaslat: dict | None = None
    ugyvedi_minosites: dict | None = None
    ugyvedi_megjegyzes: str | None = None


@dataclass
class Ugy:
    # az iroda rögzíti az ügy létrehozásakor
    ugy_azonosito: str
    felmeres_datuma: str
    vallalkozas_neve: str
    # ügyféltől
    mezok: dict[str, Mezo] = field(default_factory=lambda: {m: Mezo() for m in VALLALKOZAS_MEZOK})
    dokumentumok: list[Dokumentum] = field(default_factory=list)
    ugyfel_jogi_kerdesei: list[JogiKerdes] = field(default_factory=list)
    javitasi_keresek: list[JavitasiKeres] = field(default_factory=list)
    esetek: list[Eset] = field(default_factory=list)
    munkamenet: Munkamenet = field(default_factory=Munkamenet)
    # technikai (a vezérlő számára): a feltett lépések naplója és az értelmezett tények
    # lepesek: lépésazonosító -> {kerdes_id, eset_id, mezo, ertek, ugyfel_valasza, allapot, idopont, ...};
    #   ide kerülnek azok a válaszok is, amelyeknek nincs adatmezőjük (pl. a 2.2–2.9 területi kérdések)
    # ertelmezes: a szabad szövegből következő tények (3. mérföldkő: a tesztelői panel; 4.: a modell)
    lepesek: dict[str, dict] = field(default_factory=dict)
    ertelmezes: dict[str, Any] = field(default_factory=dict)
    # 4. mérföldkő („B” változat): a modell értelmezéseinek naplója (szó szerinti válasz, a modell kimenete,
    # tokenek) és a beszélgetés függő állapota (pontosítás, ellentmondás, ismétlés, előre elmondott válaszok)
    modell_naplo: list[dict] = field(default_factory=list)
    beszelgetes: dict[str, Any] = field(default_factory=dict)
    # ügyvédi réteg
    jelzesek: list[dict] = field(default_factory=list)
    ugyvedi_megjegyzes: str | None = None

    def eset(self, eset_id: str) -> Eset:
        for e in self.esetek:
            if e.eset_id == eset_id:
                return e
        raise KeyError(f"Nincs ilyen eset: {eset_id}")

    # --- szerializálás (JSON-ba menthető szótár) ---

    def szotarra(self) -> dict:
        return asdict(self)

    @classmethod
    def szotarbol(cls, d: dict) -> "Ugy":
        def mezok(m: dict) -> dict[str, Mezo]:
            return {k: Mezo(**v) for k, v in m.items()}

        esetek = [
            Eset(
                eset_id=e["eset_id"],
                hasznalat_allapota=e["hasznalat_allapota"],
                feltarasi_terulet=e.get("feltarasi_terulet"),
                mezok=mezok(e["mezok"]),
                dokumentumok=[Dokumentum(**x) for x in e["dokumentumok"]],
                jelzesek=e.get("jelzesek", []),
                szerep_javaslat=e.get("szerep_javaslat"),
                ugyvedi_minosites=e.get("ugyvedi_minosites"),
                ugyvedi_megjegyzes=e.get("ugyvedi_megjegyzes"),
            )
            for e in d["esetek"]
        ]
        return cls(
            ugy_azonosito=d["ugy_azonosito"],
            felmeres_datuma=d["felmeres_datuma"],
            vallalkozas_neve=d["vallalkozas_neve"],
            mezok=mezok(d["mezok"]),
            dokumentumok=[Dokumentum(**x) for x in d["dokumentumok"]],
            ugyfel_jogi_kerdesei=[JogiKerdes(**x) for x in d["ugyfel_jogi_kerdesei"]],
            javitasi_keresek=[JavitasiKeres(**x) for x in d["javitasi_keresek"]],
            esetek=esetek,
            munkamenet=Munkamenet(**d["munkamenet"]),
            lepesek=d.get("lepesek", {}),
            ertelmezes=d.get("ertelmezes", {}),
            modell_naplo=d.get("modell_naplo", []),
            beszelgetes=d.get("beszelgetes", {}),
            jelzesek=d.get("jelzesek", []),
            ugyvedi_megjegyzes=d.get("ugyvedi_megjegyzes"),
        )


def iso(idopont: datetime | date) -> str:
    return idopont.isoformat()
