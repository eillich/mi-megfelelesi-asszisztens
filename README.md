# MI-megfelelési asszisztens

Szakdolgozati projekt (PPKE ITK, Mesterséges Intelligencia Alkalmazásai; szerző: Dr. Illich Éva Erika): MI-alapú asszisztens a kkv-k MI-szabályozási megfelelésének (EU 2024/1689 rendelet, MI-rendelet) ügyvédi előkészítéséhez.

Az asszisztens beszélgetésben feltérképezi egy vállalkozás MI-használatát. A végén az ügyfél összefoglalót és tennivalólistát kap (hiányzó válaszok, elküldendő iratok), az ügyvéd pedig munkaanyagot (MI-nyilvántartás, esetlapok, vizsgálandó jelzések jogszabályhellyel). **Jogi tanácsot nem ad; a minősítés az ügyvéd feladata.**

A dolgozat két felépítést hasonlít össze ugyanazon a kérdésbankon, ugyanazzal a modellel (Claude Sonnet 5.5) és ugyanazzal a kimenettel:

- **„A” változat:** egyetlen nagy rendszerprompt a kérdésbank kivonatával; a modell vezeti a beszélgetést, és a végén eszközhívással rögzíti az eredményt.
- **„B” változat:** a kérdések sorrendjét, feltételeit és a rövid utat a program vezérli (`asszisztens/vezerlo.py`); a modell csak az ügyfél szabad válaszát alakítja adattá (`asszisztens/ertelmezo.py`).

> A kódtár kizárólag kitalált tesztadatokat tartalmaz. Valós ügyféladat nem kerülhet bele. Az API-kulcs és az iroda e-mail-címe nem a kódtárban, hanem az alkalmazás titkos beállításai között van.

## Állapot

| Mérföldkő | Tartalom | Állapot |
|---|---|---|
| 1 | A kérdésbank adatfájllá alakítása, szövegellenőrzéssel | kész |
| 2 | Adatmodell és tárolás (mentés minden válasz után, lezáratlan munkamenet, munkanaptár) | kész |
| 3 | Modell nélküli felület (a „B” vezérlése űrlapokkal), tesztelői panel | kész |
| 4 | A modell bekötése: „B” változat (hét élő próba, ELO-1…ELO-7), „A” változat (ELO-8) | kész |
| 5 | Kimenetek: összefoglaló, letölthető tennivalólista, ügyvédi munkaanyag, jelzéskatalógus | kész (egyszerűsítve) |
| 6 | Ügyvédi felület | az 5.-be olvadt (munkaanyag nézet) |
| 7 | Szimulált ügyfél és 20 tesztesetes értékelés | fejlesztési irány |
| 8 | Közzététel (tartós tárolás, valódi belépés, e-mailes emlékeztetők) | fejlesztési irány |

Automatikus ellenőrzés: 189 teszt (API-kulcs nélkül, rögzített modellkimenetekkel), GitHub Actionsben minden feltöltésnél.

## A két változat egy-egy élő próbán (kitalált ügy; az ELO-8 az ELO-7 cégéből kiindulva, részben eltérő válaszokkal)

| | „B” (ELO-7) | „A” (ELO-8) |
|---|---|---|
| Modellhívás | 56 | 39 |
| Idő | kb. 14 perc | kb. 12 perc |
| Költség | kb. 0,25 USD | kb. 0,18 USD |
| Kötelező területek | mind elhangzott (a program kényszeríti) | három kimaradt (köztük a HR) |
| Esetek | külön cél = külön eset | két cél egy esetbe vonva |
| Adatvesztés, kitalált adat | egy program „saját fejlesztés” ténye és egy cél elveszett (azóta javítva); kitalált adat nem volt | csomagnév, bemutatkozás elveszett; a modell a tényeken túl is következtetett |

Következtetés (egy-egy próba alapján megfigyelés, nem mérés): az „A” az ügyfélnek természetesebb, a „B” az ügyvédnek szükséges teljességet biztosítja jobban. A részletek a dolgozatban és a naplókban.

## Felépítés

| Mappa, fájl | Tartalom |
|---|---|
| `forras/kerdesek.md` | a jóváhagyott kérdésbank (v21); ez az irányadó, minden kérdésszöveg innen jön |
| `forras/adatszerkezet.md` | az adatszerkezet (v14) |
| `forras/promptok/b_ertelmezo.md` | a „B” értelmező utasítása (v8) |
| `forras/promptok/a_rendszerprompt.md` | az „A” rendszerpromptja |
| `kerdesbank/` | a kérdésbank gépileg olvasható formában (generált, kézzel nem szerkesztendő) |
| `asszisztens/vezerlo.py` | „B”: a következő kérdés kiszámítása a mentett adatokból, feltételek, rövid út, esetek sorrendje, összefoglaló, tennivalólista |
| `asszisztens/ertelmezo.py` | „B”: a modellhívás és a modell kimenetének kódbeli ellenőrzése |
| `asszisztens/beszelgetes.py` | „B”: a beszélgetés (pontosítás, „nem értem”, megerősítés, gyorsválaszok, visszalépés) |
| `asszisztens/a_valtozat.py` | „A”: a beszélgetés és a záró eszközhívás átalakítása ugyanabba az adatszerkezetbe |
| `asszisztens/munkaanyag.py` | az ügyvédi munkaanyag és a jelzéskatalógus (szabályalapú, modell nélkül) |
| `asszisztens/bemutato_ertelmezo.py` | szabályalapú bemutató értelmező kulcs nélküli kipróbáláshoz (nem modell) |
| `asszisztens/adatmodell.py`, `munkamenet.py`, `tarolo.py`, `munkanaptar.py` | adatmodell, munkamenet-szabályok, JSON-tárolás, munkanaptár |
| `konfiguracio/` | évente frissítendő beállítások (áthelyezett munkanapok) |
| `eszkozok/` | a kérdésbank átalakítása, áttekintő táblázat |
| `tesztek/` | automatikus ellenőrzések |
| `dokumentacio/` | a kipróbálás leírása (`kiprobalas.md`), a kérdésbank áttekintése |
| `app.py` | a Streamlit-felület: ügyfélnézet, ügyvédi munkaanyag nézet, tesztelői panel |

## Használat

Python 3.11 vagy újabb kell.

```bash
pip install -r requirements.txt
python -m pytest            # ellenőrzések, API-kulcs nélkül
streamlit run app.py        # a felület
```

Élő modellhez az `ANTHROPIC_API_KEY`, a tennivalólistához az `IRODA_EMAIL` beállítás kell (Streamlit titkos beállítások vagy környezeti változó). Kulcs nélkül a „B” a bemutató értelmezővel, illetve űrlapokkal próbálható ki; az „A” csak kulccsal fut.

Telepítés nélküli kipróbálás (Streamlit Community Cloud), a két változat összehasonlítása: [`dokumentacio/kiprobalas.md`](dokumentacio/kiprobalas.md).

### A kérdésbank módosítása

1. A szöveget a `forras/kerdesek.md` fájlban kell módosítani.
2. Utána: `python eszkozok/kerdesbank_atalakito.py` és `python eszkozok/attekintes.py`.
3. A `python -m pytest` ellenőrzi, hogy az adatfájl minden szövege szó szerint a forrásból származik.

## Ismert korlátok

- **A modell nem determinisztikus:** a Sonnet 5.5 nem fogadja el a hőmérséklet beállítását. A „B”-ben a kód csak megengedett kódot, tényt és idézetet fogad el; az „A”-ban csak a záró eszközhívás ellenőrzött.
- **A „B” rövid útjai részben a modell ítéletén múlnak** (például konkrét-e a cél, nehéz eset-e a program).
- **Az „A”-ban** nincs pótlás, visszalépés, megerősítés és gyorsválasz-gomb; kötelező területek kimaradhatnak.
- **A jelzéskatalógus szűk** (vállalkozásszintű V1–V3, esetszintű J1–J6, J8), és a referencia-besorolással nem mértük össze.
- **Tárolás:** a felhős futtatás fájlrendszere nem tartós; nincs valódi belépés és e-mail-küldés.
- Az ELO-8-ban a zárás után a felület a lap tetejére ugrott, az összefoglaló és a tennivalólista csak görgetéssel látszott (a „B”-ben valószínű, élő próbán nem ellenőrizve).

## Fejlesztési irányok

- Szimulált ügyfél és a 20 tesztesetes mért értékelés mindkét változaton.
- Az „A”-ban a kötelező területek és esetszabályok kikényszerítése; pótlás, megerősítés.
- A kérdezés további szűkítése kockázat szerint; „nem vonatkozik” jellegű válaszlehetőségek.
- A zárás láthatósága (mondat a nyitásban, a nézet az összefoglalóra ugrik); PDF-letöltés; az iratok állapotának jelölése az irodában.
- Tartós adatbázis, belépés, e-mailes emlékeztetők; valós ügyféladathoz adatfeldolgozási és titoktartási feltételek.

## MI-használat

A kódot Claude (Anthropic, Claude Opus 5.5) generálta a szerző irányításával és jóváhagyásával; minden változás pull requestben, a szerző jóváhagyásával került a main ágra. A részleteket a dolgozat MI-melléklete és a szerző MI-használati naplója tartalmazza.
