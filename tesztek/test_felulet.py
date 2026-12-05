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
from conftest import zaras_utan_felul  # noqa: E402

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
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = st_testing.AppTest.from_file(APP, default_timeout=60)
    app.session_state["felulet"] = "Űrlapok"   # a 3. mérföldkő űrlapos felülete
    app.run()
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
            at.main.radio[0].set_value(at.main.radio[0].options[2 if lepes.mezo == "letszam_sav" else 0])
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
            at.main.radio[0].set_value("a cég által fizetett üzleti előfizetés")
            gomb(at, "Válasz").click()
        elif t == "esetlista":
            gomb(at, "Igen, jól látja").click()
        elif t == "iratok":
            for r in at.main.radio:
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
    assert {"0", "1.1", "2.1/programok", "E1/2.E.1", "2.11", "E1/3.1", "4.1", "5.3", "5.4"} <= set(lepesek)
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
    at.main.radio[0].set_value("kb. 800 millió Ft alatt")
    gomb(at, "Válasz").click().run()
    gomb(at, "Befejezés").click().run()
    assert not at.exception
    ugy, _ = aktualis(at)
    assert ugy.mezok["arbevetel_sav"].ertek == "2_millio_euro_alatt"
    # a mélyítés egyszerűsítése óta (Éva döntései, 2026-11-19) itt nem marad irat; a csak iratos zárást a
    # vezérlő tesztje ellenőrzi
    vege = [c.markdown[0].value for c in at.chat_message if c.markdown][-1]
    assert "Nincs további teendője." in vege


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



# --- 4. mérföldkő: beszélgetés (a bemutató értelmezővel, kulcs nélkül) ---------------------------

@pytest.fixture
def bat(tmp_path, monkeypatch):
    monkeypatch.setenv("ASSZISZTENS_ADATMAPPA", str(tmp_path))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    import streamlit as st
    st.cache_resource.clear()
    app = st_testing.AppTest.from_file(APP, default_timeout=60).run()
    app.sidebar.text_input[0].input("TESZT-UI")
    app.sidebar.text_input[1].input("Minta Kft.")
    gomb(app, "Ügy létrehozása").click().run()
    assert not app.exception
    app.tarolo_mappa = tmp_path
    return app


def utolso_asszisztens(app):
    return [c.markdown[-1].value for c in app.chat_message if c.name == "assistant" and c.markdown][-1]


def test_beszelgetes_gombbal_es_gepelve(bat):
    gomb(bat, "Kezdhetjük").click().run()
    assert not bat.exception
    assert utolso_asszisztens(bat).startswith("Mi indította el")
    bat.chat_input[0].set_value("Egy partnerünk kérdőívet küldött.").run()
    assert not bat.exception
    ugy, lepes = aktualis(bat)
    assert ugy.mezok["megkereses_oka"].ugyfel_valasza == "Egy partnerünk kérdőívet küldött."
    assert ugy.modell_naplo[-1]["kulcs"] == "1.1"
    # a bemutató értelmező a panelen jelölve
    assert any("A modell értelmezése" in e.label for e in bat.sidebar.expander)


def test_beszelgetes_nem_ertem_gomb_a_rogzitett_magyarazattal(bat):
    gomb(bat, "Kezdhetjük").click().run()
    gomb(bat, "Nem értem a kérdést").click().run()
    assert not bat.exception
    ugy, lepes = aktualis(bat)
    assert utolso_asszisztens(bat).startswith(lepes.magyarazat)


def test_beszelgetes_vegig_a_lezarasig(bat):
    valaszok = {"programfelvetel": "csevegőprogram – levélírásra"}
    for _ in range(150):
        ugy, lepes = aktualis(bat)
        if ugy.munkamenet.munkamenet_allapota == "lezarva":
            break
        gombok = [b.label for b in bat.button]
        if lepes.tipus == "programfelvetel" and "Használnak-e erre még más programot?" not in utolso_asszisztens(bat):
            bat.chat_input[0].set_value(valaszok["programfelvetel"]).run()
        elif lepes.tipus == "igen_nem":
            gomb(bat, "Igen" if lepes.kerdes_id == "2.1" else "Nem").click().run()
        elif lepes.tipus in ("szabad", "esetfelvetel", "fejleszto"):
            bat.chat_input[0].set_value("nem tudom" if lepes.tipus != "szabad" else "három kolléga").run()
        elif "Nem tudom" in gombok and lepes.tipus in ("zart", "tobbes"):
            bat.chat_input[0].set_value(lepes.valaszok[-1][0]).run()
        else:
            gomb(bat, next(g for g in gombok if g not in ("Nem értem a kérdést", "Feljegyzés"))).click().run()
        assert not bat.exception, lepes.kulcs
    ugy, _ = aktualis(bat)
    assert ugy.munkamenet.munkamenet_allapota == "lezarva"
    assert ugy.esetek[0].mezok["eszkoz_neve"].ertek == "csevegőprogram"
    # 3a (Éva döntése, 2026-11-07): a lezárás után a beszélgetés megáll, a pótlás csak új belépéssel indul
    assert any("véget ért" in x.value for x in bat.success)
    assert not bat.chat_input
    zaras_utan_felul(bat)
    assert not any("A tennivalólistáján" in u for u in [m.value for c in bat.chat_message for m in c.markdown])
    gomb(bat, "Új belépés ügyfélként").click().run()
    assert not bat.exception
    szovegek = [m.value for c in bat.chat_message for m in c.markdown]
    assert sum("A tennivalólistáján" in u for u in szovegek) == 1   # egyszer, üres képernyőn
    # a korábbi beszélgetés nem vész el: lenyitható részben (Éva döntése, 2026-11-08)
    korabbi = [x for x in bat.expander if x.label.startswith("Korábbi beszélgetés")]
    assert len(korabbi) == 1
    assert any("a felmérést lezártam" in m.value for c in korabbi[0].chat_message for m in c.markdown)
    fo = [m.value for c in bat.main.chat_message for m in c.markdown]
    assert sum("a felmérést lezártam" in u for u in fo) == 1        # csak a lenyitható részben
    # 5. mérföldkő (Éva döntése, 2026-11-19): lezárás után a tennivalólista lenyitható és letölthető,
    # az ügyvédi munkaanyag külön nézetben
    assert any(x.label == "Tennivalólista" for x in bat.expander)
    bat.sidebar.radio[-1].set_value("Ügyvédi munkaanyag").run()
    assert not bat.exception
    assert bat.title[0].value == "Ügyvédi munkaanyag"
    assert any("## 2. MI-nyilvántartás" in m.value for m in bat.main.markdown)


def test_a_panel_nem_irja_felul_a_modell_tenyeit(bat):
    """Élő próba, 2026-11-06: az „Értelmezett tények” választói minden megjelenítéskor visszaírták a saját
    állapotukat, és törölték a modell által megállapított tényeket."""
    kezelo = Munkamenetkezelo(JsonTarolo(bat.tarolo_mappa))
    ugy = kezelo.tarolo.betoltes("TESZT-UI")
    kezelo.ertelmezes_beallitasa(ugy, "hatarido_kerdes", False)   # mintha a modell állapította volna meg
    gomb(bat, "Kezdhetjük").click().run()
    bat.run()
    assert not bat.exception
    assert kezelo.tarolo.betoltes("TESZT-UI").ertelmezes.get("hatarido_kerdes") is False


def test_varatlan_hiba_a_modellnaploba_kerul(bat, monkeypatch):
    """ELO-4: a 3.5 „részben, néha” válasza nyom nélkül eltűnt; a váratlan hiba most naplózva van."""
    from asszisztens import beszelgetes

    gomb(bat, "Kezdhetjük").click().run()

    def hibas(self, ugy, szoveg, most):
        raise RuntimeError("próbahiba")

    monkeypatch.setattr(beszelgetes.Beszelgetes, "valasz", hibas)
    bat.chat_input[0].set_value("Egy partnerünk kérdőívet küldött.").run()
    assert not bat.exception
    assert any("nem sikerült" in e.value for e in bat.error)
    ugy, _ = aktualis(bat)
    assert ugy.modell_naplo[-1]["hibak"] == ["programhiba: RuntimeError('próbahiba')"]


def test_elozo_valasz_javitasa_a_feluleten(bat):
    gomb(bat, "Kezdhetjük").click().run()
    bat.chat_input[0].set_value("Egy partnerünk kérdőívet küldött.").run()
    ugy, lepes = aktualis(bat)
    elotte = lepes.kulcs
    gomb(bat, "← Előző válasz javítása").click().run()
    assert not bat.exception
    ugy, lepes = aktualis(bat)
    assert lepes.kulcs != elotte and ugy.beszelgetes["visszavont"][-1]["valasz"] == "Egy partnerünk kérdőívet küldött."
    szovegek = [m.value for c in bat.main.chat_message for m in c.markdown]
    assert "Egy partnerünk kérdőívet küldött." not in szovegek
