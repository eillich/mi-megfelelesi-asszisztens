# Közös adatszerkezet (v14, 2026. november 19.)

Ezt az adatszerkezetet használja az asszisztens (4. projekt) és a dokumentumgenerátor (3. projekt). Az ügyfél tennivalólistája és az ügyvédi munkaanyag is ebből készül.

Két szint: a **vállalkozás** (szülőrekord, egy ügyhöz tartozik) és az **MI-használati esetek**, amelyek az ügyhöz kapcsolódnak.

Változás a v12-höz képest (Éva döntése, 2026-11-08): új esetmező: `elofizetes_kezdete` (az előfizetés kezdete, szó szerint). Indok: ismert szolgáltatónál az ügyvéd a nyilvános feltételeket maga keresi meg, és tudnia kell, mikortól melyik változat vonatkozott a cégre.

Korábbi változás (v11 → v12, Éva döntése, 2026-10-31, az 5. modul jóváhagyásakor): új szülőrekord-mező: `tanacsadas_formaja` (online / szemelyes / mindegy); megjelenik az összefoglalóban és az ügyvédi munkaanyag fejlécében.

Korábbi változás (v10 → v11, Éva döntése, 2026-10-31, a 4. modul kérdéseinek jóváhagyásakor): új esetmezők: `elofizetesi_konstrukcio` (a pontos csomag, szó szerint), `fejleszto` és `alapmodell_szolgaltato` (saját vagy megbízott fejlesztésnél); a `hozzaferes_modja` új értékei: `egyeni_elofizetes`, `vallalati_szerzodes`. Indok, Éva szavaival: „A megfelelőséghez pontosan tudnunk kell, hogy mit használnak, azt is ha saját fejlesztés vagy külső szereplő van.”

Korábbi változás (v9 → v10, Éva döntései, 2026-10-31, a 3. modul kérdéseinek jóváhagyásakor): az `emberi_ellenorzes` feltételes mező lett (csak ha a program emberekről szóló döntést befolyásol), tartalma: ki dönt végül, és eltérnek-e a programtól; a `sajat_nev_alatt` feltételes; a rövid úton levezetett érték jelölése (`ugyfel_valasza`: „[levezetve …]”). A mélyítés kérdezési sorrendje és feltételei: `claude/kerdezesi-modulok.md` (v10), a kérdések szövege: `claude/kerdesek.md`.

Korábbi változás (v8 → v9, Éva döntései, 2026-10-31, a referencia-besorolás második ellenőrzése nyomán): a `generalt_tartalom` kiegészül a valósághűséggel; a `kozvetlen_interakcio` kiegészül a gépi jelleg jelzésével; új feltételes esetmezők: `elemzes_alapja`, `dontesi_szempontok`; a dokumentumállapot új értéke: `nem_tudja`; a mélyítés kérdezési sorrendje a kérdezési modulokban (v8) rögzített.

Korábbi változás (v7 → v8): mentés minden válasz után; két emlékeztető (`emlekezteto_1_datuma`, `emlekezteto_2_datuma`); `hozzaferes_megszunese`.

## Mezőszerkezet (az ügyféltől származó mezőknél, mindkét szinten)

```
{ "ertek": ..., "ugyfel_valasza": "szó szerint", "allapot": "megvalaszolt | nem_tudja | nem_kerdeztuk | dokumentumra_var" }
```

- Minden válasz azonnal mentődik (Éva döntése); a mezőszintű állapot ezért a munkamenet bármely pontján pontosan mutatja, mi hangzott el.
- Az ügyfél tennivalólistáján azok a mezők szerepelnek, amelyek állapota `nem_tudja` vagy `dokumentumra_var`; kivétel a `dontesi_szempontok`: ennek „nem tudom” válasza csak a munkaanyagba kerül, hogy a tennivalólista ne nőjön olyan kérdéssel, amelyre az ügyfél jellemzően csak a szállítótól kapna választ.
- Az ügyvédi munkaanyag a szó szerinti válaszokat kapja.
- **Rövid út (v10):** ha egy mező értéke a kérdezési modulok zárt szabályai szerint a korábbi válaszokból egyértelműen következik, a kérdés elmarad; az állapot `megvalaszolt`, az `ugyfel_valasza` „[levezetve a(z) X. lépés válaszából: …]”. A zárás összefoglalója mutatja, az ügyfél ott javíthatja.
- **Feltétel nélkül maradt feltételes mező:** ha egy feltételes mező feltétele nem teljesül, állapota `nem_kerdeztuk`; ez nem kerül a tennivalólistára.

## Dokumentumok kezelése (mindkét szinten)

Az asszisztens nem fogad és nem tárol dokumentumot. Csak azt rögzíti, milyen dokumentumot kell átadni; az ügyfél e-mailben küldi meg az ügyvédnek, az ügyszámmal.

- `atadando`: az asszisztens jelöli, ha a dokumentum létezik, és az ügyvédnek szüksége van rá.
- `nincs`: az ügyfél szerint ilyen dokumentum nincs.
- `nem_tudja`: az ügyfél nem tudja, létezik-e ilyen dokumentum (pl. csoporton belüli fejlesztési megállapodás); a tennivalólistára kerül, „kitől tudhatja meg” tippel.
- `atadva`: az iroda jelöli, amikor az e-mail beérkezett.

---

## 1. Vállalkozás (szülőrekord)

Az asszisztens nem kérdezi az ügyféltől a vállalkozás azonosító adatait. A cégnevet az iroda rögzíti az ügy létrehozásakor, a hozzáférés kiadásával együtt. Adószám és székhely nem kerül be.

### Az iroda által rögzített mezők (az ügy létrehozásakor)

| Kulcs | Tartalom |
|---|---|
| `ugy_azonosito` | az iroda ügyszáma; ez a rekord kulcsa |
| `felmeres_datuma` | a felmérés dátuma; egy későbbi újrafelmérés új ügy, új dátummal |
| `vallalkozas_neve` | cégnév (egyéni vállalkozónál a vállalkozó neve), az iroda nyilvántartása szerint |

### Ügyféltől származó mezők

| Csoport | Kulcs | Tartalom / értékkészlet |
|---|---|---|
| B. Forma és méret | `vallalkozas_formaja` | egyeni_vallalkozo / gazdasagi_tarsasag / egyeb |
| | `letszam_sav` | 1 / 2–9 / 10–49 / 50–249 / 250+ |
| | `arbevetel_sav` | a kkv-határokhoz igazított sávok (2 / 10 / 50 millió euró), az ügyfélnek forintban kérdezve |
| | `kapcsolt_vallalkozas` | igen / nem / nem_tudja + a cég megnevezése, ha igen. Kérdés: „Van-e olyan cég, amelyben az önök vállalkozásának részesedése van, vagy amely részesedéssel bír az önök vállalkozásában?” A 25%-os és 50%-os határok szerinti minősítés az ügyvédé. |
| C. Tevékenység | `fo_tevekenyseg` | az ügyfél szavaival |
| | `ugyfelkor` | vallalkozasok / maganszemelyek / kozszfera |
| D. Korábbi intézkedések | `korabbi_intezkedes` | volt-e már bármilyen MI-megfeleléshez kapcsolódó intézkedés; az ügyfél szavaival |
| D2. Általános kérdések (Éva döntése, 2026-11-19) | `emberekrol_dontes` | döntenek-e program alapján emberekről, vagy értékelik-e őket; az ügyfél szavaival (3.12) |
| | `automatizalt_mukodes` | érvényesül-e program eredménye munkatársi átnézés nélkül; az ügyfél szavaival (3.13) |
| | `dokumentumok` | MI-megfeleléshez kapcsolódó dokumentumok listája: megnevezés + állapot (atadando / nincs / nem_tudja / atadva) |
| E. Tanácsadás előkészítése | `megkereses_oka` | mi indította el a megkeresést (pl. partneri elvárás, pályázat, ellenőrzés, saját kezdeményezés), határidővel, ha van |
| | `tanacsadas_formaja` | online / szemelyes / mindegy – melyik formát részesíti előnyben az ügyfél a tanácsadáshoz (az 5. modulban kérdezve); megjelenik a munkaanyag fejlécében; „nem tudom” válasza nem kerül a tennivalólistára |
| | `ugyfel_jogi_kerdesei` | lista: kérdés szó szerint + kapcsolódó `eset_id`, ha van |
| | `javitasi_keresek` | lista: pótláskor egy lezárt válaszhoz fűzött javítás, szó szerint + az érintett mező és `eset_id`. Az eredeti válasz nem íródik felül; az ügyvéd mindkettőt látja, és ő dönti el, melyik az irányadó. |
| F. Munkamenet | `munkamenet_allapota` | folyamatban / lezaratlan / lezarva / potlas + az utolsó kérdezési modul és kérdés. `lezaratlan`: a munkamenet nincs lezárva, és az utolsó mentés óta 5 munkanap eltelt; ha az ügyfél visszatér, ismét `folyamatban`. |
| | `osszefoglalo_megerositve` | igen / nem – megerősítette-e az ügyfél a zárásnál a rögzített tények összefoglalóját; az ügyvédi munkaanyag fejlécében jelenik meg |
| | `utolso_mentes` | a rendszer vezeti: az ügyfél utolsó mentett válaszának időpontja; ebből számít az 5 munkanap |
| | `emlekezteto_1_datuma` | a rendszer vezeti: az első emlékeztető dátuma (az utolsó mentés után 5 munkanappal) |
| | `emlekezteto_2_datuma` | a rendszer vezeti: a második emlékeztető dátuma (az első után 5 munkanappal, ha az ügyfél nem tért vissza) |
| | `utolso_tevekenyseg` | a rendszer vezeti: az ügyfél utolsó tevékenységének dátuma (zárás vagy pótlás, amelyik később történt) |
| | `hozzaferes_megszunese` | a rendszer vezeti: lezárt munkamenetnél az `utolso_tevekenyseg` + 7 nap; lezáratlan munkamenetnél az `emlekezteto_2_datuma` + 7 nap |

### Ügyvédi réteg (az ügyfél nem látja)

| Kulcs | Ki tölti ki | Tartalom |
|---|---|---|
| `jelzesek` | asszisztens | vállalkozásszintű jelzések: típus, indok, kapcsolódó mezők |
| `ugyvedi_megjegyzes` | ügyvéd | szabad szöveg |

---

## 2. MI-használati eset

Egy eset egy eszköz egy felhasználási célra. Ha ugyanazt az eszközt két célra használják, az két eset. A tervezett, még be nem vezetett használat is eset, `tervezett` állapottal.

### Ügyféltől származó mezők (a kérdések folyamatokra vonatkoznak, nem jogi kategóriákra)

| Csoport | Kulcs | Tartalom / értékkészlet |
|---|---|---|
| A. Azonosítás | `eset_id` | belső azonosító |
| | `ugy_azonosito` | kapcsolat az ügyhöz (vállalkozás szülőrekordja) |
| | `hasznalat_allapota` | jelenlegi / tervezett |
| | `eszkoz_neve` | szabad szöveg (tervezett esetnél lehet „még nincs kiválasztva”) |
| | `eszkoz_szallitoja` | szabad szöveg |
| | `hozzaferes_modja` | ingyenes_fiok / egyeni_elofizetes / ceges_elofizetes / vallalati_szerzodes / mas_szoftverbe_epitett / sajat_fejlesztes_api |
| | `elofizetesi_konstrukcio` | a használt szolgáltatás és csomag pontos neve, szó szerint (pl. üzleti vagy vállalati csomag, API); „nem tudom” válasza a tennivalólistára kerül |
| | `elofizetes_kezdete` | szabványos előfizetésnél: pontosan mióta használják a programot ezzel az előfizetéssel, szó szerint; ha nem pontos dátum vagy „nem tudom”, a tennivalólistára kerül (a közelítő válasz megmarad) |
| | `fejleszto` | feltételes (saját vagy megbízott fejlesztésnél): saját munkatárs vagy külső cég, megnevezéssel |
| | `alapmodell_szolgaltato` | feltételes (saját vagy megbízott fejlesztésnél): melyik szolgáltató MI-modelljére épül, milyen hozzáféréssel (API, vállalati szerződés) |
| B. Felhasználás | `felhasznalasi_cel` | az ügyfél szavaival |
| | `felhasznalok` | munkakör, hozzávetőleges létszám |
| | `kimenet_felhasznalasa` | belso / ugyfelnek / nyilvanos |
| | `emberi_ellenorzes` | feltételes (v10; csak ha a program emberekről szóló döntést befolyásol): ki dönt végül – magától érvényesül / munkatárs dönt, a programtól el is tér / munkatárs dönt, de a programtól nem tér el / vegyes / nem_tudja, szó szerinti válasszal |
| | `szemelyekrol_szolo_dontes` | befolyásol-e döntést emberekről (felvétel, értékelés, ár, hitel); ha a program személyekről elemzést, pontszámot, rangsort vagy grafikont készít, a szó szerinti válasz azt is rögzíti, ki látja az eredményt, és mire használják |
| | `elemzes_alapja` | feltételes (ha a program személyekről elemzést, pontszámot, rangsort vagy grafikont készít): miből készül – hang / kép_video / szoveg / megadott_adatok / egyeb, szó szerinti válasszal; hang vagy kép esetén azt is, mit állapít meg belőle (pl. ki beszél, mit mond, vagy hangulat, érzelmi állapot, figyelem) |
| | `dontesi_szempontok` | feltételes (ha a program személyeket rangsorol vagy pontoz): milyen szempontok vagy adatok alapján, szó szerint; „nem tudom” válasza nem kerül a tennivalólistára |
| C. Érintettek, adatok | `erintett_szemelyek` | munkavallalok / allaspalyazok / ugyfelek / nyilvanossag |
| | `szemelyes_adat` | van-e, és milyen |
| D. Szerepjelek | `sajat_nev_alatt` | feltételes (v10): a cég nevén vagy arculatával érik-e el kívülállók; levezetett érték, ha kívülálló a programmal nem vagy csak a kész tartalommal találkozik |
| | `kozvetlen_interakcio` | kívülálló közvetlenül a rendszerrel kommunikál-e; ha igen, jelzi-e a rendszer, hogy nem emberrel kommunikál, és hogyan mutatkozik be (szó szerint) |
| | `generalt_tartalom` | szöveg / kép / hang / videó; utánoz-e valós személyt vagy eseményt; kép, hang vagy videó esetén: valósághű-e (fotónak, valódi felvételnek tűnik-e: igen / nem / nem_tudja), és látható vagy hallható-e rajta valós személy, termék, hely vagy esemény |
| E. Dokumentumok | `dokumentumok` | lista: megnevezés + állapot (atadando / nincs / nem_tudja / atadva) |
| F. Tervezett használat (csak `tervezett` esetnél) | `bevezetes_allapota` | otlet / merlegeles / ajanlatkeres / eldontve |
| | `tervezett_idopont` | szabad szöveg, ha ismert |

A mélyítés kérdezési sorrendje nem azonos a csoportok sorrendjével; a rögzített sorrend a kérdezési modulokban (`claude/kerdezesi-modulok.md`, v10, 3. modul) található.

Tervezett esetnél rövidített mélyítés: cél, várható felhasználók, érintettek, a döntés állapota, időpont. A B–D csoport többi mezője (az új feltételes mezőkkel együtt) `nem_kerdeztuk` maradhat; ez nem kerül a tennivalólistára.

### Ügyvédi réteg (az ügyfél nem látja)

| Kulcs | Ki tölti ki | Tartalom |
|---|---|---|
| `jelzesek` | asszisztens | lista: típus, indok, kapcsolódó mezők |
| `szerep_javaslat` | asszisztens | alkalmazo / szolgaltato / tisztazando + indok + kapcsolódó mezők; előszűrés, az ügyvéd felülbírálja |
| `ugyvedi_minosites` | csak az ügyvéd | szerep, kockázati kategória, kötelezettségek |
| `ugyvedi_megjegyzes` | ügyvéd | szabad szöveg |
