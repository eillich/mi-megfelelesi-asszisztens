"""Bemutató értelmező API-kulcs nélkül: egyszerű, szabályalapú szövegfelismerés a modell helyett.

Csak a felület kipróbálására és a felületi tesztekre szolgál, amikor nincs API-kulcs. Nem modell,
és nem is helyettesíti: rövid, egyértelmű válaszokat ért (gombfeliratok, „igen”, „nem tudom”,
„ChatGPT – levélírásra”). Az értékelésben (7. mérföldkő) nem használjuk.
"""

from __future__ import annotations

import re

from .ertelmezo import RogzitettKliens

NEM_TUDOM = ("nem tudom", "fogalmam sincs", "utánanézek", "meg kell kérdeznem")
NEM_ERTEM = ("nem értem", "hogy érti", "mire gondol", "ezt hogyan")


def _ertekek(uzenet: str, cimke: str) -> list[tuple[str, str]]:
    m = re.search(rf"^  {cimke}: (.+)$", uzenet, re.M)
    if not m:
        return []
    return [tuple(x.rsplit(" → ", 1)) for x in m.group(1).split("; ") if " → " in x]


def _illeszt(szoveg: str, ertekek: list[tuple[str, str]], tobbes: bool):
    s = szoveg.lower().strip()
    pontos = [k for c, k in ertekek if c.lower() == s]
    if pontos:
        return pontos if tobbes else pontos[0]
    talalat = [k for c, k in ertekek if (len(c) > 2 and c.lower() in s) or (len(s) > 2 and s in c.lower())]
    if tobbes:
        return talalat or None
    return talalat[0] if len(talalat) >= 1 else None


def bemutato_kimenet(kulcs: str, szoveg: str, uzenet: str) -> dict:
    s = szoveg.strip().lower()
    tipus = re.search(r"^  típus: (\S+)$", uzenet, re.M).group(1)
    k: dict = {"szandek": "valasz", "megjegyzes": "bemutató értelmező (szabályalapú, nem modell)"}
    if "?" in szoveg and re.search(r"\b(kell|kötelez|szabad|szabályos|jogszerű)", s):
        k["jogi_kerdesek"] = [szoveg.strip()]
    if any(x in s for x in NEM_ERTEM):
        return {**k, "szandek": "nem_erti"}
    nem_tudom = any(x in s for x in NEM_TUDOM)
    nemleges = bool(re.match(r"^(nem|nincs)\b", s))
    igenlo = bool(re.match(r"^(igen|rendben|jó|teljes|persze|kezdhetjük)\b", s))

    if tipus in ("zart", "tobbes", "igen_nem", "szabad") and nem_tudom:
        return {**k, "szandek": "nem_tudom"}
    if tipus == "szabad":
        return k
    if tipus == "igen_nem":
        return {**k, "ertek": "igen" if igenlo else "nem" if nemleges else None}
    if tipus in ("zart", "tobbes"):
        return {**k, "ertek": _illeszt(szoveg, _ertekek(uzenet, "megengedett értékek"), tipus == "tobbes")}
    if tipus == "programfelvetel":
        if nemleges or nem_tudom:
            return {**k, "adatok": {"kesz": True}}
        reszek = re.split(r"\s+[–-]\s+|:\s+|,\s+", szoveg.strip(), maxsplit=1)
        cel = reszek[1] if len(reszek) > 1 else ""
        return {**k, "adatok": {"programok": [{"program": reszek[0], "cel": cel}]}}
    if tipus == "esetfelvetel":
        return {**k, "adatok": {"csomag": "" if nem_tudom else szoveg.strip(),
                                "hozzaferes": _illeszt(szoveg, _ertekek(uzenet, "hozzáférés kódjai"), False)}}
    if tipus == "fejleszto":
        return {**k, "szandek": "nem_tudom"} if nem_tudom else {**k, "adatok": {"fejleszto": szoveg.strip()}}
    if tipus == "tervezett_felvetel":
        if nemleges or nem_tudom:
            return {**k, "adatok": {"kesz": True}}
        return {**k, "adatok": {"tervek": [{"cel": szoveg.strip()}], "kesz": True}}
    if tipus == "esetlista":
        return {**k, "adatok": {"muvelet": "rendben" if igenlo else "?"}}
    if tipus == "iratok":
        allapot = "nem_tudja" if nem_tudom else "nincs" if nemleges else "atadando"
        nevek = re.search(r"^  iratok: (.+)$", uzenet, re.M).group(1).split("; ")
        return {**k, "adatok": {n: allapot for n in nevek}}
    if tipus in ("intezkedes_iratok", "jogi_kerdesek"):
        if tipus == "jogi_kerdesek" and not (nemleges or igenlo) and "?" in szoveg:
            return {**k, "jogi_kerdesek": [szoveg.strip()]}
        return {**k, "adatok": {"kesz": True}}
    if tipus == "osszefoglalo":
        return {**k, "adatok": {"muvelet": "kihagy" if "nincs időm" in s else "rendben"}}
    if tipus == "lezaras":
        return {**k, "adatok": {"muvelet": "lezar"}}
    return k


def bemutato_kliens() -> RogzitettKliens:
    return RogzitettKliens(bemutato_kimenet)
