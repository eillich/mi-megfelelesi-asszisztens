"""A „B” változat értelmező rétegének és beszélgetésének tesztjei, kulcs nélkül: a modell helyett
előre megadott (kitalált) kimenetek. Csak kitalált tesztadat."""

from datetime import date, datetime, timedelta

import pytest

from asszisztens.beszelgetes import Beszelgetes
from asszisztens.ertelmezo import Ertelmezo, RogzitettKliens, rendszerutasitas
from asszisztens.munkamenet import Munkamenetkezelo
from asszisztens.munkanaptar import Munkanaptar
from asszisztens.tarolo import JsonTarolo
from asszisztens.vezerlo import Vezerlo

MOST = datetime(2026, 11, 4, 10, 0)


def alapkimenet(lepes, szoveg):
    """Egy „együttműködő” modell: minden lépésre érvényes, egyszerű kimenet."""
    t = lepes.tipus
    k = {"szandek": "valasz", "megjegyzes": "teszt"}
    if t == "zart":
        k["ertek"] = "10-49" if lepes.mezo == "letszam_sav" else lepes.valaszok[0][1]
    elif t == "tobbes":
        k["ertek"] = [lepes.valaszok[0][1]]
    elif t == "igen_nem":
        k["ertek"] = "igen" if lepes.kerdes_id == "2.1" else "nem"
    elif t == "programfelvetel":
        k["adatok"] = {"programok": [{"program": "csevegőprogram", "cel": "levélírásra"}]}
    elif t == "esetfelvetel":
        k["adatok"] = {"csomag": "üzleti csomag", "hozzaferes": "ceges_elofizetes"}
    elif t == "esetlista":
        k["adatok"] = {"muvelet": "rendben"}
    elif t == "iratok":
        k["adatok"] = {n: "atadando" for n, _ in lepes.extra["iratok"]}
    elif t in ("intezkedes_iratok", "jogi_kerdesek", "tervezett_felvetel"):
        k["adatok"] = {"kesz": True}
    elif t == "osszefoglalo":
        k["adatok"] = {"muvelet": "rendben"}
    elif t == "lezaras":
        k["adatok"] = {"muvelet": "lezar"}
    return k


class Futtato:
    """Egy kitalált ügy végigvitele a beszélgetésen keresztül. `kulonleges`: lépéskulcs -> kimenet(ek)."""

    def __init__(self, tmp_path, kulonleges=None):
        self.kezelo = Munkamenetkezelo(JsonTarolo(tmp_path), Munkanaptar())
        self.v = Vezerlo(self.kezelo)
        self.kulonleges = {k: (x if isinstance(x, list) else [x]) for k, x in (kulonleges or {}).items()}
        self.kliens = RogzitettKliens(self._kimenet)
        self.b = Beszelgetes(self.v, Ertelmezo(self.v, self.kliens))
        self.ugy = self.kezelo.uj_ugy("T-B01", "Teszt Kft.", date(2026, 11, 4))
        self.most = MOST
        self.atirat: list[tuple[str, str]] = []

    def _kimenet(self, kulcs, szoveg, uzenet):
        if self.kulonleges.get(kulcs):
            return self.kulonleges[kulcs].pop(0)
        if "Használnak-e erre még más programot?" in uzenet:
            return {"szandek": "valasz", "megjegyzes": "nincs több", "adatok": {"kesz": True}}
        return alapkimenet(self.v.kovetkezo(self.ugy, self.most), szoveg)

    def kerdes(self):
        f = self.b.kerdes(self.ugy, self.most)
        self.atirat += [("asszisztens", u) for u in f.uzenetek]
        return f

    def mond(self, szoveg):
        self.most += timedelta(minutes=1)
        self.atirat.append(("ugyfel", szoveg))
        valasz = self.b.valasz(self.ugy, szoveg, self.most)
        self.atirat += [("asszisztens", u) for u in valasz]
        return valasz

    def amig(self, feltetel, valasz="a válaszom", legfeljebb=400):
        for _ in range(legfeljebb):
            f = self.kerdes()
            if not feltetel(f) or f.vege:
                return f
            self.mond(valasz)
        raise AssertionError("nem ért véget")


# --- a rendszerutasítás és az üzenet ---------------------------------------------------------

def test_a_rendszerutasitas_a_jovahagyott_tervezetbol_jon():
    r = rendszerutasitas()
    assert r.startswith("Egy ügyvédi iroda mesterségesintelligencia-megfelelési felmérésének értelmező lépése vagy.")
    assert "Csak abból dolgozz, amit az ügyfél mondott." in r
    assert "**Összetett lépések**" in r and "`szandek`" in r
    assert "## 5." not in r and "Felvetések" not in r


def test_az_uzenet_a_lepes_adatait_es_a_kontextust_tartalmazza(tmp_path):
    f = Futtato(tmp_path)
    f.amig(lambda f: f.lepes.kulcs != "1.3")
    f.mond("kb. ötvenen")
    uzenet = f.kliens.hivasok[-1]["uzenet"]
    assert "  kulcs: 1.3" in uzenet and "megengedett értékek: 1 → 1; 2–9 → 2-9" in uzenet
    assert "[2] „Inkább 50 alatt vagy 50 felett?”" in uzenet
    assert "vállalkozás: Teszt Kft." in uzenet and uzenet.rstrip().endswith("„kb. ötvenen”")


# --- ellenőrzés ---------------------------------------------------------------------------------

def test_nem_megengedett_kod_utan_ismetles_majd_nyers_rogzites(tmp_path):
    rossz = {"szandek": "valasz", "ertek": "harminc", "megjegyzes": "rossz kód"}
    f = Futtato(tmp_path, {"1.3": [rossz, rossz]})
    f.amig(lambda f: f.lepes.kulcs != "1.3")
    f.mond("hát úgy harmincan")
    k = f.kerdes()
    assert k.lepes.kulcs == "1.3"
    assert k.uzenetek[0].startswith("Elnézést, ezt nem egészen értettem. Megismétlem a kérdést:")
    f.mond("harmincan vagyunk")
    m = f.ugy.mezok["letszam_sav"]
    assert m.allapot == "nem_tudja" and f.ugy.modell_naplo[-1]["nyersen_rogzitve"] is True
    assert f.kerdes().lepes.kulcs != "1.3"


def test_nem_megadott_teny_es_pontositas_elvetve(tmp_path):
    ki = {"szandek": "valasz", "megjegyzes": "x", "tenyek": {"jel_4": True, "hatarido_kerdes": "talán"},
          "pontositas": 7}
    f = Futtato(tmp_path, {"1.1": ki})
    f.amig(lambda f: f.lepes.kulcs != "1.1")
    f.mond("Egy partner kérdezte.")
    naplo = f.ugy.modell_naplo[-1]
    assert "nem kitölthető tény: jel_4" in naplo["hibak"]
    assert any(h.startswith("érvénytelen tényérték: hatarido_kerdes") for h in naplo["hibak"])
    assert "nem megadott pontosító kérdés: 7" in naplo["hibak"]
    assert "jel_4" not in f.ugy.ertelmezes and "hatarido_kerdes" not in f.ugy.ertelmezes
    assert f.ugy.mezok["megkereses_oka"].ugyfel_valasza == "Egy partner kérdezte."


# --- a beszélgetés -----------------------------------------------------------------------------

def test_nyitas_modellhivas_nelkul(tmp_path):
    f = Futtato(tmp_path)
    k = f.kerdes()
    assert k.lepes.tipus == "nyitas" and k.gombok == ["Kezdhetjük"]
    f.mond("Kezdhetjük")
    assert f.kliens.hivasok == [] and f.kerdes().lepes.kulcs == "1.1"


def test_teny_a_szabad_valaszbol_utvonalat_valt(tmp_path):
    f = Futtato(tmp_path, {"1.1": {"szandek": "valasz", "megjegyzes": "partneri kérdőív",
                                   "tenyek": {"hatarido_kerdes": True, "megkereses_irat": "kérdőívet"}}})
    f.amig(lambda f: f.lepes.kulcs != "1.1")
    f.mond("Egy nagy partnerünk kérdőívet küldött.")
    assert f.ugy.ertelmezes["megkereses_irat"] == "kérdőívet"
    assert f.kerdes().lepes.kulcs == "1.1/hatarido"


def test_nem_erti_a_rogzitett_magyarazat_majd_a_kerdes(tmp_path):
    f = Futtato(tmp_path, {"1.6": {"szandek": "nem_erti", "megjegyzes": "visszakérdez"}})
    f.amig(lambda f: f.lepes.kulcs != "1.6")
    f.mond("Ezt hogy érti?")
    k = f.kerdes()
    magyarazat = f.v.bank.kerdes("1.6").ha_nem_erti
    assert k.lepes.kulcs == "1.6" and k.uzenetek[0].startswith(magyarazat)
    assert k.uzenetek[0].endswith(f.v.bank.kerdes("1.6").kerdes)
    f.mond("Kerti bútorokat árulunk.")
    assert f.ugy.mezok["fo_tevekenyseg"].ugyfel_valasza == "Kerti bútorokat árulunk."


def test_pontositas_rogzitett_szoveggel_es_a_ket_valasz_egyutt(tmp_path):
    f = Futtato(tmp_path, {"1.3": [{"szandek": "valasz", "pontositas": 2, "megjegyzes": "sávhatár"},
                                   {"szandek": "valasz", "ertek": "50-249", "megjegyzes": "felett",
                                    "pontositas": 2}]})
    f.amig(lambda f: f.lepes.kulcs != "1.3")
    f.mond("kb. ötvenen")
    k = f.kerdes()
    assert k.uzenetek == ["Inkább 50 alatt vagy 50 felett?"]
    f.mond("inkább felett")
    m = f.ugy.mezok["letszam_sav"]
    # a második pontosítást a kód elveti, a válasz rögzül; a szó szerinti szöveg mindkét választ megőrzi
    assert m.ertek == "50-249"
    assert m.ugyfel_valasza == "kb. ötvenen [pontosítás: „Inkább 50 alatt vagy 50 felett?”] inkább felett"
    assert "pontosítás már volt ennél a kérdésnél" in f.ugy.modell_naplo[-1]["hibak"]


def test_beagyazott_jogi_kerdes_feljegyezve_a_valasz_is_rogzul(tmp_path):
    f = Futtato(tmp_path, {"1.6": {"szandek": "valasz", "megjegyzes": "x",
                                   "jogi_kerdesek": ["Kell erről tájékoztatni a vevőket?"]}})
    f.amig(lambda f: f.lepes.kulcs != "1.6")
    valasz = f.mond("Bútort árulunk. Kell erről tájékoztatni a vevőket?")
    assert [q.kerdes for q in f.ugy.ugyfel_jogi_kerdesei] == ["Kell erről tájékoztatni a vevőket?"]
    assert valasz == ["Feljegyeztem, az ügyvéd a tanácsadáson válaszol rá."]
    assert f.ugy.mezok["fo_tevekenyseg"].allapot == "megvalaszolt"


def test_tobb_program_egy_valaszban_a_tenyekkel(tmp_path):
    f = Futtato(tmp_path, {"2.1/programok": {"szandek": "valasz", "megjegyzes": "két program", "adatok": {
        "programok": [{"program": "ChatGPT", "cel": "levélírásra"},
                      {"program": "toborzóprogram", "cel": "önéletrajzok rangsorolására",
                       "emberekrol_2_modulban": True}]}}})
    f.amig(lambda f: f.lepes.kulcs != "2.1/programok")
    f.mond("A ChatGPT-t levelekhez, és egy toborzóprogramot, ami rangsorolja az önéletrajzokat.")
    assert [e.mezok["eszkoz_neve"].ertek for e in f.ugy.esetek] == ["ChatGPT", "toborzóprogram"]
    assert f.ugy.ertelmezes["E2/emberekrol_2_modulban"] is True
    assert f.v.eset_csoportja(f.ugy, f.ugy.eset("E2")) == 1
    k = f.kerdes()
    assert k.lepes.kulcs == "2.1/programok" and k.uzenetek == ["Használnak-e erre még más programot?"]
    assert k.gombok == ["Igen", "Nem"]          # eldöntendő kérdés (Éva, 2026-11-08)
    f.mond("Nem, nincs több.")
    assert f.kerdes().lepes.kulcs == "E1/2.E.1"


def test_ujabb_program_a_rakerdezes_utan(tmp_path):
    f = Futtato(tmp_path, {"2.1/programok": [
        {"szandek": "valasz", "megjegyzes": "x", "adatok": {"programok": [{"program": "ChatGPT", "cel": "levélírásra"}]}},
        {"szandek": "valasz", "megjegyzes": "y", "adatok": {"programok": [{"program": "fordító", "cel": "fordításra"}]}}]})
    f.amig(lambda f: f.lepes.kulcs != "2.1/programok")
    f.mond("A ChatGPT-t levelekhez.")
    f.mond("Igen, egy fordítót is.")
    assert [e.mezok["eszkoz_neve"].ertek for e in f.ugy.esetek] == ["ChatGPT", "fordító"]
    assert f.kerdes().uzenetek == ["Használnak-e erre még más programot?"]
    f.mond("Nincs több")
    assert f.kerdes().lepes.kulcs == "E1/2.E.1"


def test_program_cel_nelkul_ismetles(tmp_path):
    f = Futtato(tmp_path, {"2.1/programok": {"szandek": "valasz", "megjegyzes": "x",
                                             "adatok": {"programok": [{"program": "ChatGPT"}]}}})
    f.amig(lambda f: f.lepes.kulcs != "2.1/programok")
    f.mond("A ChatGPT-t.")
    k = f.kerdes()
    assert k.lepes.kulcs == "2.1/programok" and k.uzenetek[0].startswith("Elnézést")
    assert f.ugy.esetek == []


def test_elore_elmondott_valasz_megerositese(tmp_path):
    idezet = "a válaszleveleket persze megkapják a vásárlók"
    f = Futtato(tmp_path, {
        "E1/3.2": {"szandek": "valasz", "megjegyzes": "x", "elore": [
            {"mezo": "kimenet_felhasznalasa", "ertek": ["ugyfelnek"], "idezet": idezet}]},
        "E1/3.3": {"szandek": "valasz", "ertek": ["ugyfelnek"], "megjegyzes": "megerősítette"},
    })
    f.amig(lambda f: f.lepes.kulcs != "E1/3.2")
    f.mond(f"Hárman használjuk, és {idezet}.")
    k = f.kerdes()
    assert k.lepes.kulcs == "E1/3.3" and k.uzenetek[-1].endswith(f"\n\nÚgy jegyeztem fel, hogy „{idezet}”. Jól értem?")
    assert k.uzenetek[-1].startswith(f.v.bank.kerdes("3.3").kerdes)
    assert k.gombok == ["Igen", "Nem egészen"]
    f.mond("Igen")
    m = f.ugy.eset("E1").mezok["kimenet_felhasznalasa"]
    assert m.ertek == ["ugyfelnek"] and m.ugyfel_valasza.startswith(f"{idezet} [megerősítés] Igen")
    assert "E1/kimenet_felhasznalasa" not in f.ugy.beszelgetes["elore"]


def test_elore_idezet_csak_a_valasz_szovegebol(tmp_path):
    f = Futtato(tmp_path, {"E1/3.2": {"szandek": "valasz", "megjegyzes": "x", "elore": [
        {"mezo": "kimenet_felhasznalasa", "ertek": ["ugyfelnek"], "idezet": "kitalált mondat"}]}})
    f.amig(lambda f: f.lepes.kulcs != "E1/3.2")
    f.mond("Hárman használjuk.")
    assert f.ugy.beszelgetes.get("elore", {}) == {}
    assert f.kerdes().uzenetek[-1] == f.v.bank.kerdes("3.3").kerdes


def test_ellentmondas_rogzitett_mondattal(tmp_path):
    f = Futtato(tmp_path, {"E1/3.3": [
        {"szandek": "valasz", "ertek": ["belso"], "megjegyzes": "x",
         "ellentmondas": {"korabbi": "a vásárlók is használják", "mostani_idezet": "csak mi látjuk"}},
        {"szandek": "valasz", "ertek": ["ugyfelnek"], "megjegyzes": "tisztázva"}]})
    f.amig(lambda f: f.lepes.kulcs != "E1/3.3")
    f.mond("csak mi látjuk")
    k = f.kerdes()
    assert k.uzenetek[0].startswith("**") and k.uzenetek[1:] == ["Korábban azt mondta: „a vásárlók is használják”. Most úgy értem: „csak mi látjuk”. "
                          "Melyik a pontos?"]
    f.mond("A vásárlók is megkapják a leveleket.")
    m = f.ugy.eset("E1").mezok["kimenet_felhasznalasa"]
    assert m.ertek == ["ugyfelnek"] and "[tisztázás]" in m.ugyfel_valasza


def test_uj_program_menet_kozben(tmp_path):
    f = Futtato(tmp_path, {"E1/3.1": {"szandek": "valasz", "megjegyzes": "x",
                                      "uj_programok": [{"program": "képkészítő", "cel": "hirdetésképekhez"}]}})
    f.amig(lambda f: f.lepes.kulcs != "E1/3.1")
    valasz = f.mond("Leveleket írunk vele. Van egy képkészítőnk is a hirdetésekhez.")
    assert valasz == ["Ezt külön is felírtam, később rátérünk."]
    assert f.ugy.eset("E2").mezok["eszkoz_neve"].ertek == "képkészítő"


def test_teljes_beszelgetes_a_lezarasig(tmp_path):
    f = Futtato(tmp_path)
    vege = f.amig(lambda f: True)
    assert vege.lepes.tipus == "vege" or f.ugy.munkamenet.munkamenet_allapota == "lezarva"
    assert f.ugy.munkamenet.munkamenet_allapota == "lezarva"
    assert any("Köszönöm a válaszait, a felmérést lezártam." in s for _, s in f.atirat)
    # minden modellhívás naplózva, mind érvényes
    assert f.ugy.modell_naplo and all(n["ervenyes"] for n in f.ugy.modell_naplo)
    # a beszélgetés minden mondata a kérdésbankból vagy a vezérlő rögzített kitöltéséből jön
    assert not any("teszt" == s for _, s in f.atirat)


def test_megszakitas_utan_a_fuggo_pontositas_megmarad(tmp_path):
    f = Futtato(tmp_path, {"1.3": {"szandek": "valasz", "pontositas": 2, "megjegyzes": "sávhatár"}})
    f.amig(lambda f: f.lepes.kulcs != "1.3")
    f.mond("kb. ötvenen")
    ujra = f.kezelo.tarolo.betoltes("T-B01")
    k = f.b.kerdes(ujra, f.most)
    assert k.uzenetek == ["Inkább 50 alatt vagy 50 felett?"]


def test_az_anthropic_kliens_hivasa_kulcs_nelkul(monkeypatch):
    """A Claude API-hívás paraméterei (hálózat nélkül, a kliens helyettesítésével)."""
    import types

    from asszisztens import ertelmezo

    hivas = {}

    class Uzenetek:
        def create(self, **kw):
            hivas.update(kw)
            blokk = types.SimpleNamespace(type="tool_use", input={"szandek": "valasz", "megjegyzes": "x"})
            usage = types.SimpleNamespace(input_tokens=1200, output_tokens=80, cache_read_input_tokens=1000,
                                          cache_creation_input_tokens=0)
            return types.SimpleNamespace(content=[blokk], usage=usage)

    hamis = types.SimpleNamespace(Anthropic=lambda api_key: types.SimpleNamespace(messages=Uzenetek()))
    monkeypatch.setitem(__import__("sys").modules, "anthropic", hamis)
    kimenet, hasznalat = ertelmezo.AnthropicKliens("kitalalt-kulcs").ertelmez("rendszer", "üzenet")
    assert kimenet == {"szandek": "valasz", "megjegyzes": "x"}
    assert hivas["model"] == "claude-sonnet-5-5" and "temperature" not in hivas
    assert hivas["tool_choice"] == {"type": "auto"}
    assert hivas["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert hasznalat["gyorsitotar_olvasas"] == 1000


def test_nem_ertem_es_nem_tudom_gomb_modellhivas_nelkul(tmp_path):
    f = Futtato(tmp_path)
    f.amig(lambda f: f.lepes.kulcs != "1.4")
    hivasok = len(f.kliens.hivasok)
    f.mond("Nem értem a kérdést")
    assert f.kerdes().uzenetek[0].startswith(f.v.bank.kerdes("1.4").ha_nem_erti)
    f.mond("Nem tudom")
    assert len(f.kliens.hivasok) == hivasok
    assert f.ugy.mezok["arbevetel_sav"].allapot == "nem_tudja"



def test_a_hivas_parameterei_megfelelnek_a_telepitett_sdk_nak():
    """Az élő próbán derült ki, hogy a programkönyvtár már nem ismeri a `temperature` paramétert.
    Ez a teszt a valódi SDK `messages.create` aláírásához köti a hívást (hálózat nélkül)."""
    import inspect

    from anthropic.resources.messages import Messages

    from asszisztens.ertelmezo import AnthropicKliens

    kliens = AnthropicKliens.__new__(AnthropicKliens)
    kliens.modell, kliens.max_tokens = "claude-sonnet-5-5", 1500
    parameterek = kliens.hivas_parameterei("rendszer", "üzenet")
    inspect.signature(Messages.create).bind(None, **parameterek)   # ismeretlen paraméternél TypeError
    assert parameterek["tool_choice"]["type"] not in ("tool", "any")


def test_technikai_hiba_nem_vezet_nem_tudom_rogziteshez(tmp_path):
    f = Futtato(tmp_path)

    def hibas(rendszer, uzenet):
        raise RuntimeError("hálózati hiba")

    f.kliens.ertelmez = hibas
    f.amig(lambda f: f.lepes.kulcs != "1.1")
    f.mond("Egy partner kérdezte.")
    f.mond("Egy partner kérdezte.")
    f.mond("Egy partner kérdezte.")
    assert f.ugy.mezok["megkereses_oka"].allapot == "nem_kerdeztuk"
    assert f.kerdes().uzenetek[0].startswith("Elnézést, ezt nem egészen értettem.")


# --- az első élő próba (2026-11-06) hibáinak regressziós tesztjei ---------------------------------

def test_igen_nem_valaszban_megnevezett_programok_rogzulnek(tmp_path):
    f = Futtato(tmp_path, {"2.1": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x", "adatok": {
        "programok": [{"program": "csevegőprogram", "cel": "a levelekhez"},
                      {"program": "képkészítő", "cel": "a hirdetésekhez"}]}}})
    f.amig(lambda f: f.lepes.kulcs != "2.1")
    f.mond("Igen, egy csevegőprogramot a levelekhez, meg egy képkészítőt a hirdetésekhez.")
    assert [e.mezok["eszkoz_neve"].ertek for e in f.ugy.esetek] == ["csevegőprogram", "képkészítő"]
    k = f.kerdes()
    assert k.lepes.kulcs == "2.1/programok" and k.uzenetek == ["Használnak-e erre még más programot?"]


def test_2_10_igen_valaszban_megnevezett_terv_rogzul(tmp_path):
    f = Futtato(tmp_path, {"2.10": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x", "adatok": {
        "tervek": [{"cel": "hangalapú asszisztens a webshopban", "bevezetes": "eldontve", "idopont": "6-8 hét"}]}}})
    f.amig(lambda f: f.lepes.kulcs != "2.10")
    f.mond("Igen, hangalapú asszisztenst a webshopba, eldöntöttük, 6-8 hét múlva.")
    terv = [e for e in f.ugy.esetek if e.hasznalat_allapota == "tervezett"]
    assert len(terv) == 1 and terv[0].mezok["bevezetes_allapota"].ertek == "eldontve"
    assert f.kerdes().lepes.kulcs == "2.11"


def test_teruleti_kerdesnel_nincs_modell_altal_valaszthato_pontositas(tmp_path):
    f = Futtato(tmp_path, {"2.10": {"szandek": "valasz", "ertek": "igen", "pontositas": 0, "megjegyzes": "x"}})
    f.amig(lambda f: f.lepes.kulcs != "2.10")
    f.mond("Igen")
    assert "nem megadott pontosító kérdés: 0" in f.ugy.modell_naplo[-1]["hibak"]
    assert f.kerdes().lepes.kulcs == "2.10/programok"
    assert "pontosító kérdések: nincs" in f.kliens.hivasok[-1]["uzenet"]


def test_ismeretlen_program_eset_ha_nem_tudja_megnevezni(tmp_path):
    f = Futtato(tmp_path, {"2.7": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"},
                           "2.7/programok": {"szandek": "nem_tudom", "megjegyzes": "x"}})
    f.amig(lambda f: f.lepes.kulcs != "2.7")
    f.mond("Igen")
    f.mond("Nem tudom")
    e = f.ugy.esetek[-1]
    assert e.mezok["eszkoz_neve"].ertek == "ismeretlen program"
    assert e.mezok["felhasznalasi_cel"].ertek == "megfigyelés, beléptetés, biztonság"
    assert f.v.eset_csoportja(f.ugy, e) == 1
    assert f.kerdes().lepes.kulcs == f"{e.eset_id}/2.E.1"


def test_esetlista_tervezett_hozzaadasa_cel_nelkul_is(tmp_path):
    f = Futtato(tmp_path, {"2.11": [{"szandek": "valasz", "megjegyzes": "x", "adatok": {
        "muvelet": "hozzaad_tervezett", "program": "hangalapú asszisztens"}},
        {"szandek": "valasz", "megjegyzes": "y", "adatok": {"muvelet": "rendben"}}]})
    f.amig(lambda f: f.lepes.kulcs != "2.11")
    f.mond("Nem teljes, írtam a hangalapú asszisztens bevezetését.")
    terv = [e for e in f.ugy.esetek if e.hasznalat_allapota == "tervezett"]
    assert terv and terv[0].mezok["felhasznalasi_cel"].ertek == "hangalapú asszisztens"


def test_ismetlesnel_a_modell_latja_az_elozo_valaszt_es_az_esetlista_nem_zsakutca(tmp_path):
    rossz = {"szandek": "nem_kapcsolodik", "megjegyzes": "x"}
    f = Futtato(tmp_path, {"2.11": [rossz, rossz]})
    f.amig(lambda f: f.lepes.kulcs != "2.11")
    f.mond("Nem teljes a lista, írtam a hangalapú asszisztenst.")
    f.mond("de nem írtad hozzá, amit kértem")
    assert "Az előző válasz: „Nem teljes a lista, írtam a hangalapú asszisztenst.”" in f.kliens.hivasok[-1]["uzenet"]
    assert f.kerdes().lepes.kulcs != "2.11"
    assert f.ugy.lepesek["2.11"]["ugyfel_valasza"].startswith("[nem értelmezhető válasz, az ügyvéd látja]")


def test_a_2_modulban_elhangzott_cel_a_3_1_nel_megerosites(tmp_path):
    f = Futtato(tmp_path, {"2.1/programok": {"szandek": "valasz", "megjegyzes": "x", "adatok": {
        "programok": [{"program": "Copilot", "cel": "leveleket fogalmaz"}]}}})
    f.amig(lambda f: f.lepes.kulcs != "2.1/programok")
    f.mond("A Copilot leveleket fogalmaz.")
    k = f.amig(lambda f: f.lepes.kulcs != "E1/3.1")
    assert k.uzenetek[-1].endswith("Úgy jegyeztem fel, hogy „leveleket fogalmaz”. Jól értem?")
    assert "Kezdjük ezzel: Copilot (leveleket fogalmaz). (1. az 1 közül.)" in k.uzenetek


def test_a_kontextusban_a_megkereses_oka(tmp_path):
    f = Futtato(tmp_path)
    f.amig(lambda f: f.lepes.kulcs != "1.2")
    f.mond("kft")
    assert "a megkeresés oka (az ügyfél szavaival): a válaszom" in f.kliens.hivasok[-1]["uzenet"]


def test_nevelo():
    from asszisztens.vezerlo import nevelo
    assert [nevelo(n) for n in (1, 2, 5, 10, 15, 50, 51)] == ["az", "a", "az", "a", "a", "az", "az"]



# --- a második élő próba (ELO-3) hibáinak regressziós tesztjei -----------------------------------

def _elo3(tmp_path, kimenet_2_2, kimenet_2_3=None):
    # a 2.1 a területek végére került (2026-11-07): a korábbi felvétel most a 2.2-ben, az ismétlés a 2.3-ban
    k = {"2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x", "adatok": {"programok": [
            {"program": "Copilot", "cel": "levelek"}, {"program": "ChatGPT", "cel": "hirdetések"}]}},
         "2.3": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"},
         "2.3/programok": kimenet_2_2}
    if kimenet_2_3:
        k["2.4"] = kimenet_2_3
    return Futtato(tmp_path, k)


def test_mar_felirt_program_nem_kerul_fel_ujra(tmp_path):
    # pontosan az ELO-3 kimenete: a felírt eset jelölése mellett a szétbontott célok
    f = _elo3(tmp_path, {"szandek": "valasz", "megjegyzes": "x", "adatok": {"meglevo_eset": "E1", "programok": [
        {"program": "Copilot", "cel": "levelek fogalmazása"}, {"program": "Copilot", "cel": "értekezletek leiratozása"}]}})
    f.amig(lambda f: f.lepes.kulcs != "2.3/programok")
    valasz = f.mond("copilot, leveleket fogalmaz, leiratozza a meetingeket")
    assert [(e.mezok["eszkoz_neve"].ertek, e.mezok["felhasznalasi_cel"].ertek) for e in f.ugy.esetek] == [
        ("Copilot", "levelek"), ("ChatGPT", "hirdetések"), ("Copilot", "értekezletek leiratozása")]
    assert valasz == ["Ezt már felírtam."]


def test_igen_nem_valaszban_jelzett_felirt_program(tmp_path):
    f = _elo3(tmp_path, {"szandek": "valasz", "megjegyzes": "x", "adatok": {"kesz": True}},
              {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x", "adatok": {"programok": [
                  {"program": "ChatGPT", "cel": "képek készítése", "meglevo_eset": "E2"}]}})
    f.amig(lambda f: f.lepes.kulcs != "2.4")
    f.mond("igen, már írtam korábban, chatgpt-t használunk a képekhez")
    assert len(f.ugy.esetek) == 2
    assert "már felírt programok: E1: Copilot – levelek; E2: ChatGPT – hirdetések" in f.kliens.hivasok[-1]["uzenet"]


def test_azonos_program_es_cel_a_kod_szuri(tmp_path):
    f = _elo3(tmp_path, {"szandek": "valasz", "megjegyzes": "x", "adatok": {"programok": [
        {"program": "copilot", "cel": "Levelek"}]}})
    f.amig(lambda f: f.lepes.kulcs != "2.3/programok")
    f.mond("copilot, levelek")
    assert len(f.ugy.esetek) == 2


def test_programcimke_a_2E_es_a_melyites_kerdesei_folott(tmp_path):
    f = _elo3(tmp_path, {"szandek": "valasz", "megjegyzes": "x", "adatok": {"kesz": True}})
    k = f.amig(lambda f: f.lepes.kulcs != "E1/2.E.1")
    assert k.uzenetek[0] == "**Copilot – levelek**"
    k = f.amig(lambda f: f.lepes.kulcs != "E1/3.2")
    assert k.uzenetek[0] == f"**Copilot – {f.ugy.eset('E1').mezok['felhasznalasi_cel'].ertek}**"


def test_ismeretlen_programnal_nincs_szallito_kerdes(tmp_path):
    f = Futtato(tmp_path, {"2.1": {"szandek": "valasz", "ertek": "nem", "megjegyzes": "x"},
                           "2.7": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"},
                           "2.7/programok": {"szandek": "nem_tudom", "megjegyzes": "x"},
                           "E1/2.E.1": {"szandek": "nem_tudom", "megjegyzes": "x"}})
    f.amig(lambda f: f.lepes.kulcs != "E1/2.E.1")
    assert f.ugy.eset("E1").mezok["eszkoz_neve"].ertek == "ismeretlen program"
    f.mond("Nem tudom")
    assert f.kerdes().lepes.kulcs != "E1/2.E.3"
    assert "E1/2.E.3" not in f.ugy.lepesek


def test_tervezett_eset_a_listan_ismetles_nelkul(tmp_path):
    f = Futtato(tmp_path, {"2.10": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x", "adatok": {
        "tervek": [{"cel": "hangalapú asszisztens", "program": "Hangalapú asszisztens", "bevezetes": "eldontve"}]}}})
    k = f.amig(lambda f: f.lepes.kulcs != "2.11")
    assert "- hangalapú asszisztens – már eldöntötték" in k.uzenetek[-1]


# --- a negyedik élő próba (ELO-4) hibáinak regressziós tesztjei, 1. rész -------------------------

def test_rovid_cel_a_cimkeben_a_szo_szerinti_valasz_megmarad(tmp_path):
    valasz = "a dolgozók ebben generálják az e-mailek szövegét, és van egy fordítóprogramunk is a szerződésekhez"
    f = Futtato(tmp_path, {
        "2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                "adatok": {"programok": [{"program": "Copilot", "cel": "levelek"}]}},
        "E1/3.1": {"szandek": "valasz", "ertek": "e-mailek szövegének megírása", "megjegyzes": "x",
                   "uj_programok": [{"program": "fordítóprogram", "cel": "szerződések fordítása"}]}})
    f.amig(lambda f: f.lepes.kulcs != "E1/3.1")
    f.mond(valasz)
    cel = f.ugy.eset("E1").mezok["felhasznalasi_cel"]
    assert cel.ertek == "e-mailek szövegének megírása" and valasz in cel.ugyfel_valasza
    k = f.amig(lambda f: f.lepes.kulcs != "E1/3.2")
    assert k.uzenetek[0] == "**Copilot – e-mailek szövegének megírása**"


def test_tul_hosszu_rovid_celnal_a_szo_szerinti_valasz_marad(tmp_path):
    f = Futtato(tmp_path, {
        "2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                "adatok": {"programok": [{"program": "Copilot", "cel": "levelek"}]}},
        "E1/3.1": {"szandek": "valasz", "ertek": "x" * 200, "megjegyzes": "x"}})
    f.amig(lambda f: f.lepes.kulcs != "E1/3.1")
    f.mond("leveleket írunk vele")
    assert f.ugy.eset("E1").mezok["felhasznalasi_cel"].ertek == "leveleket írunk vele"


def test_az_utasitas_v3_szabalyai_a_rendszerutasitasban():
    s = rendszerutasitas()
    assert "képek a hirdetésekhez" in s and "16. **Rövid cél.**" in s



# --- ELO-4, 2. rész: mélyítés ------------------------------------------------------------------

def _copilot_310(tmp_path, **tobbi):
    """Copilot levélírásra; a 3.1-nél a modell előre feljegyzi a tartalom fajtáját (mint az ELO-4-ben)."""
    k = {"2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                 "adatok": {"programok": [{"program": "Copilot", "cel": "levelek"}]}}}
    k.update(tobbi)
    return Futtato(tmp_path, k)


def test_megerosites_gombjai_ujrarajzolaskor_is_megmaradnak(tmp_path):
    idezet = "a válaszleveleket persze megkapják a vásárlók"
    f = Futtato(tmp_path, {"E1/3.2": {"szandek": "valasz", "megjegyzes": "x", "elore": [
        {"mezo": "kimenet_felhasznalasa", "ertek": ["ugyfelnek"], "idezet": idezet}]}})
    f.amig(lambda f: f.lepes.kulcs != "E1/3.2")
    f.mond(f"Hárman használjuk, és {idezet}.")
    assert f.kerdes().gombok == ["Igen", "Nem egészen"]
    assert f.kerdes().gombok == ["Igen", "Nem egészen"]   # a Streamlit újrarajzol


def test_nem_egeszen_utan_a_rogzitett_kerdes_jon_nem_nem_tudom(tmp_path):
    idezet = "a válaszleveleket persze megkapják a vásárlók"
    f = Futtato(tmp_path, {"E1/3.2": {"szandek": "valasz", "megjegyzes": "x", "elore": [
        {"mezo": "kimenet_felhasznalasa", "ertek": ["ugyfelnek"], "idezet": idezet}]}})
    f.amig(lambda f: f.lepes.kulcs != "E1/3.2")
    f.mond(f"Hárman használjuk, és {idezet}.")
    f.kerdes()
    hivas = len(f.kliens.hivasok)
    f.mond("Nem egészen")
    assert len(f.kliens.hivasok) == hivas                     # modellhívás nélkül
    k = f.kerdes()
    assert k.lepes.kulcs == "E1/3.3" and k.uzenetek[-1] == f.v.bank.kerdes("3.3").kerdes
    assert f.ugy.eset("E1").mezok["kimenet_felhasznalasa"].allapot != "nem_tudja"


def test_kovetokerdesnel_nincs_megerosites(tmp_path):
    """ELO-4: a 3.10.1 (valósághűség) helyén a 3.1-ből előre feljegyzett „generálunk vele képeket” jelent meg."""
    from asszisztens.beszelgetes import KOVETO_KERDESEK
    assert {"3.4.2", "3.9.1", "3.10.1"} <= KOVETO_KERDESEK
    f = Futtato(tmp_path)
    f.ugy.beszelgetes["elore"] = {"E1/generalt_tartalom": {"eset_id": "E1", "mezo": "generalt_tartalom",
                                                         "ertek": ["kep"], "idezet": "képeket generálunk"}}
    from asszisztens.vezerlo import Lepes
    lepes = Lepes("E1/3.10.1", "szabad", kerdes_id="3.10.1", eset_id="E1", mezo="generalt_tartalom")
    assert f.b._elore(f.ugy, lepes) is None


def test_igen_nem_kezdetu_szabad_kerdeseknel_igen_nem_gomb(tmp_path):
    from asszisztens.vezerlo import Lepes
    f = Futtato(tmp_path)
    for kid in ("3.11", "4.1", "3.9.1"):
        assert f.b.gombok(Lepes(kid, "szabad", kerdes_id=kid))[:2] == ["Igen", "Nem"]
    assert f.b.gombok(Lepes("3.2", "szabad", kerdes_id="3.2")) == ["Nem tudom"]


def _melyites_3_5_ig(tmp_path, tenyek, terulet="2.2"):
    k = {terulet: {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                   "adatok": {"programok": [{"program": "ChatGPT", "cel": "hirdetések"}]}},
         "E1/3.1": {"szandek": "valasz", "ertek": "hirdetésszövegek írása", "megjegyzes": "x", "tenyek": tenyek}}
    f = Futtato(tmp_path, k)
    f.amig(lambda k: k.lepes.kulcs != "E1/3.1")
    f.mond("hirdetésszövegeket írunk vele")
    k = f.amig(lambda k: not k.lepes.kulcs.startswith(("E1/3.4", "E1/3.5", "E1/3.7")))
    return f, k


def test_tartalomkeszito_celnal_az_5_lepes_levezetve(tmp_path):
    f, k = _melyites_3_5_ig(tmp_path, {"jel_4": False, "cel_tartalomkeszites": True})
    assert k.lepes.kulcs == "E1/3.7"
    assert "E1/3.4.0" not in f.ugy.lepesek and "E1/3.5" in f.ugy.lepesek
    m = f.ugy.eset("E1").mezok["szemelyekrol_szolo_dontes"]
    assert m.ertek == "nem" and m.ugyfel_valasza.startswith("[levezetve")
    assert "Döntés emberekről: nem (a korábbi válaszai alapján)." in f.v.osszefoglalo(f.ugy)


def test_bizonytalan_celnal_az_5_lepes_elhangzik(tmp_path):
    f, k = _melyites_3_5_ig(tmp_path, {"jel_4": False})
    assert k.lepes.kulcs == "E1/3.5"


def test_hr_teruletrol_az_5_lepes_mindig_elhangzik(tmp_path):
    f, k = _melyites_3_5_ig(tmp_path, {"jel_4": False, "cel_tartalomkeszites": True}, terulet="2.6")
    assert k.lepes.kulcs == "E1/3.4.0"          # a 2.6-ról: a 4.0 elhangzik
    f.mond("Nem")
    assert f.kerdes().lepes.kulcs == "E1/3.5"   # és az 5. lépés is


# --- ELO-4, 3. rész: zárás és pótlás ------------------------------------------------------------

def _lezarva(tmp_path, kulonleges):
    f = Futtato(tmp_path, kulonleges)
    f.amig(lambda k: k.lepes.tipus != "lezaras")
    f.mond("Igen")
    assert f.ugy.munkamenet.munkamenet_allapota == "lezarva"
    return f


def _potlas(f, valaszok, legfeljebb=80):
    """A pótlás végigvitele; `valaszok`: lépéskulcs -> ügyfélválasz (alapból „a válaszom”)."""
    kulcsok = []
    f.mond("Kezdhetjük")
    for _ in range(legfeljebb):
        k = f.kerdes()
        kulcsok.append(k.lepes.kulcs)
        if k.lepes.tipus in ("potlas_vege", "vege"):
            return kulcsok, k
        f.mond(valaszok.get(k.lepes.kulcs, "a válaszom"))
    raise AssertionError("a pótlás nem ért véget")


def test_potlasban_igen_a_teruletre_programfelvetel_es_teljes_melyites(tmp_path):
    """3b („B”, Éva döntése, 2026-11-07): a pótlásban a 2.4-re adott „Igen” után programfelvétel, 2.E és mélyítés."""
    f = _lezarva(tmp_path, {"2.4": {"szandek": "nem_tudom", "megjegyzes": "x"}})
    f.kulonleges["P1/2.4"] = [{"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                               "adatok": {"programok": [{"program": "Tidio", "cel": "válaszol a honlapon"}]}}]
    kulcsok, vege = _potlas(f, {"P1/2.4": "Igen, a Tidio válaszol a honlapon"})
    uj = next(e for e in f.ugy.esetek if e.mezok["eszkoz_neve"].ertek == "Tidio")
    assert uj.feltarasi_terulet == "2.4"
    for k in ("P1/2.4/programok", f"{uj.eset_id}/2.E.1", f"{uj.eset_id}/3.1", f"{uj.eset_id}/3.9.0",
              f"{uj.eset_id}/3.11"):
        assert k in kulcsok
    assert uj.mezok["felhasznalok"].allapot == "megvalaszolt"
    assert vege.lepes.tipus == "potlas_vege"
    # az új eset iratai is elhangzanak (Éva döntése, 2026-11-07)
    assert f"P1/{uj.eset_id}/4.3" in kulcsok and uj.dokumentumok


def test_potlasban_a_programnev_rogzul_a_szallito_kerdes_elmarad(tmp_path):
    """3c (ELO-4: „DeepL”): a részleges 2.E-válaszból a név rögzül, csak a hiányzó rész marad."""
    f = _lezarva(tmp_path, {
        "2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                "adatok": {"programok": [{"program": "fordítóprogram", "cel": "fordítás"}]}},
        "E1/2.E.1": {"szandek": "nem_tudom", "megjegyzes": "x"},
        "E1/2.E.3": {"szandek": "nem_tudom", "megjegyzes": "x"}})
    f.kulonleges["P1/E1/2.E.1"] = [{"szandek": "valasz", "megjegyzes": "x", "tenyek": {"szallito_a_nevbol": True},
                                    "adatok": {"program": "DeepL", "csomag_nem_tudja": True,
                                               "hozzaferes_nem_tudja": True}}]
    kulcsok, vege = _potlas(f, {"P1/E1/2.E.1": "DeepL, a csomagot nem tudom"})
    e1 = f.ugy.eset("E1")
    assert e1.mezok["eszkoz_neve"].ertek == "DeepL"
    assert "P1/E1/mezo:eszkoz_szallitoja" not in kulcsok
    assert f.ugy.lepesek["P1/E1/mezo:eszkoz_szallitoja"]["allapot"] == "levezetve"
    assert e1.mezok["eszkoz_szallitoja"].allapot == "megvalaszolt"
    assert "*DeepL – " in vege.uzenetek[-1] and "- Pontosan melyik programot" in vege.uzenetek[-1]


def test_azonos_program_2E_tetele_osszevonva(tmp_path):
    """3d: ugyanannak a programnak a 2.E-je egy tétel, a válasz mindegyik esetre rögzül."""
    f = Futtato(tmp_path, {
        "2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                "adatok": {"programok": [{"program": "Copilot", "cel": "levelek"}]}},
        "2.3": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                "adatok": {"programok": [{"program": "Copilot", "cel": "hirdetések"}]}},
        "E1/2.E.1": {"szandek": "nem_tudom", "megjegyzes": "x"}})
    f.amig(lambda k: k.lepes.tipus != "lezaras")
    f.mond("Igen")
    tetelek = [t for t in f.v.tennivalok(f.ugy) if t.kerdes_id == "2.E.1"]
    assert len(tetelek) == 1 and {tetelek[0].eset_id, *tetelek[0].tarsak} == {"E1", "E2"}
    f.kulonleges[f"P1/{tetelek[0].kulcs}"] = [{"szandek": "valasz", "megjegyzes": "x", "adatok": {
        "csomag": "Copilot for Microsoft 365", "hozzaferes": "ceges_elofizetes"}}]
    _potlas(f, {})
    for e in ("E1", "E2"):
        assert f.ugy.eset(e).mezok["elofizetesi_konstrukcio"].ertek == "Copilot for Microsoft 365"
    assert not [t for t in f.v.tennivalok(f.ugy) if t.kerdes_id == "2.E.1"]


def test_potlas_vege_ket_pont_nelkul(tmp_path):
    f = _lezarva(tmp_path, {"1.4": {"szandek": "nem_tudom", "megjegyzes": "x"}})
    _, vege = _potlas(f, {"P1/mezo:arbevetel_sav": "Nem tudom"})
    assert ". ." not in vege.uzenetek[-1] and "\n." not in vege.uzenetek[-1]


def test_osszefoglalo_olvashato_formaban():
    from asszisztens.vezerlo import olvashato
    assert olvashato("a dolgozók, kb. 10 fő [megerősítés] Igen") == "a dolgozók, kb. 10 fő"
    assert olvashato("igen [pontosítás: „Milyen adatokról van szó?”] név, e-mail") == "igen – név, e-mail"
    assert olvashato("régi | [pótlás 3.10.1] új") == "régi; új"


def test_osszefoglalo_cegforma_es_csomag(tmp_path):
    f = Futtato(tmp_path, {"1.2": {"szandek": "valasz", "ertek": "gazdasagi_tarsasag", "megjegyzes": "x"},
                           "2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                                   "adatok": {"programok": [{"program": "ChatGPT", "cel": "levelek"}]}},
                           "E1/2.E.1": {"szandek": "nem_tudom", "megjegyzes": "x"}})
    f.amig(lambda k: k.lepes.kulcs != "1.2")
    f.mond("kft.")
    f.amig(lambda k: k.lepes.tipus != "osszefoglalo")
    o = f.v.osszefoglalo(f.ugy)
    assert "**A vállalkozás:** kft.," in o and "kft., bt., kkt." not in o
    assert "ChatGPT (csomag: még utánanéz)" in o and "((" not in o


def test_osszefoglalo_javitasa_nem_ellentmondas(tmp_path):
    f = Futtato(tmp_path, {"5.3": {"szandek": "valasz", "megjegyzes": "x", "adatok": {"javitasok": []},
                                   "ellentmondas": {"korabbi": "nem", "mostani_idezet": "van szabályzatunk"}}})
    f.amig(lambda k: k.lepes.tipus != "osszefoglalo")
    f.mond("A korábbi intézkedéseknél: van szabályzatunk")
    assert "Melyik a pontos?" not in f.kerdes().uzenetek[-1]



def test_puszta_igen_utan_a_4_1_nel_mit_tettek(tmp_path):
    """Éva döntése (2026-11-07, „B”): a 4.1 Igen gombja után „Mit tettek pontosan?”, utána az írásos anyag."""
    f = Futtato(tmp_path)
    f.amig(lambda k: k.lepes.kulcs != "4.1")
    f.mond("Igen")
    k = f.kerdes()
    assert k.lepes.kulcs == "4.1/mit" and k.uzenetek[-1] == "Mit tettek pontosan?"
    f.mond("tavaly szabályzatot írtunk a ChatGPT használatáról")
    assert "szabályzatot írtunk" in f.ugy.mezok["korabbi_intezkedes"].ugyfel_valasza
    assert f.kerdes().lepes.kulcs == "4.1/iratok"


def test_reszletes_igen_utan_nincs_kulon_kerdes(tmp_path):
    f = Futtato(tmp_path)
    f.amig(lambda k: k.lepes.kulcs != "4.1")
    f.mond("Igen, tavaly tartottunk egy képzést")
    assert f.kerdes().lepes.kulcs == "4.1/iratok"


def test_puszta_igen_utan_a_3_9_1_nel_a_bemutatkozas(tmp_path):
    f = Futtato(tmp_path, {
        "2.4": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                "adatok": {"programok": [{"program": "Tidio", "cel": "válaszol a honlapon"}]}},
        "E1/3.9.0": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"}})
    f.amig(lambda k: k.lepes.kulcs != "E1/3.9.1")
    f.mond("Igen")
    k = f.kerdes()
    assert k.lepes.kulcs == "E1/3.9.1/pont" and k.uzenetek[-1] == "Emlékszik, mit mond vagy ír pontosan az elején?"


def test_puszta_igen():
    from asszisztens.vezerlo import puszta_igen
    assert puszta_igen("Igen") and puszta_igen(" igen. ") and not puszta_igen("Igen, szabályzatunk van")



def test_masodszor_sem_erti_nem_tudja_es_tovabblep(tmp_path):
    """Éva döntése (2026-11-07): ugyanannál a kérdésnél másodszor sem érti → „nem tudja”, továbblép."""
    f = Futtato(tmp_path)
    f.amig(lambda k: k.lepes.kulcs != "1.2")
    f.mond("Nem értem a kérdést")
    assert f.kerdes().lepes.kulcs == "1.2"                    # első: magyarázat, újra a kérdés
    f.mond("Nem értem a kérdést")
    m = f.ugy.mezok["vallalkozas_formaja"]
    assert m.allapot == "nem_tudja" and m.ugyfel_valasza.startswith("[nem értette a kérdést]")
    assert f.kerdes().lepes.kulcs == "1.3"
    assert f.ugy.modell_naplo[-1]["nem_ertette"] is True
    assert any(t.mezo == "vallalkozas_formaja" for t in f.v.tennivalok(f.ugy))


def test_magyarazat_nelkuli_kerdesnel_nem_ismetel(tmp_path):
    """A 3.4.0-nak nincs magyarázata: a beírt „nem értem” után nem ismétlődik ugyanaz a kérdés."""
    f = Futtato(tmp_path, {
        "2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                "adatok": {"programok": [{"program": "Copilot", "cel": "értekezletek leirata"}]}},
        "E1/3.4.0": {"szandek": "nem_erti", "megjegyzes": "nem érti"}})
    f.amig(lambda k: k.lepes.kulcs != "E1/3.4.0")
    f.mond("ezt nem értem")
    assert f.ugy.lepesek["E1/3.4.0"]["allapot"] == "nem_tudja"
    assert f.kerdes().lepes.kulcs != "E1/3.4.0"


def test_egy_iratnal_megvan_nincs_nem_tudom_gomb(tmp_path):
    from asszisztens.vezerlo import Lepes
    f = Futtato(tmp_path)
    egy = Lepes("E1/4.3", "iratok", kerdes_id="4.3", extra={"iratok": [("a vállalati szerződés", "szerzodes")]})
    ketto = Lepes("E1/4.3", "iratok", kerdes_id="4.3", extra={"iratok": [("a", "x"), ("b", "y")]})
    assert f.b.gombok(egy) == ["Megvan", "Nincs", "Nem tudom"]
    assert "Megvan" not in f.b.gombok(ketto)   # több iratnál beírja, melyik van meg


# --- a zárás kimenetei (Éva döntései, 2026-11-08) ----------------------------------------------

def _chatgpt(tmp_path, **tobbi):
    k = {"2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                 "adatok": {"programok": [{"program": "ChatGPT", "cel": "levelek"}]}},
         "E1/2.E.1": {"szandek": "valasz", "megjegyzes": "x", "tenyek": {"szallito_a_nevbol": True},
                      "adatok": {"program": "ChatGPT", "csomag": "ChatGPT Business", "hozzaferes": "ceges_elofizetes"}}}
    k.update(tobbi)
    return Futtato(tmp_path, k)


def test_elofizetes_kezdete_pontos_datum(tmp_path):
    f = _chatgpt(tmp_path, **{"E1/2.E.4": {"szandek": "valasz", "megjegyzes": "x", "tenyek": {"kezdete_pontos": True}}})
    k = f.amig(lambda k: k.lepes.kulcs != "E1/2.E.4")
    assert k.uzenetek[-1] == "Pontosan mióta használják ezt a programot ezzel az előfizetéssel?"
    f.mond("2024. március 4. óta")
    m = f.ugy.eset("E1").mezok["elofizetes_kezdete"]
    assert m.allapot == "megvalaszolt" and m.ertek == "2024. március 4. óta"


def test_elofizetes_kezdete_nem_pontos_a_listara_kerul(tmp_path):
    f = _chatgpt(tmp_path, **{"E1/2.E.4": {"szandek": "valasz", "megjegyzes": "x", "tenyek": {"kezdete_pontos": False}}})
    f.amig(lambda k: k.lepes.kulcs != "E1/2.E.4")
    f.mond("tavaly óta")
    m = f.ugy.eset("E1").mezok["elofizetes_kezdete"]
    assert m.allapot == "nem_tudja" and m.ugyfel_valasza == "tavaly óta"   # a közelítő válasz megmarad
    assert any(t.mezo == "elofizetes_kezdete" for t in f.v.tennivalok(f.ugy))


def test_sajat_fejlesztesnel_nincs_kezdet_kerdes(tmp_path):
    f = _chatgpt(tmp_path, **{"E1/2.E.1": {"szandek": "valasz", "megjegyzes": "x", "adatok": {
        "program": "ChatGPT", "csomag": "API", "hozzaferes": "sajat_fejlesztes_api"}}})
    f.amig(lambda k: not k.lepes.kulcs.startswith("2.3"))
    assert "E1/2.E.4" not in f.ugy.lepesek


def test_ismert_szolgaltatonal_nincs_termekleiras_keres_feljegyzes_van(tmp_path):
    """Éva döntése (2026-11-08, „a)”): ismert szolgáltató, szabványos előfizetés → nincs 4.3.6."""
    f = _chatgpt(tmp_path, **{"E1/2.E.4": {"szandek": "valasz", "megjegyzes": "x", "tenyek": {"kezdete_pontos": True}},
                              "E1/3.5": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"}})
    f.amig(lambda k: k.lepes.tipus != "lezaras")
    assert "E1/4.3" not in f.ugy.lepesek
    fj = f.ugy.lepesek["E1/4.3/ismert"]["megjegyzes"]
    assert "az ügyvéd keresi meg" in fj and "a válaszom" in fj


def test_tennivalolista_reszei_email_es_indok(tmp_path):
    f = Futtato(tmp_path, {"1.4": {"szandek": "nem_tudom", "megjegyzes": "x"},
                           "2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                                   "adatok": {"programok": [{"program": "csevegő", "cel": "levelek"}]}},
                           "E1/2.E.1": {"szandek": "valasz", "megjegyzes": "x", "adatok": {
                               "program": "csevegő", "csomag": "egyedi", "hozzaferes": "vallalati_szerzodes"}},
                           "E1/4.3": {"szandek": "valasz", "megjegyzes": "x",
                                      "adatok": {"a vállalati szerződés": "atadando"}}})
    f.v.iroda_email = "iroda@example.com"
    f.amig(lambda k: k.lepes.tipus != "lezaras")
    f.ugy.ugyfel_jogi_kerdesei.append(__import__("asszisztens.adatmodell", fromlist=["JogiKerdes"]).JogiKerdes(
        "Kell-e szabályzat?"))
    szoveg = f.v.tennivalolista_szovege(f.ugy)
    for resz in ("**Megválaszolandó kérdések**", "*Általános*", "**Elküldendő iratok** (e-mailben: **iroda@example.com**",
                 "- csevegő – a vállalati szerződés. *A feltételei nem nyilvánosak",
                 "**Az ügyvédnek feltett kérdései**", "„Kell-e szabályzat?”",
                 "e-mailben küldje el az ügyvédnek (**iroda@example.com**)"):
        assert resz in szoveg, resz
    f.v.iroda_email = None
    assert "[e-mail-cím]" not in f.v.tennivalolista_szovege(f.ugy) and "()" not in f.v.tennivalolista_szovege(f.ugy)


def test_osszefoglaloban_bemutatkozas_valosaghuseg_pontositas(tmp_path):
    f = Futtato(tmp_path, {
        "2.4": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                "adatok": {"programok": [{"program": "Tidio", "cel": "válaszol a honlapon"}]}},
        "E1/3.9.0": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"},
        "E1/3.10.0": {"szandek": "valasz", "ertek": ["kep"], "megjegyzes": "x"},
        "E1/3.3": {"szandek": "valasz", "ertek": ["nyilvanos"], "megjegyzes": "x"},
        "E1/3.5": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"}})
    valaszok = {"E1/3.9.1": "Azt írja: a cég virtuális asszisztense vagyok", "E1/3.10.1": "rajzolt hatású",
                "E1/3.5/pont": "kit hívnak be interjúra"}
    for _ in range(300):
        k = f.kerdes()
        if k.lepes.tipus == "osszefoglalo":
            break
        f.mond(valaszok.get(k.lepes.kulcs, "a válaszom"))
    o = f.v.osszefoglalo(f.ugy)
    assert "igen (bemutatkozás: „Azt írja: a cég virtuális asszisztense vagyok”)" in o
    assert "kép (valósághűség: „rajzolt hatású”)" in o
    assert "Döntés emberekről: igen (kit hívnak be interjúra)" in o


def test_pontosito_kerdesek_kinalata(tmp_path):
    """Az élő próba előtti ellenőrzés: a 2.E.4 pontosítója „.”-tal zárul, mégis választható; a példák nem."""
    from asszisztens.vezerlo import Lepes
    f = Futtato(tmp_path)
    kinalat = dict(f.b.e.pontosito_kerdesek(Lepes("E1/2.E.4", "szabad", kerdes_id="2.E.4", eset_id="E1",
                                                mezo="elofizetes_kezdete")))
    assert list(kinalat.values()) == ["Meg tudja mondani a pontos dátumot? Ha most nem, később is pótolhatja."]
    assert all("?" in s for s in dict(f.b.e.pontosito_kerdesek(Lepes("3.1", "szabad", kerdes_id="3.1"))).values())


def test_arbevetel_pontositas_a_savhatarral(tmp_path):
    from asszisztens.ertelmezo import sav_hatara
    assert sav_hatara("kb. 800 millió") == "800 millió Ft"
    assert sav_hatara("olyan 4,2 milliárd körül") == "4 milliárd Ft"
    assert sav_hatara("nem tudom pontosan") is None
    assert sav_hatara("nyolcszáz millió körül") == "800 millió Ft" and sav_hatara("négy milliárd") == "4 milliárd Ft"
    f = Futtato(tmp_path, {"1.4": {"szandek": "valasz", "megjegyzes": "határeset", "pontositas": 0}})
    f.amig(lambda k: k.lepes.kulcs != "1.4")
    f.mond("kb. 800 millió forint")
    assert f.kerdes().uzenetek[-1] == "Inkább 800 millió Ft alatt vagy felett?"


def test_letszam_pontositas_a_legkozelebbi_hatarral(tmp_path):
    from asszisztens.ertelmezo import letszam_hatara
    assert letszam_hatara("kb. 10-en") == "10" and letszam_hatara("48–52") == "50" and letszam_hatara("240 körül") == "250"
    assert letszam_hatara("kb. ötvenen") == "50" and letszam_hatara("tízen vagyunk") == "10"
    assert letszam_hatara("sokan") is None
    f = Futtato(tmp_path, {"1.3": {"szandek": "valasz", "megjegyzes": "határeset", "pontositas": 2}})
    f.amig(lambda k: k.lepes.kulcs != "1.3")
    f.mond("kb. 10-en vagyunk")
    assert f.kerdes().uzenetek[-1] == "Inkább 10 alatt vagy 10 felett?"


# --- az ötödik élő próba (ELO-5) hibái ----------------------------------------------------------

def test_intezkedes_irata_iras_kulccsal_is_rogzul(tmp_path):
    """ELO-5: „az oktatási anyag megvan valahol” – a modell „iras” kulccsal adta vissza, az irat elveszett."""
    f = Futtato(tmp_path, {"4.1/iratok": {"szandek": "valasz", "megjegyzes": "x", "adatok": {
        "intezkedesek": [{"megnevezes": "oktatási anyag", "iras": "atadando"}]}}})
    f.amig(lambda k: k.lepes.kulcs != "4.1")
    f.mond("volt egy oktatás")
    f.amig(lambda k: k.lepes.kulcs != "4.1/iratok")
    f.mond("az oktatási anyag megvan valahol")
    assert [(d.megnevezes, d.allapot) for d in f.ugy.dokumentumok] == [("oktatási anyag", "atadando")]


def test_nev_nelkuli_program_cellal_ismeretlen_program(tmp_path):
    f = Futtato(tmp_path, {"2.4": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"},
                           "2.4/programok": {"szandek": "valasz", "megjegyzes": "x", "adatok": {
                               "programok": [{"program": None, "cel": "chatbot a webshop felületén"}]}}})
    f.amig(lambda k: k.lepes.kulcs != "2.4")
    f.mond("Igen")
    f.mond("Nem tudom a nevét, webshop chat")
    e = next(x for x in f.ugy.esetek if x.feltarasi_terulet == "2.4")
    assert e.mezok["eszkoz_neve"].ertek == "ismeretlen program"
    assert e.mezok["felhasznalasi_cel"].ertek == "chatbot a webshop felületén"


def test_ismeretlen_program_neve_kesobb_beirodik(tmp_path):
    f = Futtato(tmp_path, {"2.4": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"},
                           "2.4/programok": {"szandek": "valasz", "megjegyzes": "x", "adatok": {
                               "programok": [{"program": None, "cel": "webshop chat"}]}}})
    f.amig(lambda k: k.lepes.kulcs != "2.4")
    f.mond("Igen")
    f.mond("nem tudom a nevét, webshop chat")
    e = next(x for x in f.ugy.esetek if x.feltarasi_terulet == "2.4")
    f.kulonleges[f"{e.eset_id}/3.1"] = [{"szandek": "valasz", "ertek": "vásárlói kérdések megválaszolása",
                                        "megjegyzes": "x", "adatok": {"program_neve": "AI chat"}}]
    f.amig(lambda k: k.lepes.kulcs != f"{e.eset_id}/3.1")
    f.mond("válaszolgat a vásárlók kérdéseire, AI chat a neve")
    assert f.ugy.eset(e.eset_id).mezok["eszkoz_neve"].ertek == "AI chat"


def test_ismeretlen_programnal_az_iratkerdes_szovege(tmp_path):
    from asszisztens.adatmodell import Mezo
    f = Futtato(tmp_path)
    eset = f.kezelo.uj_eset(f.ugy, "ismeretlen program", "webshop chat", f.most, feltarasi_terulet="2.4")
    eset.mezok["sajat_nev_alatt"] = Mezo("ceg_neven", "a cég nevén", "megvalaszolt")
    lepes = f.v._eset_iratai(f.ugy, eset)
    assert lepes.szoveg.startswith("Ehhez a programhoz megvan-e") and "ismeretlen program program" not in lepes.szoveg


def test_potlasban_nincs_ellentmondas_a_csomag_javitasi_keres(tmp_path):
    f = _chatgpt(tmp_path, **{"E1/2.E.1": {"szandek": "valasz", "megjegyzes": "x", "adatok": {
        "program": "Copilot", "csomag": "MS-előfizetéshez járó", "hozzaferes": None}},
        "E1/2.E.4": {"szandek": "valasz", "megjegyzes": "x", "tenyek": {"kezdete_pontos": True}}})
    f.amig(lambda k: k.lepes.tipus != "lezaras")
    f.mond("Igen")
    tetel = next(t for t in f.v.tennivalok(f.ugy) if t.kerdes_id == "2.E.1")
    f.kulonleges[f"P1/{tetel.kulcs}"] = [{"szandek": "valasz", "megjegyzes": "x",
                                         "adatok": {"csomag": "Copilot for Microsoft 365", "hozzaferes": "ceges_elofizetes"},
                                         "ellentmondas": {"korabbi": "MS-előfizetéshez járó",
                                                          "mostani_idezet": "Copilot for Microsoft 365"}}]
    kulcsok, vege = _potlas(f, {})
    assert not any("Melyik a pontos?" in u for u in vege.uzenetek)
    e1 = f.ugy.eset("E1").mezok
    assert e1["hozzaferes_modja"].ertek == "ceges_elofizetes"
    assert e1["elofizetesi_konstrukcio"].ertek == "MS-előfizetéshez járó"           # a lezárt nem íródik felül
    assert [k.mezo for k in f.ugy.javitasi_keresek] == ["elofizetesi_konstrukcio"]


def test_megerosites_ujrarajzolaskor_az_esetnyitoval(tmp_path):
    idezet = "levelek"
    f = Futtato(tmp_path, {"2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x",
                                   "adatok": {"programok": [{"program": "Copilot", "cel": "levelek"}]}}})
    k1 = f.amig(lambda k: k.lepes.kulcs != "E1/3.1")
    k2 = f.kerdes()                                     # a Streamlit újrarajzol
    assert k1.uzenetek == k2.uzenetek and any(u.startswith("Kezdjük ezzel") for u in k2.uzenetek)


def test_osszefoglalo_megerosites_igen_nelkul_es_jeloles_helye():
    from asszisztens.vezerlo import olvashato
    assert olvashato("a dolgozók [megerősítés] Igen [pontosítás: „Körülbelül hány főről van szó?”] kb 50") \
        == "a dolgozók – kb 50"


def test_elofizetes_kezdete_erteke_a_vegso_valasz(tmp_path):
    f = _chatgpt(tmp_path, **{"E1/2.E.4": [
        {"szandek": "valasz", "megjegyzes": "x", "pontositas": 2, "tenyek": {"kezdete_pontos": False}},
        {"szandek": "valasz", "megjegyzes": "x", "tenyek": {"kezdete_pontos": True}}]})
    f.amig(lambda k: k.lepes.kulcs != "E1/2.E.4")
    f.mond("idén júniusban")
    f.mond("2026.06.01")
    m = f.ugy.eset("E1").mezok["elofizetes_kezdete"]
    assert m.ertek == "2026.06.01" and "idén júniusban" in m.ugyfel_valasza



# --- gombok és visszalépés (Éva döntései, 2026-11-08) ----------------------------------------------

def test_meg_program_igen_utan_a_koveto_kerdes(tmp_path):
    f = Futtato(tmp_path, {"2.2": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"},
                           "2.2/programok": [
                               {"szandek": "valasz", "megjegyzes": "x", "adatok": {"programok": [
                                   {"program": "Copilot", "cel": "levelek"}]}},
                               {"szandek": "valasz", "megjegyzes": "x", "adatok": {"programok": [
                                   {"program": "DeepL", "cel": "fordítás"}], "kesz": True}}]})
    f.amig(lambda k: k.lepes.kulcs != "2.2/programok")
    assert f.kerdes().gombok == ["Nem tudom"]
    f.mond("Copilot levelekhez")
    hivas = len(f.kliens.hivasok)
    f.mond("Igen")
    k = f.kerdes()
    assert len(f.kliens.hivasok) == hivas                       # modellhívás nélkül
    assert k.uzenetek[-1] == "Melyik program ez, és pontosan mire használják?" and k.gombok == []
    f.mond("DeepL fordításra")
    assert [e.mezok["eszkoz_neve"].ertek for e in f.ugy.esetek] == ["Copilot", "DeepL"]


def test_intezkedes_iratainal_megvan_nincs_gomb(tmp_path):
    from asszisztens.vezerlo import Lepes
    f = Futtato(tmp_path)
    assert f.b.gombok(Lepes("4.1/iratok", "intezkedes_iratok", kerdes_id="4.1")) == ["Igen, megvan", "Nincs", "Nem tudom"]


def test_elozo_valasz_javitasa(tmp_path):
    """Éva döntése (2026-11-08): visszalépés a lezárás előtt; a visszavont válasz megmarad az ügyvédnek."""
    f = Futtato(tmp_path)
    f.amig(lambda k: k.lepes.kulcs != "1.3")
    assert f.b.visszaleheto(f.ugy)
    f.mond("kb. 10-en")
    assert f.kerdes().lepes.kulcs == "1.4"
    naplo_hossz = len(f.ugy.modell_naplo)
    f.ugy = f.b.vissza(f.ugy, f.most)
    assert f.kerdes().lepes.kulcs == "1.3" and "1.3" not in f.ugy.lepesek
    assert f.ugy.mezok["letszam_sav"].allapot == "nem_kerdeztuk"
    assert f.ugy.beszelgetes["visszavont"][-1]["valasz"] == "kb. 10-en"
    assert len(f.ugy.modell_naplo) == naplo_hossz and f.ugy.modell_naplo[-1]["visszavonva"] is True
    f.mond("kb. 60-an")
    assert f.kerdes().lepes.kulcs == "1.4"


def test_lezaras_utan_nincs_visszalepes(tmp_path):
    f = Futtato(tmp_path)
    f.amig(lambda k: k.lepes.tipus != "lezaras")
    f.mond("Igen")
    assert not f.b.visszaleheto(f.ugy)


# --- ELO-6 adatvesztési javítások (Éva jóváhagyása, 2026-11-19) -------------------------------

def test_ket_nev_nelkuli_program_nem_azonos(tmp_path):
    """ELO-6: a HR-program (név nélkül) a webshop-chat (név nélkül) 2.E-jét kapta, mert mindkettő
    „ismeretlen program” volt. Két név nélküli program sosem azonos."""
    nt = {"szandek": "nem_tudom", "megjegyzes": "x"}
    igen = {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"}
    f = Futtato(tmp_path, {"2.4": igen, "2.4/programok": nt, "2.6": igen, "2.6/programok": nt})
    f.amig(lambda k: k.lepes.kulcs != "2.4")
    f.mond("Igen")
    f.mond("Nem tudom")
    elso = f.ugy.esetek[-1]
    f.amig(lambda k: k.lepes.kulcs != "2.6")
    f.mond("Igen")
    f.mond("Nem tudom")
    masodik = f.ugy.esetek[-1]
    assert masodik is not elso and masodik.mezok["eszkoz_neve"].ertek == "ismeretlen program"
    assert f.v._ugyanaz_a_program(f.ugy, masodik) is None
    assert f.kerdes().lepes.kulcs == f"{masodik.eset_id}/2.E.1"      # a saját csomagkérdése elhangzik
    tetelek = f.v._azonos_program_osszevonasa(f.ugy, f.v.tennivalok(f.ugy))
    assert all(not t.tarsak for t in tetelek)


def test_intezkedes_irata_gombbal_modell_nelkul_rogzul(tmp_path):
    """ELO-6: „volt egy oktatás” → „Igen, megvan” gomb; a modell nem tudta, mihez kösse, az irat elveszett."""
    f = Futtato(tmp_path, {"4.1": {"szandek": "valasz", "megjegyzes": "x"}})
    f.amig(lambda k: k.lepes.kulcs != "4.1")
    f.mond("volt egy oktatás")
    k = f.kerdes()
    assert k.lepes.kulcs == "4.1/iratok" and k.lepes.extra["intezkedes"] == "volt egy oktatás"
    hivas = len(f.kliens.hivasok)
    f.mond("Igen, megvan")
    assert len(f.kliens.hivasok) == hivas                       # modellhívás nélkül
    assert [(d.megnevezes, d.allapot) for d in f.ugy.dokumentumok] == [("írásos anyag: volt egy oktatás", "atadando")]
    assert f.kerdes().lepes.kulcs != "4.1/iratok"


def test_intezkedes_irata_megnevezes_nelkul_a_4_1_bol(tmp_path):
    """Szabad szövegnél, ha a modell nem nevez meg iratot, az intézkedés nevét kapja."""
    f = Futtato(tmp_path, {"4.1": {"szandek": "valasz", "megjegyzes": "x"},
                           "4.1/iratok": {"szandek": "valasz", "megjegyzes": "x",
                                          "adatok": {"intezkedesek": [{"allapot": "atadando"}], "kesz": True}}})
    f.amig(lambda k: k.lepes.kulcs != "4.1")
    f.mond("volt egy oktatás")
    f.mond("igen, a prezentáció megvan")
    assert [(d.megnevezes, d.allapot) for d in f.ugy.dokumentumok] == [("írásos anyag: volt egy oktatás", "atadando")]


# --- ELO-6 javításai, 2. kör (Éva döntése, 2026-11-19) ------------------------------------------

def test_csomag_az_ugyfel_szavaival_ha_a_modell_nem_ad_nevet(tmp_path):
    f = _chatgpt(tmp_path, **{"E1/2.E.1": {"szandek": "valasz", "megjegyzes": "x",
                                           "adatok": {"program": "Copilot", "csomag": None,
                                                      "hozzaferes": "mas_szoftverbe_epitett"}}})
    f.amig(lambda k: k.lepes.kulcs != "E1/2.E.1")
    f.mond("Ami a MS előfizetéshez jár ingyenesen")
    m = f.ugy.eset("E1").mezok["elofizetesi_konstrukcio"]
    assert m.allapot == "megvalaszolt" and m.ertek == "Ami a MS előfizetéshez jár ingyenesen"


def test_teruleti_programfelvetel_cel_nelkul_a_terulet_celjaval(tmp_path):
    f = Futtato(tmp_path, {"2.4": {"szandek": "valasz", "ertek": "igen", "megjegyzes": "x"},
                           "2.4/programok": {"szandek": "valasz", "megjegyzes": "x",
                                             "adatok": {"programok": [{"program": "webshop chat"}]}}})
    f.amig(lambda k: k.lepes.kulcs != "2.4")
    f.mond("Igen")
    f.mond("Nem tudom a nevét, a webshop szolgáltatón keresztül fizetjük, webshop chat")
    e = f.ugy.esetek[-1]
    assert e.mezok["eszkoz_neve"].ertek == "webshop chat" and e.mezok["felhasznalasi_cel"].ertek


def test_iratkerdes_tobb_feltetelnel_egyszer(tmp_path):
    from asszisztens.adatmodell import Mezo
    f = Futtato(tmp_path)
    eset = f.kezelo.uj_eset(f.ugy, "Szűrő", "jelentkezők", f.most, feltarasi_terulet="2.6")
    eset.mezok["szemelyekrol_szolo_dontes"] = Mezo("igen", "igen", "megvalaszolt")
    eset.mezok["sajat_nev_alatt"] = Mezo(None, "nem tudom", "nem_tudja")
    lepes = f.v._eset_iratai(f.ugy, eset)
    assert lepes.szoveg.count("?") == 1
    assert "szerződés" in lepes.szoveg and "termékleírás" in lepes.szoveg


def test_tervezett_eset_neve_nem_ismetlodik_ha_a_celban_van(tmp_path):
    f = Futtato(tmp_path)
    eset = f.v._tervezett_eset_felvetele(f.ugy, {"program": "hangalapú web asszisztens",
                                                 "cel": "hangalapú web asszisztens a webshopban"}, f.most, "2.10")
    szoveg = f.v._esetlista(f.ugy).szoveg
    assert "a webshopban (hangalapú" not in szoveg and eset.eset_id
