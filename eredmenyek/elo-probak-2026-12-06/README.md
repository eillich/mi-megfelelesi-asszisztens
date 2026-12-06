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

## T19-A2 – Éva saját próbája az „A2” v1-en (2026. december 6., 16:46–17:00)

Az ügyfelet Éva játszotta (a projekt `claude/T19-A2-utmutato.md` útmutatója szerint), a #29 egyesítése után élő
kóddal (`e303cd6`). Kitalált tesztadat (Minta Épületgépészet Kft.).

- `ugyek/T19-A2.json` – a mentett ügy, ahogy az alkalmazás letöltés gombja adta.
- `v1/munkaanyag-T19-A2.md`, `v1/tennivalok-T19-A2.md` – a mentett ügyből, a fenti eszközzel (`e303cd6`, az élő kód).
- `ugyfelnezet/T19-A2-ugyfelnezet.docx` – az ügyfélnézet teljes oldala Éva mentésében (tennivalólista és beszélgetés).
- `ugyfelnezet/tennivalok_T19-A2-alkalmazasbol.md` – a tennivalólista az alkalmazás letöltés gombjából. Az eszközzel
  előállítottól csak a záró mondatban tér el (az alkalmazás az iroda e-mail-címét a beállításokból veszi).
- `ugyfelnezet/munkaanyag_T19-A2-alkalmazasbol.md` – a munkaanyag az alkalmazás letöltés gombjából (Éva, 2026-12-06).
  Szövege azonos a `v1/munkaanyag-T19-A2.md`-vel (az eszköz fejlécsorát nem számítva).

## T10-A2v1 és T05-A2v1 – az „A2” v1 megismételt próbái (2026. december 6., este)

A T10-A2 és a T05-A2 megismétlése az „A2” v1-en (az élő kód a #29 óta változatlan), azonos ügyfélválaszokkal ahol a
kérdés azonos tartalmú; az eltérések a projekt `claude/futasok-2026-12-06.md` dokumentumában. Az ügyfelet Claude
játszotta a Claude in Chrome bővítménnyel.

- `ugyek/T10-A2v1.json`, `ugyek/T05-A2v1.json` – a mentett ügyek (az alkalmazás letöltéséből, Éva gépéről).
- `v1/munkaanyag-T10-A2v1.md`, `v1/tennivalok-T10-A2v1.md`, `v1/munkaanyag-T05-A2v1.md`, `v1/tennivalok-T05-A2v1.md`
  – a mentett ügyből, a fenti eszközzel.
