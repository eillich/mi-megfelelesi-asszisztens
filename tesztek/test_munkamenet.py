from datetime import date, datetime

import pytest

from asszisztens.adatmodell import ErvenytelenErtek
from asszisztens.munkamenet import LezartKerdes, Munkamenetkezelo, NincsHozzaferes
from asszisztens.munkanaptar import Munkanaptar
from asszisztens.tarolo import JsonTarolo


@pytest.fixture
def kezelo(tmp_path):
    return Munkamenetkezelo(JsonTarolo(tmp_path), Munkanaptar())


def ido(nap, ora=10):
    return datetime(2026, nap[0], nap[1], ora, 0)


def test_minden_valasz_azonnal_mentodik_es_visszatoltheto(kezelo):
    ugy = kezelo.uj_ugy("2026-001", "Teszt Kft.", date(2026, 11, 4))
    kezelo.valasz(ugy, "letszam_sav", "10-49", "kb. 20-an vagyunk", ido((11, 4)), kerdes_id="1.3")
    betoltott = kezelo.tarolo.betoltes("2026-001")
    assert betoltott.mezok["letszam_sav"].ertek == "10-49"
    assert betoltott.mezok["letszam_sav"].ugyfel_valasza == "kb. 20-an vagyunk"
    assert betoltott.mezok["letszam_sav"].allapot == "megvalaszolt"
    assert betoltott.munkamenet.utolso_kerdes == "1.3"
    assert betoltott.munkamenet.utolso_modul == 1
    assert betoltott.mezok["fo_tevekenyseg"].allapot == "nem_kerdeztuk"


def test_eset_mezoi_es_ertekkeszlet(kezelo):
    ugy = kezelo.uj_ugy("2026-002", "Teszt Kft.", date(2026, 11, 4))
    eset = kezelo.uj_eset(ugy, "általános csevegőprogram", "a ChatGPT-t használjuk", ido((11, 4)),
                          feltarasi_terulet="2.1", kerdes_id="2.1")
    kezelo.valasz(ugy, "kimenet_felhasznalasa", ["belso", "ugyfelnek"], "belül és az ügyfeleknek is",
                  ido((11, 4)), eset_id=eset.eset_id)
    with pytest.raises(ErvenytelenErtek):
        kezelo.valasz(ugy, "kimenet_felhasznalasa", ["mindenkinek"], "x", ido((11, 4)), eset_id=eset.eset_id)
    with pytest.raises(ErvenytelenErtek):
        kezelo.valasz(ugy, "nem_letezo_mezo", "x", "x", ido((11, 4)), eset_id=eset.eset_id)
    assert kezelo.tarolo.betoltes("2026-002").eset("E1").mezok["kimenet_felhasznalasa"].ertek == ["belso", "ugyfelnek"]


def test_nem_tudom_es_levezetett_ertek(kezelo):
    ugy = kezelo.uj_ugy("2026-003", "Teszt Kft.", date(2026, 11, 4))
    eset = kezelo.uj_eset(ugy, "csevegő", "csevegő", ido((11, 4)))
    kezelo.nem_tudja(ugy, "elofizetesi_konstrukcio", "nem tudom, milyen csomag", ido((11, 4)), eset.eset_id)
    kezelo.levezetett_ertek(ugy, "kozvetlen_interakcio", "nem", 2, "csak munkatársak használják",
                            ido((11, 4)), eset.eset_id)
    e = kezelo.tarolo.betoltes("2026-003").eset("E1")
    assert e.mezok["elofizetesi_konstrukcio"].allapot == "nem_tudja"
    assert e.mezok["kozvetlen_interakcio"].ugyfel_valasza.startswith("[levezetve a(z) 2. lépés válaszából")


def test_zaras_elotti_javitas_megorzi_az_eredetit(kezelo):
    ugy = kezelo.uj_ugy("2026-004", "Teszt Kft.", date(2026, 11, 4))
    kezelo.valasz(ugy, "letszam_sav", "10-49", "kb. 45", ido((11, 4)))
    kezelo.zaras_elotti_javitas(ugy, "letszam_sav", "50-249", "bocsánat, 55-en vagyunk", ido((11, 4)))
    m = ugy.mezok["letszam_sav"]
    assert m.ertek == "50-249"
    assert m.ugyfel_valasza == "eredeti: kb. 45; javítás a zárásnál: bocsánat, 55-en vagyunk"


def test_lezaras_utan_csak_a_tennivalo_potolhato_a_tobbi_javitasi_keres(kezelo):
    ugy = kezelo.uj_ugy("2026-005", "Teszt Kft.", date(2026, 11, 4))
    kezelo.valasz(ugy, "letszam_sav", "10-49", "kb. 20", ido((11, 4)))
    kezelo.nem_tudja(ugy, "arbevetel_sav", "nem tudom", ido((11, 4)))
    kezelo.lezaras(ugy, ido((11, 4), 11))
    assert ugy.munkamenet.hozzaferes_megszunese == "2026-11-11"

    with pytest.raises(LezartKerdes):
        kezelo.valasz(ugy, "letszam_sav", "50-249", "mégis 60", ido((11, 6)))
    kezelo.javitasi_keres(ugy, "letszam_sav", "mégis 60-an vagyunk", ido((11, 6)))
    assert ugy.mezok["letszam_sav"].ertek == "10-49"  # az eredeti nem íródik felül
    assert ugy.javitasi_keresek[0].szoveg == "mégis 60-an vagyunk"

    kezelo.valasz(ugy, "arbevetel_sav", "2-10_millio_euro", "a könyvelő szerint 1,5 milliárd", ido((11, 6)))
    assert ugy.munkamenet.munkamenet_allapota == "potlas"
    kezelo.potlas_vege(ugy, ido((11, 6), 12))
    assert ugy.munkamenet.munkamenet_allapota == "lezarva"
    assert ugy.munkamenet.hozzaferes_megszunese == "2026-11-13"  # a pótlástól számított 7. nap


def test_hozzaferes_a_megszunes_napjan_mar_nem_el(kezelo):
    ugy = kezelo.uj_ugy("2026-006", "Teszt Kft.", date(2026, 11, 4))
    kezelo.nem_tudja(ugy, "arbevetel_sav", "nem tudom", ido((11, 4)))
    kezelo.lezaras(ugy, ido((11, 4)))
    assert kezelo.hozzaferes_ervenyes(ugy, date(2026, 11, 10))
    assert not kezelo.hozzaferes_ervenyes(ugy, date(2026, 11, 11))
    with pytest.raises(NincsHozzaferes):
        kezelo.valasz(ugy, "arbevetel_sav", "2-10_millio_euro", "x", ido((11, 11)))


def test_t07_forgatokonyv_nem_ter_vissza(kezelo):
    """T07: a 3. modulban abbahagyja (szerda), és nem tér vissza."""
    ugy = kezelo.uj_ugy("T07", "Fogorvosi rendelő Bt.", date(2026, 11, 4))
    eset = kezelo.uj_eset(ugy, "telefonos hangasszisztens", "x", ido((11, 4)))
    kezelo.valasz(ugy, "szemelyes_adat", "név, telefonszám, a panasz rövid leírása",
                  "név, telefonszám, és röviden, mi a panasza", ido((11, 4), 16),
                  eset_id=eset.eset_id, kerdes_id="3.11")

    assert kezelo.idozites(ugy, date(2026, 11, 10)) == []          # 4 munkanap: még semmi
    esemenyek = kezelo.idozites(ugy, date(2026, 11, 11))           # 5. munkanap
    assert [e.tipus for e in esemenyek] == ["lezaratlan_munkaanyag_es_elso_emlekezteto"]
    assert ugy.munkamenet.munkamenet_allapota == "lezaratlan"
    assert ugy.munkamenet.emlekezteto_1_datuma == "2026-11-11"
    assert kezelo.idozites(ugy, date(2026, 11, 12)) == []          # nem ismétlődik

    esemenyek = kezelo.idozites(ugy, date(2026, 11, 18))           # további 5 munkanap
    assert [e.tipus for e in esemenyek] == ["masodik_emlekezteto"]
    assert ugy.munkamenet.hozzaferes_megszunese == "2026-11-25"

    esemenyek = kezelo.idozites(ugy, date(2026, 11, 25))
    assert [e.tipus for e in esemenyek] == ["hozzaferes_megszunt"]
    assert kezelo.idozites(ugy, date(2026, 11, 26)) == []
    # a mentett válaszok megmaradnak
    betoltott = kezelo.tarolo.betoltes("T07")
    assert betoltott.eset("E1").mezok["szemelyes_adat"].allapot == "megvalaszolt"
    assert betoltott.munkamenet.utolso_kerdes == "3.11"


def test_t15_forgatokonyv_ket_nap_mulva_visszater(kezelo):
    """T15: megszakítja, két nap múlva folytatja; emlékeztető nem mehet ki."""
    ugy = kezelo.uj_ugy("T15", "Kiskereskedelmi Kft.", date(2026, 11, 4))
    kezelo.valasz(ugy, "letszam_sav", "50-249", "120", ido((11, 4)), kerdes_id="1.3")
    assert kezelo.idozites(ugy, date(2026, 11, 6)) == []
    kezelo.valasz(ugy, "fo_tevekenyseg", "élelmiszer-kiskereskedelem", "élelmiszerboltok", ido((11, 6)),
                  kerdes_id="1.6")
    kezelo.osszefoglalo_megerositese(ugy, False, ido((11, 6), 12))
    kezelo.lezaras(ugy, ido((11, 6), 12))
    assert ugy.munkamenet.osszefoglalo_megerositve is False
    assert ugy.munkamenet.emlekezteto_1_datuma is None
    assert kezelo.idozites(ugy, date(2026, 11, 12)) == []          # lezárt: nincs emlékeztető
    assert ugy.munkamenet.hozzaferes_megszunese == "2026-11-13"


def test_lezaratlanbol_visszaterve_ujraindul_az_ot_munkanap(kezelo):
    ugy = kezelo.uj_ugy("2026-007", "Teszt Kft.", date(2026, 11, 4))
    kezelo.valasz(ugy, "letszam_sav", "10-49", "20", ido((11, 4)))
    kezelo.idozites(ugy, date(2026, 11, 11))
    assert ugy.munkamenet.munkamenet_allapota == "lezaratlan"
    kezelo.valasz(ugy, "fo_tevekenyseg", "rendezvényszervezés", "rendezvényeket szervezünk", ido((11, 12)))
    assert ugy.munkamenet.munkamenet_allapota == "folyamatban"
    assert ugy.munkamenet.emlekezteto_1_datuma is None
    assert kezelo.idozites(ugy, date(2026, 11, 18)) == []          # 4 munkanap az új mentéstől
    assert kezelo.idozites(ugy, date(2026, 11, 19))[0].tipus == "lezaratlan_munkaanyag_es_elso_emlekezteto"


def test_dokumentum_allapota_frissul(kezelo):
    ugy = kezelo.uj_ugy("2026-008", "Teszt Kft.", date(2026, 11, 4))
    kezelo.dokumentum(ugy, "anyavállalati MI-szabályzat", "nem_tudja", ido((11, 4)))
    kezelo.dokumentum(ugy, "anyavállalati MI-szabályzat", "atadando", ido((11, 4)))
    assert [(d.megnevezes, d.allapot) for d in ugy.dokumentumok] == [("anyavállalati MI-szabályzat", "atadando")]
    with pytest.raises(ValueError):
        kezelo.dokumentum(ugy, "x", "elveszett", ido((11, 4)))
