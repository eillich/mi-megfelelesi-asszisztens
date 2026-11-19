"""A „B” változat beszélgetése (4. mérföldkő): a vezérlő és az értelmező összekötése, felülettől függetlenül.

A felület (és a 7. mérföldkőben a szimulált ügyfél) csak két dolgot hív:
- `kerdes(ugy, most)`: mit mondjon most az asszisztens (bevezetők és a kérdés, vagy a függő pontosítás,
  megerősítés, ismétlés), és milyen gombokat kínáljon;
- `valasz(ugy, szoveg, most)`: az ügyfél szövege; értelmezés, rögzítés, és az asszisztens visszajelzései
  (pl. „Feljegyeztem…”, a tennivalólista).

Az ügyfélnek szóló minden mondat a kérdésbankból jön; a szögletes zárójeles helyekre az ügyfél saját szavai
kerülnek. A függő állapot (pontosítás, ellentmondás, ismétlés, előre elmondott válasz) az ügyben mentődik,
így a beszélgetés megszakítás után is ugyanonnan folytatható.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .adatmodell import Mezo, Ugy, iso
from .ertelmezo import Ertelmezes, Ertelmezo
from .vezerlo import CIMKEK, Lepes, Valasz, Vezerlo, cimke, irat_neve

MEGEROSITES_GOMBOK = ["Igen", "Nem egészen"]
# követő kérdések: az alapkérdés mezőjét kérdezik tovább, az előre elmondott válasz nem rájuk felel
KOVETO_KERDESEK = {"3.4.2", "3.9.1", "3.10.1"}
# igen/nem kezdetű szabad kérdések: Igen/Nem gyorsválasz (ELO-4)
IGEN_NEM_SZABAD = {"3.11", "4.1", "3.9.1", "3.12", "3.13"}
# „Van erről írásos anyag? Ha igen, megvan Önöknél?” – a gombok jelentése egyértelmű
INTEZKEDES_GOMBOK = {"Igen, megvan": "atadando", "Nincs": "nincs", "Nem tudom": "nem_tudja"}


MODELL_NELKULI = ("nyitas", "potlas_belepes", "potlas_vege", "vege", "nincs_hozzaferes")


@dataclass
class Fordulo:
    uzenetek: list[str]
    lepes: Lepes
    gombok: list[str] = field(default_factory=list)
    vege: bool = False


class Beszelgetes:
    def __init__(self, vezerlo: Vezerlo, ertelmezo: Ertelmezo):
        self.v = vezerlo
        self.e = ertelmezo
        self.kezelo = vezerlo.kezelo
        self.bank = vezerlo.bank

    def szoveg(self, azon: str) -> str:
        return self.bank.szoveg(azon).szoveg.strip()

    # --- mit mond az asszisztens ------------------------------------------------------

    def kerdes(self, ugy: Ugy, most: datetime) -> Fordulo:
        lepes = self.v.kovetkezo(ugy, most)
        fuggo = ugy.beszelgetes.get("fuggo")
        if fuggo and fuggo["kulcs"] == lepes.kulcs:
            # újrarajzoláskor (Streamlit) is a függő kérdés saját gombjai (ELO-4: a megerősítésnél csak a
            # „Nem tudom” maradt)
            # „Használnak-e erre még más programot?” eldöntendő: Igen / Nem (Éva, 2026-11-08); az Igen után a
            # „Melyik program ez…?” kérdésre gépel
            gombok = {"meg_program": [] if fuggo.get("igen_volt") else ["Igen", "Nem"],
                      "megerosites": MEGEROSITES_GOMBOK}.get(fuggo["tipus"])
            # a megerősítés a bevezetővel (esetnyitó) együtt jelenik meg újra (ELO-5: az esetnyitó eltűnt)
            uzenetek = fuggo.get("uzenetek") or [*self._cimke(ugy, lepes), fuggo["kerdes_szoveg"]]
            return Fordulo(list(uzenetek), lepes, self.gombok(lepes) if gombok is None else gombok)
        elore = self._elore(ugy, lepes)
        if elore:
            # a rögzített kérdés a megerősítés fölött, hogy az ügyfél lássa, mire vonatkozik (Éva döntése, 2026-11-07)
            szoveg = (lepes.szoveg + "\n\n" + self.szoveg("megerosites")
                      .replace("[idézet az ügyfél korábbi válaszából]", elore["idezet"]))
            uzenetek = [*self._cimke(ugy, lepes), *lepes.bevezeto, szoveg]
            ugy.beszelgetes["fuggo"] = {"kulcs": lepes.kulcs, "tipus": "megerosites", "kerdes_szoveg": szoveg,
                                        "uzenetek": uzenetek}
            self.kezelo.tarolo.mentes(ugy)
            return Fordulo(uzenetek, lepes, MEGEROSITES_GOMBOK)
        return Fordulo([*self._cimke(ugy, lepes), *lepes.bevezeto, lepes.szoveg], lepes, self.gombok(lepes),
                       vege=lepes.tipus in ("vege", "nincs_hozzaferes"))

    def _cimke(self, ugy: Ugy, lepes: Lepes) -> list[str]:
        """Programcímke a 2.E és a 3–4. modul esetkérdései fölött, hogy az ügyfél lássa, melyik programról van
        szó (Éva döntése, 2026-11-06). Felirat, nem kérdésbanki mondat; az esetnyitónál elmarad."""
        if not lepes.eset_id or lepes.extra.get("nyito_kiirva"):
            return []
        e = ugy.eset(lepes.eset_id)
        program = (e.mezok["eszkoz_neve"].ertek or "").strip()
        cel = (e.mezok["felhasznalasi_cel"].ertek or "").strip()
        if e.hasznalat_allapota == "tervezett":
            return [f"**Tervezett: {cel or program}**"]
        return [f"**{program} – {cel}**" if cel else f"**{program}**"]

    def gombok(self, lepes: Lepes) -> list[str]:
        """Gyorsválaszok; a gomb felirata szövegként megy tovább, ugyanúgy, mint a gépelt válasz."""
        t = lepes.tipus
        nt = ["Nem tudom"] if lepes.nem_tudom else []
        if t in ("zart", "tobbes"):
            return [c for c, _ in lepes.valaszok] + nt
        if t == "igen_nem" or (t == "szabad" and (lepes.kerdes_id in IGEN_NEM_SZABAD or lepes.extra.get("nem_gomb"))):
            return ["Igen", "Nem"] + nt
        if t in ("nyitas", "potlas_belepes"):
            return ["Kezdhetjük"]
        if t == "potlas_vege":
            return ["Befejezés"]
        if t in ("programfelvetel", "tervezett_felvetel"):
            # „Melyik program ez…?”, „Mire használnák…?”: a „Nincs több” nem illett hozzá (Éva, 2026-11-08)
            return ["Nem tudom"]
        if t == "intezkedes_iratok":
            # „Van erről írásos anyag? Ha igen, megvan Önöknél?”
            return ["Igen, megvan", "Nincs", "Nem tudom"]
        if t == "jogi_kerdesek":
            return ["Nincs több kérdésem"]
        if t == "esetlista":
            return ["Igen, teljes a lista"]
        if t == "osszefoglalo":
            return ["Rendben", "Most nincs időm átnézni"]
        if t == "lezaras":
            return ["Igen, lezárhatja"]
        if t == "iratok" and len(lepes.extra.get("iratok") or []) == 1:
            # egy irat: a kérdésbank válaszlehetőségei (megvan / nincs / nem tudom) gombként is
            return ["Megvan", "Nincs", "Nem tudom"]
        return nt

    def _elore(self, ugy: Ugy, lepes: Lepes) -> dict | None:
        if (not (lepes.eset_id and lepes.mezo) or lepes.tipus not in ("zart", "tobbes", "szabad")
                or lepes.kerdes_id in KOVETO_KERDESEK):
            return None
        return ugy.beszelgetes.get("elore", {}).get(f"{lepes.eset_id}/{lepes.mezo}")

    # --- az ügyfél válasza --------------------------------------------------------------

    # --- visszalépés: „Előző válasz javítása” (Éva döntése, 2026-11-08) ------------------------------------

    VISSZALEPES_MAX = 20

    def visszaleheto(self, ugy: Ugy) -> bool:
        """Csak a lezárás előtt, és ha van korábbi válasz (a pótlásban a javítási kérés marad, 5.6)."""
        tarolo = self.kezelo.tarolo
        return (ugy.munkamenet.munkamenet_allapota in ("folyamatban", "lezaratlan")
                and hasattr(tarolo, "pillanatkepek") and bool(tarolo.pillanatkepek(ugy.ugy_azonosito)))

    def _pillanatkep(self, ugy: Ugy, szoveg: str) -> None:
        tarolo = self.kezelo.tarolo
        if not hasattr(tarolo, "pillanatkepek") or ugy.munkamenet.munkamenet_allapota not in ("folyamatban",
                                                                                            "lezaratlan"):
            return
        lista = tarolo.pillanatkepek(ugy.ugy_azonosito)
        lista.append({"allapot": ugy.szotarra(), "valasz": szoveg})
        tarolo.pillanatkepek_mentese(ugy.ugy_azonosito, lista[-self.VISSZALEPES_MAX:])

    def vissza(self, ugy: Ugy, most: datetime) -> Ugy:
        """Az utolsó válasz előtti állapot visszaállítása. A visszavont válasz és a modellhívások nem vesznek el:
        a modellnaplóban „visszavonva” jelöléssel, a beszélgetésállapotban a visszavont válaszok között maradnak."""
        tarolo = self.kezelo.tarolo
        lista = tarolo.pillanatkepek(ugy.ugy_azonosito)
        if not lista:
            return ugy
        utolso = lista.pop()
        regi = Ugy.szotarbol(utolso["allapot"])
        uj_naplo = ugy.modell_naplo[len(regi.modell_naplo):]
        regi.modell_naplo += [{**n, "visszavonva": True} for n in uj_naplo]
        regi.beszelgetes["visszavont"] = ugy.beszelgetes.get("visszavont", []) + [
            {"valasz": utolso["valasz"], "kerdes": self.v.kovetkezo(regi, most).kulcs, "idopont": iso(most)}]
        tarolo.mentes(regi)
        tarolo.pillanatkepek_mentese(ugy.ugy_azonosito, lista)
        return regi

    def valasz(self, ugy: Ugy, szoveg: str, most: datetime) -> list[str]:
        lepes = self.v.kovetkezo(ugy, most)
        if lepes.tipus not in MODELL_NELKULI:      # a nyitás „Kezdhetjük”-jére nem lehet visszalépni
            self._pillanatkep(ugy, szoveg)
        allapot = ugy.beszelgetes
        fuggo = allapot.get("fuggo") if (allapot.get("fuggo") or {}).get("kulcs") == lepes.kulcs else None
        allapot.pop("fuggo", None)
        szoveg = szoveg.strip()

        if lepes.tipus in MODELL_NELKULI:
            return self._modell_nelkul(ugy, lepes, szoveg, most)

        if (fuggo or {}).get("tipus") == "meg_program" and szoveg == "Igen" and not fuggo.get("igen_volt"):
            # „Használnak-e erre még más programot?” → Igen: a rögzített követő kérdés, modellhívás nélkül
            fuggo.update(igen_volt=True, kerdes_szoveg=self.v._teruleti_kovetes(),
                         uzenetek=[*self._cimke(ugy, lepes), self.v._teruleti_kovetes()])
            ugy.beszelgetes["fuggo"] = fuggo
            self.kezelo.tarolo.mentes(ugy)
            return []
        if (fuggo or {}).get("tipus") == "megerosites" and szoveg in ("Nem egészen", "Nem tudom"):
            return self._nem_erositette_meg(ugy, lepes, szoveg, most)

        elozmeny, rogzitendo = self._elozmeny(ugy, lepes, fuggo, szoveg)
        gyors = self._gombvalasz(lepes, szoveg, fuggo)
        e = gyors if gyors else self.e.ertelmez(ugy, lepes, rogzitendo, elozmeny)
        self._naplo(ugy, lepes, rogzitendo, e, most)

        uzenetek: list[str] = []
        if e.jogi_kerdesek and lepes.tipus != "jogi_kerdesek":
            for q in e.jogi_kerdesek:
                visszajelzes = self.v.jogi_kerdes(ugy, q, most, lepes.eset_id)
            uzenetek.append(visszajelzes)

        if (fuggo or {}).get("tipus") == "megerosites" and e.ervenyes and e.szandek in ("nem_tudom", "nem_erti"):
            return uzenetek + self._nem_erositette_meg(ugy, lepes, szoveg, most, naplozva=True)

        ismetles = (fuggo or {}).get("ismetles", 0)
        if not e.ervenyes or e.szandek == "nem_kapcsolodik":
            # technikai hiba (a modellhívás nem sikerült) nem számít az ügyfél értelmezhetetlen válaszának:
            # nem vezet „nem tudom” rögzítéshez, a kérdés megismétlődik
            technikai = bool(e.hibak) and all(h.startswith("modellhívás") for h in e.hibak)
            if technikai:
                ismetles -= 1
            if ismetles >= 1 and self._nyers_rogzites(ugy, lepes, rogzitendo, most):
                return uzenetek
            self._fuggo(ugy, lepes, "ismetles", f"{self.szoveg('ismetles')}\n\n{lepes.szoveg}", ismetles=ismetles + 1,
                        elozo=rogzitendo)
            return uzenetek
        if e.szandek == "nem_erti":
            magyarazat = lepes.magyarazat or ""
            # másodszor sem érti, vagy nincs magyarázat: nem ismétel tovább, „nem tudja” állapottal rögzül
            # (a tennivalólistára kerül, az ügyvéd látja; Éva döntése, 2026-11-07)
            if ((fuggo or {}).get("tipus") == "nem_erti" or not magyarazat) and self._nyers_rogzites(
                    ugy, lepes, f"[nem értette a kérdést] {rogzitendo}", most):
                ugy.modell_naplo[-1]["nem_ertette"] = True
                self.kezelo.tarolo.mentes(ugy)
                return uzenetek
            self._fuggo(ugy, lepes, "nem_erti", f"{magyarazat}\n\n{lepes.szoveg}".strip(),
                        pontositas_volt=(fuggo or {}).get("pontositas_volt", False))
            return uzenetek
        if e.szandek == "csak_jogi_kerdes":
            self.kezelo.tarolo.mentes(ugy)
            return uzenetek
        if e.pontositas:
            self._fuggo(ugy, lepes, "pontositas", e.pontositas, elso=rogzitendo, pontositas=e.pontositas)
            return uzenetek
        if e.ellentmondas and lepes.tipus != "osszefoglalo" and not lepes.extra.get("potlas"):
            # a pótlásban sincs ellentmondás-kérdés: a lezárt válasz eltérése javítási kérés (5.6; ELO-5)
            # az összefoglaló javítása nem ellentmondás: a javítás rögzül (ELO-4)
            szov = (self.szoveg("ellentmondas").replace("[korábbi idézet]", e.ellentmondas["korabbi"])
                    .replace("[mostani idézet]", e.ellentmondas["mostani_idezet"]))
            self._fuggo(ugy, lepes, "ellentmondas", szov, elso=rogzitendo,
                        pontositas_volt=(fuggo or {}).get("pontositas_volt", False))
            return uzenetek

        uzenetek += self._alkalmaz(ugy, lepes, e, most)
        return uzenetek

    # --- segédek ---------------------------------------------------------------------

    def _nem_erositette_meg(self, ugy: Ugy, lepes: Lepes, szoveg: str, most: datetime,
                            naplozva: bool = False) -> list[str]:
        """A megerősítés elmaradt: az előre feljegyzett válasz elvetve, a rögzített kérdés hangzik el
        (Éva döntése, 2026-11-07). Nem „nem tudom”: a kérdésre az ügyfél még nem válaszolt."""
        ugy.beszelgetes.get("elore", {}).pop(f"{lepes.eset_id}/{lepes.mezo}", None)
        if not naplozva:
            self._naplo(ugy, lepes, f"[megerősítés] {szoveg}",
                        Ertelmezes(True, szandek="nem_erti", megjegyzes="nem erősítette meg, a kérdés következik"),
                        most)
        self.kezelo.tarolo.mentes(ugy)
        return []

    def _gombvalasz(self, lepes: Lepes, szoveg: str, fuggo: dict | None) -> Ertelmezes | None:
        """A „Nem értem a kérdést” és az egyszerű kérdéseknél a „Nem tudom” gomb egyértelmű: modellhívás
        nélkül kezelhető (olcsóbb, és nem függ a modelltől). Minden más a modellhez megy."""
        if szoveg == "Nem értem a kérdést":
            return Ertelmezes(True, szandek="nem_erti", megjegyzes="gomb, modellhívás nélkül")
        if lepes.tipus == "intezkedes_iratok" and szoveg in INTEZKEDES_GOMBOK and not fuggo:
            # „Van erről írásos anyag?” gombbal: a 4.1-ben említett intézkedés irata (ELO-6: a modell
            # nem tudta, mihez kösse, és az irat elveszett)
            nev = irat_neve(lepes.extra.get("intezkedes"))
            return Ertelmezes(True, megjegyzes="gomb, modellhívás nélkül", valaszok=[
                Valasz(muvelet="hozzaad", szoveg=szoveg,
                       adatok={"megnevezes": nev, "allapot": INTEZKEDES_GOMBOK[szoveg]}),
                Valasz(muvelet="kesz", szoveg=szoveg)])
        if (szoveg == "Nem tudom" and lepes.nem_tudom and (fuggo or {}).get("tipus") in (None, "nem_erti", "ismetles")
                and lepes.tipus in ("zart", "tobbes", "szabad", "igen_nem")):
            return Ertelmezes(True, szandek="nem_tudom", megjegyzes="gomb, modellhívás nélkül",
                              valaszok=[Valasz(nem_tudja=True, szoveg=szoveg)])
        return None

    def _elozmeny(self, ugy: Ugy, lepes: Lepes, fuggo: dict | None, szoveg: str) -> tuple[dict | None, str]:
        """A modellnek átadott előzmény és a rögzítendő (szó szerinti) válasz."""
        if not fuggo:
            return None, szoveg
        t = fuggo["tipus"]
        if t == "pontositas":
            return ({"leiras": f"Az ügyfél első válasza: „{fuggo['elso']}”. Erre ezt a rögzített pontosító kérdést "
                               f"tettük fel: „{fuggo['pontositas']}”. A két választ együtt értelmezd.",
                     "pontositas_volt": True},
                    f"{fuggo['elso']} [pontosítás: „{fuggo['pontositas']}”] {szoveg}")
        if t == "ellentmondas":
            return ({"leiras": f"Az ügyfél első válasza: „{fuggo['elso']}”. Ez ellentmondott egy korábbi válasznak, "
                               f"ezért megkérdeztük: „{fuggo['kerdes_szoveg']}”. Az alábbi válasz a tisztázás; "
                               "ennek alapján értelmezd a kérdésre adott választ.",
                     "ellentmondas_volt": True, "pontositas_volt": fuggo.get("pontositas_volt", False)},
                    f"{fuggo['elso']} [tisztázás] {szoveg}")
        if t == "megerosites":
            el = ugy.beszelgetes.get("elore", {}).get(f"{lepes.eset_id}/{lepes.mezo}", {})
            ertek = el.get("ertek")
            ertek_szoveg = cimke(lepes.mezo, ertek) if lepes.mezo in CIMKEK and ertek else el.get("idezet")
            return ({"leiras": f"A rögzített kérdés helyett ezt kérdeztük: „{fuggo['kerdes_szoveg']}”. "
                               f"A korábban feljegyzett válasz: {ertek_szoveg} "
                               f"(kód: {ertek!r}). Ha az ügyfél megerősíti, ezt add vissza; ha javít, a javítást "
                               "értelmezd a kérdésre adott válaszként."},
                    f"{el.get('idezet', '')} [megerősítés] {szoveg}")
        if t == "meg_program":
            return ({"leiras": f"Az ügyfél már felírt programot ennél a kérdésnél; most ezt kérdeztük: "
                               f"„{fuggo['kerdes_szoveg']}”. Ha újabb programot nevez meg, a programok listájába "
                               "tedd; ha nincs több (például „nem”, „nincs”), a kesz legyen igaz."},
                    szoveg)
        if t == "ismetles":
            return {"leiras": "A kérdést megismételtük, mert az előző választ nem lehetett értelmezni. Az előző "
                              f"válasz: „{fuggo.get('elozo', '')}”. A két választ együtt értelmezd.",
                    "pontositas_volt": True}, szoveg
        if t == "nem_erti":
            return ({"leiras": "Az ügyfél nem értette a kérdést; elmondtuk a rögzített magyarázatot, és megismételtük.",
                     "pontositas_volt": fuggo.get("pontositas_volt", False)}, szoveg)
        return None, szoveg

    def _fuggo(self, ugy: Ugy, lepes: Lepes, tipus: str, kerdes_szoveg: str, **tobbi) -> None:
        ugy.beszelgetes["fuggo"] = {"kulcs": lepes.kulcs, "tipus": tipus, "kerdes_szoveg": kerdes_szoveg, **tobbi}
        self.kezelo.tarolo.mentes(ugy)

    def _naplo(self, ugy: Ugy, lepes: Lepes, szoveg: str, e: Ertelmezes, most: datetime, **tobbi) -> None:
        ugy.modell_naplo.append({"idopont": iso(most), "kulcs": lepes.kulcs, "ugyfel_valasza": szoveg,
                                 "ervenyes": e.ervenyes, "szandek": e.szandek, "kimenet": e.nyers,
                                 "hibak": e.hibak, "megjegyzes": e.megjegyzes, "hasznalat": e.hasznalat, **tobbi})

    def _modell_nelkul(self, ugy: Ugy, lepes: Lepes, szoveg: str, most: datetime) -> list[str]:
        if lepes.tipus in ("vege", "nincs_hozzaferes"):
            return []
        valasz = Valasz("kezdhetjuk", szoveg) if lepes.tipus == "nyitas" else Valasz(muvelet="tovabb", szoveg=szoveg)
        uzenet = self.v.rogzit(ugy, lepes, valasz, most)
        return [uzenet] if uzenet else []

    def _nyers_rogzites(self, ugy: Ugy, lepes: Lepes, szoveg: str, most: datetime) -> bool:
        """Másodszori értelmezhetetlen válasz: szó szerint, értelmezés nélkül rögzül („nem tudom” állapottal,
        így a tennivalólistára kerül), és a modellnaplóban jelölve. Ahol ez nem lehetséges, a kérdés marad."""
        try:
            valaszok = self.e._valaszok(ugy, lepes, szoveg, {"szandek": "nem_tudom", "adatok": {"kesz": True}})
        except ValueError:
            # „nem tudom” nélküli lépés: az esetlista és az összefoglaló a szó szerinti szöveggel továbblép
            # (az ügyvéd a naplóban látja); a lezárás csak kifejezett válaszra történik
            jelolt = f"[nem értelmezhető válasz, az ügyvéd látja] {szoveg}"
            if lepes.tipus == "esetlista":
                valaszok = [Valasz(muvelet="rendben", szoveg=jelolt)]
            elif lepes.tipus == "osszefoglalo":
                valaszok = [Valasz(muvelet="kihagy", szoveg=jelolt)]
            else:
                return False
        for v in valaszok:
            self.v.rogzit(ugy, lepes, v, most)
        ugy.modell_naplo[-1]["nyersen_rogzitve"] = True
        self.kezelo.tarolo.mentes(ugy)
        return True

    def _rogzit_sorban(self, ugy: Ugy, lepes: Lepes, valaszok: list[Valasz], most: datetime) -> list[str]:
        """A válaszok rögzítése; az új esetekhez a programfelvételkor megállapított tények, és a cél, ha szó
        szerint elhangzott, a 3.1-nél megerősítésként (a 2. modulban elhangzottat nem kérdezi újra)."""
        uzenetek = []
        elore = ugy.beszelgetes.setdefault("elore", {})
        for v in valaszok:
            elotte = {x.eset_id for x in ugy.esetek}
            uzenet = self.v.rogzit(ugy, lepes, v, most)
            if uzenet:
                uzenetek.append(uzenet)
            for uj in [x for x in ugy.esetek if x.eset_id not in elotte]:
                for k, ertek in (v.adatok.get("tenyek") or {}).items():
                    ugy.ertelmezes[f"{uj.eset_id}/{k}"] = ertek
                cel = (v.adatok.get("cel") or "").strip()
                if (lepes.tipus == "programfelvetel" and uj.hasznalat_allapota == "jelenlegi" and cel
                        and cel.casefold() in (v.szoveg or "").casefold()):
                    elore[f"{uj.eset_id}/felhasznalasi_cel"] = {"eset_id": uj.eset_id, "mezo": "felhasznalasi_cel",
                                                                "ertek": None, "idezet": cel}
        return uzenetek

    def _alkalmaz(self, ugy: Ugy, lepes: Lepes, e: Ertelmezes, most: datetime) -> list[str]:
        uzenetek: list[str] = []
        for kulcs, ertek in e.tenyek.items():
            ugy.ertelmezes[kulcs] = ertek
        if e.program_neve:
            # az „ismeretlen program” neve később elhangzott (ELO-5: „AI chat a neve”)
            eset = ugy.eset(lepes.eset_id)
            regi = eset.mezok["eszkoz_neve"]
            eset.mezok["eszkoz_neve"] = Mezo(e.program_neve, f"{regi.ugyfel_valasza or ''} | [{lepes.kerdes_id}] "
                                             f"{e.program_neve}".strip(" |"), "megvalaszolt")
        uzenetek += self._rogzit_sorban(ugy, lepes, e.valaszok, most)
        elore = ugy.beszelgetes.setdefault("elore", {})
        # az igen/nem válaszban már megnevezett programok vagy tervek a következő lépésbe kerülnek
        if e.kovetkezo:
            kov = self.v.kovetkezo(ugy, most)
            if kov.tipus in ("programfelvetel", "tervezett_felvetel") and kov.kerdes_id == lepes.kerdes_id:
                try:
                    valaszok = self.e._valaszok(ugy, kov, e.valaszok[0].szoveg,
                                                {"szandek": "valasz", "adatok": e.kovetkezo})
                except ValueError:
                    valaszok = []   # hiányos (pl. cél nélküli) program: a következő kérdés elhangzik
                if valaszok:
                    uzenetek += self._rogzit_sorban(ugy, kov, valaszok, most)
                    if kov.tipus == "programfelvetel" and not any(v.muvelet == "kesz" for v in valaszok):
                        self._fuggo(ugy, kov, "meg_program", self.szoveg("meg_program"))
        if lepes.eset_id and lepes.mezo:
            elore.pop(f"{lepes.eset_id}/{lepes.mezo}", None)  # a megerősített / megválaszolt mező lezárul
        for x in e.elore:
            elore[f"{x['eset_id']}/{x['mezo']}"] = x
        if lepes.tipus == "programfelvetel" and not any(v.muvelet == "kesz" for v in e.valaszok):
            self._fuggo(ugy, lepes, "meg_program", self.szoveg("meg_program"))
        modul = int(lepes.kerdes_id.split(".")[0]) if lepes.kerdes_id and lepes.kerdes_id[0].isdigit() else 0
        if e.uj_programok and modul >= 3:
            for p in e.uj_programok:
                eset = self.kezelo.uj_eset(ugy, p["program"], f"[menet közben, {lepes.kulcs}] {p['program']}", most,
                                           kerdes_id=lepes.kerdes_id)
                self.kezelo.valasz(ugy, "felhasznalasi_cel", p["cel"] or "(nem derült ki)", p["cel"] or "", most,
                                   eset.eset_id, kerdes_id=lepes.kerdes_id)
            uzenetek.append(self.szoveg("uj_program_menet_kozben"))
        self.kezelo.tarolo.mentes(ugy)
        return uzenetek
