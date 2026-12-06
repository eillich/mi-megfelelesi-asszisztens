"""Az ügyvédi munkaanyag (5. mérföldkő; `kimenetek.md`, 2. pont) és a jelzéskatalógus.

A munkaanyag modell nélkül, a mentett adatokból készül. A jelzések rögzített szabályokból jönnek
(Éva döntése, 2026-11-19: szabálykatalógus, „A” megoldás): minden szabálynak rögzített szövege és
jogszabályhelye van, és a jelzés csak a vizsgálandó körülményt nevezi meg, minősítést nem állít.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from .adatmodell import Eset, Ugy
from .vezerlo import Vezerlo, cimke, olvashato

# --- jelzéskatalógus ------------------------------------------------------------------------------


@dataclass
class Jelzes:
    azon: str
    szoveg: str
    hely: str
    indok: str


def _ertekek(eset: Eset, mezo: str) -> list:
    e = eset.mezok[mezo].ertek
    return e if isinstance(e, list) else ([e] if e else [])


def _bizonytalan(eset: Eset, mezo: str) -> bool:
    return eset.mezok[mezo].allapot == "nem_tudja"


def _dontes(eset: Eset) -> bool:
    """Emberekről szóló döntést befolyásol, vagy ez nem tisztázott."""
    return eset.mezok["szemelyekrol_szolo_dontes"].ertek in ("igen", "reszben") or _bizonytalan(
        eset, "szemelyekrol_szolo_dontes")


def _szo(eset: Eset, mezo: str) -> str:
    """Az ügyfél szavai a technikai jelölések nélkül ([levezetve …], [megerősítés], [3.9.1] stb.)."""
    s = re.sub(r"\[[^\]]*\]\s*", "", olvashato(eset.mezok[mezo].ugyfel_valasza or ""))
    return re.sub(r"\s*(/|–|;)\s*$", "", re.sub(r"^\s*(/|–|;)\s*", "", s)).strip()


def _cel(eset: Eset) -> str:
    return str(eset.mezok["felhasznalasi_cel"].ertek or _szo(eset, "felhasznalasi_cel"))


# Esetszintű szabályok: azonosító, feltétel, jelzés szövege, jogszabályhely, indok (a mezőkből).
ESET_SZABALYOK: list[tuple[str, Callable[[Ugy, Eset, set], bool], str, str, Callable[[Eset], str]]] = [
    ("J1",
     lambda u, e, t: "2.6" in t or (
         _dontes(e) and set(_ertekek(e, "erintett_szemelyek")) & {"munkavallalok", "allaspalyazok"}),
     "Foglalkoztatással összefüggő döntést támogathat (toborzás, értékelés, feladatkiosztás) – "
     "a nagy kockázatú besorolás vizsgálandó",
     "6. cikk (2), III. melléklet 4. pont",
     lambda e: f"cél: {_cel(e)}; döntés emberekről: {_szo(e, 'szemelyekrol_szolo_dontes') or '–'}"),
    ("J2",
     lambda u, e, t: "2.8" in t,
     "Ügyfelek fizetőképességét vagy feltételeit érintő döntést támogathat – a hitelképesség-értékelés "
     "(nagy kockázat) vizsgálandó",
     "III. melléklet 5. pont b)",
     lambda e: f"cél: {_cel(e)}"),
    ("J3",
     lambda u, e, t: "2.7" in t or set(_ertekek(e, "elemzes_alapja")) & {"hang", "kep_video"}
     or (f"{e.eset_id}/nehez_eset" in u.lepesek and not t & {"2.6", "2.8"}),
     "Emberekről szóló elemzés vagy megfigyelés – az ügyvéd külön tisztázza: biometrikus azonosítás, "
     "kategorizálás, érzelemfelismerés (munkahelyen tiltott), nagy kockázat",
     "5. cikk (1) f), 6. cikk (2), III. melléklet 1. és 4. pont",
     lambda e: f"cél: {_cel(e)}; az elemzés alapja: {_szo(e, 'elemzes_alapja') or 'a részleteket nem kérdeztük'}"),
    ("J4",
     lambda u, e, t: e.mezok["kozvetlen_interakcio"].ertek == "igen",
     "Kívülállók közvetlenül a programmal kommunikálnak – ellenőrizendő, hogy a program tájékoztat-e "
     "arról, hogy nem emberrel beszélnek",
     "50. cikk (1)",
     lambda e: f"az ügyfél válasza: {_szo(e, 'kozvetlen_interakcio') or '–'}"),
    ("J5",
     lambda u, e, t: set(_ertekek(e, "generalt_tartalom")) & {"kep", "hang", "video"}
     and set(_ertekek(e, "kimenet_felhasznalasa")) & {"ugyfelnek", "nyilvanos"},
     "Generált kép, hang vagy videó jut kívülállóhoz – ha valósághű, a mesterségesen előállított "
     "tartalom közlése (deepfake) vizsgálandó",
     "50. cikk (4), 3. cikk 60. pont",
     lambda e: f"az ügyfél válasza: {_szo(e, 'generalt_tartalom') or '–'}"),
    ("J6",
     lambda u, e, t: e.mezok["hozzaferes_modja"].ertek == "sajat_fejlesztes_api",
     "Saját vagy megrendelt fejlesztés – a szolgáltatói szerep vizsgálandó",
     "3. cikk 3. pont",
     lambda e: f"fejlesztő: {_szo(e, 'fejleszto') or '–'}; alapmodell: {_szo(e, 'alapmodell_szolgaltato') or '–'}"),
]

NAGY_KOCKAZAT_VIZSGALANDO = {"J1", "J2", "J3"}


def eset_jelzesei(vezerlo: Vezerlo, ugy: Ugy, eset: Eset) -> list[Jelzes]:
    if eset.hasznalat_allapota == "tervezett":
        return [Jelzes("J8", "Tervezett bevezetés – a besorolást és a kötelezettségeket a bevezetés előtt "
                             "kell felmérni", "6. cikk, 50. cikk",
                       f"cél: {_cel(eset)}; állapot: "
                       f"{cimke('bevezetes_allapota', eset.mezok['bevezetes_allapota'].ertek) if eset.mezok['bevezetes_allapota'].ertek else '–'}; "
                       f"időpont: {_szo(eset, 'tervezett_idopont') or '–'}")]
    teruletek = vezerlo.eset_teruletei(ugy, eset)
    return [Jelzes(azon, szoveg, hely, indok(eset)) for azon, felt, szoveg, hely, indok in ESET_SZABALYOK
            if felt(ugy, eset, teruletek)]


NEMLEGES = re.compile(r"^\W*(nem|nincs|semmi\w*|még nem|még semmi\w*)\b", re.IGNORECASE)


def nemleges(ertek) -> bool:
    """Üres vagy nemleges szabad szöveges válasz („Nem, még semmit.”, „Nincs ilyen.”, „Nem történt intézkedés”).
    Az „A2” és a „B” a 4.1-nél gyakran a teljes mondatot rögzíti, nem a „nem” kódot (élő próbák, 2026-12-06)."""
    return not str(ertek or "").strip() or bool(NEMLEGES.match(str(ertek).strip()))


def vallalkozas_jelzesei(ugy: Ugy) -> list[Jelzes]:
    if not any(e.hasznalat_allapota == "jelenlegi" for e in ugy.esetek):
        return []
    m = ugy.mezok["korabbi_intezkedes"]
    if m.allapot == "megvalaszolt" and not nemleges(m.ertek):
        return [Jelzes("V1", "MI-jártasság: a meglévő intézkedés elégségessége vizsgálandó", "4. cikk",
                       f"korábbi intézkedés: {olvashato(m.ugyfel_valasza or '')}")]
    return [Jelzes("V1", "MI-jártasság biztosítása; korábbi intézkedés nincs vagy nem ismert", "4. cikk",
                   f"korábbi intézkedés: {olvashato(m.ugyfel_valasza or '') or '–'}")]


def _igen(m) -> bool:
    return m.allapot == "megvalaszolt" and not olvashato(m.ugyfel_valasza or "").strip().lower().startswith(("nem", "nincs"))


def altalanos_jelzesek(ugy: Ugy) -> list[Jelzes]:
    """A két általános kérdés (3.12, 3.13; Éva döntése, 2026-11-19) igen vagy nem tudom válasza."""
    ki = []
    for mezo, azon, szoveg, hely in (
            ("emberekrol_dontes", "V2", "Program alapján döntenek emberekről vagy értékelik őket – a nagy kockázatú "
                                        "felhasználás vizsgálandó", "6. cikk (2), III. melléklet"),
            ("automatizalt_mukodes", "V3", "Program eredménye munkatársi átnézés nélkül érvényesül – az emberi "
                                           "felügyelet vizsgálandó", "14. cikk, 26. cikk (2)")):
        m = ugy.mezok[mezo]
        if _igen(m):
            ki.append(Jelzes(azon, szoveg, hely, f"az ügyfél válasza: {olvashato(m.ugyfel_valasza or '')}"))
        elif m.allapot == "nem_tudja":
            ki.append(Jelzes(azon, szoveg + " (az ügyfél nem tudja)", hely, "a tennivalólistán"))
    return ki


def szerepjavaslat(eset: Eset, jelzesek: list[Jelzes]) -> tuple[str, str]:
    azon = {j.azon for j in jelzesek}
    if eset.hasznalat_allapota == "tervezett":
        return "tisztázandó", "a program még nincs kiválasztva"
    if "J6" in azon:
        return "szolgáltató (vizsgálandó)", "saját vagy megrendelt fejlesztés"
    if azon & NAGY_KOCKAZAT_VIZSGALANDO and eset.mezok["sajat_nev_alatt"].ertek in ("ceg_neven", "mindketto"):
        return "tisztázandó", "nagy kockázat vizsgálandó, és a program a cég nevén fut (25. cikk (1))"
    return "alkalmazó", "kész programot használ a saját tevékenységében"


# --- a munkaanyag --------------------------------------------------------------------------------

MEZO_NEVEK = {
    "eszkoz_szallitoja": "Szállító", "hozzaferes_modja": "Hozzáférés", "elofizetesi_konstrukcio": "Csomag",
    "elofizetes_kezdete": "Az előfizetés kezdete", "fejleszto": "Fejlesztő",
    "alapmodell_szolgaltato": "Alapmodell", "felhasznalasi_cel": "Cél", "felhasznalok": "Felhasználók",
    "kimenet_felhasznalasa": "Hová jut a kimenet", "elemzes_alapja": "Az elemzés alapja",
    "dontesi_szempontok": "Rangsorolás, pontozás", "szemelyekrol_szolo_dontes": "Döntés emberekről",
    "emberi_ellenorzes": "Ki dönt végül", "erintett_szemelyek": "Érintettek", "szemelyes_adat": "Személyes adat",
    "sajat_nev_alatt": "A cég nevén fut-e", "kozvetlen_interakcio": "Kívülálló közvetlenül kommunikál-e",
    "generalt_tartalom": "Mit készít", "bevezetes_allapota": "A döntés állapota",
    "tervezett_idopont": "Tervezett időpont",
}
ALLAPOT = {"megvalaszolt": "", "nem_tudja": "nem tudja", "nem_kerdeztuk": "nem kérdeztük"}
LEVEZETETT_KODOK = {"kivulallo_nem_talalkozik": "kívülálló nem találkozik vele",
                    "csak_kesz_tartalommal_talalkozik": "kívülálló csak a kész tartalommal találkozik"}
IRAT_ALLAPOT = {"atadando": "átadandó", "nincs": "nincs", "nem_tudja": "léte nem ismert", "atadva": "átadva"}


def _cella(s: str) -> str:
    return (s or "").replace("|", "/").replace("\n", " ").strip()


def munkaanyag(vezerlo: Vezerlo, ugy: Ugy) -> str:
    m, mm = ugy.mezok, ugy.munkamenet
    def sz(mezo, mz):
        szoveg = vezerlo._mezo_szovege(mezo, mz)
        for kod, nev in LEVEZETETT_KODOK.items():
            szoveg = szoveg.replace(kod, nev)
        return szoveg
    esetek = vezerlo.esetek_sorrendje(ugy) + [e for e in ugy.esetek if e.hasznalat_allapota == "tervezett"
                                              and e not in vezerlo.esetek_sorrendje(ugy)]
    jelzesek = {e.eset_id: eset_jelzesei(vezerlo, ugy, e) for e in esetek}
    vjelzes = altalanos_jelzesek(ugy) + vallalkozas_jelzesei(ugy)
    tennivalok = vezerlo.tennivalok(ugy)
    jelenlegi = [e for e in esetek if e.hasznalat_allapota == "jelenlegi"]
    tervezett = [e for e in esetek if e.hasznalat_allapota == "tervezett"]
    megerositve = {True: "igen", False: "nem"}.get(mm.osszefoglalo_megerositve, "–")
    ki = [f"# Ügyvédi munkaanyag – {ugy.ugy_azonosito}", "",
          "*Gépi előkészítés: a jelzések és a szerepjavaslat vizsgálandó körülményeket neveznek meg, "
          "minősítést nem tartalmaznak. Kitalált tesztadat.*", "",
          f"- **Ügyfél:** {ugy.vallalkozas_neve}",
          f"- **A felmérés dátuma:** {ugy.felmeres_datuma}",
          f"- **A munkamenet állapota:** {mm.munkamenet_allapota}"
          + (" – **LEZÁRATLAN MUNKAMENET**, utolsó kérdés: " + str(mm.utolso_kerdes) if mm.munkamenet_allapota
             not in ("lezarva", "potlas") else ""),
          f"- **Az összefoglalót megerősítette:** {megerositve}",
          f"- **A tanácsadás formája:** {sz('tanacsadas_formaja', m['tanacsadas_formaja'])}",
          "", "## 1. Összkép", "",
          f"- **A megkeresés oka:** {sz('megkereses_oka', m['megkereses_oka'])}",
          f"- **A vállalkozás:** {'gazdasági társaság' if m['vallalkozas_formaja'].ertek == 'gazdasagi_tarsasag' else sz('vallalkozas_formaja', m['vallalkozas_formaja'])}; létszám: "
          f"{sz('letszam_sav', m['letszam_sav'])}; árbevétel: {sz('arbevetel_sav', m['arbevetel_sav'])}; "
          f"kapcsolt vállalkozás: {sz('kapcsolt_vallalkozas', m['kapcsolt_vallalkozas'])}",
          f"- **Tevékenység:** {sz('fo_tevekenyseg', m['fo_tevekenyseg'])}; ügyfelek: {sz('ugyfelkor', m['ugyfelkor'])}",
          f"- **Esetek:** {len(jelenlegi)} jelenlegi, {len(tervezett)} tervezett; nyitott tétel: {len(tennivalok)}",
          "- **Személyes adat, üzleti titok:** bármely programba bekerülhet; a belső szabályzatban és a "
          "tanácsadáson kezelendő (az asszisztens nem kérdez rá).",
          "", "**Jelzések fontossági sorrendben:**", ""]
    sorrend = ["J3", "J1", "J2", "J6", "J4", "J5", "J8"]
    osszes = [(e, j) for e in esetek for j in jelzesek[e.eset_id]]
    osszes.sort(key=lambda p: sorrend.index(p[1].azon))
    for e, j in osszes:
        ki.append(f"- **{vezerlo._program(ugy, e.eset_id)}** ({_cel(e) or e.eset_id}): "
                  f"{j.szoveg} ({j.hely})")
    for j in vjelzes:
        ki.append(f"- **Vállalkozásszintű:** {j.szoveg} ({j.hely}); {j.indok}")
    if not osszes and not vjelzes:
        ki.append("- nincs")

    ki += ["", "## 2. MI-nyilvántartás", "",
           "| # | Program | Cél | Állapot | Csomag | Szerepjavaslat | Jelzések | Nyitott |",
           "|---|---|---|---|---|---|---|---|"]
    for n, e in enumerate(esetek, 1):
        szerep, _ = szerepjavaslat(e, jelzesek[e.eset_id])
        nyitott = sum(1 for t in tennivalok if t.eset_id == e.eset_id or e.eset_id in t.tarsak)
        ki.append(f"| {n} | {_cella(vezerlo._program(ugy, e.eset_id))} | {_cella(sz('felhasznalasi_cel', e.mezok['felhasznalasi_cel']))} | "
                  f"{e.hasznalat_allapota} | {_cella(sz('elofizetesi_konstrukcio', e.mezok['elofizetesi_konstrukcio']))} | "
                  f"{szerep} | {', '.join(j.azon for j in jelzesek[e.eset_id]) or '–'} | {nyitott} |")

    ki += ["", "## 3. Esetlapok"]
    for n, e in enumerate(esetek, 1):
        szerep, indok = szerepjavaslat(e, jelzesek[e.eset_id])
        ki += ["", f"### {n}. {vezerlo._program(ugy, e.eset_id)} – {sz('felhasznalasi_cel', e.mezok['felhasznalasi_cel'])} "
                   f"({e.eset_id}, {'tervezett' if e.hasznalat_allapota == 'tervezett' else 'terület: ' + (e.feltarasi_terulet or 'menet közben')})", "",
               f"**Szerepjavaslat:** {szerep} – {indok}", "", "**Jelzések:**", ""]
        ki += [f"- [{j.azon}] {j.szoveg} ({j.hely}). *Indok:* {j.indok}" for j in jelzesek[e.eset_id]] or ["- nincs"]
        ki += ["", "| Mező | Érték | Az ügyfél szavai | Állapot |", "|---|---|---|---|"]
        for mezo, nev in MEZO_NEVEK.items():
            mz = e.mezok[mezo]
            if mz.allapot == "nem_kerdeztuk":
                continue
            szoveg = mz.ugyfel_valasza or ""
            jel = "levezetve" if szoveg.startswith("[levezetve") else ALLAPOT.get(mz.allapot, mz.allapot)
            ki.append(f"| {nev} | {_cella(sz(mezo, mz))} | {_cella(szoveg)} | {jel} |")
        if f"{e.eset_id}/nehez_eset" in ugy.lepesek:
            ki += ["", "*Nehéz eset:* az elemzés vagy megfigyelés részleteit (alapja, szempontjai, a döntés, ki dönt "
                       "végül) és a különleges adatokat (egészségügyi, biometrikus, gyermekek adatai) az asszisztens "
                       "nem kérdezte meg; az ügyvéd külön tisztázza."]
        feljegyzes = ugy.lepesek.get(f"{e.eset_id}/4.3/ismert", {}).get("megjegyzes")
        if feljegyzes:
            ki += ["", f"*Feljegyzés:* {feljegyzes}"]
        if e.dokumentumok:
            ki += ["", "**Iratok:** " + "; ".join(f"{d.megnevezes} ({IRAT_ALLAPOT.get(d.allapot, d.allapot)})"
                                                 for d in e.dokumentumok)]

    if tervezett:
        ki += ["", "## 4. Tervezett bevezetések", ""]
        for e in tervezett:
            ki.append(f"- **{vezerlo._program(ugy, e.eset_id)}** – {sz('felhasznalasi_cel', e.mezok['felhasznalasi_cel'])}; "
                      f"felhasználók: {sz('felhasznalok', e.mezok['felhasznalok'])}; érintettek: "
                      f"{sz('erintett_szemelyek', e.mezok['erintett_szemelyek'])}; a döntés: "
                      f"{sz('bevezetes_allapota', e.mezok['bevezetes_allapota'])}; időpont: "
                      f"{sz('tervezett_idopont', e.mezok['tervezett_idopont'])}")

    ki += ["", "## 5. Nyitott kérdések és iratok", ""]
    for t in tennivalok:
        hol = vezerlo._program(ugy, t.eset_id) if t.eset_id else "általános"
        tipus = {"kerdes": "kérdés", "irat_kuldendo": "elküldendő irat", "irat_letezik": "léte nem ismert"}.get(t.tipus, t.tipus)
        ki.append(f"- [{tipus}] {hol}: {olvashato(t.szoveg)}")
    for d in ugy.dokumentumok:
        ki.append(f"- [irat] {d.megnevezes} – {IRAT_ALLAPOT.get(d.allapot, d.allapot)}")
    if not tennivalok and not ugy.dokumentumok:
        ki.append("- nincs")

    ki += ["", "## 6. A tanácsadás napirendje", "", "**Az ügyfél jogi kérdései (szó szerint):**", ""]
    ki += [f"- „{k.kerdes}”" + (f" ({vezerlo._program(ugy, k.eset_id)})" if k.eset_id else "")
           for k in ugy.ugyfel_jogi_kerdesei] or ["- nincs"]
    if ugy.javitasi_keresek:
        ki += ["", "**Javítási kérések a pótlásban (az eredeti válasz változatlan):**", ""]
        for j in ugy.javitasi_keresek:
            hol = ugy.eset(j.eset_id).mezok if j.eset_id else ugy.mezok
            ki.append(f"- {j.mezo}: „{j.szoveg}” (eredeti: {olvashato(hol[j.mezo].ugyfel_valasza or '') or '–'})")
    visszavont = ugy.beszelgetes.get("visszavont", [])
    if visszavont:
        ki += ["", "**Az ügyfél által visszavont válaszok:**", ""]
        ki += [f"- {v['kerdes']}: „{v['valasz']}”" for v in visszavont]

    ki += ["", "## 7. Ügyvédi minősítés (kitöltésre)", ""]
    for n, e in enumerate(esetek, 1):
        ki.append(f"- **{n}. {vezerlo._program(ugy, e.eset_id)}:** szerep: ____ ; kockázati kategória: ____ ; "
                  f"kötelezettségek: ____")
    return "\n".join(ki) + "\n"
