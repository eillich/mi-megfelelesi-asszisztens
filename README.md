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
| 3 | Modell nélküli változat (a „B” változat vezérlése) | következik |
| 4 | A modell bekötése („B”, majd „A” változat) | – |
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
| `dokumentacio/` | generált áttekintések |

## Használat

Python 3.11 vagy újabb kell.

```bash
pip install -r requirements.txt
python eszkozok/kerdesbank_atalakito.py   # forras/kerdesek.md -> kerdesbank/kerdesbank.yaml
python eszkozok/attekintes.py             # áttekintő táblázat a dokumentacio/ mappába
python -m pytest                          # ellenőrzések
```

### A kérdésbank módosítása

1. A szöveget a `forras/kerdesek.md` fájlban kell módosítani (a jóváhagyott változat szerint).
2. Utána: `python eszkozok/kerdesbank_atalakito.py` és `python eszkozok/attekintes.py`.
3. A `python -m pytest` ellenőrzi, hogy az adatfájl minden szövege szó szerint a forrásból származik, és a forrás minden kérdése, magyarázata, tippje és rögzített szövege benne van.

## MI-használat

A kódot Claude (Anthropic) generálta a szerző irányításával és jóváhagyásával; a részleteket a dolgozat MI-melléklete tartalmazza.
