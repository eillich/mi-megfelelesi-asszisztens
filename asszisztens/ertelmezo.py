"""A „B” változat értelmező rétege (4. mérföldkő).

A modell egyetlen feladata: az ügyfél egy kérdésre adott szabad szöveges válaszát a vezérlő számára
feldolgozható adattá alakítja – ugyanarra a szerkezetre (`Valasz`), amelyet a 3. mérföldkőben az űrlapok adtak.
A következő kérdést továbbra is a vezérlő választja, és minden, az ügyfélnek szóló szöveg a kérdésbankból jön.

A modell kimenetét ez a modul ellenőrzi: csak megengedett kód, csak a lépéshez megadott tény, csak megadott
pontosító kérdés. Ami nem felel meg, azt elveti (`Ertelmezes.ervenyes = False`).

Az utasítás szövege: `forras/promptok/b_ertelmezo.md` (Éva jóváhagyásával, 2026-11-06).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from .adatmodell import Ugy
from .vezerlo import (CIMKEK, IRAT_VALASZOK, TENY_KULCSOK, TERULETEK, Lepes, Valasz, Vezerlo, cimke, idezetek,
                      irat_neve)

MODELL = "claude-sonnet-5-5"
UTASITAS_FAJL = Path(__file__).resolve().parent.parent / "forras" / "promptok" / "b_ertelmezo.md"

SZANDEKOK = ("valasz", "nem_tudom", "nem_erti", "csak_jogi_kerdes", "nem_kapcsolodik")

# A vezérlő saját lépésként teszi fel ezeket a pontosító kérdéseket (zárt válaszból eldönthető feltétel),
# ezért a modell nem választhatja őket: (kérdés, a pontosító idézet sorszáma).
VEZERLO_PONTOSITOI = {("1.1", 0), ("1.5", 0), ("3.4.1", 0), ("3.5", 0), ("3.6", 0), ("3.7", 0), ("3.8", 0), ("4.1", 0), ("3.12", 0), ("3.13", 0)}

# A területi igen/nem kérdések és a 2.10: ha a válasz már programot vagy tervet nevez meg, a modell ezeket is
# kinyeri, és a beszélgetés a következő (programfelvételi) lépésre átviszi (élő próba, 2026-11-06).
PROGRAMOS_IGEN_NEM = set(TERULETEK) | {"2.10"}

# A programfelvételnél programonként megadható tények (2. modul; Éva döntése, 2026-11-19)
PROGRAM_TENYEK = ("emberekrol_2_modulban", "kivulallohoz_jut_2_modulban", "cel_konkret", "kimenet_a_celbol",
                  "erintettek_a_celbol", "nyilvanos_felulet", "tartalom_fajtaja", "jel_4", "magatol_kommunikal")
# a felhasználási cél lépései: a modell rövid célt ad (16. szabály, Éva döntése, 2026-11-07)
ROVID_CEL_LEPESEK = {"3.1", "3.T.1"}

# Ha az ügyfél igennel válaszolt, de a programot nem tudja megnevezni: „ismeretlen program” eset jön létre
# a terület megnevezésével (Éva döntése, 2026-11-06); a program neve a 2.E.1-gyel a tennivalólistára kerül.
ISMERETLEN_PROGRAM = "ismeretlen program"
TERULET_NEVEK = {"2.1": "mesterséges intelligenciával működő program", "2.2": "irodai munka",
                 "2.3": "marketing és értékesítés", "2.4": "ügyfélszolgálat és honlap",
                 "2.5": "saját termék vagy szolgáltatás", "2.6": "munkaerő-felvétel és HR",
                 "2.7": "megfigyelés, beléptetés, biztonság", "2.8": "pénzügy és árazás",
                 "2.9": "termelés és logisztika"}

# Melyik lépésnél mely értelmezett tényeket töltheti ki a modell (a 14 tény, `vezerlo.TENYEK`).
LEPES_TENYEI: dict[str, tuple[str, ...]] = {
    "1.1": ("hatarido_kerdes", "megkereses_irat"),
    "1.6": ("termekes_tevekenyseg",),
    "2.E.1": ("szallito_a_nevbol",),
    "2.E.4": ("kezdete_pontos",),
    "3.1": ("jel_4", "elemzest_mar_elmondta", "magatol_kommunikal", "tartalom_fajtaja", "cel_tartalomkeszites",
            "kimenet_a_celbol", "erintettek_a_celbol", "nyilvanos_felulet", "cel_konkret"),
    "3.2": ("jel_4", "elemzest_mar_elmondta", "kivulallo_hasznalja"),
    "3.3": ("jel_4", "elemzest_mar_elmondta", "csak_kesz_tartalom"),
    "3.4.0": ("rangsorol_pontoz",),
    "3.4.2": ("rangsorol_pontoz", "dontes_4_2"),
}

# A 3. modul lépéseinek mezői sorrendben: az „előre elmondott” válasz ezekre vonatkozhat.
ESET_MEZOK_SORRENDBEN = ("felhasznalasi_cel", "felhasznalok", "kimenet_felhasznalasa", "elemzes_alapja",
                         "szemelyekrol_szolo_dontes", "emberi_ellenorzes", "erintett_szemelyek", "sajat_nev_alatt",
                         "kozvetlen_interakcio", "generalt_tartalom", "szemelyes_adat")

KIMENET_SEMA: dict = {
    "type": "object",
    "properties": {
        "szandek": {"type": "string", "enum": list(SZANDEKOK)},
        "ertek": {"description": "zárt kérdésnél a kód; többesnél kódok listája; igen/nem kérdésnél igen vagy nem; a 3.1-nél és a 3.T.1-nél a rövid cél",
                  "anyOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}, {"type": "null"}]},
        "adatok": {"type": "object", "description": "összetett lépések adatai (lásd az utasítás 4. pontját)"},
        "reszben_nem_tudja": {"type": "array", "items": {"type": "string"}},
        "pontositas": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
        "tenyek": {"type": "object"},
        "elore": {"type": "array", "items": {"type": "object", "properties": {
            "mezo": {"type": "string"}, "ertek": {}, "idezet": {"type": "string"}},
            "required": ["mezo", "idezet"]}},
        "uj_programok": {"type": "array", "items": {"type": "object", "properties": {
            "program": {"type": "string"}, "cel": {"type": "string"}}, "required": ["program"]}},
        "jogi_kerdesek": {"type": "array", "items": {"type": "string"}},
        "ellentmondas": {"anyOf": [{"type": "null"}, {"type": "object", "properties": {
            "korabbi": {"type": "string"}, "mostani_idezet": {"type": "string"}}}]},
        "megjegyzes": {"type": "string"},
    },
    "required": ["szandek", "megjegyzes"],
}


# ---------------------------------------------------------------------------
# A rendszerutasítás (a jóváhagyott tervezetből)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def rendszerutasitas() -> str:
    """Az utasításfájl 1. pontja (idézetblokk) és a kimenet leírása (3–4. pont), szó szerint."""
    szoveg = UTASITAS_FAJL.read_text(encoding="utf-8")
    resz = lambda cim, kov: szoveg.split(cim, 1)[1].split(kov, 1)[0]  # noqa: E731
    elso = resz("## 1. Rendszerutasítás (állandó)", "## 2.")
    sorok = [s[2:] if s.startswith("> ") else s.lstrip(">") for s in elso.strip().splitlines() if s.startswith(">")]
    kimenet = resz("## 3. A kimenet szerkezete", "## 5.")
    return ("\n".join(sorok).strip()
            + "\n\n**A kimenet** (az `ertelmezes` eszközzel add vissza):\n" + kimenet.strip()
            .replace("## 4. Összetett lépések", "**Összetett lépések**"))


# ---------------------------------------------------------------------------
# Modellkliensek
# ---------------------------------------------------------------------------

class Kliens(Protocol):
    def ertelmez(self, rendszer: str, uzenet: str) -> tuple[dict, dict]:
        """A modell kimenete (az eszköz bemenete) és a tokenhasználat."""


ARBEVETEL_HATAROK = ((800e6, "800 millió Ft"), (4e9, "4 milliárd Ft"), (20e9, "20 milliárd Ft"))


SZAMNEVEK = (("kétszázötven", 250), ("kilencszáz", 900), ("nyolcszáz", 800), ("hétszáz", 700), ("hatszáz", 600),
             ("ötszáz", 500), ("négyszáz", 400), ("háromszáz", 300), ("kétszáz", 200), ("száz", 100),
             ("kilencven", 90), ("nyolcvan", 80), ("hetven", 70), ("hatvan", 60), ("ötven", 50), ("negyven", 40),
             ("harminc", 30), ("huszon", 20), ("húsz", 20), ("tizen", 10), ("tíz", 10), ("kilenc", 9),
             ("nyolc", 8), ("hét", 7), ("hat", 6), ("öt", 5), ("négy", 4), ("három", 3), ("kettő", 2), ("két", 2),
             ("egy", 1))


def szamok_a_szovegben(szoveg: str) -> list[float]:
    """Számjegyes és betűvel írt számok („kb. ötvenen”, „négy milliárd”) – közelítő felismerés."""
    t = szoveg.casefold()
    szamok = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", t)]
    for szo in re.findall(r"[a-záéíóöőúüű]+", t):
        ertek, i = 0, 0
        while i < len(szo):
            talalat = next(((nev, n) for nev, n in SZAMNEVEK if szo.startswith(nev, i)), None)
            if not talalat:
                break
            ertek += talalat[1]
            i += len(talalat[0])
        if ertek and i >= len(szo) - 2:   # toldalék: „ötvenen”, „tízen” (de nem „egyéni”)
            szamok.append(float(ertek))
    return szamok


def letszam_hatara(szoveg: str) -> str | None:
    """Az 1.3 pontosításához: a válaszban szereplő létszámhoz legközelebbi sávhatár (10, 50 vagy 250).
    Ha nincs szám a válaszban, None (a kérdésbank alapszövege marad: 50)."""
    import math
    szamok = szamok_a_szovegben(szoveg)
    if not szamok:
        return None
    n = max(1, sum(szamok) / len(szamok))   # „48–52” → 50
    return str(min((10, 50, 250), key=lambda h: abs(math.log(n / h))))


def sav_hatara(szoveg: str) -> str | None:
    """Az 1.4 pontosításához („Inkább [határ] alatt vagy felett?”): a válaszban szereplő összeghez legközelebbi
    árbevétel-sávhatár. Ha a válaszban nincs összeg, None (a pontosítás nem hangzik el)."""
    import math
    t = szoveg.casefold()
    m = re.search(r"([0-9a-záéíóöőúüű.,]+)\s*(milliárd|mrd|millió|m\b)", t)
    if not m:
        return None
    szamok = szamok_a_szovegben(m.group(1))
    if not szamok:
        return None
    osszeg = szamok[0] * (1e9 if m.group(2) in ("milliárd", "mrd") else 1e6)
    return min(ARBEVETEL_HATAROK, key=lambda h: abs(math.log(osszeg / h[0])))[1]


class AnthropicKliens:
    """Claude API, előírt szerkezetű kimenettel (eszközhívás), az állandó utasítás gyorsítótárazásával."""

    def __init__(self, api_kulcs: str, modell: str = MODELL, max_tokens: int = 1500):
        import anthropic  # csak élő futásnál kell

        self.kliens = anthropic.Anthropic(api_key=api_kulcs)
        self.modell = modell
        self.max_tokens = max_tokens

    def hivas_parameterei(self, rendszer: str, uzenet: str) -> dict:
        """A Sonnet 5.5 nem fogadja el a `temperature` paramétert és a kényszerített eszközhívást
        (`tool_choice` "tool"/"any"; 400-as hiba), ezért: `tool_choice` "auto", és az utasítás írja elő
        az eszköz használatát. A gondolkodás kikapcsolva (`between_tools`), alacsony ráfordítással:
        az értelmezés rövid feladat, így olcsóbb és gyorsabb."""
        return dict(
            model=self.modell,
            max_tokens=self.max_tokens,
            thinking={"type": "between_tools"},
            output_config={"effort": "low"},
            system=[{"type": "text", "text": rendszer, "cache_control": {"type": "ephemeral"}}],
            tools=[{"name": "ertelmezes", "description": "Az ügyfél válaszának értelmezése. Minden válasznál "
                    "pontosan egyszer kell meghívni.", "input_schema": KIMENET_SEMA}],
            tool_choice={"type": "auto"},
            messages=[{"role": "user", "content": uzenet}],
        )

    def ertelmez(self, rendszer: str, uzenet: str) -> tuple[dict, dict]:
        valasz = self.kliens.messages.create(**self.hivas_parameterei(rendszer, uzenet))
        if not any(b.type == "tool_use" for b in valasz.content):
            raise ValueError("a modell nem hívta meg az ertelmezes eszközt")
        blokk = next(b for b in valasz.content if b.type == "tool_use")
        u = valasz.usage
        hasznalat = {"modell": self.modell, "bemenet": u.input_tokens, "kimenet": u.output_tokens,
                     "gyorsitotar_olvasas": getattr(u, "cache_read_input_tokens", 0) or 0,
                     "gyorsitotar_iras": getattr(u, "cache_creation_input_tokens", 0) or 0}
        return dict(blokk.input), hasznalat


class RogzitettKliens:
    """Tesztekhez és kulcs nélküli fejlesztéshez: előre megadott kimeneteket ad vissza, és megjegyzi a hívásokat.
    `kimenetek`: lista (sorban), vagy függvény (lépéskulcs, ügyfélválasz, teljes üzenet) -> kimenet."""

    def __init__(self, kimenetek):
        self.kimenetek = kimenetek
        self.hivasok: list[dict] = []

    def ertelmez(self, rendszer: str, uzenet: str) -> tuple[dict, dict]:
        self.hivasok.append({"rendszer": rendszer, "uzenet": uzenet})
        if callable(self.kimenetek):
            kulcs = re.search(r"^  kulcs: (.+)$", uzenet, re.M).group(1)
            valasz = re.search(r"ÜGYFÉL VÁLASZA\n  „(.*)”\s*$", uzenet, re.S).group(1)
            kimenet = self.kimenetek(kulcs, valasz, uzenet)
        else:
            kimenet = self.kimenetek.pop(0)
        return kimenet, {"modell": "rogzitett", "bemenet": 0, "kimenet": 0, "gyorsitotar_olvasas": 0,
                         "gyorsitotar_iras": 0}


# ---------------------------------------------------------------------------
# Az értelmezés eredménye
# ---------------------------------------------------------------------------

@dataclass
class Ertelmezes:
    ervenyes: bool
    szandek: str = "valasz"
    valaszok: list[Valasz] = field(default_factory=list)   # a lépésre rögzítendő válasz(ok), sorban
    pontositas: str | None = None                            # a választott rögzített pontosító kérdés szövege
    tenyek: dict[str, Any] = field(default_factory=dict)     # teljes kulccsal (pl. "E1/jel_4")
    elore: list[dict] = field(default_factory=list)          # {kulcs, mezo, eset_id, ertek, idezet}
    kovetkezo: dict = field(default_factory=dict)            # igen/nem lépésnél a válaszban már megnevezett
                                                              # programok vagy tervek (a következő lépéshez)
    uj_programok: list[dict] = field(default_factory=list)
    jogi_kerdesek: list[str] = field(default_factory=list)
    program_neve: str | None = None                          # az „ismeretlen program” neve, ha elhangzott (21.)
    ellentmondas: dict | None = None
    megjegyzes: str = ""
    hibak: list[str] = field(default_factory=list)
    nyers: dict = field(default_factory=dict)
    hasznalat: dict = field(default_factory=dict)


class Ertelmezo:
    def __init__(self, vezerlo: Vezerlo, kliens: Kliens):
        self.v = vezerlo
        self.bank = vezerlo.bank
        self.kliens = kliens

    # --- a lépésenkénti üzenet -------------------------------------------------

    def pontosito_kerdesek(self, lepes: Lepes) -> list[tuple[int, str]]:
        """A modell által választható rögzített pontosító kérdések (sorszám, szöveg)."""
        if not lepes.kerdes_id or lepes.extra.get("pontosito") or lepes.tipus not in ("zart", "tobbes", "szabad",
                                                                                       "igen_nem"):
            return []
        if lepes.kerdes_id in PROGRAMOS_IGEN_NEM:
            # ezek pontosító kérdéseit a vezérlő maga teszi fel a következő lépésben (élő próba, 2026-11-06)
            return []
        try:
            k = self.bank.kerdes(lepes.kerdes_id)
        except KeyError:
            return []
        return [(i, sz) for i, sz in enumerate(idezetek(k.pontositas))
                if (lepes.kerdes_id, i) not in VEZERLO_PONTOSITOI and "?" in sz]   # a 2.E.4 pontosítója „.”-tal zárul

    def tenyek_a_lepeshez(self, lepes: Lepes) -> list[tuple[str, Any]]:
        kulcsok = LEPES_TENYEI.get(lepes.kerdes_id or "", ())
        if lepes.tipus == "programfelvetel":
            kulcsok = ("emberekrol_2_modulban", "kivulallohoz_jut_2_modulban")
        return [(k, TENY_KULCSOK[k]) for k in kulcsok]

    def elore_mezok(self, ugy: Ugy, lepes: Lepes) -> list[str]:
        """Az aktuális eset még meg nem válaszolt, későbbi mezői (3. modul)."""
        if not lepes.eset_id or not lepes.mezo or lepes.mezo not in ESET_MEZOK_SORRENDBEN:
            return []
        eset = ugy.eset(lepes.eset_id)
        utana = ESET_MEZOK_SORRENDBEN[ESET_MEZOK_SORRENDBEN.index(lepes.mezo) + 1:]
        return [m for m in utana if eset.mezok[m].allapot == "nem_kerdeztuk"]

    def uzenet(self, ugy: Ugy, lepes: Lepes, szoveg: str, elozmeny: dict | None = None) -> str:
        sorok = ["LÉPÉS", f"  kulcs: {lepes.kulcs}", f"  típus: {lepes.tipus}", f"  kérdés: „{lepes.szoveg.strip()}”"]
        if lepes.mezo:
            sorok.append(f"  mező: {lepes.mezo}")
        if lepes.tipus in ("zart", "tobbes"):
            sorok.append("  megengedett értékek: " + "; ".join(f"{c} → {k}" for c, k in lepes.valaszok))
        if lepes.tipus == "igen_nem":
            sorok.append("  megengedett értékek: igen → igen; nem → nem")
            if lepes.kerdes_id in PROGRAMOS_IGEN_NEM:
                if lepes.kerdes_id == "2.10":
                    sorok += ["  adatok (ha a válasz már megnevez tervezett bevezetést): tervek [{cel, program, "
                              "bevezetes (kód), idopont}]",
                              "  bevezetés kódjai: " + "; ".join(f"{c} → {k}" for c, k in CIMKEK["bevezetes_allapota"][1])]
                else:
                    sorok.append("  adatok (ha a válasz már megnevez programot): programok [{program, cel, "
                                 "meglevo_eset, emberekrol_2_modulban, kivulallohoz_jut_2_modulban, cel_konkret, kimenet_a_celbol, "
                                 "erintettek_a_celbol, nyilvanos_felulet, tartalom_fajtaja, jel_4, magatol_kommunikal}] "
                                 "(22. szabály)")
                    sorok.append("  már felírt programok: " + self._felirt_programok(ugy))
        sorok += self._osszetett_leiras(ugy, lepes)
        pont = self.pontosito_kerdesek(lepes)
        if pont and not (elozmeny and elozmeny.get("pontositas_volt")):
            k = self.bank.kerdes(lepes.kerdes_id)
            sorok.append(f"  pontosító kérdések (a kérdésbank szerint: {k.pontositas}):")
            sorok += [f"    [{i}] „{sz}”" for i, sz in pont]
        else:
            sorok.append("  pontosító kérdések: nincs (most nem kérhetsz pontosítást)")
        tenyek = self.tenyek_a_lepeshez(lepes)
        if tenyek:
            sorok.append("  kitölthető tények:")
            for k, t in tenyek:
                ertekek = ", ".join(f"{c} → {json.dumps(e, ensure_ascii=False)}" for c, e in t.ertekek)
                sorok.append(f"    {k}: {t.leiras} ({ertekek}{'; több is lehet' if t.tobbes else ''})")
        elore = self.elore_mezok(ugy, lepes)
        if elore:
            sorok.append("  előre elmondható mezők: " + ", ".join(
                f"{m}" + (f" ({'; '.join(f'{c} → {k}' for c, k in CIMKEK[m][1])})" if m in CIMKEK else "")
                for m in elore))
        sorok += ["KONTEXTUS"] + self._kontextus(ugy, lepes)
        sorok.append("ÜGYFÉL VÁLASZA")
        if elozmeny:
            sorok.insert(-1, "ELŐZMÉNY")
            sorok.insert(-1, f"  {elozmeny['leiras']}")
        sorok.append(f"  „{szoveg.strip()}”")
        return "\n".join(sorok)

    @staticmethod
    def _program_tenyei(p: dict) -> dict:
        """A programfelvételnél programonként megadható tények (Éva döntése, 2026-11-19: ami a célból
        nyilvánvaló, a mélyítésben nem kérdés); csak megengedett értékkel."""
        ki = {}
        for k in PROGRAM_TENYEK:
            x = p.get(k)
            t = TENY_KULCSOK[k]
            jo = {v for _, v in t.ertekek}
            if t.tobbes:
                x = x if isinstance(x, list) else ([x] if x else [])
                if x and all(y in jo for y in x):
                    ki[k] = x
            elif isinstance(x, bool) and x in jo:
                ki[k] = x
        return ki

    def _osszetett_leiras(self, ugy: Ugy, lepes: Lepes) -> list[str]:
        t = lepes.tipus
        if t == "programfelvetel":
            return ["  adatok: programok [{program, cel, meglevo_eset, emberekrol_2_modulban, kivulallohoz_jut_2_modulban, "
                    "cel_konkret, kimenet_a_celbol, erintettek_a_celbol, nyilvanos_felulet, tartalom_fajtaja, jel_4, "
                    "magatol_kommunikal}] (22. szabály), kesz",
                    "  kódok: kimenet_a_celbol: " + "; ".join(f"{c} → {k}" for c, k in CIMKEK["kimenet_felhasznalasa"][1])
                    + "; erintettek_a_celbol: " + "; ".join(f"{c} → {k}" for c, k in CIMKEK["erintett_szemelyek"][1])
                    + "; tartalom_fajtaja: " + "; ".join(f"{c} → {k}" for c, k in CIMKEK["generalt_tartalom"][1]),
                    f"  már felírt programok: {self._felirt_programok(ugy)}"]
        if t == "esetfelvetel":
            hianyzo = lepes.extra.get("hianyzo")
            return ["  adatok: program, csomag, hozzaferes (kód)",
                    "  hozzáférés kódjai: " + "; ".join(f"{c} → {k}" for c, k in lepes.valaszok),
                    f"  program: {lepes.extra.get('program')}"] + (
                [f"  csak ezek hiányoznak: {', '.join(hianyzo)}"] if hianyzo else [])
        if t == "fejleszto":
            return ["  adatok: fejleszto, alapmodell_szolgaltato"]
        if t == "tervezett_felvetel":
            return ["  adatok: tervek [{cel, program, bevezetes (kód), idopont}], kesz",
                    "  bevezetés kódjai: " + "; ".join(f"{c} → {k}" for c, k in lepes.valaszok)]
        if t == "esetlista":
            lista = "; ".join(f"{e.eset_id}: {e.mezok['eszkoz_neve'].ertek} – {e.mezok['felhasznalasi_cel'].ertek}"
                              f" ({e.hasznalat_allapota})" for e in ugy.esetek)
            return ["  adatok: muvelet (rendben / hozzaad / hozzaad_tervezett / javit / torol), eset_id, program, cel, "
                    "bevezetes (kód), idopont",
                    "  bevezetés kódjai: " + "; ".join(f"{c} → {k}" for c, k in CIMKEK["bevezetes_allapota"][1]),
                    f"  a lista: {lista or 'üres'}"]
        if t == "iratok":
            nevek = [n for n, _ in lepes.extra.get("iratok", [])]
            return [f"  iratok: {'; '.join(nevek)}", "  irat-kódok: megvan → atadando; nincs → nincs; "
                    "nem tudom → nem_tudja"]
        if t == "intezkedes_iratok":
            return ["  adatok: intezkedesek [{megnevezes, allapot (atadando / nincs / nem_tudja)}], kesz",
                    f"  a 4.1-ben említett intézkedés: {lepes.extra.get('intezkedes') or 'nem ismert'}; ha az "
                    "ügyfél nem nevez meg külön iratot, ennek az írásos anyagáról van szó"]
        if t == "jogi_kerdesek":
            return ["  adatok: kesz (ha nincs több kérdése); a kérdéseket a jogi_kerdesek listába"]
        if t == "osszefoglalo":
            mezok = [f"vállalkozás/{m}" for m, mz in ugy.mezok.items() if mz.allapot != "nem_kerdeztuk"]
            for e in ugy.esetek:
                mezok += [f"{e.eset_id}/{m}" for m, mz in e.mezok.items() if mz.allapot != "nem_kerdeztuk"]
            return ["  adatok: muvelet (rendben / kihagy / javitas), javitasok [{hol, szoveg}]",
                    f"  javítható mezők (hol): {', '.join(mezok)}"]
        if t == "lezaras":
            return ["  adatok: muvelet (lezar / kiegeszit), program, cel"]
        return []

    @staticmethod
    def _felirt_programok(ugy: Ugy) -> str:
        return "; ".join(f"{e.eset_id}: {e.mezok['eszkoz_neve'].ertek} – {e.mezok['felhasznalasi_cel'].ertek}"
                         for e in ugy.esetek if e.hasznalat_allapota == "jelenlegi") or "–"

    def _kontextus(self, ugy: Ugy, lepes: Lepes) -> list[str]:
        k = [f"  vállalkozás: {ugy.vallalkozas_neve}"]
        ok = ugy.mezok["megkereses_oka"]
        if ok.ugyfel_valasza and lepes.kerdes_id != "1.1":
            k.append(f"  a megkeresés oka (az ügyfél szavaival): {ok.ugyfel_valasza}")
        if lepes.tipus in ("esetlista", "tervezett_felvetel") or lepes.kerdes_id == "2.10":
            r = ugy.lepesek.get("2.10")
            if r and r.get("ugyfel_valasza"):
                k.append(f"  a 2.10-re (tervezett bevezetések) adott válasz: {r['ugyfel_valasza']}")
        tev = ugy.mezok["fo_tevekenyseg"]
        if tev.ugyfel_valasza:
            k.append(f"  tevékenység: {tev.ugyfel_valasza}")
        if lepes.eset_id:
            e = ugy.eset(lepes.eset_id)
            k.append(f"  eset: {e.eset_id} – {e.mezok['eszkoz_neve'].ertek} – {e.mezok['felhasznalasi_cel'].ertek}")
            rogzitett = [f"{m}: „{mz.ugyfel_valasza}”" for m, mz in e.mezok.items()
                         if mz.allapot == "megvalaszolt" and mz.ugyfel_valasza and m != "eszkoz_neve"]
            if rogzitett:
                k.append("  ehhez az esethez eddig rögzítve: " + "; ".join(rogzitett))
            if e.mezok["eszkoz_neve"].ertek == ISMERETLEN_PROGRAM:
                k.append("  a program neve még nem ismert: ha az ügyfél megnevezi, adatok.program_neve (21. szabály)")
        return k

    # --- hívás és ellenőrzés -----------------------------------------------------

    def ertelmez(self, ugy: Ugy, lepes: Lepes, szoveg: str, elozmeny: dict | None = None) -> Ertelmezes:
        uzenet = self.uzenet(ugy, lepes, szoveg, elozmeny)
        try:
            nyers, hasznalat = self.kliens.ertelmez(rendszerutasitas(), uzenet)
        except Exception:
            # egyszeri automatikus újrapróbálás (ELO-7: a modell egyszer nem hívta meg az eszközt);
            # az ügyfél csak a második sikertelen kísérlet után kap „nem értettem” választ
            try:
                nyers, hasznalat = self.kliens.ertelmez(rendszerutasitas(), uzenet)
            except Exception as hiba:  # hálózati vagy API-hiba: a vezérlő a kérdést megismétli
                return Ertelmezes(False, hibak=[f"modellhívás (2 kísérlet): {hiba}"])
        e = self.ellenoriz(ugy, lepes, szoveg, nyers, elozmeny)
        e.nyers, e.hasznalat = nyers, hasznalat
        return e

    def ellenoriz(self, ugy: Ugy, lepes: Lepes, szoveg: str, ki: dict, elozmeny: dict | None = None) -> Ertelmezes:
        hibak: list[str] = []
        szandek = ki.get("szandek")
        if szandek not in SZANDEKOK:
            return Ertelmezes(False, hibak=[f"ismeretlen szándék: {szandek}"])
        e = Ertelmezes(True, szandek=szandek, megjegyzes=str(ki.get("megjegyzes") or ""))
        e.jogi_kerdesek = [str(q).strip() for q in ki.get("jogi_kerdesek") or [] if str(q).strip()]
        nev = str((ki.get("adatok") or {}).get("program_neve") or "").strip()
        if nev and lepes.eset_id and ugy.eset(lepes.eset_id).mezok["eszkoz_neve"].ertek == ISMERETLEN_PROGRAM:
            e.program_neve = nev[:80]

        # pontosítás: csak a megadott rögzített kérdések közül, és csak egyszer
        p = ki.get("pontositas")
        if p is not None:
            valaszthato = dict(self.pontosito_kerdesek(lepes))
            if elozmeny and elozmeny.get("pontositas_volt"):
                hibak.append("pontosítás már volt ennél a kérdésnél")
            elif p not in valaszthato:
                hibak.append(f"nem megadott pontosító kérdés: {p}")
            elif lepes.kerdes_id == "1.3":
                # „Inkább 50 alatt vagy 50 felett?” – a kérdésbank szerint „ugyanígy 10-nél és 250-nél”
                hatar = letszam_hatara(szoveg)
                e.pontositas = valaszthato[p].replace("50", hatar) if hatar else valaszthato[p]
            elif "[határ]" in valaszthato[p]:
                hatar = sav_hatara(szoveg)
                if hatar:
                    e.pontositas = valaszthato[p].replace("[határ]", hatar)
                else:
                    hibak.append("a sávhatár nem állapítható meg a válaszból")
            else:
                e.pontositas = valaszthato[p]

        # tények: csak a lépéshez megadottak, csak megengedett értékkel
        engedett = dict(self.tenyek_a_lepeshez(lepes))
        for k, ertek in (ki.get("tenyek") or {}).items():
            if ertek is None:
                continue
            if k not in engedett or lepes.tipus == "programfelvetel":
                hibak.append(f"nem kitölthető tény: {k}")
                continue
            t = engedett[k]
            jo = {v for _, v in t.ertekek}
            if t.tobbes:
                ertek = ertek if isinstance(ertek, list) else [ertek]
                if not ertek or any(x not in jo for x in ertek):
                    hibak.append(f"érvénytelen tényérték: {k}={ertek}")
                    continue
            elif ertek not in jo:
                hibak.append(f"érvénytelen tényérték: {k}={ertek}")
                continue
            e.tenyek[f"{lepes.eset_id}/{k}" if t.szint == "eset" else k] = ertek

        # előre elmondott válasz: csak az aktuális eset későbbi, még nyitott mezőire, idézettel
        elore_engedett = self.elore_mezok(ugy, lepes)
        for x in ki.get("elore") or []:
            mezo, idezet = x.get("mezo"), (x.get("idezet") or "").strip()
            if mezo not in elore_engedett or not idezet or idezet not in szoveg:
                hibak.append(f"elvetett előre elmondott válasz: {mezo}")
                continue
            ertek = x.get("ertek")
            if mezo in CIMKEK and not self._kod_jo(mezo, ertek):
                hibak.append(f"elvetett előre elmondott válasz (érték): {mezo}")
                continue
            e.elore.append({"eset_id": lepes.eset_id, "mezo": mezo, "ertek": ertek, "idezet": idezet})

        e.uj_programok = [{"program": str(x["program"]).strip(), "cel": str(x.get("cel") or "").strip()}
                          for x in ki.get("uj_programok") or [] if str(x.get("program") or "").strip()]
        ell = ki.get("ellentmondas")
        if ell and ell.get("korabbi") and ell.get("mostani_idezet") and not (elozmeny and elozmeny.get("ellentmondas_volt")):
            e.ellentmondas = {"korabbi": str(ell["korabbi"]).strip(), "mostani_idezet": str(ell["mostani_idezet"]).strip()}

        if szandek in ("nem_erti", "csak_jogi_kerdes", "nem_kapcsolodik") or e.pontositas:
            e.hibak = hibak
            return e
        if lepes.tipus == "igen_nem" and lepes.kerdes_id in PROGRAMOS_IGEN_NEM and ki.get("ertek") == "igen":
            d = ki.get("adatok") or {}
            if d.get("programok") or d.get("tervek"):
                e.kovetkezo = {k: d[k] for k in ("programok", "tervek") if d.get(k)}
        try:
            e.valaszok = self._valaszok(ugy, lepes, szoveg, ki)
        except ValueError as hiba:
            e.ervenyes = False
            hibak.append(str(hiba))
        e.hibak = hibak
        return e

    @staticmethod
    def _kod_jo(mezo: str, ertek: Any) -> bool:
        kodok = {k for _, k in CIMKEK[mezo][1]}
        if isinstance(ertek, list):
            return bool(ertek) and all(x in kodok for x in ertek)
        return ertek in kodok

    def _valaszok(self, ugy: Ugy, lepes: Lepes, szoveg: str, ki: dict) -> list[Valasz]:
        """A modell kimenete a 3. mérföldkő űrlapjainak megfelelő `Valasz`-okká alakítva."""
        t, nt = lepes.tipus, ki["szandek"] == "nem_tudom"
        ertek, d = ki.get("ertek"), ki.get("adatok") or {}
        reszben = set(ki.get("reszben_nem_tudja") or [])
        kodok = {k for _, k in lepes.valaszok}

        if t in ("zart", "tobbes", "szabad", "igen_nem"):
            if nt:
                if not lepes.nem_tudom:
                    raise ValueError("ennél a kérdésnél nincs „nem tudom”")
                return [Valasz(nem_tudja=True, szoveg=szoveg)]
            if t == "szabad":
                if lepes.kerdes_id in ROVID_CEL_LEPESEK and isinstance(ertek, str) and 0 < len(ertek.strip()) <= 120:
                    # 16. szabály: a rövid cél a mező értéke (címke, összefoglaló); a szó szerinti válasz megmarad
                    return [Valasz(ertek.strip(), szoveg)]
                return [Valasz(None, szoveg)]
            if t == "igen_nem":
                if ertek not in ("igen", "nem"):
                    raise ValueError(f"igen/nem kérdés, érték: {ertek}")
                return [Valasz(ertek, szoveg)]
            if t == "zart":
                if ertek not in kodok:
                    raise ValueError(f"nem megengedett kód: {ertek}")
                return [Valasz(ertek, szoveg)]
            ertek = ertek if isinstance(ertek, list) else [ertek]
            if not ertek or any(x not in kodok for x in ertek):
                raise ValueError(f"nem megengedett kód(ok): {ertek}")
            return [Valasz(list(dict.fromkeys(ertek)), szoveg)]

        if t == "programfelvetel":
            ki_lista: list[Valasz] = []
            jelenlegi = {e.eset_id: e for e in ugy.esetek if e.hasznalat_allapota == "jelenlegi"}
            felvett = set(lepes.extra.get("felvett") or [])
            meglevok: list[str] = []

            def meglevo(eset_id: str):
                # már felírt eset: ennél a területnél csak egyszer jelöljük (a vezérlő „Ezt már felírtam.”-ot mond)
                if eset_id not in jelenlegi:
                    raise ValueError(f"ismeretlen meglévő eset: {eset_id}")
                if eset_id not in felvett and eset_id not in meglevok:
                    meglevok.append(eset_id)
                    ki_lista.append(Valasz(muvelet="meglevo", szoveg=szoveg, adatok={"eset_id": eset_id}))

            if d.get("meglevo_eset"):
                meglevo(d["meglevo_eset"])
            for p in d.get("programok") or []:
                program, cel = str(p.get("program") or "").strip(), str(p.get("cel") or "").strip()
                if not program and cel:
                    # a nevét nem tudja, de a cél ismert (ELO-5: „Nem tudom a nevét, … webshop chat”)
                    program = ISMERETLEN_PROGRAM
                if not program:
                    continue
                if p.get("meglevo_eset"):
                    meglevo(p["meglevo_eset"])
                    continue
                # a kód is szűr: ugyanaz a program ugyanarra (vagy a jelzett felírt esettel rokon) célra nem kerül fel
                azonos = _azonos_eset(jelenlegi.values(), program, cel, meglevok)
                if azonos:
                    meglevo(azonos)
                    continue
                if not cel and lepes.kerdes_id in TERULET_NEVEK and lepes.kerdes_id != "2.1":
                    cel = TERULET_NEVEK[lepes.kerdes_id]   # a területi kérdésből adódik (ELO-6)
                if not cel:
                    raise ValueError(f"hiányzik a cél: {program}")
                ki_lista.append(Valasz(muvelet="hozzaad", szoveg=szoveg, adatok={
                    "program": program, "cel": cel,
                    "tenyek": self._program_tenyei(p)}))
            kesz = d.get("kesz") or nt or ertek == "nem"
            if nt and not ki_lista and not lepes.extra.get("felvett"):
                # igen volt, de a programot nem tudja megnevezni: „ismeretlen program” eset (Éva döntése)
                ki_lista.append(Valasz(muvelet="hozzaad", szoveg=szoveg, adatok={
                    "program": ISMERETLEN_PROGRAM, "cel": TERULET_NEVEK.get(lepes.kerdes_id, "nem ismert cél"),
                    "tenyek": {}}))
                return ki_lista + [Valasz(muvelet="kesz", szoveg=szoveg)]
            if (not ki_lista and not kesz and not lepes.extra.get("felvett") and lepes.kerdes_id in TERULET_NEVEK
                    and lepes.kerdes_id != "2.1" and szoveg.strip() and len(szoveg.strip()) <= 80
                    and "[" not in szoveg):
                # programnév nélküli rövid válasz (ELO-7: „saját fejlesztés”): a program az ügyfél szavaival
                # kerül fel, a cél a területből adódik (Éva döntése, 2026-11-19)
                ki_lista.append(Valasz(muvelet="hozzaad", szoveg=szoveg, adatok={
                    "program": szoveg.strip().rstrip(".!"), "cel": TERULET_NEVEK[lepes.kerdes_id], "tenyek": {}}))
            if not ki_lista and not kesz:
                raise ValueError("nincs program és nincs „nincs több”")
            # ha új program került fel, a programfelvétel nyitva marad: a beszélgetés rákérdez,
            # használnak-e erre még más programot (Éva döntése, 2026-11-06)
            return ki_lista + ([Valasz(muvelet="kesz", szoveg=szoveg)] if kesz or not any(
                v.muvelet == "hozzaad" for v in ki_lista) else [])

        if t == "esetfelvetel":
            hianyzo = set(lepes.extra.get("hianyzo") or ("elofizetesi_konstrukcio", "hozzaferes_modja"))
            csomag = str(d.get("csomag") or "").strip()
            if (not csomag and not nt and "csomag" not in reszben and d.get("hozzaferes")
                    and 0 < len(szoveg.strip()) <= 120 and "[" not in szoveg):
                # a modell nem adott csomagnevet, de az ügyfél leírta (ELO-6: „Ami a MS előfizetéshez jár
                # ingyenesen”): az ügyfél szavai a csomag, nem „nem tudom”
                csomag = szoveg.strip()
            adatok = {"program": str(d.get("program") or lepes.extra.get("program") or "").strip(), "csomag": csomag,
                      "csomag_nem_tudja": nt or "csomag" in reszben or not csomag}
            if "hozzaferes_modja" in hianyzo:
                if nt or "hozzaferes" in reszben or not d.get("hozzaferes"):
                    adatok["hozzaferes_nem_tudja"] = True
                elif d["hozzaferes"] in kodok:
                    adatok["hozzaferes"] = d["hozzaferes"]
                else:
                    raise ValueError(f"nem megengedett hozzáférési kód: {d['hozzaferes']}")
            return [Valasz(adatok=adatok, szoveg=szoveg)]

        if t == "fejleszto":
            f, a = str(d.get("fejleszto") or "").strip(), str(d.get("alapmodell_szolgaltato") or "").strip()
            return [Valasz(szoveg=szoveg, adatok={
                "fejleszto": f, "fejleszto_nem_tudja": nt or "fejleszto" in reszben or not f,
                "alapmodell_szolgaltato": a,
                "alapmodell_szolgaltato_nem_tudja": nt or "alapmodell_szolgaltato" in reszben or not a})]

        if t == "tervezett_felvetel":
            ki_lista = []
            for p in d.get("tervek") or []:
                cel = str(p.get("cel") or "").strip()
                if not cel:
                    raise ValueError("tervezett bevezetés cél nélkül")
                adatok = {"cel": cel, "program": str(p.get("program") or "").strip(),
                          "idopont": str(p.get("idopont") or "").strip()}
                if p.get("bevezetes") in kodok:
                    adatok["bevezetes"] = p["bevezetes"]
                elif p.get("bevezetes"):
                    raise ValueError(f"nem megengedett bevezetési kód: {p['bevezetes']}")
                ki_lista.append(Valasz(muvelet="hozzaad", szoveg=szoveg, adatok=adatok))
            return ki_lista + [Valasz(muvelet="kesz", szoveg=szoveg)]

        if t == "esetlista":
            m = d.get("muvelet")
            esetek = {e.eset_id for e in ugy.esetek}
            if m == "rendben":
                return [Valasz(muvelet="rendben", szoveg=szoveg)]
            if m in ("javit", "torol") and d.get("eset_id") not in esetek:
                raise ValueError(f"ismeretlen eset: {d.get('eset_id')}")
            if m == "torol":
                return [Valasz(muvelet="torol", szoveg=szoveg, adatok={"eset_id": d["eset_id"]})]
            if m == "javit":
                return [Valasz(muvelet="javit", szoveg=szoveg, adatok={
                    "eset_id": d["eset_id"], "program": str(d.get("program") or ""), "cel": str(d.get("cel") or "")})]
            if m == "hozzaad" and d.get("program"):
                return [Valasz(muvelet="hozzaad", szoveg=szoveg, adatok={
                    "program": d["program"], "cel": d.get("cel") or "(nem derült ki)"})]
            if m == "hozzaad_tervezett" and (d.get("cel") or d.get("program")):
                adatok = {"cel": d.get("cel") or d["program"], "program": str(d.get("program") or ""),
                          "idopont": str(d.get("idopont") or "")}
                if d.get("bevezetes") in {k for _, k in CIMKEK["bevezetes_allapota"][1]}:
                    adatok["bevezetes"] = d["bevezetes"]
                return [Valasz(muvelet="hozzaad_tervezett", szoveg=szoveg, adatok=adatok)]
            raise ValueError(f"esetlista: érvénytelen művelet: {m}")

        if t == "iratok":
            jo = {k for _, k in IRAT_VALASZOK}
            adatok = {}
            for nev, _ in lepes.extra["iratok"]:
                x = "nem_tudja" if nt else d.get(nev, "nem_tudja")
                if x not in jo:
                    raise ValueError(f"érvénytelen irat-válasz: {nev}={x}")
                adatok[nev] = x
            return [Valasz(adatok=adatok, szoveg=szoveg)]

        if t == "intezkedes_iratok":
            ki_lista = []
            for x in d.get("intezkedesek") or []:
                # az utasítás korábbi táblázata „iras” néven adta meg (ELO-5: az irat elveszett) – mindkettő jó
                allapot = x.get("allapot") or x.get("iras")
                if not x.get("megnevezes"):
                    if not allapot:
                        continue
                    # megnevezés nélkül: a 4.1-ben említett intézkedés irata (ELO-6)
                    x = {**x, "megnevezes": irat_neve(lepes.extra.get("intezkedes"))}
                if allapot not in {k for _, k in IRAT_VALASZOK}:
                    raise ValueError(f"érvénytelen irat-állapot: {x.get('megnevezes')}={allapot}")
                ki_lista.append(Valasz(muvelet="hozzaad", szoveg=szoveg,
                                       adatok={"megnevezes": x["megnevezes"], "allapot": allapot}))
            return ki_lista + [Valasz(muvelet="kesz", szoveg=szoveg)]

        if t == "jogi_kerdesek":
            ki_lista = [Valasz(muvelet="hozzaad", szoveg=q, adatok={"eset_id": None})
                        for q in (ki.get("jogi_kerdesek") or [])]
            if d.get("kesz") or nt or not ki_lista:
                ki_lista.append(Valasz(muvelet="kesz", szoveg=szoveg))
            return ki_lista

        if t == "osszefoglalo":
            m = d.get("muvelet")
            if m in ("rendben", "kihagy"):
                return [Valasz(muvelet=m, szoveg=szoveg)]
            if m == "javitas":
                ki_lista = []
                for j in d.get("javitasok") or []:
                    hol, uj = str(j.get("hol") or ""), str(j.get("szoveg") or "").strip()
                    if "/" not in hol or not uj:
                        raise ValueError(f"érvénytelen javítás: {j}")
                    eset_id, mezo = hol.split("/", 1)
                    eset_id = None if eset_id == "vállalkozás" else eset_id
                    mezok = ugy.eset(eset_id).mezok if eset_id else ugy.mezok
                    if mezo not in mezok:
                        raise ValueError(f"ismeretlen mező: {hol}")
                    adatok = {"mezo": mezo, "eset_id": eset_id}
                    if mezo in CIMKEK and self._kod_jo(mezo, j.get("ertek")):
                        adatok["ertek"] = j["ertek"]
                    ki_lista.append(Valasz(muvelet="javitas", szoveg=uj, adatok=adatok))
                if ki_lista:
                    return ki_lista
            raise ValueError(f"összefoglaló: érvénytelen művelet: {m}")

        if t == "lezaras":
            m = d.get("muvelet")
            if m == "lezar":
                return [Valasz(muvelet="lezar", szoveg=szoveg)]
            if m == "kiegeszit" and d.get("program"):
                return [Valasz(muvelet="kiegeszit", szoveg=szoveg,
                               adatok={"program": d["program"], "cel": str(d.get("cel") or "")})]
            raise ValueError(f"lezárás: érvénytelen művelet: {m}")

        raise ValueError(f"ennél a lépéstípusnál nincs modellhívás: {t}")


def _szotovek(szoveg: str) -> set[str]:
    return {w[:5] for w in re.findall(r"\w+", szoveg.casefold()) if len(w) >= 4}


def _azonos_eset(esetek, program: str, cel: str, jelzett: list[str]) -> str | None:
    """Felírt eset ugyanazzal a programmal és ugyanazzal a céllal; vagy olyan eset, amelyet a modell ugyanebben
    a válaszban már felírtként jelzett, ugyanazzal a programmal és rokon céllal (közös szótő). Élő próba, ELO-3:
    „Copilot – levelek” mellé a „Copilot – levelek fogalmazása” ne kerüljön fel újra."""
    for e in esetek:
        if (e.mezok["eszkoz_neve"].ertek or "").strip().casefold() != program.casefold():
            continue
        regi_cel = (e.mezok["felhasznalasi_cel"].ertek or "").strip()
        if regi_cel.casefold() == cel.casefold():
            return e.eset_id
        if e.eset_id in jelzett and _szotovek(regi_cel) & _szotovek(cel):
            return e.eset_id
    return None


def cimke_vagy_szoveg(mezo: str, ertek: Any) -> str:
    return cimke(mezo, ertek) if mezo in CIMKEK else str(ertek)
