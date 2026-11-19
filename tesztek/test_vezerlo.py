"""A „B” változat vezérlésének ellenőrzése (3. mérföldkő): sorrend, feltételek, rövid út, mentés,
folytatás, tennivalólista és pótlás. Minden forgatókönyv kitalált tesztadat."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from asszisztens.kerdesbank import betolt
from asszisztens.munkamenet import Munkamenetkezelo
from asszisztens.munkanaptar import Munkanaptar
from asszisztens.tarolo import JsonTarolo
from asszisztens.vezerlo import CIMKEK, TENYEK, Valasz, Vezerlo

FORRAS = (Path(__file__).resolve().parent.parent / "forras" / "kerdesek.md").read_text(encoding="utf-8")
KEZDET = datetime(2026, 11, 4, 9, 0)
# a kérdésbank rögzített szövegei mintaként: a szögletes zárójeles helyekre bármi kerülhet
SABLONOK = [re.compile(re.sub(r"\\\[[^\]]*\\\]", ".+?", re.escape(s.szoveg.strip())), re.S)
            for s in betolt().szovegek]


@pytest.fixture
def kornyezet(tmp_path):
    kezelo = Munkamenetkezelo(JsonTarolo(tmp_path), Munkanaptar())
    return kezelo, Vezerlo(kezelo)


def alapvalasz(lepes) -> Valasz:
    t = lepes.tipus
    if t == "nyitas":
        return Valasz("kezdhetjuk", "Kezdhetjük")
    if t == "zart":
        cimke, kod = lepes.valaszok[2 if lepes.mezo == "letszam_sav" else 0]  # 10–49 fő: van alkalmazott
        return Valasz(kod, cimke)
    if t == "tobbes":
        cimke, kod = lepes.valaszok[0]
        return Valasz([kod], cimke)
    if t == "szabad":
        return Valasz(None, "teszt válasz")
    if t == "igen_nem":
        return Valasz("nem", "Nem")
    if t in ("programfelvetel", "tervezett_felvetel", "intezkedes_iratok", "jogi_kerdesek"):
        return Valasz(muvelet="kesz")
    if t == "esetfelvetel":
        return Valasz(adatok={"csomag": "üzleti csomag", "hozzaferes": "ceges_elofizetes"})
    if t == "fejleszto":
        return Valasz(adatok={"fejleszto": "külső webfejlesztő", "alapmodell_szolgaltato": "nagy szolgáltató, API"})
    if t == "esetlista":
        return Valasz(muvelet="rendben", szoveg="Igen, teljes.")
    if t == "iratok":
        return Valasz(adatok={nev: "atadando" for nev, _ in lepes.extra["iratok"]})
    if t == "osszefoglalo":
        return Valasz(muvelet="rendben", szoveg="rendben")
    if t == "lezaras":
        return Valasz(muvelet="lezar", szoveg="Igen")
    if t in ("potlas_belepes", "potlas_vege"):
        return Valasz(muvelet="tovabb")
    raise AssertionError(t)


class Futtato:
    """Végigvezet egy ügyet a vezérlőn: a forgatókönyv lépéskulcs szerint adja a választ,
    a többi lépésre az alapválasz megy. A feltett lépéseket naplózza."""

    def __init__(self, kezelo, vezerlo, ugy, forgatokonyv=None):
        self.kezelo, self.v, self.ugy = kezelo, vezerlo, ugy
        self.fk = forgatokonyv or {}
        self.most = KEZDET
        self.lepesek = []
        self.uzenetek = []

    def lep(self):
        lepes = self.v.kovetkezo(self.ugy, self.most)
        if lepes.tipus in ("vege", "nincs_hozzaferes"):
            return lepes
        valasz = self.fk.get(lepes.kulcs)
        if isinstance(valasz, list):
            valasz = valasz.pop(0) if valasz else None
        if callable(valasz):
            valasz = valasz(lepes)
        valasz = valasz or alapvalasz(lepes)
        self.lepesek.append(lepes)
        uzenet = self.v.rogzit(self.ugy, lepes, valasz, self.most)
        if uzenet:
            self.uzenetek.append(uzenet)
        self.most += timedelta(minutes=1)
        return lepes

    def amig(self, feltetel, max_lepes=400):
        for _ in range(max_lepes):
            if not feltetel(self):
                return
            if self.lep().tipus in ("vege", "nincs_hozzaferes"):
                return
        raise AssertionError("túl sok lépés")

    def zarasig(self):
        self.amig(lambda f: f.ugy.munkamenet.munkamenet_allapota not in ("lezarva",))

    def kulcsok(self):
        return [lepes.kulcs for lepes in self.lepesek]


def uj(kornyezet, azon="T-001"):
    kezelo, v = kornyezet
    return kezelo, v, kezelo.uj_ugy(azon, "Teszt Kft.", date(2026, 11, 4))


def program(nev, cel):
    return Valasz(muvelet="hozzaad", szoveg=f"{nev}, {cel}", adatok={"program": nev, "cel": cel})


def kesz():
    return Valasz(muvelet="kesz")


def igen():
    return Valasz("igen", "Igen")


def lista(*elemek):
    """Programfelvétel forgatókönyve: a programok egymás után, majd kész."""
    return [*(program(n, c) for n, c in elemek), kesz()]


# --- a kérdésbank és a vezérlő kapcsolata --------------------------------------------------

def test_a_valaszcimkek_szo_szerint_a_kerdesbankbol_valok():
    bank = betolt()
    for mezo, (kid, cimkek) in CIMKEK.items():
        k = bank.kerdes(kid)
        forras = (k.valaszlehetosegek or "") + (k.pontositas or "")
        for cimke, _ in cimkek:
            assert cimke in forras, f"{mezo}: „{cimke}” nem szerepel a(z) {kid} válaszlehetőségei között"


def test_a_tenyek_katalogusa_egyedi_es_teljes():
    kulcsok = [t.kulcs for t in TENYEK]
    assert len(kulcsok) == len(set(kulcsok))
    for t in TENYEK:
        assert t.szint in ("ugy", "eset") and t.leiras and t.hatas and t.ha_nincs


def test_minden_feltett_kerdes_szovege_a_jovahagyott_forrasbol_szarmazik(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.1": igen(), "2.1/programok": lista(("csevegőprogram", "levélírásra")),
        "2.6": igen(), "2.6/programok": lista(("toborzóprogram", "önéletrajzok rangsorolására")),
        "2.10": igen(), "2.10/programok": [Valasz(muvelet="hozzaad", adatok={"cel": "gyártástervezés"}), kesz()],
        "E2/3.4.0": igen(),
    })
    f.zarasig()
    for lepes in f.lepesek:
        if lepes.tipus in ("zart", "tobbes", "szabad", "igen_nem", "esetfelvetel", "fejleszto", "nyitas",
                           "lezaras", "jogi_kerdesek", "tervezett_felvetel", "programfelvetel",
                           "intezkedes_iratok"):
            for sor in lepes.szoveg.splitlines():
                assert not sor.strip() or sor.strip() in FORRAS, f"{lepes.kulcs}: nem a forrás szövege: {sor}"
        if lepes.magyarazat:
            assert lepes.magyarazat in FORRAS
        for bevezeto in lepes.bevezeto:
            assert any(minta.fullmatch(bevezeto.strip()) for minta in SABLONOK), bevezeto


# --- sorrend és feltételek ------------------------------------------------------------------

def test_az_1_modul_sorrendje_es_az_egyeni_vallalkozo(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"1.2": Valasz("egyeni_vallalkozo", "egyéni vállalkozó"),
                                 "1.3": Valasz("1", "egyedül dolgozom")})
    f.amig(lambda f: "2.2" not in f.ugy.lepesek)
    assert f.kulcsok() == ["0", "1.1", "1.1/hatarido", "1.2", "1.3", "1.4", "1.6", "1.7", "2.2"]
    # az 1.1 határidő-kérdése az 1.1 szó szerinti válaszát egészíti ki
    assert "[1.1] teszt válasz" in ugy.mezok["megkereses_oka"].ugyfel_valasza


def test_a_hr_terulet_elmarad_ha_nincs_alkalmazott_a_2_9_az_ertelmezett_tenytol_fugg(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    kezelo.ertelmezes_beallitasa(ugy, "termekes_tevekenyseg", False)
    kezelo.ertelmezes_beallitasa(ugy, "hatarido_kerdes", False)
    f = Futtato(kezelo, v, ugy, {"1.3": Valasz("1", "1")})
    f.amig(lambda f: "2.11" not in f.ugy.lepesek)
    kulcsok = f.kulcsok()
    assert "1.1/hatarido" not in kulcsok
    assert "2.6" not in kulcsok and "2.9" not in kulcsok
    assert [k for k in kulcsok if k.startswith("2.")] == ["2.2", "2.3", "2.4", "2.5", "2.7", "2.8", "2.1", "2.10",
                                                         "2.11"]


def test_ovatos_alapertelmezes_beallitatlan_tenynel_a_2_9_elhangzik(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy)
    f.amig(lambda f: "2.11" not in f.ugy.lepesek)
    assert "2.9" in f.kulcsok() and "2.6" in f.kulcsok()


def test_rovid_esetfelvetel_minden_uj_programnal_es_ugyanaz_a_program_mas_celra(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.2": igen(),
        "2.2/programok": lista(("Csevegő", "levélírásra"), ("csevegő", "fordításra")),
        "2.4": igen(), "2.4/programok": lista(("honlapi csevegőablak", "vásárlói kérdésekre")),
        "E3/2.E.1": Valasz(adatok={"csomag": "", "hozzaferes": "sajat_fejlesztes_api"}),
    })
    kezelo.ertelmezes_beallitasa(ugy, "E1/szallito_a_nevbol", True)
    f.amig(lambda f: "2.11" not in f.ugy.lepesek)
    kulcsok = f.kulcsok()
    # E1: 2.E.1, a szállító a névből kiderül; E2: ugyanaz a program, átvéve; E3: saját fejlesztés → 2.E.2 és 2.E.3
    assert "E1/2.E.1" in kulcsok and "E1/2.E.3" not in kulcsok
    assert "E2/2.E.1" not in kulcsok and ugy.lepesek["E2/2.E.1"]["allapot"] == "atveve"
    assert ugy.eset("E2").mezok["hozzaferes_modja"].ertek == "ceges_elofizetes"
    assert ugy.eset("E2").mezok["elofizetesi_konstrukcio"].ugyfel_valasza.startswith("[ugyanaz a program, lásd E1]")
    assert kulcsok.index("E3/2.E.1") < kulcsok.index("E3/2.E.2") < kulcsok.index("E3/2.E.3") < kulcsok.index("2.5")
    # a 2.E közvetlenül a programfelvétel után, a következő terület előtt
    assert kulcsok.index("E1/2.E.1") < kulcsok.index("2.3")


def test_meglevo_program_ujabb_teruleten_ezt_mar_felirtam(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.1": igen(), "2.1/programok": lista(("csevegő", "ügyfélpontozásra")),
        "2.8": igen(), "2.8/programok": [Valasz(muvelet="meglevo", adatok={"eset_id": "E1"}), kesz()],
    })
    f.amig(lambda f: "2.11" not in f.ugy.lepesek)
    assert "Ezt már felírtam." in f.uzenetek
    assert v.eset_csoportja(ugy, ugy.eset("E1")) == 1  # a 2.8 területen is előkerült


def test_az_esetek_rogzitett_csoportsorrendje(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.1": igen(), "2.1/programok": lista(("csevegő", "levélírásra")),
        "2.3": igen(), "2.3/programok": lista(("képkészítő", "hirdetésekhez")),
        "2.6": igen(), "2.6/programok": lista(("toborzóprogram", "jelentkezők szűrésére")),
        "2.10": igen(), "2.10/programok": [Valasz(muvelet="hozzaad", adatok={"cel": "új munkaterület"}), kesz()],
    })
    f.amig(lambda f: "2.11" not in f.ugy.lepesek)
    # a 2.1 a területek után: E1 képkészítő (2.3), E2 toborzó (2.6), E3 csevegő (2.1), E4 tervezett
    assert [e.eset_id for e in v.esetek_sorrendje(ugy)] == ["E2", "E1", "E3", "E4"]
    # a toborzóprogram nehéz eset: mélyítő kérdés nincs (ELO-7), így a képkészítővel kezdünk;
    # az esetnyitóban nincs sorszám, és az „első” szöveg annál a programnál jelenik meg (Éva döntése, 2026-11-19)
    lepes = v.kovetkezo(ugy, f.most)
    assert lepes.kulcs == "E1/3.1" and "E2/nehez_eset" in ugy.lepesek
    assert any(b.startswith("Kezdjük ezzel: képkészítő") and "közül" not in b for b in lepes.bevezeto)
    assert any(b.startswith("Köszönöm. Most a felsorolt programokat") for b in lepes.bevezeto)


def test_ertelmezett_teny_atsorolja_az_esetet(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.1": igen(), "2.1/programok": lista(("A", "x"), ("B", "értekezletek leírására"))})
    f.amig(lambda f: "2.11" not in f.ugy.lepesek)
    assert [e.eset_id for e in v.esetek_sorrendje(ugy)] == ["E1", "E2"]
    kezelo.ertelmezes_beallitasa(ugy, "E2/emberekrol_2_modulban", True)
    assert [e.eset_id for e in v.esetek_sorrendje(ugy)] == ["E2", "E1"]


# --- a 3. modul: feltételek és rövid út -------------------------------------------------------

def _mely_lepesek(f, eset_id):
    return [k.split("/", 1)[1] for k in f.kulcsok() if k.startswith(f"{eset_id}/3.")]


def _egy_eset(kornyezet, forgatokonyv, tenyek=None):
    kezelo, v, ugy = uj(kornyezet)
    fk = {"2.1": igen(), "2.1/programok": lista(("csevegőprogram", "levélírásra")), **forgatokonyv}
    for kulcs, ertek in (tenyek or {}).items():
        kezelo.ertelmezes_beallitasa(ugy, kulcs, ertek)
    f = Futtato(kezelo, v, ugy, fk)
    f.amig(lambda f: "4.1" not in f.ugy.lepesek)
    return kezelo, v, ugy, f


def test_levelirasra_hasznalt_belso_eszkoz_hat_kerdes_a_kerdesbank_peldaja(kornyezet):
    """kérdések.md, rövid út: „egy levélírásra használt, belső felhasználású csevegőprogramnál hat kérdés
    hangzik el (1., 2., 3., 5., 7. és 11. lépés)”."""
    _, _, ugy, f = _egy_eset(kornyezet, {
        "E1/3.3": Valasz(["belso"], "a cégen belül"),
        "E1/3.5": Valasz("nem", "nem"),
    }, tenyek={"E1/jel_4": False, "E1/kivulallo_hasznalja": False, "E1/magatol_kommunikal": False,
               "E1/tartalom_fajtaja": ["szoveg"]})
    assert _mely_lepesek(f, "E1") == ["3.1", "3.7"]   # Éva döntései, 2026-11-19
    m = ugy.eset("E1").mezok
    assert m["sajat_nev_alatt"].allapot == "nem_kerdeztuk"      # a 3.8 kivezetve
    assert m["kozvetlen_interakcio"].ertek == "nem"
    assert m["generalt_tartalom"].ertek == ["szoveg"]
    assert m["emberi_ellenorzes"].allapot == "nem_kerdeztuk"


def test_beallitatlan_tenyeknel_a_vezerlo_kerdez_es_nem_hagy_ki(kornyezet):
    _, _, ugy, f = _egy_eset(kornyezet, {
        "E1/3.3": Valasz(["belso"], "a cégen belül"),
        "E1/3.4.0": Valasz("nem", "Nem"),
        "E1/3.5": Valasz("nem", "nem"),
        "E1/3.9.0": Valasz("nem", "nem"),
    })
    # Éva döntései (2026-11-19): a cél, és ami nem nyilvánvaló; a közvetlen kapcsolat levezetve „nem”
    assert _mely_lepesek(f, "E1") == ["3.1", "3.7", "3.10.0"]
    assert ugy.eset("E1").mezok["kozvetlen_interakcio"].ertek == "nem"


def test_nehez_eset_elemzes_emberekrol_a_melyebb_kerdesek_elmaradnak(kornyezet):
    """Éva döntése (2026-11-19, ELO-7 után): nehéz esetnél egyáltalán nincs mélyítő kérdés, az ügyvéd
    külön tisztázza. A 4.3 irata megmarad."""
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.6": igen(), "2.6/programok": lista(("toborzóprogram", "jelentkezők rangsorolására")),
        "E1/3.4.0": igen(),
        "E1/3.9.0": Valasz("nem", "nem"),
    })
    f.amig(lambda f: "5.1" not in f.ugy.lepesek)
    assert _mely_lepesek(f, "E1") == []
    assert "E1/nehez_eset" in ugy.lepesek
    lepes = ugy.lepesek["E1/4.3"]
    assert [i["megnevezes"] for i in lepes["iratok"]] == ["a szállító termékleírása vagy használati útmutatója"]


def test_nehez_eset_kameras_megfigyeles_a_4_lepes_sem(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.7": igen(), "2.7/programok": lista(("kamerarendszer", "beléptetés"))})
    f.amig(lambda f: "4.1" not in f.ugy.lepesek)
    lepesek = _mely_lepesek(f, "E1")
    assert lepesek == [] and "E1/nehez_eset" in ugy.lepesek


def test_nem_szabvanyos_hozzaferesnel_a_szallitoi_szerzodest_is_keri(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.6": igen(), "2.6/programok": lista(("toborzóprogram", "jelentkezők rangsorolására")),
        "E1/2.E.1": Valasz(adatok={"csomag": "egyedi", "hozzaferes": "mas_szoftverbe_epitett"}),
        "E1/3.4.0": igen(),
        "E1/3.5": Valasz("igen", "igen"),
        "E1/3.8": Valasz("ceg_neven", "a cég nevén"),
    })
    f.amig(lambda f: "5.1" not in f.ugy.lepesek)
    lepes = ugy.lepesek["E1/4.3"]
    assert [i["megnevezes"] for i in lepes["iratok"]] == ["a szállítóval kötött szerződés",
                                                         "a szállító termékleírása vagy használati útmutatója"]


def test_kozvetlen_kapcsolat_gepi_jelleg_es_valosaghuseg(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.4": igen(), "2.4/programok": lista(("hangasszisztens", "időpontfoglalásra")),
        "E1/3.3": Valasz(["ugyfelnek"], "az ügyfeleknek"),
        "E1/3.4.0": Valasz("nem", "Nem"),
        "E1/3.5": Valasz("nem", "nem"),
        "E1/3.8": Valasz("ceg_neven", "a cég nevén"),
        "E1/3.9.0": Valasz("igen", "igen"),
        "E1/3.9.1": Valasz(None, "nem tudom"),
        "E1/3.10.0": Valasz(["hang"], "hang"),
    })
    f.fk["E1/3.9.1"] = Valasz(nem_tudja=True, szoveg="nem tudom")
    f.amig(lambda f: "4.1" not in f.ugy.lepesek)
    lepesek = _mely_lepesek(f, "E1")
    assert "3.9.1" in lepesek and "3.10.1" in lepesek
    assert "3.8/pont" not in lepesek  # a 2.E-ből kiderül, hogy vásárolt program
    assert ugy.lepesek["E1/3.9.1"]["allapot"] == "nem_tudja"
    assert ugy.eset("E1").mezok["kozvetlen_interakcio"].ertek == "igen"


def test_tervezett_eset_rovidtett_melyitese(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.10": igen(),
        "2.10/programok": [Valasz(muvelet="hozzaad", adatok={"cel": "gyártástervezés", "bevezetes": "otlet"}), kesz()],
    })
    f.amig(lambda f: "4.1" not in f.ugy.lepesek)
    assert _mely_lepesek(f, "E1") == ["3.T.1", "3.T.2", "3.T.3", "3.T.5"]
    elso = next(lepes for lepes in f.lepesek if lepes.kulcs == "E1/3.T.1")
    assert any(b.startswith("Végül a tervezett bevezetésekről") for b in elso.bevezeto)
    assert ugy.eset("E1").mezok["eszkoz_neve"].ertek == "még nincs kiválasztva"
    assert "E1/2.E.1" not in ugy.lepesek and "E1/4.3" not in ugy.lepesek


def test_tervezett_eset_nyitomondata_a_celt_nevezi_meg(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.10": igen(),
        "2.10/programok": [Valasz(muvelet="hozzaad", adatok={"cel": "hírlevél küldésre", "bevezetes": "otlet"}), kesz()],
    })
    f.amig(lambda f: "E1/3.T.1" not in f.ugy.lepesek)
    elso = next(lepes for lepes in f.lepesek if lepes.kulcs == "E1/3.T.1")
    assert "Most nézzük ezt a tervezett bevezetést: hírlevél küldésre." in elso.bevezeto
    assert not any("még nincs kiválasztva" in b for b in elso.bevezeto)


def test_esetlista_javitas_es_torles(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.1": igen(), "2.1/programok": lista(("Chatgpt", "levélírásra"), ("chatgpt", "levélírásra"),
                                                ("fordító", "fordításra")),
        "2.11": [Valasz(muvelet="torol", szoveg="törlés", adatok={"eset_id": "E2"}),
                 Valasz(muvelet="javit", szoveg="javítás", adatok={"eset_id": "E3", "program": "",
                                                                   "cel": "szerződések fordítására"}),
                 Valasz(muvelet="rendben", szoveg="Igen, teljes.")],
    })
    f.amig(lambda f: "E1/3.1" not in f.ugy.lepesek)
    assert [e.eset_id for e in ugy.esetek] == ["E1", "E3"]
    assert not any(k.startswith("E2/") for k in ugy.lepesek)
    assert any(n["esemeny"].startswith("eset_torolve:E2") for n in ugy.munkamenet.esemenynaplo)
    cel = ugy.eset("E3").mezok["felhasznalasi_cel"]
    assert cel.ertek == "szerződések fordítására"
    assert cel.ugyfel_valasza == "fordító, fordításra | [javítás a 2.11-nél] szerződések fordítására"
    assert ugy.eset("E3").mezok["eszkoz_neve"].ertek == "fordító"
    # a 2.11 a javítás és a törlés után újra elhangzik; az új eset nem kapja meg a törölt azonosítót
    assert f.kulcsok().count("2.11") == 3
    assert kezelo.uj_eset(ugy, "új", "új", f.most).eset_id == "E4"


def test_programfelvetel_cel_nelkul_nem_rogzit(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.1": igen()})
    f.amig(lambda f: "2.1" not in f.ugy.lepesek)
    lepes = v.kovetkezo(ugy, f.most)
    assert lepes.tipus == "programfelvetel"
    with pytest.raises(ValueError):
        v.rogzit(ugy, lepes, Valasz(muvelet="hozzaad", szoveg="Chatgpt", adatok={"program": "Chatgpt", "cel": " "}),
                 f.most)
    assert ugy.esetek == []


def test_ha_csak_irat_maradt_a_visszatero_ugyfel_a_listat_latja(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.6": igen(), "2.6/programok": lista(("toborzóprogram", "szűrésre"))})
    f.zarasig()
    assert {t.tipus for t in v.tennivalok(ugy)} == {"irat_kuldendo"}
    vege = v.kovetkezo(ugy, f.most)
    assert vege.tipus == "vege" and vege.szoveg.startswith("**Ami még hátravan:**")
    assert "Elküldendő irat" in vege.szoveg and "T-001" in vege.szoveg
    assert "Nincs további teendője" not in vege.szoveg


def test_ures_esetlista_eseten_a_3_modul_elmarad(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy)
    f.amig(lambda f: "4.1" not in f.ugy.lepesek)
    esetlista = next(lepes for lepes in f.lepesek if lepes.kulcs == "2.11")
    assert esetlista.szoveg == "Úgy látom, jelenleg nem használnak ilyen programot. Jól értem?"
    assert not [k for k in f.kulcsok() if "/3." in k]


def test_esetlista_kiegeszitese_utan_a_2e_es_a_lista_ujra(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.11": [program("fordítóprogram", "fordításra"),
                                          Valasz(muvelet="rendben", szoveg="most már teljes")]})
    f.amig(lambda f: "E1/3.1" not in f.ugy.lepesek)
    kulcsok = f.kulcsok()
    assert kulcsok.count("2.11") == 2
    assert kulcsok.index("E1/2.E.1") < len(kulcsok) - 1 - kulcsok[::-1].index("2.11")
    masodik = [lepes for lepes in f.lepesek if lepes.kulcs == "2.11"][1]
    assert "fordítóprogram – fordításra" in masodik.szoveg


# --- mentés és folytatás ------------------------------------------------------------------------

def test_megszakitas_utan_pontosan_ott_folytatodik(kornyezet, tmp_path):
    kezelo, v, ugy = uj(kornyezet)
    fk = {"2.1": igen(), "2.1/programok": lista(("csevegő", "levélírásra"))}
    f = Futtato(kezelo, v, ugy, fk)
    f.amig(lambda f: "E1/3.1" not in f.ugy.lepesek)
    kovetkezo = v.kovetkezo(ugy, f.most).kulcs
    # új munkamenet: betöltés a tárolóból, új vezérlő
    kezelo2 = Munkamenetkezelo(JsonTarolo(tmp_path), Munkanaptar())
    v2 = Vezerlo(kezelo2)
    betoltott = kezelo2.tarolo.betoltes("T-001")
    assert v2.kovetkezo(betoltott, f.most).kulcs == kovetkezo == "E1/3.7"
    assert v2.folytatas_szovege(betoltott) == (
        "Üdvözlöm újra! A legutóbb a(z) csevegő program részletei résznél hagytuk abba, az eddigi válaszai "
        "megvannak. Onnan folytatjuk, ahol abbahagyta.")
    # ugyanaz a szó szerinti válasz megvan
    assert betoltott.eset("E1").mezok["felhasznalasi_cel"].ugyfel_valasza == "teszt válasz"


def test_lezaratlan_munkamenet_es_visszateres_a_vezerlon_at(kornyezet):
    """T07/T15: a mélyítés közben abbahagyja; 5 munkanap után lezáratlan, visszatérve folytatódik."""
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.4": igen(), "2.4/programok": lista(("hangasszisztens", "időpontfoglalásra"))})
    f.amig(lambda f: "E1/3.1" not in f.ugy.lepesek)
    utolso = datetime.fromisoformat(ugy.munkamenet.utolso_mentes).date()
    esemenyek = kezelo.idozites(ugy, utolso + timedelta(days=7))
    assert [e.tipus for e in esemenyek] == ["lezaratlan_munkaanyag_es_elso_emlekezteto"]
    assert ugy.munkamenet.munkamenet_allapota == "lezaratlan"
    f.most = datetime.combine(utolso + timedelta(days=8), datetime.min.time()).replace(hour=10)
    assert f.lep().kulcs == "E1/3.7"
    assert ugy.munkamenet.munkamenet_allapota == "folyamatban"
    assert ugy.munkamenet.emlekezteto_1_datuma is None


def test_jogi_kerdes_barmikor_szo_szerint(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    valasz = v.jogi_kerdes(ugy, "Kell-e szólnunk a dolgozóknak a kameráról?", KEZDET)
    assert valasz == "Feljegyeztem, az ügyvéd a tanácsadáson válaszol rá."
    assert kezelo.tarolo.betoltes("T-001").ugyfel_jogi_kerdesei[0].kerdes == "Kell-e szólnunk a dolgozóknak a kameráról?"


# --- zárás, tennivalólista, pótlás ------------------------------------------------------------------

def test_zaras_tennivalolista_es_potlas(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    nem_tudom = Valasz(nem_tudja=True, szoveg="nem tudom")
    f = Futtato(kezelo, v, ugy, {
        "1.4": nem_tudom,
        "2.1": igen(), "2.1/programok": lista(("csevegő", "levélírásra")),
        "E1/2.E.1": Valasz(adatok={"csomag_nem_tudja": True, "hozzaferes": "vallalati_szerzodes"}),
        "2.7": nem_tudom,
        "E1/3.4.0": Valasz("nem", "Nem"),
        "E1/3.5": Valasz("nem", "nem"),
        "E1/3.8": Valasz("ceg_neven", "a cég nevén"),
        "E1/4.3": Valasz(adatok={"a vállalati szerződés": "nem_tudja"}),
        "5.1": [Valasz(muvelet="hozzaad", szoveg="Kell-e szabályzat?"), kesz()],
        "5.3": Valasz(muvelet="kihagy", szoveg="most nincs időm"),
    })
    f.zarasig()
    assert ugy.munkamenet.munkamenet_allapota == "lezarva"
    assert ugy.munkamenet.osszefoglalo_megerositve is False
    tennivalok = {t.kulcs: t for t in v.tennivalok(ugy)}
    assert set(tennivalok) == {"mezo:arbevetel_sav", "E1/2.E.1", "2.7",
                               "E1/4.3#a vállalati szerződés"}
    assert tennivalok["2.7"].tipp.startswith("Az üzemeltetésért felelős kollégától")
    assert tennivalok["E1/2.E.1"].hianyzo == ["elofizetesi_konstrukcio"]
    assert tennivalok["E1/4.3#a vállalati szerződés"].tipus == "irat_letezik"
    szoveg = f.uzenetek[-1]
    assert szoveg.startswith("Köszönöm a válaszait, a felmérést lezártam.")
    assert "T-001" in szoveg and "2026. november" in szoveg and "[" not in szoveg.replace("[ügyszám]", "")

    # pótlás: csak a tennivalólistán szereplő kérdések, a lista sorrendjében
    belepes = v.kovetkezo(ugy, f.most)
    assert belepes.tipus == "potlas_belepes" and "4 megválaszolandó kérdés" in belepes.szoveg
    f.fk.update({
        "P1/mezo:arbevetel_sav": Valasz("2_millio_euro_alatt", "kb. 800 millió Ft alatt"),
        "P1/E1/2.E.1": Valasz(adatok={"csomag": "üzleti csomag"}),
        "P1/2.7": Valasz("nem", "Nem"),
        "P1/E1/4.3#a vállalati szerződés": Valasz(adatok={"a vállalati szerződés": "atadando"}),
    })
    f.amig(lambda f: not any(k.startswith("P1/vege") for k in f.ugy.lepesek))
    assert [k for k in f.kulcsok() if k.startswith("P1/")] == [
        "P1/belepes", "P1/mezo:arbevetel_sav", "P1/E1/2.E.1", "P1/2.7",
        "P1/E1/4.3#a vállalati szerződés", "P1/vege"]
    assert ugy.mezok["arbevetel_sav"].ertek == "2_millio_euro_alatt"
    assert ugy.eset("E1").mezok["elofizetesi_konstrukcio"].ertek == "üzleti csomag"
    assert [t.tipus for t in v.tennivalok(ugy)] == ["irat_kuldendo"]
    # az elküldendő irat még hátravan: nem „Nincs további teendője”
    assert "Nincs további teendője." not in f.uzenetek[-1]
    assert "- csevegő – a vállalati szerződés. *A feltételei nem nyilvánosak, ezért az ügyvédnek látnia kell.*" in f.uzenetek[-1]
    assert ugy.munkamenet.munkamenet_allapota == "lezarva"


def test_lezaras_elotti_kiegeszites_uj_programmal(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"5.4": [Valasz(muvelet="kiegeszit", szoveg="még egy",
                                                adatok={"program": "fordító", "cel": "fordításra"}),
                                         Valasz(muvelet="lezar", szoveg="Igen")]})
    f.zarasig()
    kulcsok = f.kulcsok()
    # az új program a 2.E-n és a mélyítésen végigmegy, utána az 5.3 és az 5.4 újra
    assert kulcsok.index("5.4") < kulcsok.index("E1/2.E.1") < kulcsok.index("E1/3.7")
    assert kulcsok.count("5.3") == 2 and kulcsok.count("5.4") == 2


def test_osszefoglalo_jelolesei(kornyezet):
    _, v, ugy, f = _egy_eset(kornyezet, {
        "1.4": Valasz(nem_tudja=True, szoveg="nem tudom"),
        "E1/3.3": Valasz(["belso"], "a cégen belül"),
        "E1/3.5": Valasz("nem", "nem"),
    }, tenyek={"E1/jel_4": False, "E1/kivulallo_hasznalja": False, "E1/magatol_kommunikal": False,
               "E1/tartalom_fajtaja": ["szoveg"]})
    szoveg = v.osszefoglalo(ugy)
    assert szoveg.startswith("Összefoglalom, amit rögzítettem.")
    assert "éves árbevétel (még utánanéz)" in szoveg
    assert "szöveg (a korábbi válaszai alapján)" in szoveg
    assert szoveg.rstrip().endswith("Ha minden rendben, írja: „rendben”.")


def test_a_4_1_nem_valasza_utan_nincs_iratkerdes_a_4_2_iratneve(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    kezelo.ertelmezes_beallitasa(ugy, "megkereses_irat", "kérdőívet")
    f = Futtato(kezelo, v, ugy, {"4.1": Valasz("nem", "Nem"),
                                 "4.2": Valasz(adatok={"kérdőív": "atadando"})})
    f.amig(lambda f: "5.1" not in f.ugy.lepesek)
    assert "4.1/iratok" not in f.kulcsok()
    lepes = next(lepes for lepes in f.lepesek if lepes.kulcs == "4.2")
    assert lepes.szoveg == "Az elején említette a(z) kérdőívet. Megvan Önöknél?"
    assert [(d.megnevezes, d.allapot) for d in ugy.dokumentumok] == [("kérdőív", "atadando")]


def test_teruleti_programfelvetel_nyitva_marad_tobb_programhoz(kornyezet):
    """Hiba Éva kipróbálásából (2026-11-01): a 2.3-nál felvett program 2.E-je megelőzte a terület
    programfelvételét, így a „Felírom” után nem lehetett második programot felvenni."""
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.2": igen(), "2.2/programok": lista(("csevegőprogram", "levélírásra")),
                                 "2.3": igen()})
    f.amig(lambda f: v.kovetkezo(f.ugy, f.most).kulcs != "2.3/programok")
    lepes = v.kovetkezo(ugy, f.most)
    v.rogzit(ugy, lepes, program("ChatGPT", "hirdetésszövegekhez"), f.most)
    assert v.kovetkezo(ugy, f.most).kulcs == "2.3/programok"
    lepes = v.kovetkezo(ugy, f.most)
    v.rogzit(ugy, lepes, program("képkészítő", "hirdetésképekhez"), f.most)
    assert v.kovetkezo(ugy, f.most).kulcs == "2.3/programok"
    v.rogzit(ugy, v.kovetkezo(ugy, f.most), kesz(), f.most)
    assert v.kovetkezo(ugy, f.most).kulcs == "E2/2.E.1"


def test_az_osszefoglaloban_nem_duplazodik_az_irasjel(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"1.6": Valasz(None, "Kerti bútorokat árulunk."),
                                 "2.1": igen(), "2.1/programok": lista(("csevegő", "levélírásra"))})
    f.amig(lambda f: v.kovetkezo(f.ugy, f.most).kulcs != "5.3")
    szoveg = v.kovetkezo(ugy, f.most).szoveg
    assert "Kerti bútorokat árulunk; ügyfelek" in szoveg
    assert ".." not in szoveg and ".;" not in szoveg and "; –." not in szoveg


def test_a_2_1_a_teruletek_utan_a_felirtakon_tul_kerdez(kornyezet):
    """Éva döntése (2026-11-07, ELO-4): a 2.1 a területkérdések után; ha már van felírt program,
    „a felírtakon túl” kérdez, egyébként az eredeti szöveggel."""
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.2": igen(), "2.2/programok": lista(("Copilot", "levélírásra"))})
    f.amig(lambda f: v.kovetkezo(f.ugy, f.most).kulcs != "2.1")
    assert v.kovetkezo(ugy, f.most).szoveg.startswith("A felírtakon túl használnak-e")
    assert f.kulcsok()[-1] == "2.9" or "2.9" in f.kulcsok()  # a 2.9 a 2.1 előtt hangzott el
    kezelo2, v2, ugy2 = uj(kornyezet, "T-002")
    f2 = Futtato(kezelo2, v2, ugy2)
    f2.amig(lambda f: v2.kovetkezo(f.ugy, f.most).kulcs != "2.1")
    assert v2.kovetkezo(ugy2, f2.most).szoveg.startswith("Használnak-e a munkájuk során olyan programot")


def test_csak_irat_maradt_nincs_potlasra_hivo_mondat(kornyezet):
    from asszisztens.vezerlo import Tennivalo
    kezelo, v, ugy = uj(kornyezet, "T-009")
    v.tennivalok = lambda u: [Tennivalo("x#irat", None, "4.2", "kérdőív", None, "irat_kuldendo", irat="kérdőív")]
    szoveg = v.tennivalolista_szovege(ugy)
    assert "A hiányzó válaszokat" not in szoveg and "Az iratokat e-mailben küldje el" in szoveg


# --- Éva döntései, 2026-11-19: kevesebb, nyilvánvaló kérdés -------------------------------------

def test_ami_a_celbol_nyilvanvalo_azt_nem_kerdezi(kornyezet):
    """Levélírás: a kimenet az ügyfélhez jut, az érintettek az ügyfelek – a 3. és a 7. lépés elmarad."""
    _, _, ugy, f = _egy_eset(kornyezet, {"E1/3.5": Valasz("nem", "nem")},
                             tenyek={"E1/jel_4": False, "E1/kimenet_a_celbol": ["ugyfelnek"],
                                     "E1/erintettek_a_celbol": ["ugyfelek"], "E1/tartalom_fajtaja": ["szoveg"]})
    lepesek = _mely_lepesek(f, "E1")
    assert "3.3" not in lepesek and "3.7" not in lepesek and "3.11" not in lepesek
    m = ugy.eset("E1").mezok
    assert m["kimenet_felhasznalasa"].ertek == ["ugyfelnek"] and m["erintett_szemelyek"].ertek == ["ugyfelek"]
    assert m["kimenet_felhasznalasa"].ugyfel_valasza.startswith("[levezetve")


def test_nyilvanos_feluleten_a_hasznalok_kimenet_erintettek_es_kozvetlen_kapcsolat_levezetve(kornyezet):
    _, _, ugy, f = _egy_eset(kornyezet, {"E1/3.9.1": Valasz(None, "virtuális asszisztensként mutatkozik be")},
                             tenyek={"E1/jel_4": False, "E1/nyilvanos_felulet": True, "E1/cel_tartalomkeszites": True,
                                     "E1/tartalom_fajtaja": ["szoveg"]})
    lepesek = _mely_lepesek(f, "E1")
    assert not {"3.2", "3.3", "3.7", "3.9.0"} & set(lepesek) and "3.9.1" in lepesek   # a bemutatkozás kérdés
    m = ugy.eset("E1").mezok
    assert m["kozvetlen_interakcio"].ertek == "igen" and m["kimenet_felhasznalasa"].ertek == ["nyilvanos"]


def test_ismert_szolgaltatonal_nincs_iratkerdes_mas_programba_epitettnel_sem(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.6": igen(), "2.6/programok": lista(("Copilot", "teljesítményértékelés")),
        "E1/2.E.1": Valasz(adatok={"csomag": "Microsoft 365-höz jár", "hozzaferes": "mas_szoftverbe_epitett"}),
        "E1/3.4.0": igen(),
    })
    kezelo.ertelmezes_beallitasa(ugy, "E1/szallito_a_nevbol", True)
    f.amig(lambda f: "5.1" not in f.ugy.lepesek)
    assert "E1/4.3" not in ugy.lepesek and "E1/4.3/ismert" in ugy.lepesek
    assert "E1/2.E.4" not in ugy.lepesek      # az előfizetés kezdete kivezetve (Éva döntése, 2026-11-19)


def test_ket_altalanos_kerdes_a_melyites_utan(kornyezet):
    """Éva döntése (2026-11-19): döntés emberekről és automatizálás – egyszer, a teljes cégre; igen után pontosítás."""
    from asszisztens.munkaanyag import altalanos_jelzesek
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {"2.1": igen(), "2.1/programok": lista(("csevegő", "levélírásra")),
                                 "3.12": Valasz(None, "Igen"), "3.12/mit": Valasz(None, "a toborzóprogram, behívás"),
                                 "3.13": Valasz(None, "Nem")})
    f.amig(lambda f: "4.1" not in f.ugy.lepesek)
    kulcsok = f.kulcsok()
    assert kulcsok.index("E1/3.1") < kulcsok.index("3.12") < kulcsok.index("3.12/mit") < kulcsok.index("3.13")
    assert "3.13/mit" not in kulcsok
    assert [j.azon for j in altalanos_jelzesek(ugy)] == ["V2"]


def test_nehez_eset_a_celbol_mely_kerdes_nelkul(kornyezet):
    _, _, ugy, f = _egy_eset(kornyezet, {"E1/3.10.1": Valasz(None, "valódi fotónak tűnik")},
                             tenyek={"E1/jel_4": True, "E1/tartalom_fajtaja": ["kep"]})
    assert "E1/nehez_eset" in ugy.lepesek
    assert _mely_lepesek(f, "E1") == []


# --- ELO-7 javításai (Éva döntései, 2026-11-19) -----------------------------------------------

def test_elo7_aki_a_programrol_semmit_sem_tud_attol_a_szallitot_sem_kerdezzuk(kornyezet):
    _, _, ugy, f = _egy_eset(kornyezet, {
        "E1/2.E.1": Valasz(adatok={"csomag_nem_tudja": True, "hozzaferes_nem_tudja": True})})
    assert "E1/2.E.3" not in f.kulcsok()
    assert ugy.lepesek["E1/2.E.3"]["allapot"] == "levezetve"
    assert ugy.eset("E1").mezok["eszkoz_szallitoja"].allapot == "nem_tudja"


def test_elo7_ismeretlen_nevu_programnal_nincs_iratkeres(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.4": igen(), "2.4/programok": [Valasz(muvelet="hozzaad", adatok={"program": "ismeretlen program",
                                                                          "cel": "webshop chat"}), kesz()],
        "E1/3.9.0": igen()})
    f.amig(lambda f: "5.1" not in f.ugy.lepesek)
    assert not any(k.startswith("E1/4.3") for k in f.kulcsok())


def test_elo7_a_pontositas_jeloloje_nem_kerul_az_irat_nevebe():
    from asszisztens.vezerlo import irat_neve, tiszta_valasz
    nyers = "Igen [pontosítás: „Mit tettek pontosan?”] volt egy oktatás"
    assert tiszta_valasz(nyers) == "volt egy oktatás"
    assert irat_neve(nyers) == "írásos anyag: volt egy oktatás"
    assert tiszta_valasz("tartottunk egy oktatást.") == "tartottunk egy oktatást"


def test_elo7_a_3_1_nem_tudom_nem_torli_a_teruletbol_adodo_celt(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.3": igen(), "2.3/programok": lista(("képkészítő", "hirdetésekhez")),
        "E1/3.1": Valasz(nem_tudja=True, szoveg="nem tudom")})
    f.amig(lambda f: "E1/3.1" not in f.ugy.lepesek)
    assert ugy.eset("E1").mezok["felhasznalasi_cel"].ertek == "hirdetésekhez"


def test_elo7_tervezettnel_nem_jelenik_meg_a_meg_nincs_kivalasztva(kornyezet):
    kezelo, v, ugy = uj(kornyezet)
    f = Futtato(kezelo, v, ugy, {
        "2.10": igen(),
        "2.10/programok": [Valasz(muvelet="hozzaad", adatok={"cel": "hangalapú asszisztens", "bevezetes": "otlet"}),
                           kesz()]})
    f.amig(lambda f: "5.1" not in f.ugy.lepesek)
    szoveg = v.osszefoglalo(ugy)
    sor = next(s for s in szoveg.split("\n") if "Tervezett bevezetések" in s)
    assert "még nincs kiválasztva" not in sor and sor.startswith("**Tervezett bevezetések:** teszt válasz")
