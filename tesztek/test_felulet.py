"""A Streamlit-felület ellenőrzése böngésző nélkül (streamlit.testing): egy kitalált ügy
végigvitele a felületen a lezárásig, minden lépéstípuson; a válaszok mentése és a tennivalólista."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")

from asszisztens.munkamenet import Munkamenetkezelo  # noqa: E402
from asszisztens.tarolo import JsonTarolo  # noqa: E402
from asszisztens.vezerlo import Vezerlo  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def gomb(at, felirat):
    for b in at.button:
        if b.label == felirat:
            return b
    raise AssertionError(f"Nincs „{felirat}” gomb: {[b.label for b in at.button]}")


@pytest.fixture
def at(tmp_path, monkeypatch):
    monkeypatch.setenv("ASSZISZTENS_ADATMAPPA", str(tmp_path))
    import streamlit as st
    st.cache_resource.clear()
    app = st_testing.AppTest.from_file(APP, default_timeout=60).run()
    app.sidebar.text_input[0].input("TESZT-UI")
    app.sidebar.text_input[1].input("Minta Kft.")
    gomb(app, "Ügy létrehozása").click().run()
    assert not app.exception
    app.tarolo_mappa = tmp_path
    return app


def aktualis(at):
    kezelo = Munkamenetkezelo(JsonTarolo(at.tarolo_mappa))
    ugy = kezelo.tarolo.betoltes("TESZT-UI")
    return ugy, Vezerlo(kezelo).kovetkezo(ugy, datetime.now())


def vegigvisz(at, igen=frozenset({"2.1"}), nem_tudom=frozenset(), meddig=None):
    """A felületen keresztül végigviszi az ügyet a lezárásig (vagy a `meddig` lépéstípusig);
    a feltett lépések kulcsait adja vissza."""
    lepesek = []
    for _ in range(200):
        ugy, lepes = aktualis(at)
        if ugy.munkamenet.munkamenet_allapota == "lezarva" or lepes.tipus == meddig:
            break
        lepesek.append(lepes.kulcs)
        t = lepes.tipus
        if lepes.kulcs in nem_tudom:
            gomb(at, "Nem tudom").click()
        elif t == "nyitas":
            gomb(at, "Kezdhetjük").click()
        elif t == "zart":
            at.radio[0].set_value(at.radio[0].options[2 if lepes.mezo == "letszam_sav" else 0])
            gomb(at, "Válasz").click()
        elif t == "tobbes":
            at.checkbox[0].check()
            gomb(at, "Válasz").click()
        elif t == "szabad":
            at.text_area[0].input("teszt válasz")
            gomb(at, "Válasz").click()
        elif t == "igen_nem":
            gomb(at, "Igen" if lepes.kulcs in igen else "Nem").click()
        elif t == "programfelvetel":
            if not lepes.extra.get("felvett"):
                at.text_input[0].input("csevegőprogram")
                at.text_input[1].input("levélírásra")
                gomb(at, "Felírom").click()
            else:
                gomb(at, "Nincs több").click()
        elif t == "esetfelvetel":
            at.text_input[1].input("üzleti csomag")
            at.radio[0].set_value("a cég által fizetett üzleti előfizetés")
            gomb(at, "Válasz").click()
        elif t == "esetlista":
            gomb(at, "Igen, jól látja").click()
        elif t == "iratok":
            for r in at.radio:
                r.set_value("megvan")
            gomb(at, "Válasz").click()
        elif t == "intezkedes_iratok":
            gomb(at, "Nincs (több) írásos anyag").click()
        elif t == "jogi_kerdesek":
            gomb(at, "Nincs több kérdésem").click()
        elif t == "osszefoglalo":
            gomb(at, "Rendben").click()
        elif t == "lezaras":
            gomb(at, "Igen, lezárhatja").click()
        else:
            raise AssertionError(t)
        at.run()
        assert not at.exception, at.exception
    else:
        raise AssertionError("nem jutott el a lezárásig")
    return ugy, lepesek


def test_teljes_beszelgetes_a_feluleten(at):
    ugy, lepesek = vegigvisz(at)
    assert {"0", "1.1", "2.1/programok", "E1/2.E.1", "2.11", "E1/3.1", "E1/3.11", "4.1", "5.3", "5.4"} <= set(lepesek)
    assert ugy.eset("E1").mezok["elofizetesi_konstrukcio"].ertek == "üzleti csomag"
    assert ugy.munkamenet.osszefoglalo_megerositve is True
    assert any("a felmérést lezártam" in c.markdown[0].value for c in at.chat_message if c.markdown)
    assert any("A beszélgetés véget ért" in s.value for s in at.success)


def test_nem_ertem_es_nem_tudom(at):
    gomb(at, "Kezdhetjük").click().run()
    gomb(at, "Nem értem a kérdést").click().run()
    assert at.info[0].value.startswith("Például egy ügyfelük vagy partnerük kérdezte")
    gomb(at, "Nem tudom").click().run()
    ugy, lepes = aktualis(at)
    assert ugy.mezok["megkereses_oka"].allapot == "nem_tudja"
    assert lepes.kulcs == "1.2"


def test_jogi_kerdes_barmikor(at):
    gomb(at, "Kezdhetjük").click().run()
    at.text_area[1].input("Kell-e szabályzat a csevegőprogramhoz?")
    gomb(at, "Feljegyzés").click().run()
    ugy, _ = aktualis(at)
    assert ugy.ugyfel_jogi_kerdesei[0].kerdes == "Kell-e szabályzat a csevegőprogramhoz?"
    assert any("Feljegyeztem, az ügyvéd a tanácsadáson válaszol rá." in c.markdown[0].value
               for c in at.chat_message if c.markdown)


def test_ertelmezett_teny_a_panelen_es_potlas(at):
    # a tesztelői panelen: a tevékenység nem termékes → a 2.9 elmarad
    teny = next(s for s in at.sidebar.selectbox if s.label.startswith("Az 1.6 szerint"))
    teny.set_value("nem").run()
    ugy, lepesek = vegigvisz(at, nem_tudom=frozenset({"1.4"}))
    assert "2.9" not in lepesek and ugy.ertelmezes["termekes_tevekenyseg"] is False
    # visszatérés: pótlás, csak a tennivalólista kérdése
    gomb(at, "Új belépés ügyfélként").click().run()
    assert any("1 megválaszolandó kérdés" in c.markdown[0].value for c in at.chat_message if c.markdown)
    gomb(at, "Kezdhetjük").click().run()
    at.radio[0].set_value("kb. 800 millió Ft alatt")
    gomb(at, "Válasz").click().run()
    gomb(at, "Befejezés").click().run()
    assert not at.exception
    ugy, _ = aktualis(at)
    assert ugy.mezok["arbevetel_sav"].ertek == "2_millio_euro_alatt"
    # az elküldendő irat (kérdőív) még hátravan, ezért a zárás ezt felsorolja
    vege = [c.markdown[0].value for c in at.chat_message if c.markdown][-1]
    assert "Nincs további teendője." not in vege and "Elküldendő irat" in vege


def test_programfelvetel_cel_nelkul_figyelmeztet(at):
    vegigvisz(at, meddig="programfelvetel")
    at.text_input[0].input("csevegőprogram")
    gomb(at, "Felírom").click().run()
    assert not at.exception
    assert any("mire használják" in w.value for w in at.warning)
    ugy, lepes = aktualis(at)
    assert ugy.esetek == [] and lepes.tipus == "programfelvetel"


def test_esetlistan_torolheto_a_ketszer_felirt_program(at):
    vegigvisz(at, meddig="esetlista")
    ugy, _ = aktualis(at)
    assert len(ugy.esetek) == 1
    valaszto = next(s for s in at.selectbox if s.label == "Melyik?")
    valaszto.set_value(ugy.esetek[0].eset_id)
    gomb(at, "Töröljük, ezt kétszer írtam fel / nem használjuk").click().run()
    assert not at.exception
    ugy, lepes = aktualis(at)
    assert ugy.esetek == [] and lepes.tipus == "esetlista"


def test_az_emlekezteto_ugyanabban_a_megjelenitesben_latszik(at):
    gomb(at, "Kezdhetjük").click().run()
    at.sidebar.number_input[0].set_value(10).run()
    assert not at.exception
    assert any("lezáratlan munkaanyag" in i.value for i in at.sidebar.info)
