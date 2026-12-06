"""A „B” változat vezérlése: melyik kérdés következik, milyen feltétellel, és hová kerül a válasz.

Források: forras/kerdesek.md (v7) és claude/kerdezesi-modulok.md (v12). A vezérlő
- a rögzített kérdésbankból kérdez, a jóváhagyott sorrendben (0–5. modul);
- a feltételeket és a 3. modul rövid útját kódban értékeli ki;
- minden választ azonnal ment (Munkamenetkezelo), és a lépésnaplóba is beírja;
- a mentett adatokból számítja ki, hol tart a beszélgetés, ezért megszakítás után
  pontosan az utolsó megválaszolt kérdés után folytatódik.

Ahol egy feltétel szabad szövegből következő tényen múlik (például „a program értekezletet
rögzít”), a vezérlő az értelmezett tények rétegéből (`ugy.ertelmezes`) olvas. A 3. mérföldkőben
ezeket a tesztelői panelen lehet beállítani, a 4. mérföldkőben a modell tölti ki őket. Ha egy
tény nincs beállítva, a vezérlő az óvatos irányba dönt: kérdez, és nem hagy ki semmit.

A vezérlő nem fogalmaz: minden kérdés, magyarázat és rögzített szöveg a kérdésbankból jön;
a kód csak a szögletes zárójeles helyeket tölti ki (program, cél, sorszám, dátum, lista).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any

from .adatmodell import NEM_TENNIVALO_MEZOK, TERVEZETT_ESET_MEZOK, Eset, Mezo, Ugy
from .kerdesbank import Kerdesbank, betolt
from .munkamenet import Munkamenetkezelo

# ---------------------------------------------------------------------------
# Válaszlehetőségek: mező -> (a forrás kérdés azonosítója, [(címke, kód)])
# A címkék a kérdésbank válaszlehetőségeinek szövegéből valók (a teszt ellenőrzi).
# ---------------------------------------------------------------------------

CIMKEK: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "vallalkozas_formaja": ("1.2", [("egyéni vállalkozó", "egyeni_vallalkozo"),
                                    ("kft., bt., kkt., zrt., nyrt.", "gazdasagi_tarsasag"),
                                    ("egyéb (pl. szövetkezet, egyesület, alapítvány)", "egyeb")]),
    "letszam_sav": ("1.3", [("1", "1"), ("2–9", "2-9"), ("10–49", "10-49"), ("50–249", "50-249"),
                            ("250 vagy több", "250+")]),
    "arbevetel_sav": ("1.4", [("kb. 800 millió Ft alatt", "2_millio_euro_alatt"),
                              ("kb. 800 millió – 4 milliárd Ft", "2-10_millio_euro"),
                              ("kb. 4–20 milliárd Ft", "10-50_millio_euro"),
                              ("kb. 20 milliárd Ft felett", "50_millio_euro_felett")]),
    "kapcsolt_vallalkozas": ("1.5", [("igen", "igen"), ("nem", "nem")]),
    "ugyfelkor": ("1.7", [("vállalkozások", "vallalkozasok"), ("magánszemélyek", "maganszemelyek"),
                          ("állami, önkormányzati szervek", "kozszfera")]),
    "hozzaferes_modja": ("2.E.1", [("ingyenes fiók", "ingyenes_fiok"),
                                   ("a munkatárs saját fizetős előfizetése", "egyeni_elofizetes"),
                                   ("a cég által fizetett üzleti előfizetés", "ceges_elofizetes"),
                                   ("egyedi vállalati szerződés", "vallalati_szerzodes"),
                                   ("egy másik program része", "mas_szoftverbe_epitett"),
                                   ("saját vagy megbízott fejlesztés", "sajat_fejlesztes_api")]),
    "bevezetes_allapota": ("2.10", [("még csak ötlet", "otlet"), ("mérlegelik", "merlegeles"),
                                    ("ajánlatot kértek", "ajanlatkeres"), ("már eldöntötték", "eldontve")]),
    "kimenet_felhasznalasa": ("3.3", [("a cégen belül", "belso"), ("ügyfélhez, partnerhez", "ugyfelnek"),
                                      ("nyilvánosan", "nyilvanos")]),
    "elemzes_alapja": ("3.4.1", [("hang", "hang"), ("arckép, videó", "kep_video"), ("leírt szöveg", "szoveg"),
                                 ("megadott adatok", "megadott_adatok"), ("egyéb", "egyeb")]),
    "szemelyekrol_szolo_dontes": ("3.5", [("igen", "igen"), ("részben, néha", "reszben"), ("nem", "nem")]),
    "emberi_ellenorzes": ("3.6", [("magától érvényesül", "magatol_ervenyesul"),
                                  ("munkatárs dönt, a programtól el is tér", "munkatars_dont_el_is_ter"),
                                  ("munkatárs dönt, de a programtól nem tér el", "munkatars_dont_nem_ter_el"),
                                  ("néha így, néha úgy", "vegyes")]),
    "erintett_szemelyek": ("3.7", [("munkatársak", "munkavallalok"), ("állásra jelentkezők", "allaspalyazok"),
                                   ("ügyfelek", "ugyfelek"), ("bárki, a nyilvánosság", "nyilvanossag")]),
    "sajat_nev_alatt": ("3.8", [("a cég nevén", "ceg_neven"), ("a gyártó nevén", "gyarto_neven"),
                                ("mindkettő", "mindketto"),
                                ("kívülálló nem találkozik vele", "kivulallo_nem_talalkozik")]),
    "kozvetlen_interakcio": ("3.9.0", [("igen", "igen"), ("nem", "nem")]),
    "generalt_tartalom": ("3.10.0", [("szöveg", "szoveg"), ("kép", "kep"), ("hang", "hang"), ("videó", "video"),
                                     ("egyik sem", "egyik_sem")]),
    "tanacsadas_formaja": ("5.2", [("online", "online"), ("személyes", "szemelyes"), ("mindegy", "mindegy")]),
}
TOBBES = {"ugyfelkor", "kimenet_felhasznalasa", "elemzes_alapja", "erintett_szemelyek", "generalt_tartalom"}

# az iratkérdések válaszai (4. modul: „iratonként: megvan / nincs / nem tudom”)
IRAT_VALASZOK = [("megvan", "atadando"), ("nincs", "nincs"), ("nem tudom", "nem_tudja")]



def tiszta_valasz(szoveg: str | None) -> str:
    """A pontosítással kiegészített válaszból (pl. „Igen [pontosítás: „Mit tettek pontosan?”] volt egy oktatás”)
    a tartalmi rész: a jelölő és az előtte álló puszta igen elmarad (ELO-7)."""
    s = str(szoveg or "")
    if "[pontosítás:" in s:
        eleje, _, vege = s.partition("[pontosítás:")
        vege = vege.split("]", 1)[1] if "]" in vege else ""
        s = vege.strip() or eleje.strip()
    return s.strip(" .")


def irat_neve(intezkedes: str | None) -> str:
    """Egy korábbi intézkedés (4.1) írásos anyagának megnevezése."""
    intezkedes = tiszta_valasz(intezkedes)
    return f"írásos anyag: {intezkedes}" if intezkedes else "az intézkedés írásos anyaga"


# a 4.2 kérdésébe tárgyesetben kerül az irat, a dokumentumlistára alanyesetben
IRAT_NEVEK = {"kérdőívet": "kérdőív", "szerződést": "szerződés", "kódexet": "kódex", "tájékoztatót": "tájékoztató"}

# a rövid út levezetett értékeinek szövegei a kérdésbank rövid út táblázatából
# a 2.1 a területkérdések után, „a felírtakon túl” kérdésként (Éva döntése, 2026-11-07)
TERULETEK = ["2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9", "2.1"]
EMBEREKROL_TERULETEK = {"2.6", "2.7", "2.8"}
KIVULALLO_TERULETEK = {"2.3", "2.4", "2.5"}

# az 1–5. modul témája a folytatási szöveg „[modul / téma]” helyére
MODUL_TEMAK = {0: "a bevezetés", 1: "a vállalkozás adatai", 2: "a programok felsorolása",
               3: "a programok részletei", 4: "az intézkedések és iratok", 5: "a zárás"}

# Ezekre a kérdésekre adott „nem tudom” nem kerül a tennivalólistára (a kérdésbank szerint
# „tipp: nincs”, illetve a dontesi_szempontok kivétele).
NEM_TENNIVALO_KERDESEK = {"1.1", "1.6", "1.7", "2.1", "3.4.3", "5.2"}

# összetett kérdések: egy kérdés, több mező (a tennivalólistán és a pótlásban egy tétel)
OSSZETETT_KERDESEK = {"2.E.1": ("elofizetesi_konstrukcio", "hozzaferes_modja"),
                      "2.E.2": ("fejleszto", "alapmodell_szolgaltato")}

# a tervezett esetek kérdéseinél a jelenlegi esetek megfelelő lépéseinek példái (kérdésbank, 3. modul B rész)
TERVEZETT_MAGYARAZAT = {"3.T.1": "3.1", "3.T.2": "3.2", "3.T.3": "3.7"}

# melyik kérdés tölti ki a mezőt (a tennivalólistához és a pótláshoz)
MEZO_KERDES = {
    "vallalkozas_formaja": "1.2", "letszam_sav": "1.3", "arbevetel_sav": "1.4", "kapcsolt_vallalkozas": "1.5",
    "korabbi_intezkedes": "4.1", "emberekrol_dontes": "3.12", "automatizalt_mukodes": "3.13", "eszkoz_szallitoja": "2.E.3", "hozzaferes_modja": "2.E.1",
    "elofizetesi_konstrukcio": "2.E.1", "elofizetes_kezdete": "2.E.4", "fejleszto": "2.E.2", "alapmodell_szolgaltato": "2.E.2",
    "felhasznalasi_cel": "3.1", "felhasznalok": "3.2", "kimenet_felhasznalasa": "3.3", "elemzes_alapja": "3.4.1",
    "szemelyekrol_szolo_dontes": "3.5", "emberi_ellenorzes": "3.6", "erintett_szemelyek": "3.7",
    "sajat_nev_alatt": "3.8", "kozvetlen_interakcio": "3.9.0", "generalt_tartalom": "3.10.0",
    "szemelyes_adat": "3.11", "bevezetes_allapota": "3.T.4", "tervezett_idopont": "3.T.5",
}
MEZO_KERDES_TERVEZETT = {"felhasznalasi_cel": "3.T.1", "felhasznalok": "3.T.2", "erintett_szemelyek": "3.T.3"}


# ---------------------------------------------------------------------------
# Értelmezett tények: a szabad szövegből következő tények katalógusa
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Teny:
    kulcs: str
    szint: str           # ugy / eset
    leiras: str          # a tesztelői panel felirata
    hatas: str           # mit dönt el
    ha_nincs: str        # mit tesz a vezérlő, ha nincs beállítva
    ertekek: tuple[tuple[str, Any], ...] = (("igen", True), ("nem", False))
    tobbes: bool = False


TENYEK: tuple[Teny, ...] = (
    Teny("hatarido_kerdes", "ugy",
         "Az 1.1 válaszában partneri kérés, pályázat, ellenőrzés vagy szerződés szerepel",
         "elhangzik-e az 1.1 pontosító kérdése a határidőről", "a pontosító kérdés elhangzik"),
    Teny("megkereses_irat", "ugy", "Az 1.1 válaszában említett irat",
         "elhangzik-e a 4.2, és melyik iratot nevezi meg", "a 4.2 elmarad (az irat nevét nem tudja behelyettesíteni)",
         ertekek=(("kérdőívet", "kérdőívet"), ("szerződést", "szerződést"), ("kódexet", "kódexet"),
                  ("tájékoztatót", "tájékoztatót"))),
    Teny("termekes_tevekenyseg", "ugy",
         "Az 1.6 szerint gyártanak, forgalmaznak, szállítanak vagy raktároznak termékeket",
         "elhangzik-e a 2.9 (termelés és logisztika)", "a 2.9 elhangzik"),
    Teny("emberekrol_2_modulban", "eset",
         "A 2. modulban elmondta: a program emberekről elemzést, pontszámot, rangsort vagy grafikont készít",
         "az eset az 1. csoportba kerül a mélyítés sorrendjében", "csak a terület dönt"),
    Teny("kivulallohoz_jut_2_modulban", "eset",
         "A 2. modulban elmondta: a program ügyfelekkel, a nyilvánossággal kommunikál vagy nekik készít tartalmat",
         "az eset a 2. csoportba kerül a mélyítés sorrendjében", "csak a terület dönt"),
    Teny("szallito_a_nevbol", "eset", "A program vagy a csomag nevéből kiderül a szállító",
         "elmarad-e a 2.E.3 (szállító)", "a 2.E.3 elhangzik"),
    Teny("jel_4", "eset",
         "A program értekezletet, hívást, beszélgetést rögzít, vagy emberekről szóló adatokkal dolgozik (1–3. lépés)",
         "elhangzik-e a 4.0 nyitó kérdés (ha az eset nem a 2.6–2.8 területről jött)", "a 4.0 elhangzik"),
    Teny("kezdete_pontos", "eset",
         "Az előfizetés kezdete pontos dátum (2.E)",
         "a közelítő válasz a tennivalólistára kerül-e", "a válasz pontosnak számít"),
    Teny("cel_tartalomkeszites", "eset",
         "A felhasználási cél konkrét tartalomkészítés, emberekről szóló döntés nem merül fel (1. lépés)",
         "elmarad-e az 5. lépés (levezetett „nem”), ha az eset nem a 2.6–2.8 területről jött, és a 4.0 elmaradt "
         "vagy válasza nem", "az 5. lépés elhangzik"),
    Teny("elemzest_mar_elmondta", "eset", "Az ügyfél már elmondta, hogy a program emberekről elemzést készít",
         "a 4.0 elmarad, rögtön a 4.1 következik", "a 4.0 elhangzik"),
    Teny("rangsorol_pontoz", "eset", "A 4.0 vagy a 4.2 válasza szerint a program rangsorol vagy pontoz",
         "elhangzik-e a 4.3 (a rangsorolás szempontjai)", "a 4.3 elhangzik, ha a 4.0 válasza igen"),
    Teny("dontes_4_2", "eset", "A 4.2 válaszából kiderül, befolyásol-e döntést emberekről",
         "elmarad-e az 5. lépés kérdése", "az 5. lépés elhangzik",
         ertekek=(("igen", "igen"), ("részben, néha", "reszben"), ("nem", "nem"))),
    Teny("kivulallo_hasznalja", "eset", "A 2. lépés szerint kívülálló (ügyfél, látogató) is használja a programot",
         "a 8. lépés feltétele; a 8. és a 9. lépés rövid útja",
         "a 9. lépés elhangzik; a 8. lépés rövid úttal elmarad, ha más feltétele nem teljesül"),
    Teny("csak_kesz_tartalom", "eset",
         "Kívülálló csak a cég által felhasznált kész tartalommal találkozik (levél, ajánlat, hirdetés)",
         "a 8. lépés rövid útja (második szabály)", "a 8. lépés rövid úttal elmarad (Éva döntése, bizonytalan esetben)"),
    Teny("magatol_kommunikal", "eset",
         "Az 1. lépés szerint a program magától válaszol, ír vagy telefonál kívülállónak",
         "a 9. lépés rövid útja", "a 9. lépés elhangzik"),
    # Éva döntése (2026-11-19): ami a célból nyilvánvaló, azt nem kérdezi, vissza sem kérdez
    Teny("kimenet_a_celbol", "eset",
         "A célból nyilvánvaló, hová jut a kimenet (levél → ügyfélhez; hirdetés, honlapszöveg → nyilvános)",
         "a 3. lépés levezetett értéket kap", "a 3. lépés elhangzik",
         ertekek=tuple((c, k) for c, k in CIMKEK["kimenet_felhasznalasa"][1]), tobbes=True),
    Teny("erintettek_a_celbol", "eset",
         "A célból nyilvánvaló, kiket érint (levél → ügyfelek; hirdetés → nyilvánosság)",
         "a 7. lépés levezetett értéket kap", "a 7. lépés elhangzik",
         ertekek=tuple((c, k) for c, k in CIMKEK["erintett_szemelyek"][1]), tobbes=True),
    Teny("cel_konkret", "eset",
         "A 2. modulban megadott cél konkrét feladat (például levélírás, hirdetésképek, webshop-chat), nem általános",
         "a 3.1 elmarad, a 2. modul célja marad (Éva döntése, 2026-11-19)", "a 3.1 elhangzik vagy megerősítés"),
    Teny("nyilvanos_felulet", "eset",
         "A program nyilvános felületen magától válaszol kívülállóknak (webes chat, gépi hang a telefonban)",
         "a 2., 3., 7. és 9. lépés levezetett értéket kap (bárki használja, nyilvános, közvetlen kapcsolat)",
         "a lépések elhangzanak"),
    Teny("tartalom_fajtaja", "eset", "A tartalom fajtája az 1. lépésből egyértelmű",
         "a 10. lépés alapkérdésének rövid útja", "a 10. lépés alapkérdése elhangzik",
         ertekek=tuple((c, k) for c, k in CIMKEK["generalt_tartalom"][1]), tobbes=True),
)
TENY_KULCSOK = {t.kulcs: t for t in TENYEK}


# ---------------------------------------------------------------------------
# A lépés és a válasz
# ---------------------------------------------------------------------------

@dataclass
class Lepes:
    """Egy megjelenítendő lépés. A felület ebből rajzol, és a választ `Valasz`-ként adja vissza."""

    kulcs: str                  # egyedi azonosító a lépésnaplóban
    tipus: str                  # nyitas, zart, tobbes, szabad, igen_nem, programfelvetel, esetfelvetel,
                                # fejleszto, tervezett_felvetel, esetlista, iratok, intezkedes_iratok,
                                # jogi_kerdesek, osszefoglalo, lezaras, potlas_belepes, potlas_vege, vege,
                                # nincs_hozzaferes
    kerdes_id: str | None = None
    eset_id: str | None = None
    mezo: str | None = None
    szoveg: str = ""
    bevezeto: list[str] = field(default_factory=list)
    valaszok: list[tuple[str, str]] = field(default_factory=list)
    magyarazat: str | None = None
    nem_tudom: bool = True
    extra: dict = field(default_factory=dict)


@dataclass
class Valasz:
    ertek: Any = None
    szoveg: str = ""            # az ügyfél válasza szó szerint (gombnál a gomb felirata)
    nem_tudja: bool = False
    muvelet: str | None = None  # összetett lépéseknél: hozzaad, meglevo, kesz, rendben, kihagy, javitas, lezar, ...
    adatok: dict = field(default_factory=dict)


@dataclass
class Tennivalo:
    kulcs: str
    eset_id: str | None
    kerdes_id: str | None
    szoveg: str
    tipp: str | None
    tipus: str                  # kerdes / irat_kuldendo / irat_letezik
    mezo: str | None = None
    irat: str | None = None
    lepes_tipus: str = "szabad"  # a pótlásnál a kérdés formája
    hianyzo: list = field(default_factory=list)  # összetett kérdésnél (2.E): a még hiányzó mezők
    tarsak: list = field(default_factory=list)   # 2.E: ugyanannak a programnak a többi esete (összevont tétel)


# ---------------------------------------------------------------------------
# Segédfüggvények
# ---------------------------------------------------------------------------

_MEGEROSITETT = re.compile(r"^(.*?) \[megerősítés\] (igen|jól|így van|rendben|pontosan)[.!]?$", re.I | re.S)
_MEGEROSITES_KOZEPEN = re.compile(r" \[megerősítés\] (igen|jól|így van|rendben|pontosan)[.!]?(?= \[)", re.I)


def puszta_igen(szoveg: str | None) -> bool:
    """A válasz csak „igen”, részletek nélkül (pl. az Igen gomb)."""
    return (szoveg or "").strip().rstrip(".!").casefold() in ("igen", "igen, van", "van", "igen, jelzi", "jelzi")


def olvashato(szoveg: str) -> str:
    """A szó szerinti válasz az összefoglalóhoz, a technikai jelölések nélkül (ELO-4: „[megerősítés] …”)."""
    szoveg = _MEGEROSITES_KOZEPEN.sub("", szoveg)   # „… [megerősítés] Igen [pontosítás: …] kb 50” (ELO-5)
    m = _MEGEROSITETT.match(szoveg.strip())
    if m:
        szoveg = m.group(1)
    szoveg = re.sub(r" \| \[[^\]]+\] ", "; ", szoveg)
    szoveg = re.sub(r" \[(megerősítés|tisztázás|pontosítás: „[^”]*”)\] ", " – ", szoveg)
    return szoveg.strip()

def idezetek(szoveg: str | None) -> list[str]:
    """A „…” közötti idézetek egy kérdésbanki szövegből (pontosító kérdések, tippek)."""
    return re.findall(r"„([^„”]*)”", szoveg or "")


HONAPOK = ["január", "február", "március", "április", "május", "június", "július", "augusztus",
           "szeptember", "október", "november", "december"]


def nevelo(szam: int) -> str:
    """A határozott névelő a szám kiejtése szerint: az 1, az 5, az 50; a 2, a 10."""
    return "az" if str(szam)[0] == "5" or szam == 1 or 1000 <= szam < 2000 else "a"


def magyar_datum(d: str | date | None) -> str:
    if not d:
        return "–"
    if isinstance(d, str):
        d = date.fromisoformat(d[:10])
    return f"{d.year}. {HONAPOK[d.month - 1]} {d.day}."


def cimke(mezo: str, kod: Any) -> str:
    if mezo in CIMKEK:
        szotar = dict((k, c) for c, k in CIMKEK[mezo][1])
        if isinstance(kod, list):
            return ", ".join(szotar.get(x, str(x)) for x in kod)
        return szotar.get(kod, str(kod))
    return "" if kod is None else str(kod)


# ---------------------------------------------------------------------------
# A vezérlő
# ---------------------------------------------------------------------------

ISMERETLEN_PROGRAM_NEV = "ismeretlen program"


class Vezerlo:
    def __init__(self, kezelo: Munkamenetkezelo, bank: Kerdesbank | None = None, iroda_email: str | None = None):
        self.kezelo = kezelo
        self.bank = bank or betolt()
        self.iroda_email = iroda_email   # az iroda e-mail-címe (beállításból; Éva döntése, 2026-11-08)
        self._most: datetime | None = None

    # --- nyilvános felület ------------------------------------------------------

    def kovetkezo(self, ugy: Ugy, most: datetime) -> Lepes:
        """A következő megválaszolandó lépés. A rövid út levezetett értékeit közben rögzíti."""
        self._most = most
        if not self.kezelo.hozzaferes_ervenyes(ugy, most.date()):
            return Lepes("hozzaferes", "nincs_hozzaferes",
                         szoveg=f"A hozzáférés megszűnt ({magyar_datum(ugy.munkamenet.hozzaferes_megszunese)}).")
        if ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas"):
            return self._potlas_kovetkezo(ugy, most)
        for lepes in self._felmeres_lepesei(ugy, most):
            if not self._kesz(ugy, lepes.kulcs):
                self._bevezeto_hozzaadasa(ugy, lepes)
                return lepes
        raise RuntimeError("A felmérésnek nincs következő lépése (a lezárásnak meg kellett volna történnie).")

    def rogzit(self, ugy: Ugy, lepes: Lepes, valasz: Valasz, most: datetime) -> str | None:
        """A válasz rögzítése és mentése. Visszatérési érték: rögzített szöveg, amelyet a felület kiír
        (pl. „Feljegyeztem…”, a tennivalólista), vagy None."""
        if "potlas" in lepes.extra:
            return self.potlas_valasz(ugy, lepes, valasz, most)
        kezelo = getattr(self, f"_rogzit_{lepes.tipus}")
        return kezelo(ugy, lepes, valasz, most)

    def jogi_kerdes(self, ugy: Ugy, szoveg: str, most: datetime, eset_id: str | None = None) -> str:
        """Bármikor feltehető jogi kérdés: szó szerint rögzül; az asszisztens nem válaszol rá."""
        self.kezelo.jogi_kerdes(ugy, szoveg, most, eset_id)
        return idezetek(self.bank.kerdes("5.1").pontositas)[0]

    def folytatas_szovege(self, ugy: Ugy) -> str | None:
        """Visszatérő ügyfélnek (a felmérés közben): hol hagyták abba."""
        if not ugy.lepesek or ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas"):
            return None
        modul = ugy.munkamenet.utolso_modul or 0
        tema = MODUL_TEMAK.get(modul, "")
        utolso = max(ugy.lepesek.values(), key=lambda r: r.get("idopont", ""))
        if modul == 3 and utolso.get("eset_id"):
            tema = f"a(z) {self._program(ugy, utolso['eset_id'])} program részletei"
        return self.bank.szoveg("folytatas").szoveg.strip().replace("[modul / téma]", tema)

    # --- a felmérés lépései sorrendben ------------------------------------------------

    def _felmeres_lepesei(self, ugy: Ugy, most: datetime):
        b = self.bank
        yield Lepes("0", "nyitas", kerdes_id=None, szoveg=b.szoveg("nyitas").szoveg)

        # 1. modul – a vállalkozás
        yield self._kerdes_lepes("1.1", "megkereses_oka", tipus="szabad")
        if ugy.ertelmezes.get("hatarido_kerdes") is not False and ugy.mezok["megkereses_oka"].allapot == "megvalaszolt":
            yield self._pontosito("1.1/hatarido", "1.1", 0, mezo="megkereses_oka")
        for kid, mezo in (("1.2", "vallalkozas_formaja"), ("1.3", "letszam_sav"), ("1.4", "arbevetel_sav")):
            yield self._kerdes_lepes(kid, mezo)
        if ugy.mezok["vallalkozas_formaja"].ertek != "egyeni_vallalkozo":
            yield self._kerdes_lepes("1.5", "kapcsolt_vallalkozas")
            if ugy.mezok["kapcsolt_vallalkozas"].ertek == "igen":
                yield self._pontosito("1.5/ceg", "1.5", 0, mezo="kapcsolt_vallalkozas")
        yield self._kerdes_lepes("1.6", "fo_tevekenyseg", tipus="szabad")
        yield self._kerdes_lepes("1.7", "ugyfelkor")

        # 2. modul – feltérképezés
        for terulet in TERULETEK:
            if terulet == "2.6" and ugy.mezok["letszam_sav"].ertek == "1":
                continue
            if terulet == "2.9" and ugy.ertelmezes.get("termekes_tevekenyseg") is False:
                continue
            yield self._igen_nem(terulet, ugy=ugy)
            if self._rekord(ugy, terulet).get("ertek") == "igen":
                yield self._programfelvetel(ugy, terulet)
            # a 2.E csak az ezen a területen felvett programokra, a terület programfelvételének lezárása után
            yield from self._rovid_esetfelvetel(ugy, most, {terulet})
        yield self._igen_nem("2.10")
        if self._rekord(ugy, "2.10").get("ertek") == "igen":
            yield self._tervezett_felvetel()
        yield from self._rovid_esetfelvetel(ugy, most)
        yield self._esetlista(ugy)

        # 3. modul – esetmélyítés, rögzített csoportsorrendben
        sorrend = self.esetek_sorrendje(ugy)
        for n, eset in enumerate(sorrend, start=1):
            yield from self._eset_lepesei(ugy, eset, n, len(sorrend), most)

        # általános kérdések a mélyítés után (Éva döntése, 2026-11-19): döntés emberekről, automatizálás
        if any(e.hasznalat_allapota == "jelenlegi" for e in ugy.esetek):
            for kid, mezo in (("3.12", "emberekrol_dontes"), ("3.13", "automatizalt_mukodes")):
                lepes = self._kerdes_lepes(kid, mezo, tipus="szabad", extra={"nem_gomb": True})
                if kid == "3.12" and kid not in ugy.lepesek:
                    lepes.bevezeto.append(b.szoveg("altalanos_kerdesek_bevezetes").szoveg)
                yield lepes
                if puszta_igen(ugy.mezok[mezo].ugyfel_valasza):
                    yield self._pontosito(f"{kid}/mit", kid, 0, mezo=mezo)

        # 4. modul – intézkedések és dokumentumok
        yield self._kerdes_lepes("4.1", "korabbi_intezkedes", tipus="szabad",
                                 extra={"nem_gomb": True})
        if ugy.mezok["korabbi_intezkedes"].allapot == "megvalaszolt" and ugy.mezok["korabbi_intezkedes"].ertek != "nem":
            if puszta_igen(ugy.mezok["korabbi_intezkedes"].ugyfel_valasza):
                # csak „igen”: mit tettek (Éva döntése, 2026-11-07)
                yield self._pontosito("4.1/mit", "4.1", 1, mezo="korabbi_intezkedes")
            # az intézkedés a 4.1 válaszából: ehhez kötődik a gombválasz (ELO-6: az irat elveszett)
            yield Lepes("4.1/iratok", "intezkedes_iratok", kerdes_id="4.1",
                        szoveg=idezetek(b.kerdes("4.1").pontositas)[0], nem_tudom=False,
                        extra={"intezkedes": tiszta_valasz(ugy.mezok["korabbi_intezkedes"].ertek)})
        irat = ugy.ertelmezes.get("megkereses_irat")
        if irat:
            k = b.kerdes("4.2")
            szoveg = k.kerdes.replace("[kérdőívet / szerződést / kódexet / tájékoztatót]", irat)
            yield Lepes("4.2", "iratok", kerdes_id="4.2", szoveg=szoveg, nem_tudom=False,
                        extra={"iratok": [(IRAT_NEVEK.get(irat, irat), "4.2")]})
        for eset in sorrend:
            if eset.hasznalat_allapota == "jelenlegi":
                lepes = self._eset_iratai(ugy, eset)
                if lepes:
                    yield lepes

        # 5. modul – zárás
        yield Lepes("5.1", "jogi_kerdesek", kerdes_id="5.1", szoveg=b.kerdes("5.1").kerdes, nem_tudom=False)
        yield self._kerdes_lepes("5.2", "tanacsadas_formaja")
        yield Lepes("5.3", "osszefoglalo", kerdes_id=None, szoveg=self.osszefoglalo(ugy), nem_tudom=False)
        yield Lepes("5.4", "lezaras", kerdes_id=None, szoveg=b.szoveg("lezaras_megerositese").szoveg,
                    nem_tudom=False)

    # --- 2. modul ---------------------------------------------------------------

    def _rovid_esetfelvetel(self, ugy: Ugy, most: datetime, teruletek: set[str] | None = None):
        """2.E: minden új (jelenlegi) programnál egyszer; ugyanannál a programnál átveszi a korábbi választ.
        `teruletek`: csak az ezeken a területeken felvett programok (None: mind, pl. a 2.11 kiegészítései)."""
        b = self.bank
        for eset in ugy.esetek:
            if eset.hasznalat_allapota != "jelenlegi":
                continue
            if teruletek is not None and eset.feltarasi_terulet not in teruletek:
                continue
            e = eset.eset_id
            elozo = self._ugyanaz_a_program(ugy, eset)
            if elozo is not None:
                self._2e_atvetele(ugy, eset, elozo, most)
                continue
            k = b.kerdes("2.E.1")
            yield Lepes(f"{e}/2.E.1", "esetfelvetel", kerdes_id="2.E.1", eset_id=e, szoveg=k.kerdes,
                        valaszok=CIMKEK["hozzaferes_modja"][1], magyarazat=k.ha_nem_erti,
                        extra={"program": self._program(ugy, e),
                               "csomag_pontosito": idezetek(k.pontositas)[0]})
            if eset.mezok["hozzaferes_modja"].ertek == "sajat_fejlesztes_api":
                k2 = b.kerdes("2.E.2")
                yield Lepes(f"{e}/2.E.2", "fejleszto", kerdes_id="2.E.2", eset_id=e, szoveg=k2.kerdes,
                            magyarazat=k2.ha_nem_erti)
            ismeretlen = (eset.mezok["eszkoz_neve"].ertek or "").strip() == "ismeretlen program"
            semmit_nem_tud = (eset.mezok["hozzaferes_modja"].allapot == "nem_tudja"
                              and eset.mezok["elofizetesi_konstrukcio"].allapot == "nem_tudja")
            if (semmit_nem_tud and not ismeretlen and f"{e}/2.E.3" not in ugy.lepesek
                    and eset.mezok["eszkoz_szallitoja"].allapot == "nem_kerdeztuk" and self._most is not None):
                # ELO-7: aki a programról semmit sem tud, attól a szállítót sem kérdezzük; tennivaló lesz belőle
                # (Éva döntése, 2026-11-19)
                self.kezelo.nem_tudja(ugy, "eszkoz_szallitoja", "[a 2.E.1 válaszából: a programról nem tud többet]",
                                      self._most, e, "2.E.3")
                self.kezelo.lepes(ugy, f"{e}/2.E.3", {"kerdes_id": "2.E.3", "eset_id": e, "mezo": "eszkoz_szallitoja",
                                                      "allapot": "levezetve", "modul": 2}, self._most)
            if ugy.ertelmezes.get(f"{e}/szallito_a_nevbol") is not True and not ismeretlen:
                # ismeretlen programnál, amíg a neve nem ismert, a szállító-kérdés elmarad (Éva döntése, 2026-11-06)
                yield self._kerdes_lepes("2.E.3", "eszkoz_szallitoja", tipus="szabad", eset=eset)
            hozzaferes = eset.mezok["hozzaferes_modja"]
            # az előfizetés kezdete (2.E.4) kivezetve (Éva döntése, 2026-11-19: a szabályzat a jelenre és a
            # jövőre készül)

    def _ugyanaz_a_program(self, ugy: Ugy, eset: Eset) -> Eset | None:
        nev = (eset.mezok["eszkoz_neve"].ertek or "").strip().casefold()
        if nev == "ismeretlen program":
            # két név nélküli program nem azonos (ELO-6: a HR-program a webshop-chat 2.E-jét kapta)
            return None
        for masik in ugy.esetek:
            if masik is eset:
                return None
            if (masik.hasznalat_allapota == "jelenlegi"
                    and (masik.mezok["eszkoz_neve"].ertek or "").strip().casefold() == nev
                    and self._kesz(ugy, f"{masik.eset_id}/2.E.1")):
                return masik
        return None

    def _2e_atvetele(self, ugy: Ugy, eset: Eset, elozo: Eset, most: datetime) -> None:
        """Ugyanaz a program más célra: a 2.E válaszait nem kérdezi újra (2. modul, közös szabályok)."""
        kulcs = f"{eset.eset_id}/2.E.1"
        if kulcs in ugy.lepesek:
            return
        for mezo in ("elofizetesi_konstrukcio", "elofizetes_kezdete", "hozzaferes_modja", "fejleszto",
                     "alapmodell_szolgaltato", "eszkoz_szallitoja"):
            forras = elozo.mezok[mezo]
            if forras.allapot != "nem_kerdeztuk":
                eset.mezok[mezo] = Mezo(forras.ertek, f"[ugyanaz a program, lásd {elozo.eset_id}] "
                                        f"{forras.ugyfel_valasza or ''}".strip(), forras.allapot)
        self.kezelo.lepes(ugy, kulcs, {"kerdes_id": "2.E.1", "eset_id": eset.eset_id, "allapot": "atveve",
                                       "forras_eset": elozo.eset_id, "modul": 2}, most)

    def _programfelvetel(self, ugy: Ugy, terulet: str) -> Lepes:
        szoveg = self._teruleti_kovetes()
        segitseg = idezetek(self.bank.kerdes("2.1").pontositas)[0]
        return Lepes(f"{terulet}/programok", "programfelvetel", kerdes_id=terulet, szoveg=szoveg, nem_tudom=False,
                     extra={"segitseg": segitseg, "meglevok": self._esetlista_elemek(ugy, "jelenlegi"),
                            "felvett": self._rekord(ugy, f"{terulet}/programok").get("esetek", [])})

    def _teruleti_kovetes(self) -> str:
        szabaly = next(s for s in self.bank.szabalyok if s["id"].startswith("2.2_2_2_9"))
        return [i for i in idezetek(szabaly["leiras"][0]) if "program" in i][0]

    def _tervezett_felvetel(self) -> Lepes:
        k = self.bank.kerdes("2.10")
        p = idezetek(k.pontositas)
        return Lepes("2.10/programok", "tervezett_felvetel", kerdes_id="2.10", szoveg=p[0], nem_tudom=False,
                     valaszok=CIMKEK["bevezetes_allapota"][1], extra={"idopont_kerdes": p[1]})

    def _esetlista(self, ugy: Ugy) -> Lepes:
        b = self.bank
        jelenlegi = self._esetlista_elemek(ugy, "jelenlegi")
        tervezett = self._esetlista_elemek(ugy, "tervezett")
        if not jelenlegi and not tervezett:
            szabaly = next(s for s in b.szabalyok if s["id"] == "2.11")
            szoveg = idezetek(szabaly["feltetel"])[0]
        else:
            szoveg = b.szoveg("esetlista_megerosites").szoveg
            szoveg = szoveg.replace("[program – mire, soronként]",
                                    "\n" + "\n".join(f"- {p} – {c}" if c else f"- {p}" for _, p, c in jelenlegi)
                                    if jelenlegi else "–")
            tervezett_sorok = []
            for e, p, c in tervezett:
                allapot = ugy.eset(e).mezok["bevezetes_allapota"]
                sor = f"- {c}" + (f" ({p})" if p and p != "még nincs kiválasztva"
                                  and p.strip().casefold() not in (c or "").strip().casefold() else "")
                if allapot.allapot != "nem_kerdeztuk":
                    sor += f" – {self._mezo_szovege('bevezetes_allapota', allapot)}"
                tervezett_sorok.append(sor)
            szoveg = szoveg.replace("[mit – hol tart a döntés]",
                                    "\n" + "\n".join(tervezett_sorok) if tervezett_sorok else "–")
        return Lepes("2.11", "esetlista", kerdes_id=None, szoveg=szoveg, nem_tudom=False,
                     valaszok=CIMKEK["bevezetes_allapota"][1],
                     extra={"ures": not jelenlegi and not tervezett, "segitseg": self._teruleti_kovetes(),
                            "idopont_kerdes": idezetek(b.kerdes("2.10").pontositas)[1],
                            "tervezett_kerdes": idezetek(b.kerdes("2.10").pontositas)[0]})

    def _esetlista_elemek(self, ugy: Ugy, allapot: str) -> list[tuple[str, str, str]]:
        return [(e.eset_id, self._program(ugy, e.eset_id), e.mezok["felhasznalasi_cel"].ertek or "")
                for e in ugy.esetek if e.hasznalat_allapota == allapot]

    # --- 3. modul ---------------------------------------------------------------

    def eset_teruletei(self, ugy: Ugy, eset: Eset) -> set[str]:
        """Mely területeken került elő az eset (a felvétel területe és ahol később újra említette)."""
        t = {eset.feltarasi_terulet} if eset.feltarasi_terulet else set()
        for terulet in TERULETEK:
            if eset.eset_id in self._rekord(ugy, f"{terulet}/programok").get("esetek", []):
                t.add(terulet)
        return t

    def eset_csoportja(self, ugy: Ugy, eset: Eset) -> int:
        if eset.hasznalat_allapota == "tervezett":
            return 4
        t = self.eset_teruletei(ugy, eset)
        e = eset.eset_id
        if t & EMBEREKROL_TERULETEK or ugy.ertelmezes.get(f"{e}/emberekrol_2_modulban") is True:
            return 1
        if t & KIVULALLO_TERULETEK or ugy.ertelmezes.get(f"{e}/kivulallohoz_jut_2_modulban") is True:
            return 2
        return 3

    def esetek_sorrendje(self, ugy: Ugy) -> list[Eset]:
        """Rögzített csoportsorrend; csoporton belül a felvétel (a 2.11-es lista) sorrendje."""
        return sorted(ugy.esetek, key=lambda e: (self.eset_csoportja(ugy, e), ugy.esetek.index(e)))

    def _eset_lepesei(self, ugy: Ugy, eset: Eset, n: int, osszesen: int, most: datetime):
        e = eset.eset_id
        mezok = eset.mezok
        teny = lambda kulcs: ugy.ertelmezes.get(f"{e}/{kulcs}")  # noqa: E731
        nyito = {"eset_nyito": (n, osszesen)}

        if eset.hasznalat_allapota == "tervezett":
            yield self._kerdes_lepes("3.T.1", "felhasznalasi_cel", tipus="szabad", eset=eset, extra=nyito)
            yield self._kerdes_lepes("3.T.2", "felhasznalok", tipus="szabad", eset=eset)
            yield self._kerdes_lepes("3.T.3", "erintett_szemelyek", eset=eset)
            if mezok["bevezetes_allapota"].allapot == "nem_kerdeztuk":
                yield self._kerdes_lepes("3.T.4", "bevezetes_allapota", eset=eset)
            if mezok["tervezett_idopont"].allapot == "nem_kerdeztuk":
                yield self._kerdes_lepes("3.T.5", "tervezett_idopont", tipus="szabad", eset=eset)
            return

        teruletek = self.eset_teruletei(ugy, eset)
        # Éva döntései (2026-11-19, ELO-6 után): programonként csak a cél, és ami a célból nem nyilvánvaló.
        # Kihúzva: 3.2, 3.3, 3.4.0–3.4.3, 3.5, 3.6, 3.8, 3.11 és a 3.7, 3.9.1 pontosítója. Emberekről szóló
        # döntést és automatizálást két általános kérdés kérdez a mélyítés után (3.12, 3.13).
        def nehez_eset() -> bool:
            # nehéz eset (Éva döntése, 2026-11-19): HR, kamera, fizetőképesség területe, vagy a cél szerint
            # emberekről szóló adatot dolgoz fel. ELO-7 után: mélyítő kérdés egyáltalán nincs, a részleteket
            # az ügyvéd külön tisztázza.
            nehez = (bool(teruletek & EMBEREKROL_TERULETEK) or teny("elemzest_mar_elmondta") is True
                     or (teny("jel_4") is True and teny("nyilvanos_felulet") is not True))
            if nehez and f"{e}/nehez_eset" not in ugy.lepesek and self._most is not None:
                self.kezelo.lepes(ugy, f"{e}/nehez_eset", {
                    "eset_id": e, "allapot": "levezetve", "modul": 3,
                    "megjegyzes": "emberekről szóló elemzés, döntés vagy megfigyelés lehet: az ügyvéd külön tisztázza"},
                    self._most)
            return nehez

        if nehez_eset():
            return
        if (teny("cel_konkret") is True and mezok["felhasznalasi_cel"].allapot == "megvalaszolt"
                and f"{e}/3.1" not in ugy.lepesek and self._most is not None):
            # a 2. modulban elhangzott konkrét cél marad, nincs kérdés és megerősítés (Éva döntése, 2026-11-19)
            self.kezelo.lepes(ugy, f"{e}/3.1", {"kerdes_id": "3.1", "eset_id": e, "mezo": "felhasznalasi_cel",
                                                "allapot": "levezetve"}, self._most)
            ugy.beszelgetes.get("elore", {}).pop(f"{e}/felhasznalasi_cel", None)
        yield self._kerdes_lepes("3.1", "felhasznalasi_cel", tipus="szabad", eset=eset, extra=nyito)
        if nehez_eset():   # a 3.1 válaszából derült ki
            return
        nyilvanos = teny("nyilvanos_felulet") is True
        if nyilvanos:
            self._celbol(ugy, eset, "3.2", "felhasznalok", "bárki (kívülállók a nyilvános felületen)", most)
            if teny("kivulallo_hasznalja") is None:
                self.kezelo.ertelmezes_beallitasa(ugy, f"{e}/kivulallo_hasznalja", True)
        kimenet_celbol = teny("kimenet_a_celbol") or (["nyilvanos"] if nyilvanos else None)
        if kimenet_celbol:
            self._celbol(ugy, eset, "3.3", "kimenet_felhasznalasa", list(kimenet_celbol), most)
        kimenet = mezok["kimenet_felhasznalasa"].ertek or []

        # 7. lépés – érintettek (ha a célból nem nyilvánvaló)
        erintett_celbol = teny("erintettek_a_celbol") or (["ugyfelek", "nyilvanossag"] if nyilvanos else None)
        if erintett_celbol:
            self._celbol(ugy, eset, "3.7", "erintett_szemelyek", list(erintett_celbol), most)
        yield self._kerdes_lepes("3.7", "erintett_szemelyek", eset=eset, extra=nyito)

        # 9. lépés – közvetlen kapcsolat kívülállóval: csak ha a terület vagy a cél erre utal
        if nyilvanos:
            self._celbol(ugy, eset, "3.9.0", "kozvetlen_interakcio", "igen", most)
        elif not teruletek & {"2.4", "2.5"} and teny("magatol_kommunikal") is not True:
            self._levezetes(ugy, eset, "kozvetlen_interakcio", "nem", "1", 2, most)
        yield self._kerdes_lepes("3.9.0", "kozvetlen_interakcio", eset=eset, extra=nyito)
        if mezok["kozvetlen_interakcio"].ertek == "igen":
            yield self._kerdes_lepes("3.9.1", "kozvetlen_interakcio", tipus="szabad", eset=eset, kulcs=f"{e}/3.9.1",
                                     extra=nyito)

        # 10. lépés – készített tartalom
        fajta = teny("tartalom_fajtaja")
        if fajta:
            self._levezetes(ugy, eset, "generalt_tartalom", list(fajta), "1", 3, most)
        else:
            yield self._kerdes_lepes("3.10.0", "generalt_tartalom", eset=eset, extra=nyito)
        tartalom = mezok["generalt_tartalom"].ertek or []
        # a valósághűség minden kép-, hang- és videókészítésnél, kivéve, ha a kimenet bizonyosan belső
        if set(tartalom) & {"kep", "hang", "video"} and kimenet != ["belso"]:
            yield self._kerdes_lepes("3.10.1", "generalt_tartalom", tipus="szabad", eset=eset, kulcs=f"{e}/3.10.1",
                                     extra=nyito)

        # 11. lépés – személyes adat: kivezetve (Éva döntése, 2026-11-19). Bármely programba kerülhet
        # személyes adat és üzleti titok; a belső szabályzat és az ügyvéd kezeli, a munkaanyag jelzi.

    def _celbol(self, ugy: Ugy, eset: Eset, kerdes_id: str, mezo: str, ertek: Any, most: datetime) -> None:
        """A célból nyilvánvaló érték (Éva döntése, 2026-11-19): a lépés elmarad, megerősítés sincs; az
        összefoglalóban „a korábbi válaszai alapján” jelöléssel látszik, az ügyfél ott javíthatja."""
        kulcs = f"{eset.eset_id}/{kerdes_id}"
        if kulcs in ugy.lepesek or eset.mezok[mezo].allapot != "nem_kerdeztuk":
            return
        indok = cimke(mezo, ertek) if mezo in CIMKEK else str(ertek)
        self.kezelo.levezetett_ertek(ugy, mezo, ertek, "1", indok, most, eset.eset_id)
        self.kezelo.lepes(ugy, kulcs, {"kerdes_id": kerdes_id, "eset_id": eset.eset_id, "mezo": mezo,
                                       "ertek": ertek, "allapot": "levezetve", "modul": 3}, most)
        ugy.beszelgetes.get("elore", {}).pop(f"{eset.eset_id}/{mezo}", None)

    def _levezetes(self, ugy: Ugy, eset: Eset, mezo: str, ertek: Any, lepes: str, szabaly: int,
                   most: datetime) -> None:
        """A rövid út: a lépés elmarad, a levezetett érték a kérdésbank rövid út táblázatából jön."""
        sorszam = {"sajat_nev_alatt": "3.8", "kozvetlen_interakcio": "3.9.0", "generalt_tartalom": "3.10.0",
                   "szemelyekrol_szolo_dontes": "3.5"}[mezo]
        kulcs = f"{eset.eset_id}/{sorszam}"
        if kulcs in ugy.lepesek:
            return
        if mezo == "generalt_tartalom":
            indok = cimke(mezo, ertek)
        else:
            indok = self.bank.rovid_ut[szabaly]["levezetett_ertek"].strip("„”")
        self.kezelo.levezetett_ertek(ugy, mezo, ertek, lepes, indok, most, eset.eset_id)
        self.kezelo.lepes(ugy, kulcs, {"kerdes_id": sorszam, "eset_id": eset.eset_id, "mezo": mezo,
                                       "ertek": ertek, "allapot": "levezetve", "modul": 3}, most)

    def _dontes_4_2_alapjan(self, ugy: Ugy, eset: Eset, ertek: str, most: datetime) -> None:
        """Az 5. lépés elmarad, mert a 4.2 válaszából kiderül a döntés (értelmezett tény)."""
        kulcs = f"{eset.eset_id}/3.5"
        if kulcs in ugy.lepesek:
            return
        szoveg = eset.mezok["szemelyekrol_szolo_dontes"].ugyfel_valasza
        self.kezelo.valasz(ugy, "szemelyekrol_szolo_dontes", ertek, szoveg, most, eset.eset_id)
        self.kezelo.lepes(ugy, kulcs, {"kerdes_id": "3.5", "eset_id": eset.eset_id,
                                       "mezo": "szemelyekrol_szolo_dontes", "ertek": ertek,
                                       "allapot": "ertelmezve", "modul": 3}, most)

    # --- 4. modul ---------------------------------------------------------------

    IRAT_FELTETELEK = {
        "4.3.1": [("a szállítóval kötött szerződés", "szerzodes"),
                  ("a szállító termékleírása vagy használati útmutatója", "termekleiras")],
        "4.3.2": [("a szállítóval kötött szerződés", "szerzodes")],
        "4.3.3": [("írásos megállapodás a fejlesztővel", "fejlesztes"),
                  ("az alapmodell szolgáltatójának feltételei vagy a vele kötött szerződés", "szerzodes"),
                  ("az ügyfeleikkel kötött szerződés", "szerzodes")],
        "4.3.4": [("a vállalati szerződés", "szerzodes")],
        "4.3.5": [("a termék leírása vagy dokumentációja", "termekleiras")],
        "4.3.6": [("a szállító termékleírása vagy használati útmutatója", "termekleiras")],
    }
    # Éva döntése (2026-11-01, 13. pont): szabványos előfizetésnél nincs szállítói szerződés kérés
    SZABVANYOS_ELOFIZETES = {"ingyenes_fiok", "egyeni_elofizetes", "ceges_elofizetes"}

    def ismert_szolgaltato_feljegyzes(self, ugy: Ugy, eset: Eset) -> str | None:
        """Az ügyvédnek: ismert szolgáltató szabványos csomagjánál a nyilvános dokumentációt ő keresi meg."""
        m = eset.mezok
        if eset.hasznalat_allapota == "jelenlegi" and self._ismert_szolgaltato(ugy, eset):
            kezdet = m["elofizetes_kezdete"]
            mikortol = (kezdet.ugyfel_valasza or "").strip() if kezdet.allapot != "nem_kerdeztuk" else ""
            return (f"Ismert szolgáltató ({m['elofizetesi_konstrukcio'].ertek or 'csomag: nem ismert'}): "
                    f"a nyilvános feltételeket és dokumentációt az ügyvéd keresi meg"
                    + (f", az előfizetés kezdetétől: {mikortol}" + (" (nem pontos)" if kezdet.allapot == "nem_tudja" else "")
                       if mikortol else "") + ".")
        return None

    def _ismert_szolgaltato(self, ugy: Ugy, eset: Eset) -> bool:
        """Ismert szolgáltató (a névből kiderül), nem egyedi vállalati szerződés és nem saját fejlesztés: a
        feltételek és a dokumentáció nyilvános (Éva döntése, 2026-11-19, a hozzáférés módjától függetlenül)."""
        return (ugy.ertelmezes.get(f"{eset.eset_id}/szallito_a_nevbol") is True
                and eset.mezok["hozzaferes_modja"].ertek not in ("vallalati_szerzodes", "sajat_fejlesztes_api"))

    def _eset_iratai(self, ugy: Ugy, eset: Eset) -> Lepes | None:
        m = eset.mezok
        e = eset.eset_id
        teljesul = []
        if (m["eszkoz_neve"].ertek or "").strip() == ISMERETLEN_PROGRAM_NEV:
            # ELO-7: amíg a program neve nem ismert, iratot nem kérünk; a tennivalólista úgyis jelzi, hogy
            # ki kell deríteni, melyik program az (Éva döntése, 2026-11-19)
            return None
        if self._ismert_szolgaltato(ugy, eset):
            if f"{e}/4.3/ismert" not in ugy.lepesek and self._most is not None:
                self.kezelo.lepes(ugy, f"{e}/4.3/ismert", {
                    "kerdes_id": "4.3", "eset_id": e, "allapot": "levezetve", "modul": 4,
                    "megjegyzes": self.ismert_szolgaltato_feljegyzes(ugy, eset)}, self._most)
            if "2.5" not in self.eset_teruletei(ugy, eset):
                return None
        szabvanyos = m["hozzaferes_modja"].ertek in self.SZABVANYOS_ELOFIZETES
        if (self._rekord(ugy, f"{e}/3.4.0").get("ertek") == "igen" or f"{e}/nehez_eset" in ugy.lepesek
                or ugy.ertelmezes.get(f"{e}/elemzest_mar_elmondta") is True
                or m["szemelyekrol_szolo_dontes"].ertek in ("igen", "reszben")):
            if not szabvanyos:
                teljesul.append("4.3.1")
            elif ugy.ertelmezes.get(f"{e}/szallito_a_nevbol") is not True:
                teljesul.append("4.3.6")
            elif f"{e}/4.3/ismert" not in ugy.lepesek and self._most is not None:
                # ismert szolgáltató, szabványos előfizetés: nincs iratkérés, a dokumentáció nyilvános; az ügyvéd
                # maga keresi meg az előfizetés kezdetétől (Éva döntése, 2026-11-08); feljegyzés a munkaanyaghoz
                self.kezelo.lepes(ugy, f"{e}/4.3/ismert", {
                    "kerdes_id": "4.3", "eset_id": e, "allapot": "levezetve", "modul": 4,
                    "megjegyzes": self.ismert_szolgaltato_feljegyzes(ugy, eset)}, self._most)
        if (not szabvanyos and (m["sajat_nev_alatt"].ertek in ("ceg_neven", "mindketto")
                                or m["sajat_nev_alatt"].allapot == "nem_tudja")) \
                or m["kozvetlen_interakcio"].ertek == "igen":
            # kívülállókkal közvetlenül kommunikál, a szállító nem ismert: ki a szolgáltató, ki tájékoztat
            # (50. cikk (1); Éva döntése, 2026-11-19)
            teljesul.append("4.3.2")
        if m["hozzaferes_modja"].ertek == "sajat_fejlesztes_api":
            teljesul.append("4.3.3")
        if m["hozzaferes_modja"].ertek == "vallalati_szerzodes":
            teljesul.append("4.3.4")
        if "2.5" in self.eset_teruletei(ugy, eset):
            teljesul.append("4.3.5")
        if not teljesul:
            return None
        program = self._program(ugy, e)
        szovegek, iratok = [], []
        for kid in teljesul:
            szoveg = self.bank.kerdes(kid).kerdes
            if program == "ismeretlen program":
                # a név nem ismert: a címke fölötte mutatja, melyik programról van szó (ELO-5)
                szoveg = (szoveg.replace("A(z) [program] programhoz", "Ehhez a programhoz")
                          .replace("A(z) [program] programra", "Erre a programra")
                          .replace("A(z) [program] fejlesztéséről", "A program fejlesztéséről"))
            szovegek.append(szoveg.replace("[program]", program))
            for nev, tipus in self.IRAT_FELTETELEK[kid]:
                if nev not in [i for i, _ in iratok]:
                    iratok.append((nev, tipus))
        if len(szovegek) > 1:
            # több feltétel: a leghosszabb (a legtöbb iratot felsoroló) kérdés, az iratok összesített listájával
            szovegek = [max(szovegek, key=len)]
            nevek = [n for n, _ in iratok]
            if not all(n in szovegek[0] for n in nevek):
                szovegek = [szovegek[0].split("?")[0].split(" megvan-e")[0] + " megvan-e "
                            + ", és ".join(nevek) + "?"]
        return Lepes(f"{e}/4.3", "iratok", kerdes_id="4.3", eset_id=e, szoveg=" ".join(szovegek),
                     magyarazat=next(s for s in self.bank.szabalyok if s["id"] == "4.3")["ha_nem_erti"],
                     nem_tudom=False, extra={"iratok": iratok, "feltetelek": teljesul})

    # --- lépésépítők -------------------------------------------------------------

    def _kerdes_lepes(self, kerdes_id: str, mezo: str, tipus: str | None = None, eset: Eset | None = None,
                      extra: dict | None = None, kulcs: str | None = None) -> Lepes:
        k = self.bank.kerdes(kerdes_id)
        if tipus is None:
            tipus = "tobbes" if mezo in TOBBES else "zart"
        e = eset.eset_id if eset else None
        szoveg = k.kerdes
        magyarazat = k.ha_nem_erti
        if kerdes_id in TERVEZETT_MAGYARAZAT:
            magyarazat = self.bank.kerdes(TERVEZETT_MAGYARAZAT[kerdes_id]).ha_nem_erti
        return Lepes(kulcs or (f"{e}/{kerdes_id}" if e else kerdes_id), tipus, kerdes_id=kerdes_id, eset_id=e,
                     mezo=mezo, szoveg=szoveg, valaszok=CIMKEK[mezo][1] if tipus in ("zart", "tobbes") else [],
                     magyarazat=magyarazat, extra=dict(extra or {}))

    def _igen_nem(self, kerdes_id: str, eset: Eset | None = None, ugy: Ugy | None = None) -> Lepes:
        k = self.bank.kerdes(kerdes_id)
        e = eset.eset_id if eset else None
        szoveg = k.kerdes
        if kerdes_id == "2.1" and ugy is not None and not any(
                x.hasznalat_allapota == "jelenlegi" and x.feltarasi_terulet != "2.1" for x in ugy.esetek):
            szoveg = idezetek(k.egyeb["kerdes_elso"])[0]   # még nincs felírt program: az eredeti szöveg
        return Lepes(f"{e}/{kerdes_id}" if e else kerdes_id, "igen_nem", kerdes_id=kerdes_id, eset_id=e,
                     szoveg=szoveg, magyarazat=k.ha_nem_erti)

    def _pontosito(self, kulcs: str, kerdes_id: str, index: int, mezo: str, eset: Eset | None = None) -> Lepes:
        """A kérdésbank pontosító kérdése (szó szerint), ha a feltétele zárt válaszból eldönthető."""
        szoveg = idezetek(self.bank.kerdes(kerdes_id).pontositas)[index]
        return Lepes(kulcs, "szabad", kerdes_id=kerdes_id, eset_id=eset.eset_id if eset else None, mezo=mezo,
                     szoveg=szoveg, extra={"pontosito": True})

    def _bevezeto_hozzaadasa(self, ugy: Ugy, lepes: Lepes) -> None:
        """Átvezetések és esetnyitó: a modul, illetve az eset első még fel nem tett lépése előtt."""
        b = self.bank
        modul = int(lepes.kerdes_id.split(".")[0]) if lepes.kerdes_id and lepes.kerdes_id[0].isdigit() else None
        if lepes.kulcs in ("5.3", "5.4"):
            modul = 5
        if lepes.kulcs == "2.11":
            modul = 2
        if modul is None:
            return
        # a levezetett (kérdés nélkül rögzített) lépések nem számítanak: az átvezetés az első ténylegesen
        # feltett kérdés elé kerül (ELO-7: a nehéz eset kérdés nélkül zárul)
        elozo_lepesek = [r for r in ugy.lepesek.values() if r.get("modul") == modul and r.get("allapot") != "levezetve"]
        if not elozo_lepesek:
            atvezetes = {1: "vallalkozas_bevezetes", 2: "atvezetes_2_modul", 3: "atvezetes_3_modul",
                         4: "atvezetes_4_modul", 5: "atvezetes_5_modul"}.get(modul)
            if atvezetes:
                lepes.bevezeto.append(b.szoveg(atvezetes).szoveg)
        if "eset_nyito" in lepes.extra and lepes.eset_id and not any(
                r.get("eset_id") == lepes.eset_id and r.get("modul") == 3 and r.get("allapot") != "levezetve"
                for r in ugy.lepesek.values()):
            # az eset első ténylegesen feltett kérdése elé (a 3.1 elmaradhat; Éva döntése, 2026-11-19)
            lepes.extra["nyito_kiirva"] = True
            eset = ugy.eset(lepes.eset_id)
            if eset.hasznalat_allapota == "tervezett" and not any(
                    r.get("eset_id") and ugy.eset(r["eset_id"]).hasznalat_allapota == "tervezett"
                    and r.get("modul") == 3 for r in ugy.lepesek.values()):
                lepes.bevezeto.append(b.szoveg("tervezett_esetek_bevezetes").szoveg)
            n, osszesen = lepes.extra["eset_nyito"]
            korabbi_nyito = any(r.get("eset_id") and r.get("eset_id") != lepes.eset_id and r.get("modul") == 3
                                and r.get("allapot") != "levezetve" for r in ugy.lepesek.values())
            sablon = "esetnyito_tovabbi" if korabbi_nyito else "esetnyito_elso"
            if eset.hasznalat_allapota == "tervezett":
                sablon = "esetnyito_tervezett"
            lepes.bevezeto.append(
                b.szoveg(sablon).szoveg.replace("[program]", self._program(ugy, lepes.eset_id))
                .replace("[cél]", eset.mezok["felhasznalasi_cel"].ertek or "")
                .replace("[n]", str(n)).replace("a [összesen]", f"{nevelo(osszesen)} {osszesen}")
                .replace("[összesen]", str(osszesen)).strip())

    # --- rögzítés lépéstípusonként -------------------------------------------------

    def _naplo(self, ugy: Ugy, lepes: Lepes, most: datetime, **rekord) -> None:
        modul = int(lepes.kerdes_id.split(".")[0]) if lepes.kerdes_id and lepes.kerdes_id[0].isdigit() else None
        if lepes.kulcs in ("5.3", "5.4"):
            modul = 5
        if lepes.kulcs == "2.11":
            modul = 2
        if lepes.kulcs == "0":
            modul = 0
        alap = {"kerdes_id": lepes.kerdes_id, "eset_id": lepes.eset_id, "mezo": lepes.mezo, "modul": modul,
                "tipus": lepes.tipus, "pontosito": bool(lepes.extra.get("pontosito"))}
        kerdes_id = lepes.kerdes_id if lepes.kerdes_id and lepes.kerdes_id[0].isdigit() else None
        self.kezelo.lepes(ugy, lepes.kulcs, {**alap, **rekord}, most, kerdes_id)

    def _rogzit_nyitas(self, ugy, lepes, valasz, most):
        self._naplo(ugy, lepes, most, ertek="kezdhetjuk", allapot="megvalaszolt")

    def _mezo_irasa(self, ugy: Ugy, lepes: Lepes, valasz: Valasz, most: datetime) -> str:
        """Egy mező írása; a pontosító kérdés válasza a mező szó szerinti válaszát egészíti ki."""
        mezok = ugy.eset(lepes.eset_id).mezok if lepes.eset_id else ugy.mezok
        regi = mezok[lepes.mezo]
        pontosito = lepes.extra.get("pontosito") or lepes.kulcs.endswith(("/3.9.1", "/3.10.1", "/hatarido"))
        if pontosito:
            # a pontosító kérdés (és a 9.1, 10.1) a mező szó szerinti válaszát egészíti ki, az értéket nem írja át
            szoveg = f"{regi.ugyfel_valasza or ''} | [{lepes.kerdes_id}] " + (valasz.szoveg or "nem tudom")
            ertek = szoveg if lepes.mezo == "megkereses_oka" else regi.ertek
            self.kezelo.valasz(ugy, lepes.mezo, ertek, szoveg, most, lepes.eset_id, regi.allapot, lepes.kerdes_id)
            return "nem_tudja" if valasz.nem_tudja else "megvalaszolt"
        if lepes.kerdes_id == "3.5" and regi.ugyfel_valasza:
            # az 5. lépés a 4.2 után: a két válasz együtt marad meg szó szerint
            szoveg = f"{regi.ugyfel_valasza} | [3.5] " + (valasz.szoveg or "nem tudom")
            allapot = "nem_tudja" if valasz.nem_tudja else "megvalaszolt"
            self.kezelo.valasz(ugy, lepes.mezo, None if valasz.nem_tudja else valasz.ertek, szoveg, most,
                               lepes.eset_id, allapot, lepes.kerdes_id)
            return allapot
        if lepes.kerdes_id == "3.4.2":
            if valasz.nem_tudja:
                return "nem_tudja"
            self.kezelo.valasz(ugy, lepes.mezo, None, valasz.szoveg, most, lepes.eset_id, "megvalaszolt",
                               lepes.kerdes_id)
            return "megvalaszolt"
        if valasz.nem_tudja:
            if lepes.mezo == "felhasznalasi_cel" and lepes.eset_id and ugy.eset(lepes.eset_id).mezok[lepes.mezo].ertek:
                # ELO-7: a „nem tudom” nem törli a már ismert (pl. a területből adódó) célt
                return "nem_tudja"
            self.kezelo.nem_tudja(ugy, lepes.mezo, valasz.szoveg or "nem tudom", most, lepes.eset_id, lepes.kerdes_id)
            return "nem_tudja"
        ertek = valasz.ertek
        if lepes.tipus == "szabad" and ertek is None:
            ertek = valasz.szoveg
        if lepes.mezo == "elofizetes_kezdete" and isinstance(ertek, str):
            # az érték a végső válasz, a pontosító kérdés nélkül; a szó szerinti válasz teljesen megmarad (ELO-5)
            ertek = re.split(r"\[pontosítás: „[^”]*”\] ", ertek)[-1].strip()
        if lepes.mezo == "elofizetes_kezdete" and ugy.ertelmezes.get(f"{lepes.eset_id}/kezdete_pontos") is False:
            # nem pontos dátum: a közelítő válasz megmarad, a kérdés a tennivalólistára kerül (Éva, 2026-11-08)
            self.kezelo.valasz(ugy, lepes.mezo, None, valasz.szoveg, most, lepes.eset_id, "nem_tudja",
                               lepes.kerdes_id)
            return "nem_tudja"
        self.kezelo.valasz(ugy, lepes.mezo, ertek, valasz.szoveg, most, lepes.eset_id, "megvalaszolt",
                           lepes.kerdes_id)
        return "megvalaszolt"

    def _rogzit_zart(self, ugy, lepes, valasz, most):
        allapot = self._mezo_irasa(ugy, lepes, valasz, most)
        self._naplo(ugy, lepes, most, ertek=valasz.ertek, ugyfel_valasza=valasz.szoveg, allapot=allapot)

    _rogzit_tobbes = _rogzit_zart
    _rogzit_szabad = _rogzit_zart

    def _rogzit_igen_nem(self, ugy, lepes, valasz, most):
        allapot = "nem_tudja" if valasz.nem_tudja else "megvalaszolt"
        self._naplo(ugy, lepes, most, ertek=None if valasz.nem_tudja else valasz.ertek,
                    ugyfel_valasza=valasz.szoveg, allapot=allapot)

    def _rogzit_programfelvetel(self, ugy, lepes, valasz, most):
        terulet = lepes.kerdes_id
        rekord = dict(self._rekord(ugy, lepes.kulcs)) or {"esetek": []}
        rekord.setdefault("esetek", [])
        uzenet = None
        if valasz.muvelet == "hozzaad":
            if not valasz.adatok.get("program", "").strip() or not valasz.adatok.get("cel", "").strip():
                raise ValueError("Adja meg a program nevét, és azt is, mire használják.")
            eset = self.kezelo.uj_eset(ugy, valasz.adatok["program"].strip(), valasz.szoveg, most,
                                       feltarasi_terulet=terulet, kerdes_id=terulet)
            self.kezelo.valasz(ugy, "felhasznalasi_cel", valasz.adatok.get("cel", "").strip(), valasz.szoveg, most,
                               eset.eset_id, kerdes_id=terulet)
            rekord["esetek"] = rekord["esetek"] + [eset.eset_id]
        elif valasz.muvelet == "meglevo":
            rekord["esetek"] = rekord["esetek"] + [valasz.adatok["eset_id"]]
            szabaly = next(s for s in self.bank.szabalyok if s["id"].startswith("2.közös"))
            uzenet = [i for i in idezetek(" ".join(t["szoveg"] for t in szabaly["tetelek"])) if "felírtam" in i][0]
            uzenet = uzenet[0].upper() + uzenet[1:] + "."
        kesz = valasz.muvelet == "kesz"
        self._naplo(ugy, lepes, most, esetek=rekord["esetek"], allapot="megvalaszolt", kesz=kesz)
        return uzenet

    def _rogzit_esetfelvetel(self, ugy, lepes, valasz, most):
        """2.E.1: a pontos program, a csomag (szó szerint) és a hozzáférés módja."""
        e = lepes.eset_id
        d = valasz.adatok
        if d.get("program") and d["program"].strip() != self._program(ugy, e):
            eset = ugy.eset(e)
            regi = eset.mezok["eszkoz_neve"]
            self.kezelo.valasz(ugy, "eszkoz_neve", d["program"].strip(),
                               f"{regi.ugyfel_valasza} | [2.E.1] {d['program'].strip()}", most, e)
        if d.get("csomag_nem_tudja"):
            self.kezelo.nem_tudja(ugy, "elofizetesi_konstrukcio", valasz.szoveg or "nem tudom", most, e, "2.E.1")
        else:
            self.kezelo.valasz(ugy, "elofizetesi_konstrukcio", d.get("csomag", "").strip(), d.get("csomag", "").strip(),
                               most, e, kerdes_id="2.E.1")
        if d.get("hozzaferes_nem_tudja"):
            self.kezelo.nem_tudja(ugy, "hozzaferes_modja", "nem tudom", most, e, "2.E.1")
        else:
            self.kezelo.valasz(ugy, "hozzaferes_modja", d["hozzaferes"], cimke("hozzaferes_modja", d["hozzaferes"]),
                               most, e, kerdes_id="2.E.1")
        self._naplo(ugy, lepes, most, ertek=d, allapot="megvalaszolt")

    def _rogzit_fejleszto(self, ugy, lepes, valasz, most):
        e = lepes.eset_id
        for mezo in ("fejleszto", "alapmodell_szolgaltato"):
            if valasz.adatok.get(f"{mezo}_nem_tudja"):
                self.kezelo.nem_tudja(ugy, mezo, "nem tudom", most, e, "2.E.2")
            else:
                szoveg = valasz.adatok.get(mezo, "").strip()
                self.kezelo.valasz(ugy, mezo, szoveg, szoveg, most, e, kerdes_id="2.E.2")
        self._naplo(ugy, lepes, most, ertek=valasz.adatok, allapot="megvalaszolt")

    def _tervezett_eset_felvetele(self, ugy: Ugy, d: dict, most: datetime, kerdes_id: str) -> Eset:
        program = (d.get("program") or "").strip() or "még nincs kiválasztva"
        eset = self.kezelo.uj_eset(ugy, program, d.get("szoveg") or program, most, hasznalat_allapota="tervezett",
                                   feltarasi_terulet="2.10", kerdes_id="2.10")
        cel = (d.get("cel") or "").strip()
        self.kezelo.valasz(ugy, "felhasznalasi_cel", cel, cel, most, eset.eset_id, kerdes_id="2.10")
        if d.get("bevezetes_nem_tudja"):
            self.kezelo.nem_tudja(ugy, "bevezetes_allapota", "nem tudom", most, eset.eset_id, "2.10")
        elif d.get("bevezetes"):
            self.kezelo.valasz(ugy, "bevezetes_allapota", d["bevezetes"], cimke("bevezetes_allapota", d["bevezetes"]),
                               most, eset.eset_id, kerdes_id="2.10")
        if d.get("idopont_nem_tudja"):
            self.kezelo.nem_tudja(ugy, "tervezett_idopont", "nem tudom", most, eset.eset_id, "2.10")
        elif (d.get("idopont") or "").strip():
            self.kezelo.valasz(ugy, "tervezett_idopont", d["idopont"].strip(), d["idopont"].strip(), most,
                               eset.eset_id, kerdes_id="2.10")
        return eset

    def _rogzit_tervezett_felvetel(self, ugy, lepes, valasz, most):
        rekord = dict(self._rekord(ugy, lepes.kulcs))
        esetek = rekord.get("esetek", [])
        if valasz.muvelet == "hozzaad":
            esetek = esetek + [self._tervezett_eset_felvetele(ugy, valasz.adatok, most, "2.10").eset_id]
        self._naplo(ugy, lepes, most, esetek=esetek, allapot="megvalaszolt", kesz=valasz.muvelet == "kesz")

    def _rogzit_esetlista(self, ugy, lepes, valasz, most):
        """2.11: megerősítés; kiegészítésnél a lista frissül, és újra elhangzik."""
        rekord = dict(self._rekord(ugy, lepes.kulcs))
        uj = rekord.get("kiegeszitesek", [])
        if valasz.muvelet == "hozzaad":
            eset = self.kezelo.uj_eset(ugy, valasz.adatok["program"].strip(), valasz.szoveg, most,
                                       feltarasi_terulet="2.11", kerdes_id="2.1")
            self.kezelo.valasz(ugy, "felhasznalasi_cel", valasz.adatok.get("cel", "").strip(), valasz.szoveg, most,
                               eset.eset_id, kerdes_id="2.1")
            uj = uj + [eset.eset_id]
        elif valasz.muvelet == "hozzaad_tervezett":
            uj = uj + [self._tervezett_eset_felvetele(ugy, valasz.adatok, most, "2.10").eset_id]
        elif valasz.muvelet == "torol":
            # az ügyfél egy felírt programot töröl (pl. kétszer írta fel); a törlés az eseménynaplóban marad
            self.kezelo.eset_torlese(ugy, valasz.adatok["eset_id"], most)
            uj = [e for e in uj if e != valasz.adatok["eset_id"]]
        elif valasz.muvelet == "javit":
            # a program nevének vagy céljának javítása: az eredeti válasz is megmarad
            e = valasz.adatok["eset_id"]
            for mezo, kulcs in (("eszkoz_neve", "program"), ("felhasznalasi_cel", "cel")):
                uj_ertek = (valasz.adatok.get(kulcs) or "").strip()
                regi = ugy.eset(e).mezok[mezo]
                if uj_ertek and uj_ertek != regi.ertek:
                    self.kezelo.valasz(ugy, mezo, uj_ertek,
                                       f"{regi.ugyfel_valasza or ''} | [javítás a 2.11-nél] {uj_ertek}".strip(" |"),
                                       most, e)
        self._naplo(ugy, lepes, most, kiegeszitesek=uj, ugyfel_valasza=valasz.szoveg,
                    allapot="megvalaszolt", kesz=valasz.muvelet == "rendben")

    def _rogzit_iratok(self, ugy, lepes, valasz, most):
        """4.2 és 4.3: iratonként megvan / nincs / nem tudom."""
        tetelek = []
        for nev, tipus in lepes.extra["iratok"]:
            allapot = valasz.adatok[nev]
            self.kezelo.dokumentum(ugy, nev, allapot, most, lepes.eset_id)
            tetelek.append({"megnevezes": nev, "tipus": tipus, "allapot": allapot})
        self._naplo(ugy, lepes, most, iratok=tetelek, allapot="megvalaszolt")

    def _rogzit_intezkedes_iratok(self, ugy, lepes, valasz, most):
        """4.1 pontosítása: a megnevezett intézkedések írásos anyagai."""
        rekord = dict(self._rekord(ugy, lepes.kulcs))
        tetelek = rekord.get("iratok", [])
        if valasz.muvelet == "hozzaad":
            nev = valasz.adatok["megnevezes"].strip()
            self.kezelo.dokumentum(ugy, nev, valasz.adatok["allapot"], most)
            tetelek = tetelek + [{"megnevezes": nev, "tipus": "4.1", "allapot": valasz.adatok["allapot"]}]
        self._naplo(ugy, lepes, most, iratok=tetelek, allapot="megvalaszolt", kesz=valasz.muvelet == "kesz")

    def _rogzit_jogi_kerdesek(self, ugy, lepes, valasz, most):
        uzenet = None
        if valasz.muvelet == "hozzaad":
            uzenet = self.jogi_kerdes(ugy, valasz.szoveg, most, valasz.adatok.get("eset_id"))
        self._naplo(ugy, lepes, most, allapot="megvalaszolt", kesz=valasz.muvelet == "kesz")
        return uzenet

    def _rogzit_osszefoglalo(self, ugy, lepes, valasz, most):
        """5.3: „rendben” → megerősítve; kihagyás → nem; javítás → a mező frissül, az eredeti megmarad."""
        if valasz.muvelet == "javitas":
            d = valasz.adatok
            mezok = ugy.eset(d["eset_id"]).mezok if d.get("eset_id") else ugy.mezok
            ertek = d.get("ertek", mezok[d["mezo"]].ertek)
            if CIMKEK.get(d["mezo"]) is None and "ertek" not in d:
                ertek = valasz.szoveg
            self.kezelo.zaras_elotti_javitas(ugy, d["mezo"], ertek, valasz.szoveg, most, d.get("eset_id"))
            self._naplo(ugy, lepes, most, allapot="megvalaszolt", kesz=False)
            return None
        megerositve = valasz.muvelet == "rendben"
        self.kezelo.osszefoglalo_megerositese(ugy, megerositve, most)
        self._naplo(ugy, lepes, most, ertek=megerositve, ugyfel_valasza=valasz.szoveg, allapot="megvalaszolt")

    def _rogzit_lezaras(self, ugy, lepes, valasz, most):
        """5.4: lezárás és a tennivalólista átadása; kiegészítésnél az 5.3 és az 5.4 újra elhangzik."""
        if valasz.muvelet == "kiegeszit":
            eset = self.kezelo.uj_eset(ugy, valasz.adatok["program"].strip(), valasz.szoveg, most,
                                       feltarasi_terulet="5.4", kerdes_id="2.1")
            self.kezelo.valasz(ugy, "felhasznalasi_cel", valasz.adatok.get("cel", "").strip(), valasz.szoveg, most,
                               eset.eset_id, kerdes_id="2.1")
            for kulcs in ("5.3", "5.4"):
                self.kezelo.lepes_torlese(ugy, kulcs)
            ugy.munkamenet.osszefoglalo_megerositve = None
            self.kezelo.tarolo.mentes(ugy)
            return None
        self._naplo(ugy, lepes, most, ertek="lezarva", allapot="megvalaszolt")
        self.kezelo.lezaras(ugy, most)
        return self.tennivalolista_szovege(ugy)

    # --- pótlás (a zárás után) -------------------------------------------------------

    def _potlas_kor(self, ugy: Ugy) -> int:
        return 1 + sum(1 for e in ugy.munkamenet.esemenynaplo if e["esemeny"] == "potlas_vege")

    def _potlas_kovetkezo(self, ugy: Ugy, most: datetime) -> Lepes:
        kor = self._potlas_kor(ugy)
        belepes = f"P{kor}/belepes"
        if belepes not in ugy.lepesek:
            osszes = self.tennivalok(ugy)
            nyitott = [t for t in osszes if t.tipus != "irat_kuldendo"]
            if not osszes:
                return Lepes("vege", "vege", szoveg=self.bank.szoveg("tennivalolista_ures").szoveg)
            if not nyitott:
                # kérdés nincs, de irat még hátravan: a tennivalólista rögzített mondatai a listával
                atadas = self.bank.szoveg("tennivalolista_atadasa").szoveg
                fejlec = "**Ami még hátravan:**"
                kuldes = next(m for m in atadas.split("\n") if m.startswith("A hiányzó válaszokat"))
                kuldes = self._email_beillesztese(kuldes[kuldes.index("Az iratokat"):]).replace(
                    "[ügyszám]", ugy.ugy_azonosito)
                return Lepes("vege", "vege", szoveg=f"{fejlec}\n\n{self._lista(ugy, osszes)}\n\n{kuldes}")
            return Lepes(belepes, "potlas_belepes", nem_tudom=False,
                         szoveg=self.bank.szoveg("potlas_belepes").szoveg.replace("[n]", str(len(nyitott))),
                         extra={"tetelek": [asdict(t) for t in nyitott]})
        for tetel in ugy.lepesek[belepes]["tetelek"]:
            kulcs = f"P{kor}/{tetel['kulcs']}"
            if kulcs not in ugy.lepesek:
                t = Tennivalo(**tetel)
                if self._potlas_kihagyhato(ugy, t, kulcs, most):
                    continue
                return self._potlas_lepes(ugy, t, kulcs)
        for lepes in self._potlas_uj_esetek(ugy, kor, most):
            if not self._kesz(ugy, lepes.kulcs):
                self._bevezeto_hozzaadasa(ugy, lepes)
                return lepes
        return Lepes(f"P{kor}/vege", "potlas_vege", szoveg=self.potlas_vege_szovege(ugy), nem_tudom=False)

    def _potlas_kihagyhato(self, ugy: Ugy, t: Tennivalo, kulcs: str, most: datetime) -> bool:
        """Pótláskor fölössé vált tétel: a 2.E.3 (szállító), ha a pótolt programnévből kiderül (ELO-4: „DeepL”),
        illetve ugyanannak a programnak egy már pótolt 2.E-je (összevont tétel)."""
        if t.kerdes_id == "2.E.3" and ugy.ertelmezes.get(f"{t.eset_id}/szallito_a_nevbol") is True:
            nev = self._program(ugy, t.eset_id)
            self.kezelo.valasz(ugy, "eszkoz_szallitoja", nev, f"[a program nevéből: {nev}]", most, t.eset_id,
                               kerdes_id="2.E.3")
            self.kezelo.lepes(ugy, kulcs, {"kerdes_id": "2.E.3", "eset_id": t.eset_id, "mezo": "eszkoz_szallitoja",
                                           "allapot": "levezetve", "potolt": t.kulcs}, most)
            return True
        return False

    def _potlas_uj_esetek(self, ugy: Ugy, kor: int, most: datetime):
        """A pótlásban egy területi kérdésre adott „igen” után: programfelvétel, 2.E és teljes mélyítés
        (Éva döntése, 2026-11-07, 3b: „B”), ahogy a lezárás előtti kiegészítésnél (5.4)."""
        for tetel in ugy.lepesek[f"P{kor}/belepes"]["tetelek"]:
            terulet = tetel["kerdes_id"]
            if terulet not in TERULETEK or self._rekord(ugy, f"P{kor}/{tetel['kulcs']}").get("ertek") != "igen":
                continue
            pf = self._programfelvetel(ugy, terulet)
            pf.kulcs = f"P{kor}/{terulet}/programok"
            pf.extra["felvett"] = self._rekord(ugy, pf.kulcs).get("esetek", [])
            yield pf
            yield from self._rovid_esetfelvetel(ugy, most, {terulet})
        uj = [e for e in self.esetek_sorrendje(ugy) if e.eset_id in self.kezelo.potlasban_felvett_esetek(ugy)
              and e.hasznalat_allapota == "jelenlegi"]
        for n, eset in enumerate(uj, start=1):
            yield from self._eset_lepesei(ugy, eset, n, len(uj), most)
            # az új eset iratai is, mint minden más használatnál (Éva döntése, 2026-11-07)
            iratok = self._eset_iratai(ugy, eset)
            if iratok:
                iratok.kulcs = f"P{kor}/{iratok.kulcs}"
                yield iratok

    def _potlas_lepes(self, ugy: Ugy, t: Tennivalo, kulcs: str) -> Lepes:
        extra = {"potlas": t.kulcs, "program": self._program(ugy, t.eset_id) if t.eset_id else None,
                 "tarsak": list(t.tarsak)}
        if t.tipus == "irat_letezik":
            szoveg = f"{extra['program']}: {t.irat}" if t.eset_id else t.irat
            return Lepes(kulcs, "iratok", kerdes_id=t.kerdes_id, eset_id=t.eset_id, szoveg=szoveg, nem_tudom=False,
                         extra={**extra, "iratok": [(t.irat, "")]})
        k = self.bank.kerdes(t.kerdes_id)
        if t.lepes_tipus in ("esetfelvetel", "fejleszto"):
            return Lepes(kulcs, t.lepes_tipus, kerdes_id=t.kerdes_id, eset_id=t.eset_id, szoveg=k.kerdes,
                         valaszok=CIMKEK["hozzaferes_modja"][1] if t.lepes_tipus == "esetfelvetel" else [],
                         magyarazat=k.ha_nem_erti, extra={**extra, "hianyzo": t.hianyzo})
        return Lepes(kulcs, t.lepes_tipus, kerdes_id=t.kerdes_id, eset_id=t.eset_id, mezo=t.mezo, szoveg=t.szoveg,
                     valaszok=CIMKEK[t.mezo][1] if t.lepes_tipus in ("zart", "tobbes") else [],
                     magyarazat=k.ha_nem_erti, extra=extra)

    def _2e_potlas_tarsra(self, ugy: Ugy, forras: Eset, cel: Eset, hianyzo: list, most: datetime) -> None:
        """Az összevont 2.E-tétel válasza ugyanannak a programnak egy másik esetére."""
        cel.mezok["eszkoz_neve"] = Mezo(forras.mezok["eszkoz_neve"].ertek, cel.mezok["eszkoz_neve"].ugyfel_valasza,
                                        "megvalaszolt")
        for mezo in hianyzo:
            m = forras.mezok[mezo]
            if cel.mezok[mezo].allapot == "nem_tudja":
                cel.mezok[mezo] = Mezo(m.ertek, f"[ugyanaz a program, lásd {forras.eset_id}] {m.ugyfel_valasza or ''}"
                                       .strip(), m.allapot)
        self.kezelo.tarolo.mentes(ugy)

    def _rogzit_potlas_belepes(self, ugy, lepes, valasz, most):
        self.kezelo.lepes(ugy, lepes.kulcs, {"tetelek": lepes.extra["tetelek"], "allapot": "megvalaszolt"}, most)

    def _rogzit_potlas_vege(self, ugy, lepes, valasz, most):
        self.kezelo.lepes(ugy, lepes.kulcs, {"allapot": "megvalaszolt"}, most)
        self.kezelo.potlas_vege(ugy, most)
        return self.potlas_vege_szovege(ugy)

    def potlas_valasz(self, ugy: Ugy, lepes: Lepes, valasz: Valasz, most: datetime) -> None:
        """Pótlás: a tennivalólistán szereplő kérdés megválaszolása; a lezárt kérdés nem nyílik újra."""
        tkulcs = lepes.extra["potlas"]
        allapot = "nem_tudja" if valasz.nem_tudja else "megvalaszolt"
        if lepes.tipus in ("esetfelvetel", "fejleszto"):
            d = valasz.adatok
            meg_nem_tudja = False
            if d.get("program") and d["program"].strip() != self._program(ugy, lepes.eset_id):
                # részleges válasz: a pontos programnév rögzül (ELO-4: „DeepL”), a hiányzó rész marad
                eset = ugy.eset(lepes.eset_id)
                regi = eset.mezok["eszkoz_neve"]
                eset.mezok["eszkoz_neve"] = Mezo(d["program"].strip(),
                                                 f"{regi.ugyfel_valasza or ''} | [pótlás 2.E.1] {d['program'].strip()}",
                                                 "megvalaszolt")
            for mezo in lepes.extra["hianyzo"]:
                if mezo == "hozzaferes_modja":
                    nt, ertek = d.get("hozzaferes_nem_tudja") or not d.get("hozzaferes"), d.get("hozzaferes")
                    szoveg = cimke(mezo, ertek) if ertek else "nem tudom"
                elif mezo == "elofizetesi_konstrukcio":
                    ertek = (d.get("csomag") or "").strip()
                    nt, szoveg = d.get("csomag_nem_tudja") or not ertek, ertek
                else:
                    ertek = (d.get(mezo) or "").strip()
                    nt, szoveg = d.get(f"{mezo}_nem_tudja") or not ertek, ertek
                if nt:
                    meg_nem_tudja = True
                    self.kezelo.nem_tudja(ugy, mezo, "nem tudom", most, lepes.eset_id)
                else:
                    self.kezelo.valasz(ugy, mezo, ertek, szoveg, most, lepes.eset_id)
            allapot = "nem_tudja" if meg_nem_tudja else "megvalaszolt"
            regi_csomag = ugy.eset(lepes.eset_id).mezok["elofizetesi_konstrukcio"]
            uj_csomag = (d.get("csomag") or "").strip()
            if ("elofizetesi_konstrukcio" not in lepes.extra["hianyzo"] and uj_csomag
                    and regi_csomag.allapot == "megvalaszolt" and uj_csomag.casefold() != str(regi_csomag.ertek).casefold()):
                # a lezárt csomagnév eltérése: javítási kérés az ügyvédnek, az eredeti nem íródik felül (5.6; ELO-5)
                self.kezelo.javitasi_keres(ugy, "elofizetesi_konstrukcio", f"[pótlás 2.E.1] {uj_csomag}", most,
                                           lepes.eset_id)
            for tars in lepes.extra.get("tarsak", []):
                self._2e_potlas_tarsra(ugy, ugy.eset(lepes.eset_id), ugy.eset(tars), lepes.extra["hianyzo"], most)
        elif lepes.tipus == "iratok":
            nev = lepes.extra["iratok"][0][0]
            uj = valasz.adatok[nev]
            self.kezelo.dokumentum(ugy, nev, uj, most, lepes.eset_id)
            allapot = "nem_tudja" if uj == "nem_tudja" else "megvalaszolt"
        elif lepes.mezo:
            mezok = ugy.eset(lepes.eset_id).mezok if lepes.eset_id else ugy.mezok
            regi = mezok[lepes.mezo]
            if lepes.mezo == "elofizetes_kezdete" and regi.allapot == "nem_tudja":
                # a közelítő válasz is megmarad; ha most sem pontos dátum, a listán marad (Éva, 2026-11-08)
                pontos = not valasz.nem_tudja and ugy.ertelmezes.get(f"{lepes.eset_id}/kezdete_pontos") is not False
                szoveg = f"{regi.ugyfel_valasza or ''} | [pótlás 2.E.4] {valasz.szoveg or 'nem tudom'}".strip(" |")
                self.kezelo.valasz(ugy, lepes.mezo, valasz.szoveg if pontos else None, szoveg, most, lepes.eset_id,
                                   "megvalaszolt" if pontos else "nem_tudja", "2.E.4")
                allapot = "megvalaszolt" if pontos else "nem_tudja"
                for tars in lepes.extra.get("tarsak", []):
                    ugy.eset(tars).mezok["elofizetes_kezdete"] = Mezo(
                        mezok["elofizetes_kezdete"].ertek, f"[ugyanaz a program, lásd {lepes.eset_id}] {szoveg}",
                        mezok["elofizetes_kezdete"].allapot)
            elif regi.allapot == "nem_tudja":
                if valasz.nem_tudja:
                    self.kezelo.nem_tudja(ugy, lepes.mezo, valasz.szoveg or "nem tudom", most, lepes.eset_id)
                else:
                    ertek = valasz.szoveg if lepes.tipus == "szabad" else valasz.ertek
                    self.kezelo.valasz(ugy, lepes.mezo, ertek, valasz.szoveg, most, lepes.eset_id)
            elif not valasz.nem_tudja:
                # a mezőnek már van értéke (pl. 9.1, 10.1): a pótolt válasz a szó szerinti választ egészíti ki,
                # az érték nem íródik felül
                mezok[lepes.mezo] = Mezo(regi.ertek, f"{regi.ugyfel_valasza or ''} | [pótlás {lepes.kerdes_id}] "
                                         f"{valasz.szoveg}".strip(" |"),
                                         "megvalaszolt" if regi.allapot == "nem_kerdeztuk" else regi.allapot)
        self.kezelo.lepes(ugy, lepes.kulcs, {"kerdes_id": lepes.kerdes_id, "eset_id": lepes.eset_id,
                                             "mezo": lepes.mezo, "ertek": valasz.ertek,
                                             "ugyfel_valasza": valasz.szoveg, "allapot": allapot,
                                             "potolt": tkulcs}, most, lepes.kerdes_id)

    # --- tennivalólista és összefoglaló (alapszint; a teljes szerkezet az 5. mérföldkő) -----------

    def _tipp(self, kerdes_id: str | None, irat_tipus: str | None = None) -> str | None:
        if irat_tipus:
            if irat_tipus in ("4.1", "4.2"):
                return self._tipp(irat_tipus)
            sorok = next(s for s in self.bank.szabalyok if s["id"] == "4.3")["tipp"].splitlines()
            kezdet = {"szerzodes": "- szerződésnél", "termekleiras": "- termékleírásnál",
                      "fejlesztes": "- fejlesztési megállapodásnál"}[irat_tipus]
            sor = next(s for s in sorok if s.startswith(kezdet))
            return idezetek(sor)[0]
        if not kerdes_id:
            return None
        tipp = self.bank.kerdes(kerdes_id).tipp
        if kerdes_id.startswith("3.T"):
            tipp = next(s for s in self.bank.szabalyok if s["id"].startswith("3.tervezett"))["tipp"]
        if kerdes_id in TERULETEK or kerdes_id == "2.10":
            tipp = self.bank.kerdes(kerdes_id).tipp
        if not tipp or tipp.startswith("nincs"):
            return None
        return idezetek(tipp)[0] if tipp.startswith("„") else tipp

    def tennivalok(self, ugy: Ugy) -> list[Tennivalo]:
        """A tennivalólista tételei.

        - Mezők „nem tudom” állapotban (a kivételekkel: dontesi_szempontok és a „tipp: nincs” kérdések;
          tervezett esetnél csak a rövidített mélyítés mezői). A pótolt mező állapota maga frissül.
        - Válaszok, amelyeknek nincs saját mezőjük, vagy a mező már kitöltött (2.2–2.10 területi kérdések,
          4.0, 4.2, 9.1, 10.1), ha az utolsó válasz „nem tudom”.
        - Iratok: elküldendők (`atadando`) és „nézzen utána, létezik-e” (`nem_tudja`)."""
        tetelek: list[Tennivalo] = []
        potlasok: dict[str, dict] = {}
        for r in sorted(ugy.lepesek.values(), key=lambda r: r.get("idopont", "")):
            if r.get("potolt"):
                potlasok[r["potolt"]] = r

        def mezo_tetelek(mezok: dict[str, Mezo], eset: Eset | None):
            # a 2.E egy kérdés több mezővel: egy tétel, a hiányzó mezők felsorolásával
            if eset and eset.hasznalat_allapota == "jelenlegi":
                for kid, tipus in (("2.E.1", "esetfelvetel"), ("2.E.2", "fejleszto")):
                    hianyzo = [m for m in OSSZETETT_KERDESEK[kid] if mezok[m].allapot == "nem_tudja"]
                    if hianyzo:
                        szoveg = self.bank.kerdes(kid).kerdes
                        if kid == "2.E.1":  # a tennivalólistán elég az első mondat (a példák nélkül)
                            szoveg = szoveg.split("?")[0] + "?"
                        tetelek.append(Tennivalo(f"{eset.eset_id}/{kid}", eset.eset_id, kid, szoveg,
                                                 self._tipp(kid), "kerdes", None, lepes_tipus=tipus,
                                                 hianyzo=hianyzo))
            for mezo, m in mezok.items():
                if m.allapot != "nem_tudja" or mezo in NEM_TENNIVALO_MEZOK:
                    continue
                if eset and any(mezo in OSSZETETT_KERDESEK[k] for k in OSSZETETT_KERDESEK):
                    continue
                if eset and eset.hasznalat_allapota == "tervezett":
                    if mezo not in TERVEZETT_ESET_MEZOK:
                        continue
                    kid = MEZO_KERDES_TERVEZETT.get(mezo, MEZO_KERDES.get(mezo))
                else:
                    kid = MEZO_KERDES.get(mezo)
                if kid is None:
                    continue
                e = eset.eset_id if eset else None
                tipus = ("tobbes" if mezo in TOBBES else "zart") if mezo in CIMKEK else "szabad"
                tetelek.append(Tennivalo(f"{e}/mezo:{mezo}" if e else f"mezo:{mezo}", e, kid,
                                         self.bank.kerdes(kid).kerdes, self._tipp(kid), "kerdes", mezo,
                                         lepes_tipus=tipus))

        mezo_tetelek(ugy.mezok, None)
        for eset in self.esetek_sorrendje(ugy):
            mezo_tetelek(eset.mezok, eset)

        for kulcs, r in ugy.lepesek.items():
            if r.get("potolt") or kulcs.startswith("P") or r.get("pontosito") or r.get("allapot") != "nem_tudja":
                continue
            kid, e, mezo = r.get("kerdes_id"), r.get("eset_id"), r.get("mezo")
            if kid in NEM_TENNIVALO_KERDESEK:
                continue
            if mezo and kid not in ("3.4.2", "3.9.1", "3.10.1"):
                continue  # a mezőt kitöltő lépés: a mezőtétel tartalmazza (és a pótlás a mezőt frissíti)
            if potlasok.get(kulcs, {}).get("allapot") == "megvalaszolt":
                continue
            tetelek.append(Tennivalo(kulcs, e, kid, self.bank.kerdes(kid).kerdes, self._tipp(kid), "kerdes", mezo,
                                     lepes_tipus="szabad" if mezo else "igen_nem"))

        for kulcs, r in ugy.lepesek.items():
            for irat in r.get("iratok", []) if not r.get("potolt") else []:
                e = r.get("eset_id")
                allapot = self._irat_allapota(ugy, e, irat["megnevezes"])
                tkulcs = f"{kulcs}#{irat['megnevezes']}"
                if allapot == "atadando":
                    tetelek.append(Tennivalo(tkulcs, e, r.get("kerdes_id"), irat["megnevezes"], None,
                                             "irat_kuldendo", irat=irat["megnevezes"]))
                elif allapot == "nem_tudja":
                    tetelek.append(Tennivalo(tkulcs, e, r.get("kerdes_id"), irat["megnevezes"],
                                             self._tipp(None, irat.get("tipus") or r.get("kerdes_id")),
                                             "irat_letezik", irat=irat["megnevezes"]))
        return self._azonos_program_osszevonasa(ugy, tetelek)

    def _azonos_program_osszevonasa(self, ugy: Ugy, tetelek: list[Tennivalo]) -> list[Tennivalo]:
        """Ugyanannak a programnak a 2.E-je egy tétel (Éva döntése, 2026-11-07, 3d): a válasz a program
        minden esetére rögzül. A használatra vonatkozó kérdések esetenként maradnak."""
        elso: dict[tuple, Tennivalo] = {}
        maradt = []
        for t in tetelek:
            if t.tipus == "kerdes" and t.eset_id and (t.lepes_tipus in ("esetfelvetel", "fejleszto")
                                                      or t.mezo == "elofizetes_kezdete"):
                k = (t.kerdes_id, self._program(ugy, t.eset_id).strip().casefold(), tuple(t.hianyzo))
                if k[1] == "ismeretlen program":
                    k = k + (t.eset_id,)   # név nélküli programok nem vonhatók össze (ELO-6)
                if k in elso:
                    elso[k].tarsak.append(t.eset_id)
                    continue
                elso[k] = t
            maradt.append(t)
        return maradt

    def _irat_allapota(self, ugy: Ugy, eset_id: str | None, nev: str) -> str | None:
        lista = ugy.eset(eset_id).dokumentumok if eset_id else ugy.dokumentumok
        return next((d.allapot for d in lista if d.megnevezes == nev), None)

    def tennivalolista_szovege(self, ugy: Ugy) -> str:
        tetelek = self.tennivalok(ugy)
        if not tetelek:
            return self.bank.szoveg("tennivalolista_ures").szoveg
        lista = self._lista(ugy, tetelek, jogi_kerdesek=True)
        szoveg = re.sub(r"\[A tennivalólista:[^\]]*\]", lambda _: lista, self.bank.szoveg("tennivalolista_atadasa").szoveg)
        if not any(t.tipus != "irat_kuldendo" for t in tetelek):
            # nincs megválaszolandó kérdés: a pótlásra hívó mondat elmarad, az iratokról szóló marad
            szoveg = re.sub(r"A hiányzó válaszokat itt pótolhatja:[^.]*\. ", "", szoveg)
        return (self._email_beillesztese(szoveg)
                .replace("[ügyszám]", ugy.ugy_azonosito)
                .replace("[dátum]", magyar_datum(ugy.munkamenet.hozzaferes_megszunese)))

    def _email_beillesztese(self, szoveg: str) -> str:
        """Az [e-mail-cím] helyére az iroda címe; ha nincs beállítva, a zárójeles rész elmarad."""
        if self.iroda_email:
            return szoveg.replace("[e-mail-cím]", f"**{self.iroda_email}**")
        return szoveg.replace(" ([e-mail-cím])", "")

    def potlas_vege_szovege(self, ugy: Ugy) -> str:
        sablon = self.bank.szoveg("potlas_vege").szoveg
        nyitott = self.tennivalok(ugy)  # az elküldendő irat is hátravan
        eleje, maradt = sablon.split("[Ha maradt nyitott tétel:]")
        maradt, nem_maradt = maradt.split("[Ha nem maradt:]")
        nem_maradt_mondat, hozzaferes = nem_maradt.strip().split(". ", 1)
        if nyitott:
            # a lista után nem áll külön pont (ELO-4: „. .”); a hozzáférés mondata új bekezdés
            koztes = maradt.strip().replace("[frissített lista].", "[frissített lista]").replace(
                "[frissített lista]", "\n\n" + self._lista(ugy, nyitott) + "\n\n").replace(": \n\n", ":\n\n")
            return (eleje.strip() + " " + koztes + hozzaferes.strip()).replace(
                "[dátum]", magyar_datum(ugy.munkamenet.hozzaferes_megszunese))
        koztes = nem_maradt_mondat.strip() + "."
        return (eleje.strip() + " " + koztes + " " + hozzaferes.strip()).replace(
            "[dátum]", magyar_datum(ugy.munkamenet.hozzaferes_megszunese))

    def _lista(self, ugy: Ugy, tetelek: list[Tennivalo], jogi_kerdesek: bool = False) -> str:
        """A tennivalólista részei (kimenetek 1. pont; Éva döntése, 2026-11-08): kérdések esetenként, elküldendő
        iratok indokkal és az iroda címével, „nézzen utána”, az ügyvédnek feltett kérdések."""
        reszek = []
        kerdesek = [t for t in tetelek if t.tipus == "kerdes"]
        if kerdesek:
            csoportok: dict[str | None, list[Tennivalo]] = {}
            for t in kerdesek:
                csoportok.setdefault(t.eset_id, []).append(t)
            sorrend = [None] + [e.eset_id for e in self.esetek_sorrendje(ugy)]
            blokk = ["**Megválaszolandó kérdések**"]
            for eset_id in sorted(csoportok, key=lambda x: sorrend.index(x) if x in sorrend else len(sorrend)):
                blokk.append(f"*{self._csoport_cim(ugy, eset_id, csoportok[eset_id])}*")
                blokk.append("\n".join(f"- {t.szoveg}" + (f"\n  *Tipp: {t.tipp}*" if t.tipp else "")
                                       for t in csoportok[eset_id]))
            reszek.append("\n\n".join(blokk))
        kuldendo = [t for t in tetelek if t.tipus == "irat_kuldendo"]
        if kuldendo:
            fej = "**Elküldendő iratok**"
            if self.iroda_email:
                fej += f" (e-mailben: **{self.iroda_email}**, a tárgyban: {ugy.ugy_azonosito})"
            sorok = [f"- {self._irat_neve(ugy, t)}." + (f" *{ind}*" if (ind := self._irat_indoka(t)) else "")
                     for t in kuldendo]
            reszek.append(fej + "\n\n" + "\n".join(sorok))
        letezik = [t for t in tetelek if t.tipus == "irat_letezik"]
        if letezik:
            sorok = [f"- {self._irat_neve(ugy, t)}." + (f"\n  *Tipp: {t.tipp}*" if t.tipp else "") for t in letezik]
            reszek.append("**Nézzen utána, létezik-e**\n\n" + "\n".join(sorok))
        if jogi_kerdesek and ugy.ugyfel_jogi_kerdesei:
            sorok = [f"- „{k.kerdes}”" for k in ugy.ugyfel_jogi_kerdesei]
            reszek.append("**Az ügyvédnek feltett kérdései** (a tanácsadáson választ kap rájuk)\n\n" + "\n".join(sorok))
        return "\n\n".join(reszek)

    def _csoport_cim(self, ugy: Ugy, eset_id: str | None, tetelek: list[Tennivalo]) -> str:
        if eset_id is None:
            return "Általános"
        program = self._program(ugy, eset_id)
        if any(t.tarsak for t in tetelek) and all(t.kerdes_id.startswith("2.E") for t in tetelek):
            return program    # ugyanannak a programnak több esete: csak a program neve
        cel = self._mezo_szovege("felhasznalasi_cel", ugy.eset(eset_id).mezok["felhasznalasi_cel"])
        if ugy.eset(eset_id).hasznalat_allapota == "tervezett":
            return f"Tervezett: {cel}" if cel not in ("–", "") else "Tervezett bevezetés"
        return f"{program} – {cel}" if cel not in ("–", "", "(még utánanéz)") else program

    def _irat_neve(self, ugy: Ugy, t: Tennivalo) -> str:
        nev = t.irat[0].upper() + t.irat[1:] if t.irat else ""
        return f"{self._program(ugy, t.eset_id)} – {t.irat}" if t.eset_id else nev

    IRAT_INDOK = (("szállítóval kötött szerződés", "irat_indok_szallitoi_szerzodes"),
                  ("termékleírása vagy használati útmutatója", "irat_indok_termekleiras"),
                  ("fejlesztővel", "irat_indok_fejlesztes"), ("alapmodell", "irat_indok_fejlesztes"),
                  ("ügyfeleikkel kötött", "irat_indok_fejlesztes"),
                  ("vállalati szerződés", "irat_indok_vallalati"),
                  ("termék leírása vagy dokumentációja", "irat_indok_ugyfel_dokumentacio"))

    def _irat_indoka(self, t: Tennivalo) -> str | None:
        """Az irat egysoros indoka a kérdésbankból (Éva döntése, 2026-11-08)."""
        if t.kerdes_id == "4.2":
            azon = "irat_indok_megkereses"
        elif (t.kerdes_id or "").startswith("4.1"):
            azon = "irat_indok_intezkedes"
        else:
            azon = next((a for minta, a in self.IRAT_INDOK if minta in (t.irat or "")), None)
        return self.bank.szoveg(azon).szoveg.strip() if azon else None

    RESZLET_NEVEK = {"3.9.1": "bemutatkozás", "3.10.1": "valósághűség"}

    def _pontositasok(self, ugyfel_valasza: str, cimke_szoveg: str) -> list[str]:
        """A zárt mező szó szerinti válaszához fűzött kiegészítések („… | [3.5] kit hívnak be”)."""
        reszek = []
        for kid, szoveg in re.findall(r" \| \[(?:pótlás )?([0-9][0-9.E]*)\] ([^|]+)", ugyfel_valasza):
            szoveg = olvashato(szoveg).strip()
            if not szoveg or puszta_igen(szoveg) or szoveg.casefold() in ("nem", "nem tudom", cimke_szoveg.casefold()):
                continue
            nev = self.RESZLET_NEVEK.get(kid)
            reszek.append(f"{nev}: „{szoveg}”" if nev else szoveg)
        return reszek

    def _mezo_szovege(self, mezo: str, m: Mezo) -> str:
        if m.allapot == "nem_tudja":
            return "(még utánanéz)"
        if m.allapot == "nem_kerdeztuk":
            return "–"
        levezetve = bool(m.ugyfel_valasza and m.ugyfel_valasza.startswith("[levezetve"))
        if mezo in CIMKEK:
            szoveg = cimke(mezo, m.ertek)
            # a levezetés jelölése az értékhez tartozik, utána a pontosítás, a bemutatkozás (3.9.1) és a
            # valósághűség (3.10.1) (Éva, 2026-11-08; ELO-5: a jelölés rossz helyen állt)
            reszek = (["a korábbi válaszai alapján"] if levezetve else []) + self._pontositasok(
                m.ugyfel_valasza or "", szoveg)
            return szoveg + (f" ({'; '.join(reszek)})" if reszek else "")
        elif isinstance(m.ertek, str) and m.ertek.strip():
            szoveg = olvashato(m.ertek)   # a 3.1-nél a rövid cél, egyébként a szó szerinti válasz
        else:
            szoveg = olvashato(m.ugyfel_valasza or "")
        if m.ugyfel_valasza and m.ugyfel_valasza.startswith("[levezetve"):
            szoveg += " (a korábbi válaszai alapján)"
        return szoveg

    def osszefoglalo(self, ugy: Ugy) -> str:
        """Az 5.3 rögzített kerete a mentett mezőkből kitöltve (alapszint; jogi értékelés nélkül)."""
        keret = self.bank.szoveg("osszefoglalo_keret").szoveg
        bekezdesek = [b for b in keret.split("\n\n") if b.strip()]
        bevezeto, zaro = bekezdesek[0], bekezdesek[-1]
        m = ugy.mezok

        def sz(mezo, ertek):
            return self._mezo_szovege(mezo, ertek).strip() or "–"
        kapcsolt = ""
        if m["kapcsolt_vallalkozas"].allapot != "nem_kerdeztuk":
            kapcsolt = f"kapcsolt vállalkozás: {sz('kapcsolt_vallalkozas', m['kapcsolt_vallalkozas'])}; "
        forma = sz('vallalkozas_formaja', m['vallalkozas_formaja'])
        if m["vallalkozas_formaja"].ertek == "gazdasagi_tarsasag":
            # az ügyfél saját szava (pl. „kft.”), nem a válaszlehetőség teljes felirata (ELO-4)
            sajat = (m["vallalkozas_formaja"].ugyfel_valasza or "").strip()
            forma = sajat if sajat and len(sajat) <= 30 and sajat != forma and "[" not in sajat else "gazdasági társaság"
        vallalkozas = (f"**A vállalkozás:** {forma}, "
                       f"kb. {sz('letszam_sav', m['letszam_sav'])} fő, éves árbevétel {sz('arbevetel_sav', m['arbevetel_sav'])}; "
                       f"{kapcsolt}{sz('fo_tevekenyseg', m['fo_tevekenyseg'])}; ügyfelek: {sz('ugyfelkor', m['ugyfelkor'])}. "
                       f"A megkeresés oka: {sz('megkereses_oka', m['megkereses_oka'])}.")
        programok = []
        jelenlegi = [e for e in self.esetek_sorrendje(ugy) if e.hasznalat_allapota == "jelenlegi"]
        for n, e in enumerate(jelenlegi, start=1):
            em = e.mezok
            csomag = ("csomag: még utánanéz" if em["elofizetesi_konstrukcio"].allapot == "nem_tudja"
                      else sz('elofizetesi_konstrukcio', em['elofizetesi_konstrukcio']))
            # csak a rögzített adatok (Éva döntései, 2026-11-19: a felhasználók és a kimenet nem kérdés)
            # a nem kérdezett csomag nem jelenik meg „(–)” jelként (az „A2” v1, 2026-12-06)
            csomag = "" if em["elofizetesi_konstrukcio"].allapot == "nem_kerdeztuk" else f" ({csomag})"
            sor = f"**{n}. {self._program(ugy, e.eset_id)}{csomag} – {sz('felhasznalasi_cel', em['felhasznalasi_cel'])}.**"
            if em["felhasznalok"].allapot != "nem_kerdeztuk":
                sor += f" Használja: {sz('felhasznalok', em['felhasznalok'])}."
            if em["generalt_tartalom"].allapot != "nem_kerdeztuk":
                sor += f" Amit készít: {sz('generalt_tartalom', em['generalt_tartalom'])}"
                if em["kimenet_felhasznalasa"].allapot != "nem_kerdeztuk":
                    sor += f"; {sz('kimenet_felhasznalasa', em['kimenet_felhasznalasa'])}"
                sor += "."
            # a keret szerint csak az elhangzott feltételes tények, a keret megnevezéseivel
            for mezo, nev in (("elemzes_alapja", "Emberekről szóló elemzés"),
                              ("szemelyekrol_szolo_dontes", "Döntés emberekről"),
                              ("emberi_ellenorzes", "Ki dönt végül"), ("sajat_nev_alatt", "A cég nevén fut-e"),
                              ("kozvetlen_interakcio", "Közvetlenül beszélnek-e vele kívülállók")):
                # a levezetett döntés is látszik, hogy az ügyfél javíthassa (Éva döntése, 2026-11-07)
                if em[mezo].allapot != "nem_kerdeztuk" and (mezo == "szemelyekrol_szolo_dontes"
                                                            or not (em[mezo].ugyfel_valasza or "").startswith("[levezetve")):
                    sor += f" {nev}: {sz(mezo, em[mezo])}."
            sor += f" Érintettek: {sz('erintett_szemelyek', em['erintett_szemelyek'])}."
            if em["szemelyes_adat"].allapot != "nem_kerdeztuk":
                sor += f" Személyes adat: {sz('szemelyes_adat', em['szemelyes_adat'])}."
            programok.append(sor)
        def tervezett_sor(e: Eset) -> str:
            # ELO-7: a „még nincs kiválasztva” programnév és az üres részek nem jelennek meg
            nev = (e.mezok["eszkoz_neve"].ertek or "").strip()
            reszek = [] if not nev or nev == "még nincs kiválasztva" else [sz("eszkoz_neve", e.mezok["eszkoz_neve"])]
            reszek += [sz(m, e.mezok[m]) for m in ("felhasznalasi_cel", "bevezetes_allapota", "tervezett_idopont")]
            return " – ".join(r for r in reszek if r and r != "–")
        tervezett = [tervezett_sor(e) for e in ugy.esetek if e.hasznalat_allapota == "tervezett"]
        iratok = [f"{d.megnevezes} ({'elküldendő' if d.allapot == 'atadando' else 'még utánanéz' if d.allapot == 'nem_tudja' else 'nincs'})"
                  for d in ugy.dokumentumok]
        for e in jelenlegi:
            iratok += [f"{self._program(ugy, e.eset_id)}: {d.megnevezes} "
                       f"({'elküldendő' if d.allapot == 'atadando' else 'még utánanéz' if d.allapot == 'nem_tudja' else 'nincs'})"
                       for d in e.dokumentumok]
        kerdesek = [f"„{k.kerdes}”" for k in ugy.ugyfel_jogi_kerdesei]
        reszek = [
            bevezeto,
            vallalkozas,
            "**Jelenleg használt programok** (programonként):\n\n" + ("\n\n".join(programok) if programok else "–"),
            "**Tervezett bevezetések:** " + ("; ".join(tervezett) + "." if tervezett else "–"),
            *([f"**Döntés emberekről programmal:** {sz('emberekrol_dontes', m['emberekrol_dontes'])}. "
               f"**Munkatársi átnézés nélkül érvényesülő program:** {sz('automatizalt_mukodes', m['automatizalt_mukodes'])}."]
              if m["emberekrol_dontes"].allapot != "nem_kerdeztuk" else []),
            "**Korábbi intézkedések és iratok:** " + "; ".join(
                [sz('korabbi_intezkedes', m['korabbi_intezkedes'])] + iratok) + ".",
            "**Az ügyvédnek feltett kérdései:** " + (" ".join(kerdesek) if kerdesek else "–"),
            f"**A tanácsadás:** {sz('tanacsadas_formaja', m['tanacsadas_formaja'])}.",
            zaro,
        ]
        # a szó szerinti válasz saját írásjele ne duplázódjon a keret írásjelével („..”, „.;”, „?.”)
        szoveg = re.sub(r"\.(\*\*)?;", r"\1;", "\n\n".join(reszek))
        return re.sub(r"([.?!])(\*\*)?\.", r"\1\2", szoveg)

    # --- belső segédek --------------------------------------------------------------

    @staticmethod
    def _rekord(ugy: Ugy, kulcs: str) -> dict:
        return ugy.lepesek.get(kulcs, {})

    @staticmethod
    def _kesz(ugy: Ugy, kulcs: str) -> bool:
        return kulcs in ugy.lepesek and ugy.lepesek[kulcs].get("kesz", True)

    @staticmethod
    def _program(ugy: Ugy, eset_id: str) -> str:
        return ugy.eset(eset_id).mezok["eszkoz_neve"].ertek or eset_id
