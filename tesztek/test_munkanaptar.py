from datetime import date

from asszisztens.munkanaptar import Munkanaptar, alapertelmezett, husvetvasarnap, torvenyi_munkaszuneti_napok


def test_husvet():
    assert husvetvasarnap(2026) == date(2026, 4, 5)
    assert husvetvasarnap(2027) == date(2027, 3, 28)
    assert husvetvasarnap(2024) == date(2024, 3, 31)


def test_torvenyi_munkaszuneti_napok_2026():
    napok = torvenyi_munkaszuneti_napok(2026)
    for nap in [date(2026, 1, 1), date(2026, 3, 15), date(2026, 4, 3), date(2026, 4, 6),
                date(2026, 5, 1), date(2026, 5, 25), date(2026, 8, 20), date(2026, 10, 23),
                date(2026, 11, 1), date(2026, 12, 25), date(2026, 12, 26)]:
        assert nap in napok, nap
    assert date(2026, 12, 24) not in napok  # nem törvényi munkaszüneti nap (lásd a konfigurációt)


def test_hetvege_es_unnep_nem_munkanap():
    naptar = Munkanaptar()
    assert naptar.munkanap(date(2026, 11, 2))       # hétfő
    assert not naptar.munkanap(date(2026, 10, 31))  # szombat
    assert not naptar.munkanap(date(2026, 10, 23))  # péntek, nemzeti ünnep


def test_ot_munkanap_unnepen_at():
    naptar = Munkanaptar()
    # csütörtöki mentés; okt. 23. péntek ünnep; 26–30. a következő öt munkanap
    assert naptar.munkanap_hozzaadasa(date(2026, 10, 22), 5) == date(2026, 10, 30)


def test_athelyezett_napok_a_konfiguraciobol():
    naptar = alapertelmezett()
    assert naptar.munkanap(date(2026, 12, 12))      # ledolgozós szombat
    assert not naptar.munkanap(date(2026, 12, 24))  # áthelyezett pihenőnap
    # dec. 10. csütörtök: 11., 12. (szombat, munkanap), 14., 15., 16.
    assert naptar.munkanap_hozzaadasa(date(2026, 12, 10), 5) == date(2026, 12, 16)
    # dec. 21. hétfő: 22., 23., (24. pihenőnap, 25–26. ünnep), 28., 29., 30.
    assert naptar.munkanap_hozzaadasa(date(2026, 12, 21), 5) == date(2026, 12, 30)


def test_athelyezes_kikapcsolhato():
    naptar = Munkanaptar(athelyezett_pihenonapok=frozenset({date(2026, 12, 24)}),
                         athelyezes_figyelembevetele=False)
    assert naptar.munkanap(date(2026, 12, 24))
    assert naptar.munkanap_hozzaadasa(date(2026, 12, 21), 5) == date(2026, 12, 29)
