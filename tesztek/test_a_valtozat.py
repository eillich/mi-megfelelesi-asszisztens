"""Az „A” változat (egy nagy prompt) tesztjei, API-kulcs nélkül: a modell helyett előre megadott (kitalált)
válaszok és egy kitalált záró eszközhívás. Csak kitalált tesztadat; az iroda címe iroda@example.com."""

from __future__ import annotations

import inspect
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from asszisztens.a_valtozat import (
    AKTIV_KERDESEK,
    ESZKOZ_SEMA,
    KIVEZETETT_KERDESEK,
    ABeszelgetes,
    AnthropicBeszelgeto,
    RogzitettBeszelgeto,
    rendszerprompt,
    statisztika,
    tennivalolista,
)
from asszisztens.munkaanyag import munkaanyag
from asszisztens.munkamenet import Munkamenetkezelo
from asszisztens.munkanaptar import Munkanaptar
from asszisztens.tarolo import JsonTarolo
from conftest import zaras_utan_felul
from asszisztens.vezerlo import Vezerlo

MOST = datetime(2026, 11, 19, 15, 0)


def m(ertek, szoveg, allapot="megvalaszolt"):
    return {"ertek": ertek, "ugyfel_valasza": szoveg, "allapot": allapot}


ZARO_ESZKOZHIVAS = {
    "vallalkozas": {
        "megkereses_oka": m("egy partnerünk kérdőívet küldött", "Egy partnerünk kérdőívet küldött."),
        "vallalkozas_formaja": m("gazdasagi_tarsasag", "kft."),
        "letszam_sav": m("10-49", "kb. 20-an"),
        "arbevetel_sav": m(None, "nem tudom", "nem_tudja"),
        "kapcsolt_vallalkozas": m("nem", "nincs"),
        "fo_tevekenyseg": m("kerti bútort gyártunk és webshopban árulunk", "Kerti bútort gyártunk és webshopban árulunk."),
        "ugyfelkor": m(["maganszemelyek", "vallalkozasok"], "magánszemélyek és cégek"),
        "emberekrol_dontes": m("igen, a toborzóprogram alapján", "Igen, a toborzóprogram rangsorol."),
        "automatizalt_mukodes": m("nem", "nem"),
        "korabbi_intezkedes": m("tartottunk egy oktatást", "Tartottunk egy oktatást."),
        "tanacsadas_formaja": m("online", "online"),
    },
    "vallalkozas_iratai": [
        {"megnevezes": "írásos anyag: tartottunk egy oktatást", "forras": "4.1", "allapot": "atadando"},
        {"megnevezes": "kérdőív", "forras": "4.2", "allapot": "atadando"},
    ],
    "esetek": [
        {"eszkoz_neve": "ChatGPT", "hasznalat_allapota": "jelenlegi", "terulet": "2.2", "ismert_szolgaltato": True,
         "mezok": {"elofizetesi_konstrukcio": m("ChatGPT Business", "Business"),
                   "hozzaferes_modja": m("ceges_elofizetes", "a cég fizeti"),
                   "felhasznalasi_cel": m("levélírás", "leveleket írunk vele"),
                   "kimenet_felhasznalasa": m(["ugyfelnek"], "[levezetve: levélírás]"),
                   "erintett_szemelyek": m(["ugyfelek"], "[levezetve: levélírás]")}},
        {"eszkoz_neve": "Shopbot", "hasznalat_allapota": "jelenlegi", "terulet": "2.4",
         "mezok": {"elofizetesi_konstrukcio": m(None, "nem tudom", "nem_tudja"),
                   "hozzaferes_modja": m(None, "nem tudom", "nem_tudja"),
                   "eszkoz_szallitoja": m("Minta Chat Kft.", "Minta Chat Kft."),
                   "felhasznalasi_cel": m("vásárlói kérdések a honlapon", "a honlapon válaszol"),
                   "kozvetlen_interakcio": m("igen", "[levezetve: webes csevegő]"),
                   "generalt_tartalom": m(["szoveg", "nem_letezo_kod"], "szöveget ír")},
         "bemutatkozas": m(None, "nem tudom", "nem_tudja"),
         "iratok": [{"megnevezes": "a szállítóval kötött szerződés", "allapot": "nem_tudja"}]},
        {"eszkoz_neve": "Toborzó Pro", "hasznalat_allapota": "jelenlegi", "terulet": "2.6", "nehez_eset": True,
         "mezok": {"elofizetesi_konstrukcio": m("alapcsomag", "alapcsomag"),
                   "hozzaferes_modja": m("ceges_elofizetes", "a cég fizeti"),
                   "felhasznalasi_cel": m("önéletrajzok rangsorolása", "rangsorolja az önéletrajzokat")},
         "iratok": [{"megnevezes": "a szállító termékleírása vagy használati útmutatója", "allapot": "atadando"}]},
        {"eszkoz_neve": "még nincs kiválasztva", "hasznalat_allapota": "tervezett", "terulet": "2.10",
         "mezok": {"felhasznalasi_cel": m("hangalapú ügyfélszolgálat", "hangalapú asszisztens a webshopba"),
                   "bevezetes_allapota": m("merlegeles", "mérlegeljük"),
                   "tervezett_idopont": m("jövő tavasz", "jövő tavasszal")}},
    ],
    "jogi_kerdesek": [{"kerdes": "Kell-e szólnunk a vásárlóknak, hogy gép válaszol?", "program": "Shopbot"}],
}


class Futtato:
    def __init__(self, tmp_path, valaszok):
        self.kezelo = Munkamenetkezelo(JsonTarolo(tmp_path), Munkanaptar())
        self.v = Vezerlo(self.kezelo, iroda_email="iroda@example.com")
        self.kliens = RogzitettBeszelgeto(valaszok)
        self.b = ABeszelgetes(self.v, self.kliens)
        self.ugy = self.kezelo.uj_ugy("T-A01", "Teszt Kft.", date(2026, 11, 19))
        self.most = MOST

    def mond(self, szoveg):
        self.most += timedelta(minutes=1)
        return self.b.valasz(self.ugy, szoveg, self.most)


def teljes_beszelgetes(tmp_path):
    f = Futtato(tmp_path, ["Mi indította el, hogy most foglalkozzanak ezzel?", "Milyen formában működik a vállalkozás?",
                           {"szoveg": "Köszönöm, rögzítettem.", "eszkoz": ZARO_ESZKOZHIVAS}])
    f.mond("Kezdhetjük")
    f.mond("Egy partnerünk kérdőívet küldött.")
    vege = f.mond("online")
    return f, vege


# --- a rendszerprompt ------------------------------------------------------------------------

def test_a_prompt_minden_aktiv_kerdest_szo_szerint_tartalmaz(tmp_path):
    f = Futtato(tmp_path, [])
    prompt = rendszerprompt(f.v.bank)
    for kid in AKTIV_KERDESEK:
        k = f.v.bank.kerdes(kid)
        assert f"**{kid}** {k.kerdes}" in prompt, kid
        if k.ha_nem_erti:
            assert k.ha_nem_erti in prompt, kid
    for kid in KIVEZETETT_KERDESEK:
        assert f"**{kid}**" not in prompt, kid
    assert "{KERDESBANK_KIVONAT}" not in prompt and "{KODLISTAK}" not in prompt and "<!--" not in prompt
    assert "`ceges_elofizetes`" in prompt and "a szállítóval kötött szerződés" in prompt
    # a tippeket a modell nem kapja meg (a tennivalólistára a program teszi őket)
    assert f.v.bank.kerdes("1.3").tipp not in prompt


def test_a_hivas_parameterei_a_b_beallitasai_es_a_telepitett_sdk(tmp_path):
    """A „B” beállításai (temperature nélkül, tool_choice auto, gondolkodás kikapcsolva, gyorsítótárazott
    rendszerutasítás), a telepített SDK aláírásához kötve, hálózat nélkül."""
    pytest.importorskip("anthropic")
    from anthropic.resources.messages import Messages

    from asszisztens.ertelmezo import AnthropicKliens

    a = AnthropicBeszelgeto.__new__(AnthropicBeszelgeto)
    a.modell, a.max_tokens = "claude-sonnet-5-5", 8000
    p = a.hivas_parameterei("rendszer", [{"role": "user", "content": "kezdés"}, {"role": "assistant", "content": "kérdés"},
                                         {"role": "user", "content": "válasz"}])
    inspect.signature(Messages.create).bind(None, **p)
    b = AnthropicKliens.__new__(AnthropicKliens)
    b.modell, b.max_tokens = "claude-sonnet-5-5", 1500
    pb = b.hivas_parameterei("rendszer", "üzenet")
    for kulcs in ("model", "thinking", "output_config", "tool_choice", "system"):
        assert p[kulcs] == pb[kulcs], kulcs
    assert "temperature" not in p
    assert p["messages"][-1]["content"][0]["cache_control"] == {"type": "ephemeral"}   # az előzmény is
    assert p["messages"][0]["content"] == "kezdés"
    assert p["tools"][0]["input_schema"] is ESZKOZ_SEMA


# --- a beszélgetés --------------------------------------------------------------------------

def test_nyitas_modellhivas_nelkul_es_a_beszelgetes_menete(tmp_path):
    f = Futtato(tmp_path, ["Mi indította el, hogy most foglalkozzanak ezzel?"])
    fordulo = f.b.kerdes(f.ugy, f.most)
    assert fordulo.uzenetek[0] == f.v.bank.szoveg("nyitas").szoveg.strip() and fordulo.gombok == ["Kezdhetjük"]
    assert f.kliens.hivasok == []
    assert f.mond("Kezdhetjük") == []
    assert f.b.kerdes(f.ugy, f.most).uzenetek == ["Mi indította el, hogy most foglalkozzanak ezzel?"]
    hivas = f.kliens.hivasok[0]["uzenetek"]
    assert hivas[0]["role"] == "user" and hivas[1]["role"] == "assistant" and hivas[-1]["content"] == "Kezdhetjük"
    assert f.ugy.beszelgetes["valtozat"] == "A"


def test_folytatas_megszakitas_utan(tmp_path):
    f = Futtato(tmp_path, ["Első kérdés?", "Második kérdés?"])
    f.mond("Kezdhetjük")
    f.mond("válasz")
    ujra = f.kezelo.tarolo.betoltes("T-A01")   # újratöltés, mintha az ügyfél később visszatérne
    b2 = ABeszelgetes(f.v, RogzitettBeszelgeto(["Harmadik kérdés?"]))
    assert b2.kerdes(ujra, f.most).uzenetek == ["Második kérdés?"]
    b2.valasz(ujra, "válasz 2", f.most)
    assert len(b2.kliens.hivasok[0]["uzenetek"]) == 7   # a teljes előzmény (a kezdő jelzéssel és a nyitással)


def test_technikai_hiba_utan_egy_ujraproba_es_a_valasz_nem_vesz_el(tmp_path):
    f = Futtato(tmp_path, [RuntimeError("hálózat"), "Kérdés?"])
    f.mond("Kezdhetjük")
    assert f.b.kerdes(f.ugy, f.most).uzenetek == ["Kérdés?"]
    f2 = Futtato(tmp_path / "2", ["", ""])
    with pytest.raises(RuntimeError):
        f2.mond("Kezdhetjük")
    assert [u["role"] for u in f2.ugy.beszelgetes["a_uzenetek"]] == ["assistant"]   # a válasz újra beküldhető
    assert f2.ugy.modell_naplo[-1]["ervenyes"] is False


# --- a záró eszközhívásból érvényes ügy és munkaanyag ------------------------------------------

def test_az_eszkozhivasbol_ervenyes_ugy_es_munkaanyag_lesz(tmp_path):
    f, vege = teljes_beszelgetes(tmp_path)
    ugy = f.kezelo.tarolo.betoltes("T-A01")
    assert ugy.munkamenet.munkamenet_allapota == "lezarva"
    assert ugy.munkamenet.osszefoglalo_megerositve is False

    # a vállalkozás mezői
    assert ugy.mezok["letszam_sav"].ertek == "10-49" and ugy.mezok["letszam_sav"].ugyfel_valasza == "kb. 20-an"
    assert ugy.mezok["arbevetel_sav"].allapot == "nem_tudja"
    assert ugy.mezok["ugyfelkor"].ertek == ["maganszemelyek", "vallalkozasok"]
    # az esetek
    nevek = [e.mezok["eszkoz_neve"].ertek for e in ugy.esetek]
    assert nevek == ["ChatGPT", "Shopbot", "Toborzó Pro", "még nincs kiválasztva"]
    chat, bot, hr, terv = ugy.esetek
    assert chat.feltarasi_terulet == "2.2" and terv.hasznalat_allapota == "tervezett"
    assert chat.mezok["kimenet_felhasznalasa"].ugyfel_valasza.startswith("[levezetve")
    assert f"{hr.eset_id}/nehez_eset" in ugy.lepesek
    assert f"{chat.eset_id}/4.3/ismert" in ugy.lepesek          # ismert szolgáltató: feljegyzés az ügyvédnek
    # érvénytelen kód: elvetve és naplózva, a szó szerinti válasz megmarad
    assert bot.mezok["generalt_tartalom"].ertek == ["szoveg"]       # a hibás kód elvetve, a jó marad
    assert any("generalt_tartalom" in h and "nem_letezo_kod" in h for h in ugy.modell_naplo[-1]["hibak"])
    # iratok és jogi kérdés
    assert [(d.megnevezes, d.allapot) for d in bot.dokumentumok] == [("a szállítóval kötött szerződés", "nem_tudja")]
    assert {d.megnevezes for d in ugy.dokumentumok} == {"írásos anyag: tartottunk egy oktatást", "kérdőív"}
    assert ugy.ugyfel_jogi_kerdesei[0].eset_id == bot.eset_id

    # a meglévő kód kimenetei
    tennivalok = f.v.tennivalok(ugy)
    tipusok = {(t.tipus, t.kerdes_id, t.eset_id) for t in tennivalok}
    assert ("kerdes", "1.4", None) in tipusok                         # árbevétel: nem tudom
    assert ("kerdes", "2.E.1", bot.eset_id) in tipusok                # csomag: nem tudom
    assert ("kerdes", "3.9.1", bot.eset_id) in tipusok                # bemutatkozás: nem tudom
    assert ("irat_letezik", "4.3", bot.eset_id) in tipusok
    assert ("irat_kuldendo", "4.3", hr.eset_id) in tipusok
    assert ("irat_kuldendo", "4.1", None) in tipusok and ("irat_kuldendo", "4.2", None) in tipusok
    lista = tennivalolista(f.v, ugy)
    assert "pótolhatja" not in lista                                  # az „A”-ban nincs pótlás
    assert "iroda@example.com" in lista and "T-A01" in lista
    assert "A könyvelőtől vagy az utolsó éves beszámolóból tudhatja meg." in lista   # a kérdésbank tippje
    assert "Kell-e szólnunk a vásárlóknak" in lista

    anyag = munkaanyag(f.v, ugy)
    for resz in ("Teszt Kft.", "ChatGPT", "Shopbot", "Toborzó Pro", "hangalapú ügyfélszolgálat",
                 "Kell-e szólnunk a vásárlóknak", "nyilvános feltételeket"):
        assert resz in anyag, resz

    # a záró üzenetek: a modell szövege, az összefoglaló (a keret bevezetője és kérdése nélkül), a tennivalólista
    assert vege[0] == "Köszönöm, rögzítettem."
    assert vege[1].startswith("**A vállalkozás:**") and "Jól rögzítettem?" not in vege[1] and "None" not in vege[1]
    assert vege[2] == lista
    assert f.b.kerdes(ugy, f.most).vege


def test_statisztika_az_osszehasonlitashoz(tmp_path):
    f, _ = teljes_beszelgetes(tmp_path)
    s = statisztika(f.ugy)
    assert s == {"kerdesek": 2, "perc": 2.0, "hivasok": 3}


def test_ervenytelen_egyerteku_kod_nem_rogzul(tmp_path):
    adat = {"vallalkozas": {"letszam_sav": m("kb_20", "kb. 20-an"), "tanacsadas_formaja": m("online", "online")},
            "esetek": []}
    f = Futtato(tmp_path, [{"eszkoz": adat}])
    f.mond("Kezdhetjük")
    assert f.ugy.mezok["letszam_sav"].allapot == "nem_kerdeztuk"
    assert "kb. 20-an" in f.ugy.modell_naplo[-1]["hibak"][0]
    assert f.ugy.mezok["tanacsadas_formaja"].ertek == "online"


# --- a felület: változatválasztó ----------------------------------------------------------------

def _app(tmp_path, monkeypatch, kulcs):
    st_testing = pytest.importorskip("streamlit.testing.v1")
    import streamlit as st

    monkeypatch.setenv("ASSZISZTENS_ADATMAPPA", str(tmp_path))
    if kulcs:
        monkeypatch.setenv("ANTHROPIC_API_KEY", "teszt-kulcs-nem-valodi")   # hívás nem történik
    else:
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    st.cache_resource.clear()
    app = st_testing.AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=60)
    app.session_state["valtozat"] = "A"
    app.run()
    app.sidebar.text_input[0].input("TESZT-A")
    app.sidebar.text_input[1].input("Minta Kft.")
    next(b for b in app.button if b.label == "Ügy létrehozása").click().run()
    assert not app.exception
    return app


def test_felulet_a_valtozat_kulccsal_a_nyitassal_indul(tmp_path, monkeypatch):
    app = _app(tmp_path, monkeypatch, kulcs=True)
    assert any("Üdvözlöm" in m.value for m in app.markdown)
    assert "Kezdhetjük" in [b.label for b in app.button]
    assert any("„A” változat" in i.value for i in app.sidebar.info)
    assert "Jogi kérdésem van" not in [e.label for e in app.expander]


def test_felulet_a_valtozat_kulcs_nelkul_figyelmeztet(tmp_path, monkeypatch):
    app = _app(tmp_path, monkeypatch, kulcs=False)
    assert any("csak a Claude API-val" in w.value for w in app.warning)


def test_felulet_a_valtozat_vegigvitele_a_lezarasig(tmp_path, monkeypatch):
    """A felületen végig: nyitás, két kérdés, záró eszközhívás; utána a tennivalólista és az ügyvédi munkaanyag."""
    import asszisztens.a_valtozat as a_valtozat

    valaszok = ["Mi indította el, hogy most foglalkozzanak ezzel?", "Milyen formában működik a vállalkozás?",
                {"szoveg": "Köszönöm, rögzítettem.", "eszkoz": ZARO_ESZKOZHIVAS}]
    monkeypatch.setattr(a_valtozat, "AnthropicBeszelgeto", lambda kulcs: RogzitettBeszelgeto(valaszok))
    app = _app(tmp_path, monkeypatch, kulcs=True)
    next(b for b in app.button if b.label == "Kezdhetjük").click().run()
    for szoveg in ("Egy partnerünk kérdőívet küldött.", "kft."):
        assert not app.exception
        app.chat_input[0].set_value(szoveg).run()
    assert not app.exception
    ugy = JsonTarolo(tmp_path).betoltes("TESZT-A")
    assert ugy.munkamenet.munkamenet_allapota == "lezarva" and len(ugy.esetek) == 4
    assert any("A beszélgetés véget ért" in s.value for s in app.success)
    assert "Tennivalólista" in [e.label for e in app.expander]
    zaras_utan_felul(app)
    nezet = next(r for r in app.sidebar.radio if r.label == "Nézet")
    nezet.set_value("Ügyvédi munkaanyag").run()
    assert not app.exception
    assert any("Toborzó Pro" in m.value for m in app.markdown)
