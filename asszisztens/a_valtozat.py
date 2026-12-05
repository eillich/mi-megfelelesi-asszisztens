"""Az „A” változat: egy nagy rendszerprompt, a modell maga vezeti a beszélgetést (Éva döntése, 2026-11-19).

Ugyanaz a modell és ugyanazok a hívásbeállítások, mint a „B”-ben (`ertelmezo.AnthropicKliens`), ugyanaz a
kérdésbank (a kérdések szövege szó szerint a `kerdesbank.yaml`-ból), és ugyanaz az adatszerkezet. A beszélgetés
végén a modell az `ugy_rogzitese` eszközzel adja vissza az eredményt; ebből a `rogzites` függvény a meglévő
munkamenet-függvényekkel írja az ügyet, és a meglévő kód készíti el az összefoglalót, a tennivalólistát és az
ügyvédi munkaanyagot.

A felület felé ugyanúgy viselkedik, mint a „B” beszélgetése (`kerdes`, `valasz`). A legegyszerűbb megoldás
(Éva döntése): nincs pótlás, nincs visszalépés, nincs megerősítő lépés, nincsenek gyorsválasz-gombok (a nyitás
„Kezdhetjük” gombja kivételével).
"""

from __future__ import annotations

import re
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from .adatmodell import (
    DOKUMENTUM_ALLAPOTOK,
    ESET_MEZOK,
    TOBBERTEKU_MEZOK,
    VALLALKOZAS_MEZOK,
    ErvenytelenErtek,
    Ugy,
    ertek_ellenorzese,
    iso,
)
from .beszelgetes import Fordulo
from .ertelmezo import MODELL
from .kerdesbank import Kerdesbank
from .vezerlo import CIMKEK, TERULETEK, Lepes, Vezerlo

PROMPT_FAJL = Path(__file__).resolve().parent.parent / "forras" / "promptok" / "a_rendszerprompt.md"
ESZKOZ = "ugy_rogzitese"
VALTOZAT_KULCS = "valtozat"

# A kérdésbank v21-ben aktív kérdései (kivezetve: 2.E.4, 3.2–3.6, 3.8, 3.11; Éva döntései, 2026-11-19)
AKTIV_KERDESEK = ["1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.7",
                  "2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9", "2.E.1", "2.E.2", "2.E.3", "2.1", "2.10",
                  "3.1", "3.7", "3.9.0", "3.9.1", "3.10.0", "3.10.1", "3.T.1", "3.T.2", "3.T.3", "3.T.4", "3.T.5",
                  "3.12", "3.13", "4.1", "4.2", "4.3.1", "4.3.2", "4.3.3", "4.3.4", "4.3.5", "4.3.6", "5.1", "5.2"]
KIVEZETETT_KERDESEK = ["2.E.4", "3.2", "3.3", "3.4.0", "3.4.1", "3.4.2", "3.4.3", "3.5", "3.6", "3.8", "3.11"]

# Az eszközben rögzíthető mezők: a v21 szerint kérdezett vagy levezethető mezők
A_VALLALKOZAS_MEZOK = ["megkereses_oka", "vallalkozas_formaja", "letszam_sav", "arbevetel_sav",
                       "kapcsolt_vallalkozas", "fo_tevekenyseg", "ugyfelkor", "emberekrol_dontes",
                       "automatizalt_mukodes", "korabbi_intezkedes", "tanacsadas_formaja"]
A_ESET_MEZOK = ["eszkoz_szallitoja", "hozzaferes_modja", "elofizetesi_konstrukcio", "fejleszto",
                "alapmodell_szolgaltato", "felhasznalasi_cel", "felhasznalok", "kimenet_felhasznalasa",
                "erintett_szemelyek", "kozvetlen_interakcio", "generalt_tartalom", "bevezetes_allapota",
                "tervezett_idopont"]
# a zárt mezők értékkészlete (a kódlista az eszközben is)
ZART = {**{m: k for m, k in VALLALKOZAS_MEZOK.items() if k}, **{m: k for m, k in ESET_MEZOK.items() if k}}

# Az esetek iratainak megnevezései (a „B” 4.3-as iratai, hogy a tennivalólista indoka ugyanaz legyen)
ESET_IRATOK = {nev: tipus for lista in Vezerlo.IRAT_FELTETELEK.values() for nev, tipus in lista}


# ---------------------------------------------------------------------------
# A rendszerprompt
# ---------------------------------------------------------------------------

def kerdesbank_kivonat(bank: Kerdesbank) -> str:
    """Az aktív kérdések szó szerint: azonosító, kérdés, „Ha nem érti”, válaszlehetőségek."""
    sorok = []
    for kid in AKTIV_KERDESEK:
        k = bank.kerdes(kid)
        sorok.append(f"- **{kid}** {k.kerdes}")
        if k.ha_nem_erti:
            sorok.append(f"  - Ha nem érti: {k.ha_nem_erti}")
        if k.valaszlehetosegek:
            sorok.append(f"  - Válaszlehetőségek: {k.valaszlehetosegek}")
    return "\n".join(sorok)


def kodlistak() -> str:
    sorok = []
    for mezo in A_VALLALKOZAS_MEZOK + A_ESET_MEZOK:
        if mezo in CIMKEK:
            kodok = "; ".join(f"`{kod}` = {felirat}" for felirat, kod in CIMKEK[mezo][1])
        elif mezo in ZART:
            kodok = "; ".join(f"`{kod}`" for kod in ZART[mezo])
        else:
            continue
        tobb = " (több is lehet)" if mezo in TOBBERTEKU_MEZOK else ""
        sorok.append(f"- `{mezo}`{tobb}: {kodok}")
    sorok.append("- Az esetek iratainak megnevezései: " + "; ".join(f"„{n}”" for n in ESET_IRATOK))
    return "\n".join(sorok)


@lru_cache(maxsize=4)
def _sablon() -> str:
    szoveg = PROMPT_FAJL.read_text(encoding="utf-8")
    return re.sub(r"<!--.*?-->", "", szoveg, count=1, flags=re.S).strip()


def rendszerprompt(bank: Kerdesbank) -> str:
    return (_sablon().replace("{KODLISTAK}", kodlistak())
            .replace("{KERDESBANK_KIVONAT}", kerdesbank_kivonat(bank)))


# ---------------------------------------------------------------------------
# Az eszköz sémája
# ---------------------------------------------------------------------------

def _mezo_sema(mezo: str) -> dict:
    ertek: dict[str, Any] = {"description": "kód a kódlistából" if mezo in ZART else "rövid szöveg"}
    if mezo in ZART:
        ertek = ({"type": "array", "items": {"type": "string", "enum": list(ZART[mezo])}}
                 if mezo in TOBBERTEKU_MEZOK else {"type": "string", "enum": list(ZART[mezo])})
    return {"type": "object", "properties": {
        "ertek": ertek,
        "ugyfel_valasza": {"type": "string", "description": "az ügyfél szavai szó szerint; levezetésnél „[levezetve: …]”"},
        "allapot": {"type": "string", "enum": ["megvalaszolt", "nem_tudja"]}},
        "required": ["ugyfel_valasza", "allapot"]}


IRAT_ALLAPOT = {"type": "string", "enum": ["atadando", "nincs", "nem_tudja"]}

ESZKOZ_SEMA = {
    "type": "object",
    "properties": {
        "vallalkozas": {"type": "object", "properties": {m: _mezo_sema(m) for m in A_VALLALKOZAS_MEZOK}},
        "vallalkozas_iratai": {"type": "array", "items": {"type": "object", "properties": {
            "megnevezes": {"type": "string"},
            "forras": {"type": "string", "enum": ["4.1", "4.2"],
                       "description": "4.1: korábbi intézkedés irata; 4.2: a megkeresés oka szerinti irat"},
            "allapot": IRAT_ALLAPOT}, "required": ["megnevezes", "forras", "allapot"]}},
        "esetek": {"type": "array", "items": {"type": "object", "properties": {
            "eszkoz_neve": {"type": "string", "description": "a program neve; ha nem ismert: „ismeretlen program”"},
            "hasznalat_allapota": {"type": "string", "enum": ["jelenlegi", "tervezett"]},
            "terulet": {"type": "string", "enum": TERULETEK + ["2.10"]},
            "ismert_szolgaltato": {"type": "boolean"},
            "nehez_eset": {"type": "boolean"},
            "mezok": {"type": "object", "properties": {m: _mezo_sema(m) for m in A_ESET_MEZOK}},
            "bemutatkozas": _mezo_sema("bemutatkozas"),
            "valosaghuseg": _mezo_sema("valosaghuseg"),
            "iratok": {"type": "array", "items": {"type": "object", "properties": {
                "megnevezes": {"type": "string", "enum": list(ESET_IRATOK)},
                "allapot": IRAT_ALLAPOT}, "required": ["megnevezes", "allapot"]}}},
            "required": ["eszkoz_neve", "hasznalat_allapota"]}},
        "jogi_kerdesek": {"type": "array", "items": {"type": "object", "properties": {
            "kerdes": {"type": "string", "description": "szó szerint"},
            "program": {"type": "string", "description": "a program neve, ha az ügyfél megnevezte"}},
            "required": ["kerdes"]}},
    },
    "required": ["vallalkozas", "esetek"],
}


# ---------------------------------------------------------------------------
# Modellkliensek
# ---------------------------------------------------------------------------

class AnthropicBeszelgeto:
    """Claude API, a „B” hívásbeállításaival (`ertelmezo.AnthropicKliens`): temperature nélkül, `tool_choice`
    auto, gondolkodás kikapcsolva, alacsony ráfordítás, gyorsítótárazott rendszerutasítás. Két technikai
    eltérés (Éva jóváhagyása, 2026-11-19): nagyobb `max_tokens`, mert a záró eszközhívás a teljes ügyet
    tartalmazza; és a beszélgetés előzménye is gyorsítótárazva, mert minden hívás a teljes beszélgetést küldi."""

    def __init__(self, api_kulcs: str, modell: str = MODELL, max_tokens: int = 8000):
        import anthropic  # csak élő futásnál kell

        self.kliens = anthropic.Anthropic(api_key=api_kulcs)
        self.modell = modell
        self.max_tokens = max_tokens

    def hivas_parameterei(self, rendszer: str, uzenetek: list[dict]) -> dict:
        msgs = [dict(u) for u in uzenetek]
        if msgs:
            utolso = msgs[-1]
            utolso["content"] = [{"type": "text", "text": utolso["content"], "cache_control": {"type": "ephemeral"}}]
        return dict(
            model=self.modell,
            max_tokens=self.max_tokens,
            thinking={"type": "between_tools"},
            output_config={"effort": "low"},
            system=[{"type": "text", "text": rendszer, "cache_control": {"type": "ephemeral"}}],
            tools=[{"name": ESZKOZ, "description": "A felmérés eredményének rögzítése a beszélgetés végén "
                    "(az 5.2 után), egyszer.", "input_schema": ESZKOZ_SEMA}],
            tool_choice={"type": "auto"},
            messages=msgs,
        )

    def beszel(self, rendszer: str, uzenetek: list[dict]) -> tuple[str, dict | None, dict]:
        valasz = self.kliens.messages.create(**self.hivas_parameterei(rendszer, uzenetek))
        szoveg = "\n\n".join(b.text for b in valasz.content if b.type == "text").strip()
        eszkoz = next((dict(b.input) for b in valasz.content if b.type == "tool_use" and b.name == ESZKOZ), None)
        u = valasz.usage
        hasznalat = {"modell": self.modell, "bemenet": u.input_tokens, "kimenet": u.output_tokens,
                     "gyorsitotar_olvasas": getattr(u, "cache_read_input_tokens", 0) or 0,
                     "gyorsitotar_iras": getattr(u, "cache_creation_input_tokens", 0) or 0}
        return szoveg, eszkoz, hasznalat


class RogzitettBeszelgeto:
    """Tesztekhez: előre megadott modellválaszok sorban. Egy elem szöveg (az asszisztens üzenete) vagy
    {"szoveg": ..., "eszkoz": {...}} (eszközhívás)."""

    def __init__(self, valaszok: list):
        self.valaszok = list(valaszok)
        self.hivasok: list[dict] = []

    def beszel(self, rendszer: str, uzenetek: list[dict]) -> tuple[str, dict | None, dict]:
        self.hivasok.append({"rendszer": rendszer, "uzenetek": [dict(u) for u in uzenetek]})
        v = self.valaszok.pop(0)
        if isinstance(v, Exception):
            raise v
        if isinstance(v, str):
            v = {"szoveg": v}
        return v.get("szoveg", ""), v.get("eszkoz"), {"modell": "rogzitett", "bemenet": 0, "kimenet": 0,
                                                      "gyorsitotar_olvasas": 0, "gyorsitotar_iras": 0}


# ---------------------------------------------------------------------------
# Az eszközhívás átalakítása az adatszerkezetbe
# ---------------------------------------------------------------------------

def rogzites(vezerlo: Vezerlo, ugy: Ugy, adat: dict, most: datetime, lezar: bool = True) -> list[str]:
    """A modell eredménye az ügybe, a meglévő munkamenet-függvényekkel (kódellenőrzéssel). Az érvénytelen mezőt
    vagy kódot elveti, és visszaadja a hibák listáját (a modellnaplóba kerül). Utána lezárja a munkamenetet.
    `lezar=False`: lezárás és megerősítés nélkül (az „A2” megerősítő lépése és előnézete használja; az „A”
    viselkedése változatlan)."""
    k = vezerlo.kezelo
    hibak: list[str] = []

    def mezo_irasa(mezo: str, v: Any, eset_id: str | None, engedett: list[str]) -> None:
        if mezo not in engedett or not isinstance(v, dict):
            hibak.append(f"{eset_id or 'vállalkozás'}: ismeretlen vagy hibás mező: {mezo}")
            return
        szoveg = str(v.get("ugyfel_valasza") or "").strip()
        if v.get("allapot") == "nem_tudja":
            k.nem_tudja(ugy, mezo, szoveg or "nem tudom", most, eset_id)
            return
        ertek = v.get("ertek")
        if mezo in TOBBERTEKU_MEZOK and isinstance(ertek, str):
            ertek = [ertek]
        if mezo not in ZART:
            ertek = str(ertek).strip() if ertek not in (None, "") else szoveg
        keszlet = VALLALKOZAS_MEZOK if eset_id is None else ESET_MEZOK
        if mezo in TOBBERTEKU_MEZOK and isinstance(ertek, list):
            rossz = [x for x in ertek if x not in ZART[mezo]]
            if rossz:   # a hibás kód elvetve, a jók maradnak
                hibak.append(f"{eset_id or 'vállalkozás'}: {mezo}: elvetett kód: {rossz}")
                ertek = [x for x in ertek if x in ZART[mezo]]
            if not ertek:
                return
        try:
            ertek_ellenorzese(mezo, ertek, keszlet)
        except ErvenytelenErtek as hiba:
            # a mező nem rögzül (a felületen ne jelenjen meg érvénytelen érték); a szó szerinti válasz a naplóban
            hibak.append(f"{eset_id or 'vállalkozás'}: {hiba} (az ügyfél válasza: „{szoveg}”)")
            return
        k.valasz(ugy, mezo, ertek, szoveg, most, eset_id)

    for mezo, v in (adat.get("vallalkozas") or {}).items():
        mezo_irasa(mezo, v, None, A_VALLALKOZAS_MEZOK)

    for irat in adat.get("vallalkozas_iratai") or []:
        nev, forras, allapot = (str(irat.get("megnevezes") or "").strip(), irat.get("forras"), irat.get("allapot"))
        if not nev or forras not in ("4.1", "4.2") or allapot not in DOKUMENTUM_ALLAPOTOK:
            hibak.append(f"vállalkozás: hibás irat: {irat}")
            continue
        k.dokumentum(ugy, nev, allapot, most)
        kulcs = f"A/{forras}/iratok"
        regi = ugy.lepesek.get(kulcs, {}).get("iratok", [])
        k.lepes(ugy, kulcs, {"kerdes_id": forras, "modul": 4, "allapot": "megvalaszolt",
                             "iratok": regi + [{"megnevezes": nev, "tipus": forras, "allapot": allapot}]}, most)

    nevek: dict[str, str] = {}
    for e in adat.get("esetek") or []:
        if not isinstance(e, dict) or not str(e.get("eszkoz_neve") or "").strip():
            hibak.append(f"hibás eset: {e}")
            continue
        nev = str(e["eszkoz_neve"]).strip()
        allapot = e.get("hasznalat_allapota") if e.get("hasznalat_allapota") in ("jelenlegi", "tervezett") else "jelenlegi"
        terulet = e.get("terulet") if e.get("terulet") in TERULETEK else None
        eset = k.uj_eset(ugy, nev, nev, most, allapot, terulet)
        eid = eset.eset_id
        nevek.setdefault(nev.casefold(), eid)
        for mezo, v in (e.get("mezok") or {}).items():
            mezo_irasa(mezo, v, eid, A_ESET_MEZOK)
        # a bemutatkozás (3.9.1) és a valósághűség (3.10.1) a mező szó szerinti válaszát egészíti ki, mint a „B”-ben
        for kulcsszo, kid, mezo in (("bemutatkozas", "3.9.1", "kozvetlen_interakcio"),
                                    ("valosaghuseg", "3.10.1", "generalt_tartalom")):
            v = e.get(kulcsszo)
            if not isinstance(v, dict):
                continue
            m = eset.mezok[mezo]
            szoveg = str(v.get("ugyfel_valasza") or "").strip() or "nem tudom"
            k.valasz(ugy, mezo, m.ertek, f"{m.ugyfel_valasza or ''} | [{kid}] {szoveg}", most, eid,
                     m.allapot if m.allapot != "nem_kerdeztuk" else "megvalaszolt")
            nt = v.get("allapot") == "nem_tudja"
            k.lepes(ugy, f"{eid}/{kid}", {"kerdes_id": kid, "eset_id": eid, "mezo": mezo, "modul": 3,
                                          "allapot": "nem_tudja" if nt else "megvalaszolt", "ugyfel_valasza": szoveg}, most)
        if e.get("ismert_szolgaltato") is True:
            ugy.ertelmezes[f"{eid}/szallito_a_nevbol"] = True
        if e.get("nehez_eset") is True and allapot == "jelenlegi":
            k.lepes(ugy, f"{eid}/nehez_eset", {"eset_id": eid, "allapot": "levezetve", "modul": 3, "megjegyzes":
                    "emberekről szóló elemzés, döntés vagy megfigyelés lehet: az ügyvéd külön tisztázza"}, most)
        iratok = []
        for irat in e.get("iratok") or []:
            inev, iall = irat.get("megnevezes"), irat.get("allapot")
            if inev not in ESET_IRATOK or iall not in DOKUMENTUM_ALLAPOTOK:
                hibak.append(f"{eid}: hibás irat: {irat}")
                continue
            k.dokumentum(ugy, inev, iall, most, eid)
            iratok.append({"megnevezes": inev, "tipus": ESET_IRATOK[inev], "allapot": iall})
        if iratok:
            k.lepes(ugy, f"{eid}/4.3", {"kerdes_id": "4.3", "eset_id": eid, "modul": 4, "allapot": "megvalaszolt",
                                        "iratok": iratok}, most)
        feljegyzes = vezerlo.ismert_szolgaltato_feljegyzes(ugy, eset)
        if feljegyzes:
            k.lepes(ugy, f"{eid}/4.3/ismert", {"kerdes_id": "4.3", "eset_id": eid, "allapot": "levezetve",
                                                "modul": 4, "megjegyzes": feljegyzes}, most)

    for jk in adat.get("jogi_kerdesek") or []:
        kerdes = str(jk.get("kerdes") or "").strip() if isinstance(jk, dict) else ""
        if kerdes:
            k.jogi_kerdes(ugy, kerdes, most, nevek.get(str(jk.get("program") or "").strip().casefold()))

    if lezar:
        k.osszefoglalo_megerositese(ugy, False, most)   # nincs megerősítő lépés (Éva döntése)
        k.lezaras(ugy, most)
    return hibak


# ---------------------------------------------------------------------------
# A beszélgetés
# ---------------------------------------------------------------------------

class ABeszelgetes:
    """A felület felé ugyanaz, mint a „B” `Beszelgetes`-e. Az előzmény az ügyben mentődik
    (`ugy.beszelgetes["a_uzenetek"]`), így a beszélgetés megszakítás után folytatható."""

    valtozat = "A"

    def __init__(self, vezerlo: Vezerlo, kliens):
        self.v = vezerlo
        self.kezelo = vezerlo.kezelo
        self.kliens = kliens
        self.bank = vezerlo.bank

    def rendszer(self) -> str:
        return rendszerprompt(self.bank)

    @staticmethod
    def uzenetek(ugy: Ugy) -> list[dict]:
        return ugy.beszelgetes.setdefault("a_uzenetek", [])

    def kerdes(self, ugy: Ugy, most: datetime) -> Fordulo:
        u = self.uzenetek(ugy)
        if ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas"):
            return Fordulo([], Lepes("A/vege", "vege"), vege=True)
        if not u:
            return Fordulo([self.bank.szoveg("nyitas").szoveg.strip()], Lepes("A/0", "nyitas"), ["Kezdhetjük"])
        utolso = next((x["content"] for x in reversed(u) if x["role"] == "assistant"), "")
        return Fordulo([utolso], Lepes(f"A/{len(u)}", "a_kerdes"))

    def visszaleheto(self, ugy: Ugy) -> bool:
        return False   # nincs visszalépés (Éva döntése)

    def valasz(self, ugy: Ugy, szoveg: str, most: datetime) -> list[str]:
        """Az ügyfél válasza; a modell következő üzenete, vagy a záró eszközhívás után az összefoglaló és a
        tennivalólista. Technikai hibánál (nincs szöveg és eszközhívás) egy újrapróbálás; ha az is sikertelen,
        a válasz nem rögzül, és kivétel jön (a felület kéri, hogy válaszoljon újra)."""
        ugy.beszelgetes[VALTOZAT_KULCS] = "A"
        u = self.uzenetek(ugy)
        if not u:
            u.append({"role": "assistant", "content": self.bank.szoveg("nyitas").szoveg.strip(), "idopont": iso(most)})
        u.append({"role": "user", "content": szoveg, "idopont": iso(most)})
        api_uzenetek = [{"role": x["role"], "content": x["content"]} for x in u]
        if api_uzenetek[0]["role"] == "assistant":
            # az API felhasználói üzenettel kezdődő beszélgetést vár: a nyitószöveg a rendszer jelzésével
            api_uzenetek.insert(0, {"role": "user", "content": "[A beszélgetés kezdete. A program elmondta a "
                                    "nyitószöveget, az alábbi az asszisztens üzenete.]"})
        hiba = None
        for _ in range(2):
            try:
                valasz_szoveg, eszkoz, hasznalat = self.kliens.beszel(self.rendszer(), api_uzenetek)
            except Exception as h:   # noqa: BLE001
                hiba, valasz_szoveg, eszkoz, hasznalat = h, "", None, None
            if valasz_szoveg or eszkoz is not None:
                break
        if not valasz_szoveg and eszkoz is None:
            u.pop()
            self._naplo(ugy, len(u), szoveg, most, ervenyes=False, szandek=None, hasznalat=hasznalat,
                        hibak=[f"modellhívás (2 kísérlet): {hiba or 'nincs szöveg és eszközhívás'}"])
            self.kezelo.tarolo.mentes(ugy)
            raise RuntimeError("a modell nem adott választ")
        if eszkoz is None:
            u.append({"role": "assistant", "content": valasz_szoveg, "idopont": iso(most)})
            self._naplo(ugy, len(u) - 1, szoveg, most, ervenyes=True, szandek="kerdes", hasznalat=hasznalat,
                        kimenet={"szoveg": valasz_szoveg})
            ugy.munkamenet.utolso_mentes = iso(most)
            self.kezelo.tarolo.mentes(ugy)
            return []
        # a záró eszközhívás
        u.append({"role": "assistant", "content": valasz_szoveg or f"[{ESZKOZ}]", "idopont": iso(most),
                  "eszkozhivas": True})
        hibak = rogzites(self.v, ugy, eszkoz, most)
        self._naplo(ugy, len(u) - 1, szoveg, most, ervenyes=True, szandek="rogzites", hasznalat=hasznalat,
                    kimenet=eszkoz, hibak=hibak)
        self.kezelo.tarolo.mentes(ugy)
        return ([valasz_szoveg] if valasz_szoveg else []) + [osszefoglalo(self.v, ugy), tennivalolista(self.v, ugy)]

    @staticmethod
    def _naplo(ugy: Ugy, n: int, szoveg: str, most: datetime, **rekord) -> None:
        ugy.modell_naplo.append({"idopont": iso(most), "kulcs": f"A/{n}", "ugyfel_valasza": szoveg,
                                 "megjegyzes": None, **rekord})


def osszefoglalo(vezerlo: Vezerlo, ugy: Ugy) -> str:
    """Az 5.3 összefoglalója a keret bevezetője és záró kérdése nélkül: az „A”-ban nincs megerősítő lépés."""
    reszek = vezerlo.osszefoglalo(ugy).split("\n\n")
    return "\n\n".join(reszek[1:-1])


def tennivalolista(vezerlo: Vezerlo, ugy: Ugy) -> str:
    """Az 5.5 szövege a pótlásra hívó mondat nélkül: az „A”-ban nincs pótlás (Éva döntése, 2026-11-19)."""
    szoveg = vezerlo.tennivalolista_szovege(ugy)
    return re.sub(r"A hiányzó válaszokat itt pótolhatja:[^.]*\. ", "", szoveg)


def statisztika(ugy: Ugy) -> dict:
    """Az összehasonlításhoz: az asszisztens kérdéseinek száma (a nyitás és a záró hívás nélkül), az időtartam
    (az első és az utolsó üzenet között), a tokenek."""
    u = ugy.beszelgetes.get("a_uzenetek", [])
    kerdesek = sum(1 for x in u[1:] if x["role"] == "assistant" and not x.get("eszkozhivas"))
    idok = [datetime.fromisoformat(x["idopont"]) for x in u if x.get("idopont")]
    perc = round((max(idok) - min(idok)).total_seconds() / 60, 1) if len(idok) > 1 else 0
    return {"kerdesek": kerdesek, "perc": perc, "hivasok": len(ugy.modell_naplo)}
