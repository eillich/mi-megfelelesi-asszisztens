"""A jóváhagyott kérdésbank (forras/kerdesek.md) átalakítása gépileg olvasható adatfájllá.

Futtatás a kódtár gyökeréből:

    python eszkozok/kerdesbank_atalakito.py

Kimenet: kerdesbank/kerdesbank.yaml

Az átalakító csak szerkezetet ad a szövegnek, a szöveget nem változtatja meg.
Hogy ez így van-e, azt a tesztek/test_kerdesbank.py ellenőrzi: minden szöveg
az adatfájlban szó szerint megtalálható a jóváhagyott forrásban, és a forrás
minden idézett szövege és rögzített szövegblokkja szerepel az adatfájlban.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

GYOKER = Path(__file__).resolve().parent.parent
FORRAS = GYOKER / "forras" / "kerdesek.md"
KIMENET = GYOKER / "kerdesbank" / "kerdesbank.yaml"

# A kérdésleírás címkéi a forrásban -> kulcs az adatfájlban
CIMKEK = {
    "Mezőkulcs": "mezokulcs",
    "Kérdés": "kerdes",
    "Kérdés, ha még nincs felírt program": "kerdes_elso",
    "Válaszlehetőségek": "valaszlehetosegek",
    "Válaszlehetőségek (`hozzaferes_modja`)": "valaszlehetosegek",
    "Ha nem érti": "ha_nem_erti",
    "Pontosítás": "pontositas",
    "Pontosítás (felvetés, lásd lent)": "pontositas",
    "Ha nem érti, pontosítás": "ha_nem_erti_pontositas",
    "Feltétel": "feltetel",
    "Feltétel (Éva döntése, 2026-10-31)": "feltetel",
    "Feltétel (felvetés, lásd lent)": "feltetel",
    "Tipp": "tipp",
    "Tipp (felvetés)": "tipp",
    "Tipp (mindegyiknél)": "tipp",
    "Megjegyzés": "megjegyzes",
}

# Félkövér alcímek, amelyek egy szakaszon belül önálló kérdést jelölnek
ALKERDES_AZONOSITO = {
    ("2.E", "Program és előfizetés"): "2.E.1",
    ("2.E", "Fejlesztő és alapmodell"): "2.E.2",
    ("2.E", "Szállító"): "2.E.3",
    ("2.E", "Az előfizetés kezdete"): "2.E.4",
}

# egy szakasz azonosító kulcsai; ha csak ezek vannak, a szakasz üres
ALAPKULCSOK = {"id", "modul", "szakasz", "cim", "tetelek", "kerdes_id"}

# A táblázatból képzett kérdések a szakasz közös leírását kapják meg (pl. a 4.3 tippjei)
KOZOS_MEZOK = ("valaszlehetosegek", "ha_nem_erti", "ha_nem_erti_pontositas", "tipp")

# A rögzített szövegek beszédes azonosítói, a forrásbeli sorrendben
SZOVEG_AZONOSITOK = [
    "nyitas",
    "folytatas",
    "vallalkozas_bevezetes",
    "atvezetes_2_modul",
    "esetlista_megerosites",
    "atvezetes_3_modul",
    "esetnyito_elso",
    "esetnyito_tovabbi",
    "esetnyito_tervezett",
    "tervezett_esetek_bevezetes",
    "altalanos_kerdesek_bevezetes",
    "atvezetes_4_modul",
    "atvezetes_5_modul",
    "osszefoglalo_keret",
    "lezaras_megerositese",
    "tennivalolista_atadasa",
    "tennivalolista_ures",
    "irat_indok_szallitoi_szerzodes",
    "irat_indok_termekleiras",
    "irat_indok_fejlesztes",
    "irat_indok_vallalati",
    "irat_indok_ugyfel_dokumentacio",
    "irat_indok_megkereses",
    "irat_indok_intezkedes",
    "potlas_belepes",
    "potlas_lezart_valasz_javitasa",
    "potlas_vege",
    "megerosites",
    "uj_program_menet_kozben",
    "meg_program",
    "ellentmondas",
    "ismetles",
]

MODUL_RE = re.compile(r"^## (\d)\. modul")
CIMSOR_RE = re.compile(r"^(#{3,4}) (.+)$")
FELKOVER_SOR_RE = re.compile(r"^\*\*(.+?)\*\*(.*)$")
ELEM_RE = re.compile(r"^- \*\*(.+?):\*\*\s?(.*)$")
SZAMOZOTT_CIM_RE = re.compile(r"^(\d+\.(?:\d+|E))\b")
ALSZAM_RE = re.compile(r"^(\d+)\.(\d+)\b")


def idezet_belseje(szoveg: str) -> str:
    """Ha a teljes szöveg egyetlen „…” idézet, a belsejét adja vissza, egyébként a szöveget."""
    s = szoveg.strip()
    if s.startswith("„") and s.endswith("”") and s.count("„") == 1:
        return s[1:-1]
    return s


def mezokulcsok(szoveg: str) -> list[str]:
    return [k.split(":")[0].strip() for k in re.findall(r"`([^`]+)`", szoveg)]


def tablazat_sorai(sorok: list[str]) -> list[list[str]]:
    eredmeny = []
    for sor in sorok[2:]:  # fejléc és elválasztó sor nélkül
        cellak = [c.strip() for c in sor.strip().strip("|").split("|")]
        eredmeny.append(cellak)
    return eredmeny


def feldolgoz(sorok: list[str]) -> dict:
    kerdesek: list[dict] = []
    szovegek: list[dict] = []
    szabalyok: list[dict] = []
    rovid_ut: list[dict] = []

    modul: int | None = None
    szakasz_id = "alapszabalyok"
    szakasz_cim = "Alapszabályok"
    aktualis: dict | None = None  # az éppen épülő kérdés vagy szövegblokk-csoport
    utolso_cimke: str | None = None
    utolso_felkover: str | None = None
    szoveg_szamlalo: dict[str, int] = {}

    def uj_szoveg(cimke: str, sorok_: list[str]) -> None:
        alap = szakasz_id
        szoveg_szamlalo[alap] = szoveg_szamlalo.get(alap, 0) + 1
        szovegek.append(
            {
                "id": f"{alap}.szoveg{szoveg_szamlalo[alap]}",
                "modul": modul,
                "szakasz": szakasz_id,
                "cimke": cimke,
                "szoveg": "\n".join(sorok_),
            }
        )

    def lezar() -> None:
        nonlocal aktualis
        if aktualis is not None and "kerdes" in aktualis:
            kerdesek.append(aktualis)
        elif aktualis is not None and (set(aktualis) - ALAPKULCSOK or aktualis["tetelek"]):
            szabalyok.append(aktualis)
        aktualis = None

    def uj_csoport(azon: str, cim: str) -> dict:
        return {"id": azon, "modul": modul, "szakasz": szakasz_id, "cim": cim, "tetelek": []}

    i = 0
    while i < len(sorok):
        sor = sorok[i].rstrip("\n")

        if sor.startswith("## Felvetések és döntések"):
            break
        if sor.startswith("## A kérdések leírásának mezői"):
            # a kérdésleírás mezőinek magyarázata: nem a kérdésbank része
            i += 1
            while i < len(sorok) and not sorok[i].startswith("## "):
                i += 1
            continue

        m = MODUL_RE.match(sor)
        if m:
            lezar()
            modul = int(m.group(1))
            szakasz_id = f"{modul}"
            szakasz_cim = sor[3:]
            aktualis = uj_csoport(szakasz_id, szakasz_cim)
            utolso_felkover = None
            i += 1
            continue
        if sor.startswith("## Párbeszéd-szövegek"):
            lezar()
            modul, szakasz_id, szakasz_cim = None, "parbeszed", sor[3:]
            aktualis = uj_csoport(szakasz_id, szakasz_cim)
            utolso_felkover = None
            i += 1
            continue
        if sor.startswith("## Alapszabályok"):
            lezar()
            szakasz_id, szakasz_cim = "alapszabalyok", sor[3:]
            aktualis = uj_csoport(szakasz_id, szakasz_cim)
            i += 1
            continue

        m = CIMSOR_RE.match(sor)
        if m:
            lezar()
            cim = m.group(2).strip()
            sz = SZAMOZOTT_CIM_RE.match(cim)
            if sz and not cim.startswith("2.2–2.9"):
                szakasz_id = sz.group(1)
            else:
                # számozatlan szakasz: a modul és a cím rövidítése
                rov = re.sub(r"[^a-z0-9áéíóöőúüű]+", "_", cim.lower()).strip("_")[:40]
                szakasz_id = f"{modul}.{rov}"
            szakasz_cim = cim
            aktualis = uj_csoport(szakasz_id, cim)
            aktualis["kerdes_id"] = szakasz_id
            utolso_felkover = None
            i += 1
            continue

        # félkövér sor: alkérdés vagy szövegblokk címkéje
        m = FELKOVER_SOR_RE.match(sor)
        if m and not sor.startswith("- "):
            cim = m.group(1).strip().rstrip(":")
            utolso_felkover = (cim + m.group(2)).strip()
            alszam = ALSZAM_RE.match(cim)
            azon = ALKERDES_AZONOSITO.get((szakasz_id, cim))
            if azon is None and alszam and szakasz_id.count(".") == 1:
                # pl. a 3.4 szakaszon belül a „4.0 Nyitó kérdés” -> 3.4.0
                azon = f"{szakasz_id}.{alszam.group(2)}"
            if azon is not None:
                lezar()
                aktualis = uj_csoport(azon, cim)
            i += 1
            continue

        # rögzített szövegblokk (idézet), behúzva is
        if sor.lstrip().startswith(">"):
            blokk = []
            while i < len(sorok) and sorok[i].lstrip().startswith(">"):
                b = sorok[i].lstrip()[1:]
                blokk.append(b[1:] if b.startswith(" ") else b)
                i += 1
            cimke = utolso_felkover or (aktualis["cim"] if aktualis else szakasz_cim)
            if aktualis is not None and aktualis.get("tetelek") and szakasz_id.startswith("3.közös"):
                cimke = aktualis["tetelek"][-1]["cim"]
            uj_szoveg(cimke, blokk)
            continue

        # táblázat
        if sor.startswith("|"):
            tabla = []
            while i < len(sorok) and sorok[i].startswith("|"):
                tabla.append(sorok[i].rstrip("\n"))
                i += 1
            fejlec = [c.strip() for c in tabla[0].strip().strip("|").split("|")]
            sorok_t = tablazat_sorai(tabla)
            if fejlec[:2] == ["#", "Terület"]:
                for c in sorok_t:
                    kerdesek.append(
                        {
                            "id": c[0],
                            "modul": modul,
                            "szakasz": szakasz_id,
                            "cim": c[1],
                            "kerdes": idezet_belseje(c[2]),
                            "ha_nem_erti": idezet_belseje(c[3]),
                            "feltetel": c[4],
                            "tipp": idezet_belseje(c[5]),
                        }
                    )
            elif fejlec == ["Mezőkulcs", "Kérdés", "Feltétel"]:
                for n, c in enumerate(sorok_t, 1):
                    kerdesek.append(
                        {
                            "id": f"3.T.{n}",
                            "modul": modul,
                            "szakasz": szakasz_id,
                            "cim": "Tervezett eset: " + c[0].strip("`"),
                            "mezokulcs": mezokulcsok(c[0]),
                            "kerdes": idezet_belseje(c[1]),
                            "feltetel": c[2],
                        }
                    )
            elif fejlec[0].startswith("Feltétel (a 3. modul"):
                for n, c in enumerate(sorok_t, 1):
                    kerdesek.append(
                        {
                            "id": f"4.3.{n}",
                            "modul": modul,
                            "szakasz": szakasz_id,
                            "cim": "Az eset iratai",
                            "mezokulcs": ["dokumentumok"],
                            "kerdes": idezet_belseje(c[1]),
                            "feltetel": c[0],
                            "indok": c[2],
                        }
                    )
            elif fejlec[:2] == ["Lépés", "Elmarad, ha"]:
                for c in sorok_t:
                    rovid_ut.append(
                        {
                            "lepes": c[0],
                            "mezokulcs": mezokulcsok(c[0])[0],
                            "elmarad_ha": c[1],
                            "levezetett_ertek": c[2],
                        }
                    )
            else:
                raise ValueError(f"Ismeretlen táblázat: {fejlec}")
            continue

        # leírás címkével: - **Címke:** szöveg (+ behúzott folytatás)
        m = ELEM_RE.match(sor)
        if m and aktualis is not None:
            cimke_nyers, ertek = m.group(1).strip(), m.group(2).strip()
            folytatas = []
            j = i + 1
            while j < len(sorok) and sorok[j].startswith("  ") and not sorok[j].lstrip().startswith(">"):
                folytatas.append(sorok[j].rstrip("\n").strip())
                j += 1
            kulcs = CIMKEK.get(cimke_nyers)
            teljes = "\n".join([ertek] + folytatas).strip()
            if kulcs is not None and (szakasz_id[0].isdigit() and ("kerdes" in aktualis or kulcs == "kerdes" or aktualis["tetelek"] == [])):
                if kulcs == "mezokulcs":
                    aktualis["mezokulcs"] = mezokulcsok(teljes)
                    aktualis["mezokulcs_leiras"] = teljes
                elif kulcs in ("kerdes", "ha_nem_erti", "tipp") and not folytatas:
                    aktualis[kulcs] = idezet_belseje(teljes)
                else:
                    aktualis[kulcs] = teljes
                utolso_cimke = kulcs
            else:
                aktualis["tetelek"].append({"cim": cimke_nyers, "szoveg": teljes})
                utolso_cimke = None
            i = j
            continue

        # egyéb felsorolás vagy bekezdés a szakasz szabályaihoz
        s = sor.strip()
        if s and s != "---" and aktualis is not None:
            if s.startswith("- ") or s[0].isdigit() and s[1:3] == ". ":
                aktualis["tetelek"].append({"cim": "", "szoveg": s[2:] if s.startswith("- ") else s})
            else:
                aktualis.setdefault("leiras", []).append(s)
        i += 1

    lezar()

    # a táblázatból képzett kérdések megkapják a szakaszuk közös mezőit
    szakaszok = {sz["id"]: sz for sz in szabalyok}
    for k in kerdesek:
        k.pop("tetelek", None)
        k.pop("kerdes_id", None)
        kozos = szakaszok.get(k["szakasz"])
        if kozos is not None and k["id"].startswith(("3.T.", "4.3.")):
            for mezo in KOZOS_MEZOK:
                if mezo in kozos and mezo not in k:
                    k[mezo] = kozos[mezo]
    for sz in szabalyok:
        sz.pop("kerdes_id", None)
        if not sz["tetelek"]:
            sz.pop("tetelek")

    if len(szovegek) != len(SZOVEG_AZONOSITOK):
        raise ValueError(
            f"{len(szovegek)} rögzített szöveg van a forrásban, de {len(SZOVEG_AZONOSITOK)} azonosító: "
            "a SZOVEG_AZONOSITOK listát a forráshoz kell igazítani."
        )
    for szoveg, azon in zip(szovegek, SZOVEG_AZONOSITOK):
        szoveg["id"] = azon
        if not szoveg["cimke"]:
            szoveg["cimke"] = szoveg["szakasz"]

    return {
        "meta": {
            "forras": "forras/kerdesek.md",
            "forras_verzio": sorok[0].strip("# \n"),
            "megjegyzes": "Generált fájl: eszkozok/kerdesbank_atalakito.py. Kézzel ne szerkeszd; a forrást módosítsd, és futtasd újra.",
        },
        "kerdesek": kerdesek,
        "szovegek": szovegek,
        "rovid_ut": rovid_ut,
        "szabalyok": szabalyok,
    }


def main() -> int:
    sorok = FORRAS.read_text(encoding="utf-8").splitlines(keepends=True)
    adat = feldolgoz(sorok)
    KIMENET.parent.mkdir(parents=True, exist_ok=True)
    with KIMENET.open("w", encoding="utf-8") as f:
        yaml.safe_dump(adat, f, allow_unicode=True, sort_keys=False, width=1000)
    print(
        f"{KIMENET.relative_to(GYOKER)}: {len(adat['kerdesek'])} kérdés, "
        f"{len(adat['szovegek'])} rögzített szöveg, {len(adat['rovid_ut'])} rövidút-szabály, "
        f"{len(adat['szabalyok'])} szabálycsoport"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
