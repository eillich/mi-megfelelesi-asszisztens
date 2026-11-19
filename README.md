# MI-megfelelési asszisztens

Szakdolgozati projekt (PPKE ITK, Mesterséges Intelligencia Alkalmazásai): MI-alapú asszisztens a kkv-k MI-szabályozási megfelelésének ügyvédi előkészítéséhez.

Az asszisztens strukturált kérdésekkel feltérképezi egy vállalkozás MI-használatát, az ügyfélnek összeállítja a hiányzó információk és dokumentumok listáját (tennivalólista), az ügyvédnek pedig munkaanyagot készít. Jogi tanácsot nem ad; a minősítés az ügyvéd feladata.

A dolgozat két felépítést hasonlít össze ugyanazon a kérdésbankon és ugyanazokon a teszteseteken:

- **„A” változat:** egyetlen nagy prompt a teljes kérdésbankkal; a modell vezeti a beszélgetést.
- **„B” változat:** modulonkénti lépések; a kérdések sorrendjét és feltételeit a program vezérli, a modell a válaszokat értelmezi.

> A kódtár kizárólag kitalált tesztadatokat tartalmaz. Valós ügyféladat nem kerülhet bele.

## Állapot

| Mérföldkő | Tartalom | Állapot |
|---|---|---|
| 1 | A kérdésbank adatfájllá alakítása, szövegellenőrzéssel | kész |
| 2 | Adatmodell és tárolás (mentés minden válasz után, lezáratlan munkamenet, munkanaptár) | kész |
| 3 | Modell nélküli változat (a „B” változat vezérlése), kipróbálható Streamlit-felület | jóváhagyásra vár |
| 4 | A modell bekötése („B”, majd „A” változat) | „B” kész; „A” jóváhagyásra vár |
| 5 | Kimenetek: tennivalólista, munkaanyag, jelzéskatalógus | – |
| 6 | Ügyvédi felület | – |
| 7 | Szimulált ügyfél és értékelés | – |
| 8 | Közzététel | – |

## Felépítés

| Mappa | Tartalom |
|---|---|
| `forras/` | a jóváhagyott tervezési dokumentumok másolata (kérdésbank, adatszerkezet); ezek az irányadók |
| `kerdesbank/` | a kérdésbank gépileg olvasható formában (generált) |
| `asszisztens/` | az asszisztens kódja |
| `konfiguracio/` | évente frissítendő beállítások (munkanaptár: áthelyezett pihenőnapok és munkanapok) |
| `eszkozok/` | segédprogramok (a kérdésbank átalakítása, áttekintő táblázat) |
| `tesztek/` | automatikus ellenőrzések |
| `dokumentacio/` | generált áttekintések; a kipróbálás leírása (`kiprobalas.md`) |
| `app.py` | a Streamlit-felület (ügyfélnézet és tesztelői panel) |
| `asszisztens/a_valtozat.py` | az „A” változat: egy nagy prompt (`forras/promptok/a_rendszerprompt.md`), záró eszközhívás |

## Használat

Python 3.11 vagy újabb kell.

```bash
pip install -r requirements.txt
python eszkozok/kerdesbank_atalakito.py   # forras/kerdesek.md -> kerdesbank/kerdesbank.yaml
python eszkozok/attekintes.py             # áttekintő táblázat a dokumentacio/ mappába
python -m pytest                          # ellenőrzések
streamlit run app.py                      # a felület (3. mérföldkő)
```

### A felület kipróbálása

Telepítés nélkül a Streamlit Community Cloudon; a lépések és a kipróbálási ötletek: [`dokumentacio/kiprobalas.md`](dokumentacio/kiprobalas.md). A felület modell nélkül fut, API-kulcs nem kell; csak kitalált tesztadattal használható.

### A vezérlés felépítése

- `asszisztens/vezerlo.py`: a „B” változat vezérlése. A mentett adatokból számítja ki a következő kérdést (ezért megszakítás után pontosan ott folytatódik), alkalmazza a feltételeket, az esetek csoportsorrendjét és a rövid utat.
- Ahol egy feltétel szabad szöveg értelmezésén múlik, a vezérlő az **értelmezett tények** rétegéből olvas (`TENYEK`, 14 tény). A 3. mérföldkőben ezeket a tesztelői panelen lehet beállítani, a 4.-ben a modell tölti ki. Beállítatlan ténynél a vezérlő kérdez, és nem hagy ki semmit.

### A kérdésbank módosítása

1. A szöveget a `forras/kerdesek.md` fájlban kell módosítani (a jóváhagyott változat szerint).
2. Utána: `python eszkozok/kerdesbank_atalakito.py` és `python eszkozok/attekintes.py`.
3. A `python -m pytest` ellenőrzi, hogy az adatfájl minden szövege szó szerint a forrásból származik, és a forrás minden kérdése, magyarázata, tippje és rögzített szövege benne van.

## MI-használat

A kódot Claude (Anthropic) generálta a szerző irányításával és jóváhagyásával; a részleteket a dolgozat MI-melléklete tartalmazza.
