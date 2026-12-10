"""Az „A2” változat tesztjei (Éva döntései, 2026-12-05; `claude/a2-terv.md` v2), API-kulcs nélkül, rögzített
modellválaszokkal."""

from __future__ import annotations

import copy
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from asszisztens.a2_valtozat import (
    A2_ESZKOZ_SEMA,
    ESZKOZOK,
    JAVITAS_KERDES,
    A2Beszelgetes,
    AnthropicA2Beszelgeto,
    RogzitettA2Beszelgeto,
    elofeldolgozas,
    ellenorzes,
    gombok,
    rendszerprompt,
)
from asszisztens.munkaanyag import munkaanyag
from asszisztens.munkamenet import Munkamenetkezelo
from asszisztens.munkanaptar import Munkanaptar
from asszisztens.tarolo import JsonTarolo
from asszisztens.vezerlo import Vezerlo
from test_a_valtozat import ZARO_ESZKOZHIVAS, m

MOST = datetime(2026, 12, 5, 15, 0)

TERULETEK = {"2.2": {"valasz": "igen", "ugyfel_valasza": "igen"}, "2.3": {"valasz": "nem"},
             "2.4": {"valasz": "igen"}, "2.5": {"valasz": "nem"}, "2.6": {"valasz": "igen"},
             "2.7": {"valasz": "nem"}, "2.8": {"valasz": "nem_tudja", "ugyfel_valasza": "nem tudom"},
             "2.9": {"valasz": "nem_vonatkozik"}, "2.10": {"valasz": "igen"}}


def teljes_eredmeny() -> dict:
    e = copy.deepcopy(ZARO_ESZKOZHIVAS)
    e["teruletek"] = copy.deepcopy(TERULETEK)
    e["vallalkozas"]["emberekrol_dontes"]["pontositas"] = "Toborzó Pro: önéletrajzok rangsorolása"
    return e


# az ügyfél szavai a beszélgetésben (a forrásjelölés ellenőrzéséhez)
UGYFEL = ["Egy partnerünk kérdőívet küldött.", "kft.", "kb. 20-an", "nem tudom", "nincs",
          "Kerti bútort gyártunk és webshopban árulunk.", "magánszemélyek és cégek",
          "Igen, a toborzóprogram rangsorol.", "nem", "Tartottunk egy oktatást.", "online", "Business",
          "a cég fizeti", "leveleket írunk vele", "Minta Chat Kft.", "a honlapon válaszol", "szöveget ír",
          "alapcsomag", "rangsorolja az önéletrajzokat", "hangalapú asszisztens a webshopba", "mérlegeljük",
          "jövő tavasszal"]


class Futtato:
    def __init__(self, tmp_path, valaszok):
        self.kezelo = Munkamenetkezelo(JsonTarolo(tmp_path), Munkanaptar())
        self.v = Vezerlo(self.kezelo, iroda_email="iroda@example.com")
        self.kliens = RogzitettA2Beszelgeto(valaszok)
        self.b = A2Beszelgetes(self.v, self.kliens)
        self.ugy = self.kezelo.uj_ugy("T-A2", "Teszt Kft.", date(2026, 12, 5))
        self.most = MOST

    def mond(self, szoveg):
        self.most += timedelta(minutes=1)
        return self.b.valasz(self.ugy, szoveg, self.most)

    def kerdes(self):
        return self.b.kerdes(self.ugy, self.most)


def vegig(tmp_path, zaro=None, extra=()):
    """Nyitás, a modell kérdései eszközzel, az ügyfél szavai, záró eszközhívás."""
    valaszok = [{"kerdes": "Mi indította el, hogy most foglalkozzanak ezzel?", "id": "1.1"},
                {"kerdes": "Hányan dolgoznak a vállalkozásnál?", "id": "1.3"},
                {"eszkoz": zaro or teljes_eredmeny()}, *extra]
    f = Futtato(tmp_path, valaszok)
    f.mond("Kezdhetjük")
    f.mond(" ".join(UGYFEL[:3]))
    f.mond(" ".join(UGYFEL[3:]))
    return f


# --- a prompt és az eszközök --------------------------------------------------------------

def test_a_prompt_a_kerdesbankbol_es_az_a_prompt_valtozatlan(tmp_path):
    f = Futtato(tmp_path, [])
    p = rendszerprompt(f.v.bank)
    assert "`kerdes` eszközzel" in p and "{KERDESBANK_KIVONAT}" not in p and "{KODLISTAK}" not in p
    assert f.v.bank.kerdes("2.6").kerdes in p
    assert "Tervezett esetnél nem kérsz iratot." in p
    a = (Path(__file__).resolve().parent.parent / "forras" / "promptok" / "a_rendszerprompt.md").read_text("utf-8")
    assert "`kerdes` eszköz" not in a   # az „A” promptja változatlan


def test_a_hivas_parameterei_ket_eszkozzel(monkeypatch):
    pytest.importorskip("anthropic")
    k = AnthropicA2Beszelgeto("teszt-kulcs-nem-valodi")
    p = k.hivas_parameterei("R", [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": "x",
                                                                 "content": "igen"}]}])
    assert [t["name"] for t in p["tools"]] == ["kerdes", "ugy_rogzitese"]
    assert "temperature" not in p and p["tool_choice"] == {"type": "auto"}
    assert p["messages"][-1]["content"][-1]["cache_control"] == {"type": "ephemeral"}
    assert "teruletek" in A2_ESZKOZ_SEMA["required"] and ESZKOZOK[1]["input_schema"] is A2_ESZKOZ_SEMA


# --- gombok ----------------------------------------------------------------------------------

def test_gombok_a_kerdesbank_valaszlehetosegeibol(tmp_path):
    bank = Futtato(tmp_path, []).v.bank
    # „Nem vonatkozik” csak a 2.9-nél és az esetszintű kérdéseknél (D6, 2026-12-06)
    assert gombok(bank, "1.3") == ["1", "2–9", "10–49", "50–249", "250 vagy több", "Nem tudom"]
    assert gombok(bank, "1.2")[:3] == ["egyéni vállalkozó", "kft., bt., kkt., zrt., nyrt.", "egyéb"]   # mint a „B”
    assert gombok(bank, "2.2") == ["Igen", "Nem", "Nem tudom"]
    assert gombok(bank, "2.9") == ["Igen", "Nem", "Nem tudom", "Nem vonatkozik"]
    assert gombok(bank, "1.1") == ["Nem tudom"]                            # T10-A2: itt értelmetlen volt
    assert gombok(bank, "1.6") == ["Nem tudom"]                            # szabad kérdés
    assert gombok(bank, "3.7")[-2:] == ["Nem tudom", "Nem vonatkozik"]     # esetszintű kérdés
    assert gombok(bank, "3.12") == ["Igen", "Nem", "Nem tudom"]           # általános kérdés
    assert gombok(bank, None) == ["Nem tudom"]
    assert gombok(bank, "nincs-ilyen") == ["Nem tudom"]


def test_a_kerdes_eszkoz_gombokkal_jelenik_meg(tmp_path):
    f = Futtato(tmp_path, [{"kerdes": "Hányan dolgoznak a vállalkozásnál?", "id": "1.3"}, "Köszönöm."])
    fordulo = f.kerdes()
    assert fordulo.gombok == ["Kezdhetjük"]
    f.mond("Kezdhetjük")
    fordulo = f.kerdes()
    assert fordulo.uzenetek == ["Hányan dolgoznak a vállalkozásnál?"]
    assert "50–249" in fordulo.gombok and fordulo.gombok[-1] == "Nem tudom"
    f.mond("50–249")
    # a gomb szövegként, az eszközhívásra adott válaszként megy a modellhez
    utolso = f.kliens.hivasok[-1]["uzenetek"][-1]
    assert utolso["content"][0]["type"] == "tool_result" and utolso["content"][0]["content"] == "50–249"
    # eszköz nélküli kérdés: gombok nélkül
    assert f.kerdes().gombok == [] and f.kerdes().uzenetek == ["Köszönöm."]


# --- ellenőrzés --------------------------------------------------------------------------------

def test_a_teljes_eredmeny_hiany_nelkul():
    assert ellenorzes(teljes_eredmeny()) == []


def test_hianyzo_terulet_es_rossz_nem_vonatkozik():
    e = teljes_eredmeny()
    del e["teruletek"]["2.6"]
    e["teruletek"]["2.3"] = {"valasz": "nem_vonatkozik"}
    h = ellenorzes(e)
    assert any(x.startswith("2.6:") for x in h) and any(x.startswith("2.3:") for x in h)


def test_a_2_6_elmarad_egyfos_vallalkozasnal():
    e = teljes_eredmeny()
    e["vallalkozas"]["letszam_sav"] = m("1", "egyedül vagyok")
    del e["teruletek"]["2.6"]
    e["esetek"] = [x for x in e["esetek"] if x["terulet"] != "2.6"]
    e["teruletek"]["2.6"] = {"valasz": "nem"}   # ha mégis elhangzott, az sem baj
    assert ellenorzes(e) == []


def test_igen_terulet_eset_nelkul():
    e = teljes_eredmeny()
    e["teruletek"]["2.7"] = {"valasz": "igen"}
    e["teruletek"]["2.10"] = {"valasz": "igen"}
    e["esetek"] = [x for x in e["esetek"] if x["hasznalat_allapota"] != "tervezett"]
    h = ellenorzes(e)
    assert any(x.startswith("2.7:") for x in h) and any(x.startswith("2.10:") for x in h)


def test_eset_cel_nelkul_es_kettozott_eset():
    e = teljes_eredmeny()
    del e["esetek"][1]["mezok"]["felhasznalasi_cel"]
    e["esetek"].append(copy.deepcopy(e["esetek"][0]))
    h = ellenorzes(e)
    assert any("hiányzik a cél" in x for x in h) and any("kétszer szerepel" in x for x in h)


def test_ismert_szolgaltatonal_kell_a_csomag():
    e = teljes_eredmeny()
    del e["esetek"][0]["mezok"]["elofizetesi_konstrukcio"]
    assert any("előfizetési csomag" in x for x in ellenorzes(e))


def test_3_12_igen_pontositas_nelkul_es_hianyzo_3_13():
    e = teljes_eredmeny()
    del e["vallalkozas"]["emberekrol_dontes"]["pontositas"]
    del e["vallalkozas"]["automatizalt_mukodes"]
    h = ellenorzes(e)
    assert any(x.startswith("3.12:") and "pontosítás" in x for x in h) and any(x.startswith("3.13:") for x in h)


# --- forrásjelölés ----------------------------------------------------------------------------------

def test_nem_talalhato_idezet_levezetett_lesz_es_nem_vesz_el():
    e = teljes_eredmeny()
    e["vallalkozas"]["fo_tevekenyseg"] = {**m("bútorgyártás", "Bútorokat készítünk."), "forras": "ugyfel"}
    e["esetek"][0]["mezok"]["hozzaferes_modja"]["forras"] = "levezetett"
    uj, naplo = elofeldolgozas(e, UGYFEL)
    assert uj["vallalkozas"]["fo_tevekenyseg"]["ugyfel_valasza"] == "[levezetve: Bútorokat készítünk.]"
    assert uj["vallalkozas"]["fo_tevekenyseg"]["ertek"] == "bútorgyártás"
    assert uj["esetek"][0]["mezok"]["hozzaferes_modja"]["ugyfel_valasza"].startswith("[levezetve")
    assert uj["vallalkozas"]["vallalkozas_formaja"]["ugyfel_valasza"] == "kft."   # megtalálható: marad
    assert len(naplo) == 1 and "fo_tevekenyseg" in naplo[0]
    assert "[3.12] Toborzó Pro" in uj["vallalkozas"]["emberekrol_dontes"]["ugyfel_valasza"]


def test_a_bemutatkozas_a_mezok_kozott_is_elfogadott():
    e = teljes_eredmeny()
    e["esetek"][1]["mezok"]["bemutatkozas"] = e["esetek"][1].pop("bemutatkozas")
    uj, _ = elofeldolgozas(e, UGYFEL)
    assert "bemutatkozas" in uj["esetek"][1] and "bemutatkozas" not in uj["esetek"][1]["mezok"]


# --- a beszélgetés a lezárásig ----------------------------------------------------------------------

def test_hiany_eseten_visszakuld_es_masodik_korben_megerosites(tmp_path):
    hianyos = teljes_eredmeny()
    del hianyos["teruletek"]["2.6"]
    f = vegig(tmp_path, zaro=hianyos, extra=[{"kerdes": "Használnak-e programot a munkatársak kiválasztásához?",
                                              "id": "2.6"}, {"eszkoz": teljes_eredmeny()}])
    # a hiányos eredmény után a modell hibaüzenetet kapott, és rákérdezett
    hiba = f.kliens.hivasok[3]["uzenetek"][-1]["content"][0]
    assert hiba["is_error"] and "2.6:" in hiba["content"]
    assert f.kerdes().uzenetek == ["Használnak-e programot a munkatársak kiválasztásához?"]
    assert f.ugy.munkamenet.munkamenet_allapota != "lezarva"
    f.mond("igen")
    fordulo = f.kerdes()
    assert fordulo.gombok == ["Rendben", "Javítanék"] and fordulo.lepes.tipus == "a2_megerosites"
    assert "Összefoglalom" in fordulo.uzenetek[0] and "Toborzó Pro" in fordulo.uzenetek[0]
    assert f.ugy.esetek == []   # az ügy csak a „Rendben” után változik


def test_rendben_utan_lezaras_megerositve_es_kimenetek(tmp_path):
    f = vegig(tmp_path)
    assert f.kerdes().lepes.tipus == "a2_megerosites"
    vege = f.mond("rendben.")   # az összefoglaló kerete szerint begépelve is lezár
    u = f.ugy
    assert u.munkamenet.munkamenet_allapota == "lezarva" and u.munkamenet.osszefoglalo_megerositve is True
    assert len(u.esetek) == 4 and "lezártam" in vege[0]
    assert "pótolhatja" not in vege[0]
    assert f.kerdes().vege
    # a „nem tudom” terület (2.8) a tennivalólistára kerül, a kérdésbank kérdésével
    assert f.v.bank.kerdes("2.8").kerdes in vege[0]
    anyag = munkaanyag(f.v, u)
    assert "Toborzó Pro" in anyag and "[3.12] Toborzó Pro" in u.mezok["emberekrol_dontes"].ugyfel_valasza
    # az API-előzmény teljes: minden eszközhívásra van válasz
    uz = f.b.api_uzenetek(f.b.uzenetek(u))
    for i, x in enumerate(uz):
        if x["role"] == "assistant" and isinstance(x["content"], list):
            for b in x["content"]:
                if b["type"] == "tool_use":
                    assert any(c.get("tool_use_id") == b["id"] for c in uz[i + 1]["content"])


def test_ket_kor_utan_a_hiany_a_tennivalolistara_kerul(tmp_path):
    hianyos = teljes_eredmeny()
    del hianyos["teruletek"]["2.7"]
    f = vegig(tmp_path, zaro=hianyos, extra=[{"eszkoz": hianyos}, {"eszkoz": hianyos}])
    assert f.kerdes().lepes.tipus == "a2_megerosites"
    vege = f.mond("Rendben")
    assert f.ugy.lepesek["A2/2.7"]["allapot"] == "nem_tudja"
    assert f.ugy.lepesek["A2/2.7"]["ugyfel_valasza"] == "[nem kérdeztük]"
    assert f.v.bank.kerdes("2.7").kerdes in vege[0]


def test_javitanek_ujra_rogzit_es_ujra_megerosit(tmp_path):
    javitott = teljes_eredmeny()
    javitott["vallalkozas"]["tanacsadas_formaja"] = m("szemelyes", "személyesen")
    f = vegig(tmp_path, extra=[{"eszkoz": javitott}])
    f.mond("Javítanék")
    assert f.kerdes().uzenetek == [JAVITAS_KERDES] and f.kerdes().gombok == []
    f.mond("Inkább személyesen szeretném a tanácsadást.")
    utolso = f.kliens.hivasok[-1]["uzenetek"][-1]["content"][0]
    assert utolso["type"] == "tool_result" and "Inkább személyesen" in utolso["content"]
    assert f.kerdes().lepes.tipus == "a2_megerosites"
    f.mond("Rendben")
    assert f.ugy.mezok["tanacsadas_formaja"].ertek == "szemelyes"


def test_technikai_hiba_nem_rogzul(tmp_path):
    f = Futtato(tmp_path, [RuntimeError("x"), RuntimeError("y")])
    with pytest.raises(RuntimeError):
        f.mond("Kezdhetjük")
    assert f.b.uzenetek(f.ugy)[-1]["role"] == "assistant"   # az ügyfél válasza nem rögzült


# --- felület -------------------------------------------------------------------------------------------

def _app(tmp_path, monkeypatch):
    st_testing = pytest.importorskip("streamlit.testing.v1")
    import streamlit as st

    monkeypatch.setenv("ASSZISZTENS_ADATMAPPA", str(tmp_path))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teszt-kulcs-nem-valodi")   # hívás nem történik
    st.cache_resource.clear()
    app = st_testing.AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=60)
    app.session_state["valtozat"] = "A2"
    app.run()
    app.sidebar.text_input[0].input("TESZT-A2")
    app.sidebar.text_input[1].input("Minta Kft.")
    next(b for b in app.button if b.label == "Ügy létrehozása").click().run()
    assert not app.exception
    return app


def test_felulet_a2_vegigvitele_gombokkal_megerositessel(tmp_path, monkeypatch):
    import asszisztens.a2_valtozat as a2
    from conftest import zaras_utan_felul

    valaszok = [{"kerdes": "Hányan dolgoznak a vállalkozásnál?", "id": "1.3"}, {"eszkoz": teljes_eredmeny()}]
    monkeypatch.setattr(a2, "AnthropicA2Beszelgeto", lambda kulcs: RogzitettA2Beszelgeto(valaszok))
    app = _app(tmp_path, monkeypatch)
    assert any("„A2” változat" in i.value for i in app.sidebar.info)
    next(b for b in app.button if b.label == "Kezdhetjük").click().run()
    assert "50–249" in [b.label for b in app.button] and "Nem vonatkozik" not in [b.label for b in app.button]
    next(b for b in app.button if b.label == "10–49").click().run()
    assert not app.exception
    assert "Rendben" in [b.label for b in app.button]
    next(b for b in app.button if b.label == "Rendben").click().run()
    assert not app.exception
    ugy = JsonTarolo(tmp_path).betoltes("TESZT-A2")
    assert ugy.munkamenet.munkamenet_allapota == "lezarva" and ugy.munkamenet.osszefoglalo_megerositve
    zaras_utan_felul(app)
    nezet = next(r for r in app.sidebar.radio if r.label == "Nézet")
    nezet.set_value("Ügyvédi munkaanyag").run()
    assert not app.exception
    assert any("Toborzó Pro" in x.value for x in app.markdown)


# --- az „A2” v1 (Éva jóváhagyása, 2026-12-06; `claude/a2-v1-terv.md`) ---------------------------------

from asszisztens.a2_valtozat import belso_jeloles  # noqa: E402


def _talentrank(iratok=()):
    return {"eszkoz_neve": "TalentRank", "hasznalat_allapota": "jelenlegi", "terulet": "2.6",
            "ismert_szolgaltato": False, "nehez_eset": True,
            "mezok": {"hozzaferes_modja": m("ceges_elofizetes", "céges előfizetésünk van"),
                      "felhasznalasi_cel": m("jelentkezők rangsorolása", "sorba rakja a jelentkezőket")},
            "iratok": list(iratok)}


def test_jelenlegi_eset_terulet_nelkul_hiany():
    e = teljes_eredmeny()
    del e["esetek"][0]["terulet"]
    assert any("hiányzik a terület" in x for x in ellenorzes(e))


def test_kotelezo_irat_a_b_szabalyaival(tmp_path):
    """T10-A2: nehéz eset, szabványos előfizetés, a szállító a névből nem derül ki → a termékleírás kötelező."""
    f = Futtato(tmp_path, [])
    e = teljes_eredmeny()
    e["esetek"] = [_talentrank()]
    h = f.b.iratellenorzes(f.ugy, e, MOST)
    assert len(h) == 1 and "TalentRank" in h[0] and "termékleírása vagy használati útmutatója" in h[0]
    e["esetek"] = [_talentrank([{"megnevezes": "a szállító termékleírása vagy használati útmutatója",
                                 "allapot": "atadando"}])]
    assert f.b.iratellenorzes(f.ugy, e, MOST) == []
    # ismeretlen nevű program: előbb a programot kell megtudni, iratot nem kér
    ismeretlen = _talentrank()
    ismeretlen["eszkoz_neve"] = "ismeretlen program (a webshopplatform hírlevélrendszere)"
    e["esetek"] = [ismeretlen]
    assert f.b.iratellenorzes(f.ugy, e, MOST) == []
    # az ügy nem változott (ideiglenes másolat)
    assert f.ugy.esetek == []


def test_belso_jeloles_felismerese():
    assert belso_jeloles("Egy ember több van a cégben (2–9), ezért a 2.6 következik.") == ["2.6"]
    assert "nehéz eset" in belso_jeloles("Ezt nehéz esetként kezelem, és nem mélyítek.")
    assert belso_jeloles("Az 1.1-ben nem szerepelt irat, így a 4.2 elmarad.")[:2] == ["1.1", "4.2"]
    for jo in ("Hányan dolgoznak a vállalkozásban? 2–9 fő?", "kb. 800 millió – 4 milliárd Ft",
               "Kérem, írja le, mit javítana.", "Használnak-e programot a felvételhez?"):
        assert belso_jeloles(jo) == [], jo


def test_belso_jelolesu_kerdes_nem_megy_ki_hanem_visszamegy(tmp_path):
    f = Futtato(tmp_path, [{"kerdes": "Egy ember több van a cégben, ezért a 2.6 következik. Használnak "
                                      "programot a felvételhez?", "id": "2.6"},
                           {"kerdes": "Használnak-e programot a felvételhez?", "id": "2.6"}])
    f.mond("Kezdhetjük")
    assert f.kerdes().uzenetek == ["Használnak-e programot a felvételhez?"]
    visszakuldes = f.kliens.hivasok[-1]["uzenetek"][-1]["content"][0]
    assert visszakuldes["type"] == "tool_result" and visszakuldes["is_error"] and "„2.6”" in visszakuldes["content"]
    assert any("belső jelölés" in h for x in f.ugy.modell_naplo for h in x.get("hibak") or [])


def test_masodszor_is_belso_jeloles_akkor_kimegy_es_naplozza(tmp_path):
    f = Futtato(tmp_path, [{"kerdes": "Ezt nehéz esetként kezelem. Mi a program neve?"},
                           {"kerdes": "Nehéz eset. Mi a program neve?"}])
    f.mond("Kezdhetjük")
    assert f.kerdes().uzenetek == ["Nehéz eset. Mi a program neve?"]
    assert any("belső jelölés maradt" in h for x in f.ugy.modell_naplo for h in x.get("hibak") or [])


# --- v1.1 (a T19-A2, a T10-A2v1 és a T05-A2v1 tanulságai) ------------------------------------------

def test_v1_1_a_kerdes_melletti_szoveg_nem_jut_az_ugyfelhez(tmp_path):
    f = Futtato(tmp_path, [{"elotte": "Ez a program nevét nem mondta meg. Először a nevét kérdezem.",
                            "kerdes": "Hogy hívják ezt a programot?"}])
    f.mond("Kezdhetjük")
    assert f.kerdes().uzenetek == ["Hogy hívják ezt a programot?"]
    utolso = f.b.uzenetek(f.ugy)[-1]
    assert utolso["rejtett_szoveg"].startswith("Ez a program nevét")          # a mentett ügyben megmarad
    assert any((x.get("kimenet") or {}).get("rejtett_szoveg") for x in f.ugy.modell_naplo)
    # a modell a saját szövegét továbbra is látja (az API-üzenetben benne marad)
    assert utolso["content"][0]["type"] == "text"


def test_v1_1_eszkoz_nelkuli_szoveg_tovabbra_is_megjelenik(tmp_path):
    f = Futtato(tmp_path, ["Köszönöm."])
    f.mond("Kezdhetjük")
    assert f.kerdes().uzenetek == ["Köszönöm."]


def test_v1_1_igen_nem_gomb_az_eldontendo_kerdeseknel(tmp_path):
    bank = Futtato(tmp_path, []).v.bank
    for kid in ("1.5", "4.1", "4.2", "5.1"):
        assert gombok(bank, kid) == ["Igen", "Nem", "Nem tudom"], kid
    for kid in ("3.9.0", "3.9.1"):                                         # esetszintű: „Nem vonatkozik” is
        assert gombok(bank, kid) == ["Igen", "Nem", "Nem tudom", "Nem vonatkozik"], kid
    assert gombok(bank, "3.10.1") == ["Nem tudom", "Nem vonatkozik"]       # vagylagos kérdés: nincs Igen/Nem
    # a modell által eldöntendőnek jelölt, azonosító nélküli kérdés (például „Teljes ez a lista?”)
    assert gombok(bank, None, eldontendo=True) == ["Igen", "Nem", "Nem tudom"]
    # zárt válaszlehetőségű kérdésnél a jelölés nem írja felül a kérdésbank gombjait
    assert gombok(bank, "2.E.1", eldontendo=True)[0] == "ingyenes fiók"


def test_v1_1_eldontendo_jeloles_a_feluletig_er(tmp_path):
    f = Futtato(tmp_path, [{"kerdes": "Teljes ez a lista?", "eldontendo": True}])
    f.mond("Kezdhetjük")
    assert f.kerdes().gombok == ["Igen", "Nem", "Nem tudom"]


def test_v1_1_a_2_4_esetnel_kotelezo_a_kozvetlen_kapcsolat():
    e = teljes_eredmeny()
    shopbot = next(x for x in e["esetek"] if x["terulet"] == "2.4")
    del shopbot["mezok"]["kozvetlen_interakcio"]
    h = ellenorzes(e)
    assert any("Shopbot" in x and "kozvetlen_interakcio" in x for x in h)
    shopbot["mezok"]["kozvetlen_interakcio"] = {"allapot": "nem_tudja", "ugyfel_valasza": "nem tudom"}
    assert ellenorzes(e) == []
    shopbot["hasznalat_allapota"] = "tervezett"                              # tervezett esetnél nem kell
    del shopbot["mezok"]["kozvetlen_interakcio"]
    assert not any("kozvetlen_interakcio" in x for x in ellenorzes(e))


def test_v1_1_a_feluleten_a_valasz_kulon_futasban_dolgozodik_fel_hibanal_ujra_kerdez(tmp_path, monkeypatch):
    """A gombra kattintás után a válasz függő lesz; a feldolgozó futásban a régi kérdés és gombjai nem jelennek
    meg. Hibánál a függő válasz törlődik, a hibaüzenet és a kérdés gombjai újra látszanak."""
    import asszisztens.a2_valtozat as a2

    valaszok = [{"kerdes": "Hányan dolgoznak a vállalkozásnál?", "id": "1.3"}, RuntimeError("API-hiba"),
                RuntimeError("API-hiba")]
    monkeypatch.setattr(a2, "AnthropicA2Beszelgeto", lambda kulcs: RogzitettA2Beszelgeto(valaszok))
    app = _app(tmp_path, monkeypatch)
    next(b for b in app.button if b.label == "Kezdhetjük").click().run()
    next(b for b in app.button if b.label == "10–49").click().run()
    assert not app.exception
    assert app.session_state["fuggo_valasz"] is None
    assert any("nem sikerült" in e.value for e in app.error)
    assert "10–49" in [b.label for b in app.button]                       # újra válaszolhat


def test_v1_1_a_prompt_es_a_kerdes_eszkoz(tmp_path):
    p = rendszerprompt(Futtato(tmp_path, []).v.bank)
    assert "két külön kérdésben" in p and "az egy kérdés lehet" not in p              # P1
    assert "Az ügyfél válaszát nem minősíted." in p                                    # P2
    assert "A keresőmező, a termékajánló vagy a találati sorrend nem beszélgetés." in p  # P3
    assert "`eldontendo`" in p                                                         # P4
    kerdes = next(e for e in ESZKOZOK if e["name"] == "kerdes")
    assert kerdes["input_schema"]["properties"]["eldontendo"]["type"] == "boolean"
    assert kerdes["input_schema"]["required"] == ["szoveg"]
