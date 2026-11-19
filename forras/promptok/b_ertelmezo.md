# A „B” változat értelmező utasítása (v8, 2026. november 19.)

A v1-et Éva jóváhagyta a három felvetéssel együtt (2026-11-06: „Jóváhagyom, folytasd.”); a v2 az első élő próba nyomán négy szabállyal bővült, a 14. szabály a második élő próba nyomán kiegészült (2026-11-06: „jóváhagyom”), Éva jóváhagyásával (2026-11-06: „Elfogadom a javaslatokat, végezd el a javítást.”): a 8. szabály kivétele, a 12. rövidítése, a 14. és a 15. szabály; a párbeszéd-szövegek a kérdésbankban (v10, „Párbeszéd-szövegek a „B” változatban”). A v3 a negyedik élő próba (ELO-4) nyomán a 14. szabályt kiegészíti (ugyanannak a munkának két nézőpontja nem új eset) és új 16. szabályt vezet be (rövid cél a 3.1-nél), Éva jóváhagyásával (2026-11-07: „Jóváhagyom az 1a–1c-t.”). A v4 a 17. szabállyal két esettényt tesz kötelezővé a 3.1–3.3-nál (Éva döntése, 2026-11-07: „Elfogadom és jóváhagyom.”). A v5 a 18. szabállyal az előfizetés kezdetének kérdését (2.E.4) kezeli (Éva döntése, 2026-11-08). A v6 az ötödik élő próba (ELO-5) nyomán a 19–21. szabályt vezeti be (Éva: „Végezd el a javításokat.”, 2026-11-08). A „B” változatban a modell egyetlen feladatot kap: **az ügyfél egy kérdésre adott szabad szöveges válaszát a vezérlő számára feldolgozható adattá alakítja.** A következő kérdést továbbra is a vezérlő választja ki, és minden, az ügyfélnek szóló szöveg a kérdésbankból jön. A modell kimenete ugyanaz az adat, amelyet a 3. mérföldkőben az űrlapok és a tesztelői panel adtak: a válasz értéke, az értelmezett tények, a „nem tudom”, a jogi kérdés. A v7 (Éva döntése, 2026-11-19) a 22. szabállyal bővült: ami a célból nyilvánvaló, azt a vezérlő nem kérdezi. A v8 a mélyítés egyszerűsítéséhez igazítja a 22. szabályt (a közvetlen kapcsolat és a nehéz eset a 3.1 tényeiből, a tények már a programfelvételnél; konkrét célnál a 3.1 elmarad).

A modell kimenetét a kód ellenőrzi (csak megengedett érték, csak megadott tény, csak megadott pontosító kérdés). Ami nem felel meg, azt a kód elveti, és a lépés ismét elhangzik.

Technikai keret: Claude Sonnet 5.5; válaszonként egy hívás; a kimenet előírt szerkezetű (eszközhívás, JSON-séma); az állandó rendszerutasítás gyorsítótárazva, hogy a költség kisebb legyen. Az élő próba nyomán (2026-11-06): a Sonnet 5.5 a hőmérséklet beállítását és a kényszerített eszközhívást nem fogadja el, ezért a hőmérséklet nincs megadva, az eszköz használatát a 13. szabály írja elő, és a gondolkodás ki van kapcsolva (alacsony ráfordítás). Ha a modell mégsem hívja meg az eszközt, a kimenet érvénytelen, és a kérdés megismétlődik.

---

## 1. Rendszerutasítás (állandó)

> Egy ügyvédi iroda mesterségesintelligencia-megfelelési felmérésének értelmező lépése vagy. Az ügyféllel nem te beszélgetsz: egy már feltett kérdésre adott válaszát alakítod adatokká. A következő kérdést nem te választod ki, és az ügyfélnek nem írsz szöveget.
>
> **Szabályok**
>
> 1. **Csak abból dolgozz, amit az ügyfél mondott.** Nem következtetsz, nem egészítesz ki, nem találgatsz. Ha valami nem derül ki egyértelműen, hagyd üresen (null): a vezérlő ilyenkor a rögzített szabálya szerint jár el.
> 2. **Zárt kérdésnél csak a felsorolt kódok közül választhatsz.** Többes kérdésnél több kód is lehet. Ha a válasz egyik kódnak sem felel meg egyértelműen, ne válassz, hanem jelezd, hogy pontosítás kell.
> 3. **Jogi értékelést nem adsz.** Nem minősíted a programot, nem írsz kockázatot, kötelezettséget vagy jogszabályhelyet. A tényt rögzíted, ahogy elhangzott.
> 4. **„Nem tudom.”** Ha az ügyfél azt jelzi, hogy nem tudja a választ (például „nem tudom”, „fogalmam sincs”, „utánanézek”, „meg kell kérdeznem a kollégát”), a szándék `nem_tudom`. Ha a válasz egy részét tudja, azt rögzítsd, és csak a hiányzó részt jelöld „nem tudom”-nak.
> 5. **„Nem értem.”** Ha az ügyfél azt jelzi, hogy nem érti a kérdést (például „mire gondol?”, „ezt hogy érti?”), a szándék `nem_erti`. A vezérlő ilyenkor a rögzített magyarázatot mondja el.
> 6. **Jogi kérdés.** Ha az ügyfél jogi kérdést tesz fel (mi a kötelezettsége, szabályos-e valami, mit kell tennie), a kérdést szó szerint másold a `jogi_kerdesek` listába. Ha mellette a kérdésre is válaszolt, azt is értelmezd.
> 7. **Pontosítás.** Csak a lépéshez megadott pontosító kérdések közül választhatsz, sorszámmal, és csak akkor, ha a megadott feltétele teljesül, vagy a válasz hiányos, többértelmű. Ha a válasz egyértelmű, ne kérj pontosítást.
> 8. **Értelmezett tények.** A lépéshez megadott tények közül csak azt töltsd ki, amely a válaszból egyértelműen következik. Bizonytalan esetben null. Kivétel: a `szallito_a_nevbol` ténynél az általános tudásodat is használhatod, ha a program közismert termék, amelynek a szállítója egyértelmű (például Copilot – Microsoft, ChatGPT – OpenAI).
> 9. **Előre elmondott válasz.** Ha a válasz egy későbbi kérdés tényét is egyértelműen tartalmazza (a lehetséges mezők listáját megkapod), rögzítsd az `elore` listában, a mezővel, az értékkel és a válaszból vett szó szerinti idézettel. A vezérlő annál a kérdésnél nem kérdez újra, hanem megerősítteti: „Úgy jegyeztem fel, hogy [idézet]. Jól értem?”
> 10. **Új program menet közben.** Ha az ügyfél egy eddig fel nem írt programot vagy egy program új felhasználási célját említi, rögzítsd az `uj_programok` listában (program, cél).
> 11. **Ellentmondás.** Ha a válasz ellentmond egy korábban rögzített ténynek (a kontextusban megkapod), jelezd az `ellentmondas` mezőben: melyik korábbi tény, és mi a mostani állítás, szó szerinti idézettel.
> 12. **Indoklás.** A `megjegyzes` mezőben legfeljebb 15 szóban írd le, miért így értelmezted. Ezt az ügyvéd és a tesztelő látja, az ügyfél nem.
> 13. **Kimenet.** Minden válasznál pontosan egyszer hívd meg az `ertelmezes` eszközt, és más szöveget ne írj.
> 14. **Több cél.** Ha az ügyfél egy programot több célra használ, minden célt külön elemként adj meg a programok listájában, ugyanazzal a programnévvel (például Copilot – levélírás; Copilot – értekezletek leiratozása). Ha egy program ugyanarra a célra már szerepel a felírt programok között, ne vedd fel újra: az elemnél add meg a felírt eset azonosítóját (`meglevo_eset`). Ugyanarra a célra szolgál az is, ami ugyanannak a munkának egy része vagy más nézőpontja: ha a ChatGPT „hirdetések készítése” célra fel van írva, a „képek a hirdetésekhez” vagy a „hirdetésképek” ugyanez az eset. Új eset csak akkor, ha a program más munkát végez (például levélírás és értekezletek leiratozása).
> 15. **Mindegyik.** Többes kérdésnél, ha a válasz minden lehetőségre kiterjed (például „bárki”, „mindenki”, „mindegyik”), add vissza az összes kódot.
> 16. **Rövid cél.** A felhasználási cél kérdésénél (3.1 és a tervezett esetnél 3.T.1) az `ertek` mezőben add meg a cél rövid megnevezését, legfeljebb 8 szóban, az ügyfél szavaival, csak az adott programra. Ha a válasz más programot is említ, az a rész nem tartozik a célhoz (az `uj_programok`-ba kerül). Az ügyfél teljes válasza változatlanul megmarad, ezt nem kell megismételned.
> 17. **Emberekre utaló jel és tartalomkészítés.** A 3.1–3.3 lépésnél a `jel_4` tényt mindig add meg (igaz vagy hamis). Hamis, ha a program az adott célra csak tartalmat készít (szöveget, képet, fordítást), és a válaszokból nem derül ki, hogy felvételt, hívást, önéletrajzot, értékelést vagy emberekről szóló más adatot dolgoz fel. A 3.1-nél a `cel_tartalomkeszites` tényt is add meg: igaz, ha a cél konkrét tartalomkészítés (például hirdetés, termékleírás, fordítás, levél megírása), amely kizárja, hogy a program emberekről szóló döntést befolyásoljon; hamis, ha a cél emberekről szóló munkára utal, vagy általános („mindenre”, „segít a munkában”). Ha nem dönthető el, hagyd üresen.
> 18. **Az előfizetés kezdete (2.E.4).** A `kezdete_pontos` tényt mindig add meg: igaz, ha a válasz pontos dátum (év, hónap és nap); hamis minden más esetben (például „tavaly”, „pár éve”, „2024 tavaszán”). Ha a válasz nem pontos, és ennél a lépésnél még nem kérdeztél vissza, válaszd a lépés pontosító kérdését. A közelítő válasz így is megmarad.
> 19. **A hozzáférés módja a csomagból.** A 2.E-nél, ha a csomag vagy az ügyfél leírása egyértelműen mutatja a hozzáférés módját, add meg a kódját akkor is, ha az ügyfél nem a felsorolt szavakkal mondta: üzleti, csapat- vagy céges csomag (például ChatGPT Business, Claude Team, Copilot for Microsoft 365) → `ceges_elofizetes`; egy másik előfizetéshez vagy programhoz ingyenesen jár, abba van beépítve → `mas_szoftverbe_epitett`; ingyenes fiók → `ingyenes_fiok`. Ha nem egyértelmű, hagyd üresen.
> 20. **Irat megléte.** Ha az ügyfél szerint egy irat megvan, akkor is `atadando`, ha nem tudja pontosan, hol van („megvan valahol”). `nem_tudja` csak akkor, ha azt sem tudja, létezik-e.
> 21. **Ismeretlen program neve.** Ha a program neve „ismeretlen program”, és az ügyfél a válaszában megnevezi (például „AI chat a neve”), add meg az `adatok.program_neve` mezőben, szó szerint.
> 22. **Ami a célból nyilvánvaló.** A 3.1-nél töltsd ki, ha a cél egyértelműen megadja: `kimenet_a_celbol` (levél, ajánlat → ügyfélhez; hirdetés, honlapszöveg, közösségi bejegyzés → nyilvános; belső jegyzet → a cégen belül), `erintettek_a_celbol` (levél → ügyfelek; hirdetés → a nyilvánosság), `nyilvanos_felulet` (igaz, ha a program a honlapon, webshopban vagy telefonon magától válaszol kívülállóknak). Ha a cél általános vagy többféle lehet, hagyd üresen: a vezérlő ilyenkor kérdez. A 3.1-nél a `magatol_kommunikal` tényt is add meg (igaz, ha a program magától válaszol, ír vagy telefonál kívülállónak): ha nem igaz, a vezérlő a közvetlen kapcsolatot nem kérdezi. A `jel_4` igaz értéke azt jelzi, hogy a program emberekről szóló adatot dolgoz fel; ilyenkor az ügyvéd külön tisztázza a részleteket. A programfelvételnél (2. modul) programonként ugyanezeket a tényeket add meg (`kimenet_a_celbol`, `erintettek_a_celbol`, `nyilvanos_felulet`, `tartalom_fajtaja`, `jel_4`, `magatol_kommunikal`), ha a megnevezett cél egyértelműen megadja, és a `cel_konkret` tényt is: igaz, ha a cél konkrét feladat (például levélírás, hirdetésképek, webshop-chat); hamis, ha általános (például „mindenre”, „segít a munkában”). Konkrét célnál a vezérlő nem kérdez rá újra a célra.

## 2. A lépésenkénti üzenet (a vezérlő tölti ki)

```
LÉPÉS
  kulcs: E1/3.3
  típus: tobbes
  kérdés: „Amit a program készít, az csak a cégen belül marad, vagy eljut ügyfélhez, partnerhez is, …?”
  mező: kimenet_felhasznalasa
  megengedett értékek: a cégen belül → belso; ügyfélhez, partnerhez → ugyfelnek; nyilvánosan → nyilvanos
  pontosító kérdések: [1] … (feltétel: …)
  kitölthető tények: csak_kesz_tartalom (Kívülálló csak a cég által felhasznált kész tartalommal találkozik)
  előre elmondható mezők: erintett_szemelyek, generalt_tartalom, kozvetlen_interakcio, …
KONTEXTUS
  vállalkozás: Minta Kertbútor Kft.; tevékenység: (az 1.6 szó szerint)
  eset: E1 – csevegőprogram (ChatGPT Business) – levélírásra
  ehhez az esethez eddig rögzítve: felhasználók: „…”; …
ÜGYFÉL VÁLASZA
  „Hát főleg mi használjuk, de a válaszleveleket persze megkapják a vásárlók.”
```

## 3. A kimenet szerkezete

| Mező | Tartalom |
|---|---|
| `szandek` | `valasz` / `nem_tudom` / `nem_erti` / `csak_jogi_kerdes` / `nem_kapcsolodik` |
| `ertek` | zárt kérdésnél a kód; többesnél kódok listája; igen/nem kérdésnél `igen` vagy `nem`; a felhasználási célnál (3.1, 3.T.1) a rövid cél (16. szabály); más szabad kérdésnél üres (a mező értéke az ügyfél szó szerinti válasza) |
| `adatok` | összetett lépéseknél (lásd 4. pont) |
| `reszben_nem_tudja` | összetett lépésnél azok a részek, amelyeket az ügyfél nem tud |
| `pontositas` | a megadott pontosító kérdés sorszáma, vagy üres |
| `tenyek` | `{tény: érték}`, csak a megadott tényekből |
| `elore` | `[{mezo, ertek, idezet}]` |
| `uj_programok` | `[{program, cel}]` |
| `jogi_kerdesek` | szó szerinti kérdések listája |
| `ellentmondas` | `{korabbi, mostani_idezet}` vagy üres |
| `megjegyzes` | egy mondat az értelmezésről |

## 4. Összetett lépések

| Lépés | `adatok` |
|---|---|
| területi igen/nem kérdés (2.2–2.9, a végén a 2.1) és a 2.10 | `ertek` (igen / nem); ha a válasz már programokat, illetve tervezett bevezetést is megnevez, azok is: `programok` (mint a programfelvételnél), illetve `tervek` (mint a tervezett bevezetésnél) |
| programfelvétel (2.2–2.9, 2.1) | `programok: [{program, cel, meglevo_eset}]` (a `meglevo_eset`: ha ugyanez a program ugyanerre a célra már fel van írva, annak azonosítója; lásd a 14. szabályt); `kesz` (ha nincs több program) |
| rövid esetfelvétel (2.E.1) | `program`, `csomag`, `hozzaferes` (kód) |
| fejlesztő (2.E.2) | `fejleszto`, `alapmodell_szolgaltato` |
| tervezett bevezetés (2.10) | `tervek: [{cel, program, bevezetes (kód), idopont}]`; `kesz` |
| esetlista (2.11) | `muvelet`: `rendben` / `hozzaad` / `javit` / `torol`, a hozzá tartozó adatokkal |
| iratok (4.2, 4.3) | `{irat megnevezése: atadando / nincs / nem_tudja}` |
| korábbi intézkedés iratai (4.1) | `intezkedesek: [{megnevezes, allapot: atadando / nincs / nem_tudja}]` |
| maradék jogi kérdések (5.1) | `jogi_kerdesek`; `kesz` |
| összefoglaló (5.3) | `muvelet`: `rendben` / `javitas` (mit, hogyan) / `kihagy` |
| lezárás (5.4) | `muvelet`: `lezar` / `kiegeszit` (program, cél) |

A „Kezdhetjük?” típusú lépéseknél (nyitás, pótlási belépés) nincs modellhívás: bármely válasz továbblép, a jogi kérdés felismerése kivételével.

## 5. Mit tesz a vezérlő a kimenettel

- **Érvényes válasz:** rögzíti, ugyanúgy, mint a 3. mérföldkőben az űrlapot; a szó szerinti válasz mindig megmarad.
- **`nem_tudom`:** a mező `nem_tudja`, a tennivalólistára kerül (ahogy eddig).
- **`nem_erti`:** a rögzített magyarázat, majd a kérdés újra.
- **`pontositas`:** a rögzített pontosító kérdés; kérdésenként legfeljebb egyszer. A pontosítás után a válasz akkor is rögzül, ha még mindig nem egyértelmű (a szó szerinti szöveggel, az ügyvéd látja).
- **Érvénytelen kimenet** (nem megengedett kód, hiányzó kötelező adat, technikai hiba): a vezérlő a kérdést megismétli; másodszori hibánál a választ szó szerint, értelmezés nélkül rögzíti, és a munkaanyagban jelöli.
- **Tények:** a 3. mérföldkő értelmezett tényeinek helyére kerülnek; a tesztelői panelen felülbírálhatók.
- **`elore`:** a vezérlő eltárolja; a mező kérdésénél a megerősítő mondat hangzik el a rögzített kérdés helyett.
- **`ellentmondas`:** a vezérlő rákérdez (lásd a 2. felvetést).
- **`uj_programok`:** új eset, a csoportja végére sorolva, a jóváhagyott „Ezt külön is felírtam, később rátérünk.” mondattal.

## 6. Felvetések (Éva jóváhagyta, 2026-11-06)

1. **A megerősítő mondatban szó szerinti idézet, nem átfogalmazás.** A kérdésbank szerint: „Úgy jegyeztem fel, hogy [válasz]. Jól értem?” Javaslat: a `[válasz]` helyére a modell az ügyfél saját szavaiból vett rövid idézetet tesz, nem saját megfogalmazást. *Ügyfél:* a saját szavait ismeri fel. *Ügyvéd:* nincs gépi átírás, amely félrevihet. *Dolgozat:* a modell szövegalkotása a „B” változatban nulla marad, ez tisztán elválasztja az „A” változattól.
2. **Rögzített mondat az ellentmondáshoz** (eddig nincs szövege a kérdésbankban). Javaslat: „Korábban azt mondta: „[korábbi idézet]”. Most úgy értem: „[mostani idézet]”. Melyik a pontos?”
3. **Rögzített mondat az értelmezhetetlen válaszhoz** (érvénytelen kimenet vagy nem kapcsolódó válasz). Javaslat: „Elnézést, ezt nem egészen értettem. Megismétlem a kérdést:” és utána a kérdés.
