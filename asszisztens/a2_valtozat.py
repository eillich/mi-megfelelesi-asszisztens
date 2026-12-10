"""Az „A2” változat: az „A” szabad beszélgetése, a lezárásnál kódbeli ellenőrzéssel (Éva döntései, 2026-12-05).

A terv: `claude/a2-terv.md` (v2). Az „A” kódja és promptja változatlan; az „A2” ezekre épül:

- **kérdés eszközzel** (`kerdes`): a modell minden kérdését a kérdésbank-azonosítóval adja; a program a kérdésbank
  válaszlehetőségeit gombként mutatja, „Nem tudom” lehetőséggel; „Nem vonatkozik” csak a 2.9-nél és az esetszintű
  kérdéseknél (D2, a D6 módosításával, 2026-12-06);
- **kötelező területek és esetek a lezárásnál** (`ellenorzes`): ha valami hiányzik, a program nem zár le, hanem a
  hiányzók listáját visszaküldi a modellnek; legfeljebb két kör, utána a hiányzó terület a tennivalólistára kerül;
- **forrásjelölés** (`elofeldolgozas`): ha az ügyfél szavai nem találhatók a beszélgetésben, az érték nem vész el,
  hanem „[levezetve: …]” jelölést kap;
- **megerősítés**: a program megmutatja az összefoglalót, „Rendben” / „Javítanék”;
- a 3.12 és a 3.13 igen válaszánál kötelező pontosítás, külön eset nélkül, mint a „B”-ben (D3).

A felület felé ugyanaz, mint az „A” és a „B” beszélgetése (`kerdes`, `valasz`, `visszaleheto`).
"""

from __future__ import annotations

import copy
import re
import tempfile
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from .a_valtozat import (
    A_ESET_MEZOK,
    A_VALLALKOZAS_MEZOK,
    AKTIV_KERDESEK,
    ESZKOZ,
    ESZKOZ_SEMA,
    VALTOZAT_KULCS,
    kerdesbank_kivonat,
    kodlistak,
    rogzites,
    tennivalolista,
)
from .adatmodell import Ugy, iso
from .beszelgetes import Fordulo
from .ertelmezo import MODELL
from .munkamenet import Munkamenetkezelo
from .tarolo import JsonTarolo
from .vezerlo import CIMKEK, ISMERETLEN_PROGRAM_NEV, Lepes, Vezerlo

PROMPT_FAJL = Path(__file__).resolve().parent.parent / "forras" / "promptok" / "a2_rendszerprompt.md"
KERDES_ESZKOZ = "kerdes"
UZENETEK = "a2_uzenetek"
ALLAPOT = "a2_allapot"          # beszelgetes / megerosites / javitas / lezarva
EREDMENY = "a2_eredmeny"        # a megerősítésre váró, előfeldolgozott eredmény
HIANYOK = "a2_hianyok"          # a két kör után is hiányzó tételek
KOR = "a2_ellenorzesi_kor"
MAX_KOR = 2                     # ennyi visszaküldés után a hiányzó tétel a tennivalólistára kerül

TERULETEK_A2 = ["2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9", "2.10"]
TERULET_VALASZOK = ["igen", "nem", "nem_tudja", "nem_vonatkozik"]
ALTALANOS = {"emberekrol_dontes": "3.12", "automatizalt_mukodes": "3.13"}
MINDIG_GOMBOK = ["Nem tudom", "Nem vonatkozik"]
# a kérdésbank eldöntendő kérdései a területieken kívül (v1.1): Igen/Nem gombbal; a 3.10.1 vagylagos, ezért nem
IGEN_NEM_KERDESEK = ["2.1", "1.5", "3.9.0", "3.9.1", "4.1", "4.2", "5.1"]
GOMB_MAX = 8

# Belső jelölés az ügyfélnek szóló szövegben (az „A2” v1, Éva jóváhagyása 2026-12-06): kérdésazonosító (például
# „2.6”, „4.3”) vagy a prompt belső fogalmai. Találatnál a program egyszer visszaküldi a kérdést a modellnek.
BELSO_AZONOSITO = re.compile(r"(?<![\d.,])[1-5]\.(?:\d{1,2}|E)(?:\.\d{1,2})?(?![\d,])")
BELSO_KIFEJEZESEK = ("nehéz eset", "mélyít", "nem kérdezem", "nem kérek iratot", "iratot nem kér",
                     "nyilvánvaló", "kérdésbank", "terület")
BELSO_ISMETLES = 1   # ennyiszer küldi vissza egy fordulóban; utána a kérdés kimegy, és a napló jelzi

# Rögzített szövegek (új ügyfélszövegek, Éva jóváhagyására a pull requestben)
RENDBEN, JAVITANEK = "Rendben", "Javítanék"
JAVITAS_KERDES = "Kérem, írja le, mit javítana."


# ---------------------------------------------------------------------------
# A rendszerprompt és az eszközök
# ---------------------------------------------------------------------------

@lru_cache(maxsize=4)
def _sablon() -> str:
    szoveg = PROMPT_FAJL.read_text(encoding="utf-8")
    return re.sub(r"<!--.*?-->", "", szoveg, count=1, flags=re.S).strip()


def rendszerprompt(bank) -> str:
    return (_sablon().replace("{KODLISTAK}", kodlistak())
            .replace("{KERDESBANK_KIVONAT}", kerdesbank_kivonat(bank)))


def _a2_sema() -> dict:
    """Az „A” `ugy_rogzitese` sémája kiegészítve: forrás minden mezőnél, területek, pontosítás a 3.12–3.13-nál."""
    sema = copy.deepcopy(ESZKOZ_SEMA)
    forras = {"type": "string", "enum": ["ugyfel", "levezetett"],
              "description": "ugyfel: az ügyfél mondta (szó szerint); levezetett: a korábbi válaszokból"}
    for m in sema["properties"]["vallalkozas"]["properties"].values():
        m["properties"]["forras"] = forras
    for mezo in ALTALANOS:
        sema["properties"]["vallalkozas"]["properties"][mezo]["properties"]["pontositas"] = {
            "type": "string", "description": "igen válasznál kötelező: melyik program, milyen döntés vagy működés"}
    eset = sema["properties"]["esetek"]["items"]["properties"]
    for m in list(eset["mezok"]["properties"].values()) + [eset["bemutatkozas"], eset["valosaghuseg"]]:
        m["properties"]["forras"] = forras
    sema["properties"]["teruletek"] = {
        "type": "object", "description": "területenként (2.2–2.9, 2.10) az ügyfél válasza",
        "properties": {t: {"type": "object", "properties": {
            "valasz": {"type": "string", "enum": TERULET_VALASZOK},
            "ugyfel_valasza": {"type": "string"}}, "required": ["valasz"]} for t in TERULETEK_A2}}
    sema["required"] = ["vallalkozas", "esetek", "teruletek"]
    return sema


A2_ESZKOZ_SEMA = _a2_sema()
KERDES_SEMA = {
    "type": "object",
    "properties": {
        "szoveg": {"type": "string", "description": "a kérdés az ügyfélnek, magázva, egy kérdés"},
        "kerdes_id": {"type": "string", "enum": AKTIV_KERDESEK,
                      "description": "a kérdésbank kérdésének azonosítója, ha ahhoz tartozik"},
        "eldontendo": {"type": "boolean",
                       "description": "igaz, ha a kérdésre igennel vagy nemmel lehet felelni; a program ilyenkor "
                                      "Igen és Nem gombot mutat"},
    },
    "required": ["szoveg"],
}
ESZKOZOK = [
    {"name": KERDES_ESZKOZ, "description": "Egy kérdés az ügyfélnek. Minden kérdést ezzel tegyél fel.",
     "input_schema": KERDES_SEMA},
    {"name": ESZKOZ, "description": "A felmérés eredményének rögzítése a beszélgetés végén (az 5.2 után). "
     "A program ellenőrzi; hiánynál a hiányzók listáját adja vissza.", "input_schema": A2_ESZKOZ_SEMA},
]


# ---------------------------------------------------------------------------
# Modellkliensek
# ---------------------------------------------------------------------------

class AnthropicA2Beszelgeto:
    """Claude API, az „A” hívásbeállításaival (`a_valtozat.AnthropicBeszelgeto`), két eszközzel."""

    def __init__(self, api_kulcs: str, modell: str = MODELL, max_tokens: int = 8000):
        import anthropic  # csak élő futásnál kell

        self.kliens = anthropic.Anthropic(api_key=api_kulcs)
        self.modell = modell
        self.max_tokens = max_tokens

    def hivas_parameterei(self, rendszer: str, uzenetek: list[dict]) -> dict:
        msgs = copy.deepcopy(uzenetek)
        if msgs:
            utolso = msgs[-1]
            if isinstance(utolso["content"], str):
                utolso["content"] = [{"type": "text", "text": utolso["content"]}]
            utolso["content"][-1]["cache_control"] = {"type": "ephemeral"}
        return dict(
            model=self.modell,
            max_tokens=self.max_tokens,
            thinking={"type": "between_tools"},
            output_config={"effort": "low"},
            system=[{"type": "text", "text": rendszer, "cache_control": {"type": "ephemeral"}}],
            tools=ESZKOZOK,
            tool_choice={"type": "auto"},
            messages=msgs,
        )

    def beszel(self, rendszer: str, uzenetek: list[dict]) -> tuple[list[dict], dict]:
        valasz = self.kliens.messages.create(**self.hivas_parameterei(rendszer, uzenetek))
        blokkok = []
        for b in valasz.content:
            if b.type == "text" and b.text.strip():
                blokkok.append({"type": "text", "text": b.text})
            elif b.type == "tool_use":
                blokkok.append({"type": "tool_use", "id": b.id, "name": b.name, "input": dict(b.input)})
        u = valasz.usage
        hasznalat = {"modell": self.modell, "bemenet": u.input_tokens, "kimenet": u.output_tokens,
                     "gyorsitotar_olvasas": getattr(u, "cache_read_input_tokens", 0) or 0,
                     "gyorsitotar_iras": getattr(u, "cache_creation_input_tokens", 0) or 0}
        return blokkok, hasznalat


class RogzitettA2Beszelgeto:
    """Tesztekhez: előre megadott modellválaszok sorban. Egy elem: szöveg; {"kerdes": "...", "id": "1.3"} (és
    választhatóan "elotte": a kérdés előtti szöveges rész, "eldontendo": True);
    {"eszkoz": {...}} (záró eszközhívás); vagy kivétel."""

    def __init__(self, valaszok: list):
        self.valaszok = list(valaszok)
        self.hivasok: list[dict] = []
        self._n = 0

    def beszel(self, rendszer: str, uzenetek: list[dict]) -> tuple[list[dict], dict]:
        self.hivasok.append({"rendszer": rendszer, "uzenetek": copy.deepcopy(uzenetek)})
        v = self.valaszok.pop(0)
        if isinstance(v, Exception):
            raise v
        self._n += 1
        if isinstance(v, str):
            blokkok = [{"type": "text", "text": v}] if v else []
        elif "kerdes" in v:
            inp = {"szoveg": v["kerdes"], **({"kerdes_id": v["id"]} if v.get("id") else {}),
                   **({"eldontendo": True} if v.get("eldontendo") else {})}
            blokkok = [{"type": "text", "text": v["elotte"]}] if v.get("elotte") else []   # szöveges rész
            blokkok.append({"type": "tool_use", "id": f"t{self._n}", "name": KERDES_ESZKOZ, "input": inp})
        else:
            blokkok = [{"type": "tool_use", "id": f"t{self._n}", "name": ESZKOZ, "input": v["eszkoz"]}]
        return blokkok, {"modell": "rogzitett", "bemenet": 0, "kimenet": 0,
                         "gyorsitotar_olvasas": 0, "gyorsitotar_iras": 0}


# ---------------------------------------------------------------------------
# Gombok a kérdésbank válaszlehetőségeiből
# ---------------------------------------------------------------------------

def nem_vonatkozhat(kerdes_id: str | None) -> bool:
    """A „Nem vonatkozik” csak ott, ahol a záró ellenőrzés elfogadja: a 2.9-nél és az esetszintű kérdéseknél
    (2.E, 3.x a két általános kérdés nélkül, 4.3). Éva döntése (D6, 2026-12-06), a D2 módosítása."""
    k = kerdes_id or ""
    return k == "2.9" or k.startswith(("2.E", "4.3")) or (k.startswith("3.") and k not in ALTALANOS.values())


def belso_jeloles(szoveg: str) -> list[str]:
    """Az ügyfélnek szóló szövegben talált belső jelölések (üres lista, ha nincs)."""
    talalat = [m.group(0) for m in BELSO_AZONOSITO.finditer(szoveg)]
    kis = szoveg.casefold()
    return talalat + [k for k in BELSO_KIFEJEZESEK if k in kis]


def gombok(bank, kerdes_id: str | None, eldontendo: bool = False) -> list[str]:
    """A kérdésbank válaszlehetőségei gombként (a feliratok szó szerint, a kódok és a zárójeles megjegyzések
    nélkül), és mindig „Nem tudom”; „Nem vonatkozik” csak ott, ahol elfogadható (`nem_vonatkozhat`). Túl sok vagy
    nem bontható lehetőségnél csak ezek."""
    lehetosegek: list[str] = []
    try:
        szoveg = bank.kerdes(kerdes_id).valaszlehetosegek if kerdes_id else None
    except (KeyError, ValueError):
        szoveg = None
    cimkek = next((c for kid, c in CIMKEK.values() if kid == kerdes_id), None)
    if kerdes_id in TERULETEK_A2 or kerdes_id in IGEN_NEM_KERDESEK or (eldontendo and not cimkek and not szoveg):
        # területi és egyéb eldöntendő kérdés (v1.1, T19-A2: Éva 1. jegyzete), egységesen nagybetűvel
        lehetosegek = ["Igen", "Nem"]
    elif cimkek:   # zárt kérdés: ugyanazok a feliratok, mint a „B” gombjain
        lehetosegek = [re.sub(r"\s*\([^)]*\)", "", felirat).strip() for felirat, _ in cimkek]
    elif szoveg:
        szoveg = re.sub(r"\([^)]*\)", "", szoveg)
        if "→" in szoveg:
            reszek = [r.split("→")[0] for r in re.split(r"[;\n]", szoveg) if "→" in r]
        else:
            reszek = szoveg.split(" / ")
        for r in reszek:
            r = r.strip().lstrip("-").strip()
            r = r if "→" in szoveg else r.rstrip(".").strip()
            if r:
                lehetosegek.append(r[:1].upper() + r[1:])
        if len(lehetosegek) > GOMB_MAX or any(len(x) > 60 for x in lehetosegek):
            lehetosegek = []
    for g in MINDIG_GOMBOK:
        if g == "Nem vonatkozik" and not nem_vonatkozhat(kerdes_id):
            continue
        if g.casefold() not in [x.casefold() for x in lehetosegek]:
            lehetosegek.append(g)
    return lehetosegek


# ---------------------------------------------------------------------------
# Előfeldolgozás (forrásjelölés) és ellenőrzés
# ---------------------------------------------------------------------------

def _norm(s: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", s.casefold()).split())


def elofeldolgozas(adat: dict, ugyfel_szovegek: list[str]) -> tuple[dict, list[str]]:
    """A forrásjelölés ellenőrzése és az „A” átalakítója számára elfogadható alak. Visszaad: az új eredmény és a
    modellnaplóba kerülő megjegyzések."""
    adat = copy.deepcopy(adat)
    osszes = _norm(" ".join(ugyfel_szovegek))
    naplo: list[str] = []

    def mezo(hely: str, v: Any) -> None:
        if not isinstance(v, dict) or v.get("allapot") == "nem_tudja":
            return
        uv = str(v.get("ugyfel_valasza") or "").strip()
        if uv.startswith("[levezetve"):
            return
        if v.get("forras") == "levezetett":
            v["ugyfel_valasza"] = f"[levezetve: {uv}]" if uv else "[levezetve]"
            return
        if uv and _norm(uv) not in osszes:
            v["ugyfel_valasza"] = f"[levezetve: {uv}]"
            naplo.append(f"{hely}: az ügyfél szavai nem találhatók a beszélgetésben, levezetettként rögzítve: „{uv}”")

    for nev, v in (adat.get("vallalkozas") or {}).items():
        mezo(f"vállalkozás/{nev}", v)
        if nev in ALTALANOS and isinstance(v, dict) and str(v.get("pontositas") or "").strip():
            v["ugyfel_valasza"] = f"{v.get('ugyfel_valasza') or ''} | [{ALTALANOS[nev]}] {v['pontositas'].strip()}"
    for i, e in enumerate(adat.get("esetek") or [], start=1):
        if not isinstance(e, dict):
            continue
        mezok = e.get("mezok") or {}
        for kulcsszo in ("bemutatkozas", "valosaghuseg"):   # ELO-8: a bemutatkozás a mezők között érkezett
            if kulcsszo in mezok and kulcsszo not in e:
                e[kulcsszo] = mezok.pop(kulcsszo)
        for nev, v in mezok.items():
            mezo(f"eset {i}/{nev}", v)
        for kulcsszo in ("bemutatkozas", "valosaghuseg"):
            mezo(f"eset {i}/{kulcsszo}", e.get(kulcsszo))
    return adat, naplo


def _igen(v: dict | None) -> bool:
    if not isinstance(v, dict):
        return False
    return _norm(str(v.get("ertek") or v.get("ugyfel_valasza") or "")).startswith("igen")


def ellenorzes(adat: dict) -> list[str]:
    """A kizáró szempontok kódbeli ellenőrzése a lezárás előtt (az „A2” terv 3.1 pontja). Visszaad: a hiányzó
    tételek, a modellnek szóló mondatokkal; üres lista, ha minden megvan."""
    hianyok: list[str] = []
    v = adat.get("vallalkozas") or {}
    letszam = (v.get("letszam_sav") or {}).get("ertek")
    teruletek = adat.get("teruletek") or {}
    esetek = [e for e in adat.get("esetek") or [] if isinstance(e, dict)]

    for t in TERULETEK_A2:
        if t == "2.6" and letszam == "1":
            continue
        a = teruletek.get(t) if isinstance(teruletek.get(t), dict) else None
        if not a or a.get("valasz") not in TERULET_VALASZOK:
            hianyok.append(f"{t}: a terület kérdése nem hangzott el, vagy nincs rögzítve a válasz")
            continue
        if a["valasz"] == "nem_vonatkozik" and t != "2.9":
            hianyok.append(f"{t}: „nem vonatkozik” csak a 2.9-nél adható; kérdezd meg a területet")
        if a["valasz"] == "igen":
            if t == "2.10":
                if not any(e.get("hasznalat_allapota") == "tervezett" for e in esetek):
                    hianyok.append("2.10: igen volt a válasz, de nincs tervezett eset")
            elif not any(e.get("terulet") == t for e in esetek):
                hianyok.append(f"{t}: igen volt a válasz, de nincs eset ezzel a területtel")

    lattam: set[tuple[str, str]] = set()
    for i, e in enumerate(esetek, start=1):
        nev = str(e.get("eszkoz_neve") or "").strip()
        cel = (e.get("mezok") or {}).get("felhasznalasi_cel")
        if not isinstance(cel, dict) or (cel.get("allapot") != "nem_tudja"
                                         and not str(cel.get("ertek") or cel.get("ugyfel_valasza") or "").strip()):
            hianyok.append(f"{i}. eset ({nev or 'névtelen'}): hiányzik a cél (ha az ügyfél nem tudja: nem_tudja)")
        elif cel.get("allapot") != "nem_tudja":
            kulcs = (_norm(nev), _norm(str(cel.get("ertek") or cel.get("ugyfel_valasza") or "")))
            if kulcs in lattam:
                hianyok.append(f"{i}. eset ({nev}): ugyanez a program ugyanerre a célra kétszer szerepel; vond össze")
            lattam.add(kulcs)
        if e.get("hasznalat_allapota", "jelenlegi") == "jelenlegi" and e.get("terulet") not in TERULETEK_A2[:-1] + ["2.1"]:
            # a jelzések (J1–J3) a területhez kötöttek; a záró kérdésnél előkerült programnak is kell (ELO-próbák,
            # 2026-12-06: a „B”-ben a terület nélküli HR-programnál elmaradt a J1)
            hianyok.append(f"{i}. eset ({nev or 'névtelen'}): hiányzik a terület (2.1–2.9): az, amelyikhez a program "
                           "tartozik, akkor is, ha később került elő (például jelentkezők rangsorolása: 2.6)")
        kozv = (e.get("mezok") or {}).get("kozvetlen_interakcio")
        if (e.get("terulet") == "2.4" and e.get("hasznalat_allapota", "jelenlegi") == "jelenlegi"
                and not (isinstance(kozv, dict) and (kozv.get("allapot") == "nem_tudja"
                                                     or str(kozv.get("ertek") or "").strip()))):
            # v1.1 (Éva, 2026-12-06, 17:44): enélkül egy ügyfélszolgálati csevegőnél elmaradhat a J4
            hianyok.append(f"{i}. eset ({nev or 'névtelen'}): hiányzik, hogy kívülállók közvetlenül beszélgetnek-e "
                           "a programmal (kozvetlen_interakcio; ha az ügyfél nem tudja: nem_tudja)")
        if (e.get("ismert_szolgaltato") is True and e.get("hasznalat_allapota", "jelenlegi") == "jelenlegi"
                and not isinstance((e.get("mezok") or {}).get("elofizetesi_konstrukcio"), dict)):
            hianyok.append(f"{i}. eset ({nev}): hiányzik az előfizetési csomag (ha az ügyfél nem tudja: nem_tudja)")

    if any(e.get("hasznalat_allapota", "jelenlegi") == "jelenlegi" for e in esetek):
        for mezo, kid in ALTALANOS.items():
            m = v.get(mezo)
            if not isinstance(m, dict):
                hianyok.append(f"{kid}: a kérdés nem hangzott el, vagy nincs rögzítve a válasz")
            elif _igen(m) and not str(m.get("pontositas") or "").strip():
                hianyok.append(f"{kid}: igen volt a válasz; hiányzik a pontosítás (melyik program, mi a döntés "
                               "vagy működés)")
    return hianyok


# ---------------------------------------------------------------------------
# A beszélgetés
# ---------------------------------------------------------------------------

class A2Beszelgetes:
    """A felület felé ugyanaz, mint az „A” és a „B” beszélgetése. Az üzenetek az API szerkezetében, az ügyben
    mentve (`ugy.beszelgetes["a2_uzenetek"]`), így a beszélgetés megszakítás után folytatható."""

    valtozat = "A2"

    def __init__(self, vezerlo: Vezerlo, kliens):
        self.v = vezerlo
        self.kezelo = vezerlo.kezelo
        self.kliens = kliens
        self.bank = vezerlo.bank

    # --- állapot -------------------------------------------------------------------

    @staticmethod
    def uzenetek(ugy: Ugy) -> list[dict]:
        return ugy.beszelgetes.setdefault(UZENETEK, [])

    @staticmethod
    def allapot(ugy: Ugy) -> str:
        return ugy.beszelgetes.get(ALLAPOT, "beszelgetes")

    def nyitas(self) -> str:
        return self.bank.szoveg("nyitas").szoveg.strip()

    @staticmethod
    def _fuggo_eszkoz(u: list[dict]) -> dict | None:
        """Az utolsó asszisztensüzenet válaszra váró eszközhívása (kérdés vagy rögzítés)."""
        if u and u[-1]["role"] == "assistant" and isinstance(u[-1]["content"], list):
            return next((b for b in reversed(u[-1]["content"]) if b.get("type") == "tool_use"), None)
        return None

    @staticmethod
    def ugyfel_szovegek(ugy: Ugy) -> list[str]:
        return [x["ugyfel_szoveg"] for x in ugy.beszelgetes.get(UZENETEK, []) if x.get("ugyfel_szoveg")]

    # --- a felület felé --------------------------------------------------------------

    def kerdes(self, ugy: Ugy, most: datetime) -> Fordulo:
        u = self.uzenetek(ugy)
        allapot = self.allapot(ugy)
        if ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas"):
            return Fordulo([], Lepes("A2/vege", "vege"), vege=True)
        if not u:
            return Fordulo([self.nyitas()], Lepes("A2/0", "nyitas"), ["Kezdhetjük"])
        if allapot == "megerosites":
            return Fordulo([self.elonezet(ugy, most)], Lepes(f"A2/{len(u)}/megerosites", "a2_megerosites"),
                           [RENDBEN, JAVITANEK])
        if allapot == "javitas":
            return Fordulo([JAVITAS_KERDES], Lepes(f"A2/{len(u)}/javitas", "a2_javitas"))
        utolso = u[-1] if u[-1]["role"] == "assistant" else None
        szoveg = utolso.get("megjelenites", "") if utolso else ""
        kid = utolso.get("kerdes_id") if utolso else None
        return Fordulo([szoveg], Lepes(f"A2/{len(u)}", "a_kerdes", kerdes_id=kid),
                       gombok(self.bank, kid, bool(utolso.get("eldontendo")))
                       if utolso and utolso.get("kerdes_eszkoz") else [])

    def visszaleheto(self, ugy: Ugy) -> bool:
        return False   # nincs visszalépés (fejlesztési irány)

    def valasz(self, ugy: Ugy, szoveg: str, most: datetime) -> list[str]:
        """Az ügyfél válasza (vagy gombja). Visszaad: a felületen azonnal megjelenő üzenetek (a lezárás után a
        tennivalólista); a következő kérdést a `kerdes` adja."""
        ugy.beszelgetes[VALTOZAT_KULCS] = "A2"
        u = self.uzenetek(ugy)
        allapot = self.allapot(ugy)
        if not u:
            u.append({"role": "user", "content": "[A beszélgetés kezdete. A program elmondta a nyitószöveget.]",
                      "idopont": iso(most), "rendszer": True})
            u.append({"role": "assistant", "content": self.nyitas(), "idopont": iso(most), "megjelenites":
                      self.nyitas()})

        if allapot == "megerosites" and _norm(szoveg) == _norm(RENDBEN):   # gomb vagy begépelve („rendben”)
            return self._lezaras(ugy, most)
        if allapot == "megerosites" and szoveg == JAVITANEK:
            ugy.beszelgetes[ALLAPOT] = "javitas"
            self.kezelo.tarolo.mentes(ugy)
            return []
        fuggo = self._fuggo_eszkoz(u)
        if allapot in ("megerosites", "javitas") and fuggo:
            tartalom = (f"Az ügyfél az összefoglalót javítani szeretné: „{szoveg}”. Ha kell, kérdezz rá a `kerdes` "
                        "eszközzel, majd hívd meg újra az `ugy_rogzitese` eszközt a teljes, javított eredménnyel.")
            u.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": fuggo["id"],
                                                   "content": tartalom}],
                      "idopont": iso(most), "ugyfel_szoveg": szoveg})
            ugy.beszelgetes[ALLAPOT] = "beszelgetes"
            ugy.beszelgetes[KOR] = 0
        elif fuggo:
            u.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": fuggo["id"],
                                                   "content": szoveg}],
                      "idopont": iso(most), "ugyfel_szoveg": szoveg})
        else:
            u.append({"role": "user", "content": szoveg, "idopont": iso(most), "ugyfel_szoveg": szoveg})
        return self._modell_kor(ugy, szoveg, most)

    # --- belső lépések ---------------------------------------------------------------

    @staticmethod
    def api_uzenetek(u: list[dict]) -> list[dict]:
        return [{"role": x["role"], "content": copy.deepcopy(x["content"])} for x in u]

    def _hivas(self, ugy: Ugy, u: list[dict], szoveg: str, most: datetime) -> tuple[list[dict], dict | None]:
        hiba = None
        for _ in range(2):   # technikai hibánál egy újrapróbálás, mint az „A”-ban
            try:
                blokkok, hasznalat = self.kliens.beszel(rendszerprompt(self.bank), self.api_uzenetek(u))
            except Exception as h:   # noqa: BLE001
                hiba, blokkok, hasznalat = h, [], None
            if blokkok:
                return blokkok, hasznalat
        self._naplo(ugy, len(u), szoveg, most, ervenyes=False, szandek=None, hasznalat=hasznalat,
                    hibak=[f"modellhívás (2 kísérlet): {hiba or 'nincs válasz'}"])
        raise RuntimeError("a modell nem adott választ")

    def _modell_kor(self, ugy: Ugy, szoveg: str, most: datetime) -> list[str]:
        u = self.uzenetek(ugy)
        visszakuldve = 0
        for _ in range(MAX_KOR + 2 + BELSO_ISMETLES):
            try:
                blokkok, hasznalat = self._hivas(ugy, u, szoveg, most)
            except RuntimeError:
                u.pop()   # a válasz nem rögzül; az ügyfél újra elküldheti
                self.kezelo.tarolo.mentes(ugy)
                raise
            szovegek = [b["text"].strip() for b in blokkok if b["type"] == "text" and b["text"].strip()]
            eszkozok = [b for b in blokkok if b["type"] == "tool_use"]
            kerdes = next((b for b in eszkozok if b["name"] == KERDES_ESZKOZ), None)
            rogzit = next((b for b in eszkozok if b["name"] == ESZKOZ), None)
            uzenet: dict[str, Any] = {"role": "assistant", "content": blokkok, "idopont": iso(most)}
            if kerdes:
                # v1.1 (T19-A2): a kérdés melletti szöveges rész (a modell gondolatmenete) nem jut az ügyfélhez,
                # csak a naplóba; a 10. szabály szerint ilyen szöveg nem is járna
                uzenet.update(kerdes_eszkoz=True, kerdes_id=kerdes["input"].get("kerdes_id"),
                              eldontendo=bool(kerdes["input"].get("eldontendo")),
                              megjelenites=str(kerdes["input"].get("szoveg") or "").strip())
                if szovegek:
                    uzenet["rejtett_szoveg"] = "\n\n".join(szovegek)
            else:
                uzenet["megjelenites"] = "\n\n".join(szovegek)
            u.append(uzenet)
            jeloles = belso_jeloles(uzenet["megjelenites"]) if rogzit is None else []
            if kerdes and jeloles and visszakuldve < BELSO_ISMETLES:
                visszakuldve += 1
                self._naplo(ugy, len(u) - 1, szoveg, most, ervenyes=False, szandek="kerdes", hasznalat=hasznalat,
                            kimenet={"szoveg": uzenet["megjelenites"]}, hibak=[f"belső jelölés: {jeloles}"])
                uzenet["megjelenites"] = ""   # az ügyfél nem látja
                uzenet["visszakuldve"] = True
                u.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": kerdes["id"],
                          "is_error": True, "content": "A kérdés nem ment ki, mert belső jelölést tartalmaz: "
                          + ", ".join(f"„{j}”" for j in jeloles) + ". Tedd fel újra a `kerdes` eszközzel: csak a "
                          "kérdés, indoklás és a beszélgetés menetére utaló mondat nélkül."}],
                          "idopont": iso(most), "rendszer": True})
                continue
            if rogzit is None:
                kimenet = {"szoveg": uzenet["megjelenites"], "kerdes_id": uzenet.get("kerdes_id")}
                if uzenet.get("rejtett_szoveg"):
                    kimenet["rejtett_szoveg"] = uzenet["rejtett_szoveg"]
                self._naplo(ugy, len(u) - 1, szoveg, most, ervenyes=True, szandek="kerdes", hasznalat=hasznalat,
                            kimenet=kimenet, hibak=[f"belső jelölés maradt: {jeloles}"] if jeloles else [])
                ugy.munkamenet.utolso_mentes = iso(most)
                self.kezelo.tarolo.mentes(ugy)
                return []
            # a záró eszközhívás: előfeldolgozás és ellenőrzés
            eredmeny, megjegyzesek = elofeldolgozas(rogzit["input"], self.ugyfel_szovegek(ugy))
            hianyok = ellenorzes(eredmeny)
            if not hianyok:
                hianyok = self.iratellenorzes(ugy, eredmeny, most)
            kor = ugy.beszelgetes.get(KOR, 0)
            self._naplo(ugy, len(u) - 1, szoveg, most, ervenyes=True, szandek="rogzites", hasznalat=hasznalat,
                        kimenet=rogzit["input"], hibak=megjegyzesek + [f"hiány: {h}" for h in hianyok])
            if hianyok and kor < MAX_KOR:
                ugy.beszelgetes[KOR] = kor + 1
                u.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": rogzit["id"],
                          "is_error": True, "content": "Az eredmény hiányos, ezért nem zártam le. Kérdezz rá "
                          "egyenként a `kerdes` eszközzel, majd hívd meg újra az eszközt a teljes eredménnyel:\n- "
                          + "\n- ".join(hianyok)}], "idopont": iso(most), "rendszer": True})
                continue
            ugy.beszelgetes[EREDMENY] = eredmeny
            ugy.beszelgetes[HIANYOK] = hianyok
            ugy.beszelgetes[ALLAPOT] = "megerosites"
            self.kezelo.tarolo.mentes(ugy)
            return []
        raise RuntimeError("a modell nem zárta le a kört")   # pragma: no cover – védőkorlát

    def iratellenorzes(self, ugy: Ugy, eredmeny: dict, most: datetime) -> list[str]:
        """A kötelező esetiratok a „B” szabályaival (`Vezerlo._eset_iratai`), ideiglenes másolaton: ha egy irat
        állapota nincs rögzítve, hiány. Ismeretlen nevű programnál nincs iratkérés (előbb a programot kell
        megtudni). Az „A2” v1 (Éva jóváhagyása, 2026-12-06): a T10-A2-ben a HR-programhoz nem kért iratot."""
        hianyok: list[str] = []
        with tempfile.TemporaryDirectory() as mappa:
            kezelo = Munkamenetkezelo(JsonTarolo(Path(mappa)), self.kezelo.naptar)
            v = Vezerlo(kezelo, self.bank, self.v.iroda_email)
            masolat = copy.deepcopy(ugy)
            kezelo.tarolo.mentes(masolat)
            rogzites(v, masolat, eredmeny, most, lezar=False)
            for n, eset in enumerate(masolat.esetek, start=1):
                nev = (eset.mezok["eszkoz_neve"].ertek or "").strip()
                if eset.hasznalat_allapota != "jelenlegi" or nev.casefold().startswith(ISMERETLEN_PROGRAM_NEV):
                    continue
                lepes = v._eset_iratai(masolat, eset)
                if lepes is None:
                    continue
                rogzitett = {i.get("megnevezes") for i in masolat.lepesek.get(f"{eset.eset_id}/4.3", {}).get("iratok", [])}
                hiany = [irat for irat, _ in lepes.extra["iratok"] if irat not in rogzitett]
                if hiany:
                    hianyok.append(f"{n}. eset ({nev}): kérdezd meg, megvan-e: " + "; ".join(hiany)
                                   + " (megvan: atadando; nincs: nincs; nem tudja: nem_tudja)")
        return hianyok

    def elonezet(self, ugy: Ugy, most: datetime) -> str:
        """Az összefoglaló a megerősítéshez: a megerősítésre váró eredmény egy ideiglenes másolaton, hogy az ügy
        csak a „Rendben” után változzon."""
        with tempfile.TemporaryDirectory() as mappa:
            kezelo = Munkamenetkezelo(JsonTarolo(Path(mappa)), self.kezelo.naptar)
            v = Vezerlo(kezelo, self.bank, self.v.iroda_email)
            masolat = copy.deepcopy(ugy)
            kezelo.tarolo.mentes(masolat)
            rogzites(v, masolat, ugy.beszelgetes.get(EREDMENY) or {}, most, lezar=False)
            return v.osszefoglalo(masolat)

    def _lezaras(self, ugy: Ugy, most: datetime) -> list[str]:
        eredmeny = ugy.beszelgetes.get(EREDMENY) or {}
        hibak = rogzites(self.v, ugy, eredmeny, most, lezar=False)
        self._teruletek(ugy, eredmeny, ugy.beszelgetes.get(HIANYOK) or [], most)
        self.kezelo.osszefoglalo_megerositese(ugy, True, most)
        self.kezelo.lezaras(ugy, most)
        ugy.beszelgetes[ALLAPOT] = "lezarva"
        u = self.uzenetek(ugy)
        fuggo = self._fuggo_eszkoz(u)
        if fuggo:   # az API-előzmény teljes maradjon (a záró eszközhívásra is van válasz)
            u.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": fuggo["id"],
                      "content": "Rögzítve, az ügyfél megerősítette."}], "idopont": iso(most),
                      "ugyfel_szoveg": RENDBEN})
        self._naplo(ugy, len(u), RENDBEN, most, ervenyes=True, szandek="lezaras", hasznalat={}, hibak=hibak,
                    megjegyzes="gomb, modellhívás nélkül")
        self.kezelo.tarolo.mentes(ugy)
        return [tennivalolista(self.v, ugy)]

    def _teruletek(self, ugy: Ugy, eredmeny: dict, hianyok: list[str], most: datetime) -> None:
        """A területi válaszok a lépésnaplóba; a „nem tudom” és a két kör után is hiányzó terület „nem_tudja”
        állapotú lépés, így a meglévő kód a tennivalólistára és a munkaanyagba teszi (a kérdésbank kérdésével)."""
        teruletek = eredmeny.get("teruletek") or {}
        letszam = ((eredmeny.get("vallalkozas") or {}).get("letszam_sav") or {}).get("ertek")
        for t in TERULETEK_A2:
            if t == "2.6" and letszam == "1":
                continue
            a = teruletek.get(t) if isinstance(teruletek.get(t), dict) else {}
            valasz = a.get("valasz")
            if valasz in ("igen", "nem", "nem_vonatkozik"):
                rekord = {"kerdes_id": t, "modul": 2, "allapot": "megvalaszolt",
                          "ertek": "nem" if valasz == "nem_vonatkozik" else valasz,
                          "ugyfel_valasza": a.get("ugyfel_valasza") or valasz}
            else:
                rekord = {"kerdes_id": t, "modul": 2, "allapot": "nem_tudja",
                          "ugyfel_valasza": a.get("ugyfel_valasza") or (
                              "nem tudom" if valasz == "nem_tudja" else "[nem kérdeztük]")}
            self.kezelo.lepes(ugy, f"A2/{t}", rekord, most)

    @staticmethod
    def _naplo(ugy: Ugy, n: int, szoveg: str, most: datetime, **rekord) -> None:
        rekord.setdefault("megjegyzes", None)
        ugy.modell_naplo.append({"idopont": iso(most), "kulcs": f"A2/{n}", "ugyfel_valasza": szoveg, **rekord})


def statisztika(ugy: Ugy) -> dict:
    """Az összehasonlításhoz, mint az „A”-ban: a kérdések száma (a nyitás nélkül), az időtartam, a hívások."""
    u = ugy.beszelgetes.get(UZENETEK, [])
    kerdesek = sum(1 for x in u[2:] if x["role"] == "assistant" and x.get("megjelenites"))
    idok = [datetime.fromisoformat(x["idopont"]) for x in u if x.get("idopont")]
    perc = round((max(idok) - min(idok)).total_seconds() / 60, 1) if len(idok) > 1 else 0
    return {"kerdesek": kerdesek, "perc": perc, "hivasok": sum(1 for n in ugy.modell_naplo if n.get("hasznalat"))}
