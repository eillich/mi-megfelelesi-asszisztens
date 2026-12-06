# Élő próbák, 2026. december 6. – nyers adatok

Hat próba az élő alkalmazásban (https://eillich-ai-test-2026.streamlit.app/, Éva tesztelői felülete). Az ügyfelet Claude
játszotta a Claude in Chrome bővítménnyel, a `claude/tesztesetek-leirasok.md` rejtett tényei szerint. Kitalált
tesztadat. Összesítés és megfigyelések: a projekt `claude/futasok-2026-12-06.md` dokumentuma.

- `ugyek/` – a mentett ügyek (JSON), ahogy az alkalmazás „Az ügy letöltése (JSON)” gombja adta (Éva töltötte fel,
  2026-12-06). A teljes beszélgetés, a modellhívások naplója és a tokenszámok benne vannak.
- `v0/` – munkaanyag és tennivalólista a próbák napján élő kóddal (`62c8aef`, a #28 után), a mentett ügyből.
- `v1/` – ugyanez az „A2” v1 javításai után. A beszélgetés nem ismétlődött meg; a különbség a közös kód javítása
  (MI-jártasság nemleges válasznál: T05-A2, T10-A2, T10-B).

Előállítás: `python eszkozok/munkaanyag_mentett_ugybol.py eredmenyek/elo-probak-2026-12-06/ugyek/*.json --kimenet <mappa>`.

Ügyszámok: T10 = munkaerő-kölcsönző (HR-program), T05 = webshop (csevegő, hírlevél); A, A2, B = a változat.
A T10-A2 az „A2” első élő (füst)próbája volt.
