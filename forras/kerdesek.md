# Az asszisztens kérdései (v22, 2026. december 5.) – 0–5. modul

A kérdezési modulok (`claude/kerdezesi-modulok.md`, v9) kérdéseinek szövege, az adatszerkezet (`claude/adatszerkezet.md`, v9) mezőihez rendelve. A „kitől tudhatja meg” tippek az ügyfél tennivalólistájára kerülnek (`claude/kimenetek.md`, v7, 1. pont). A 3. modul kérdései a modulterv (v9) rögzített mélyítési sorrendjét és feltételes kérdéseit követik (az elemzés alapja és felhasználása, a rangsorolás szempontjai, a gépi jelleg jelzése, a valósághűség).

**Állapot:** a 0–2. modul Éva jóváhagyásával végleges (2026-10-31; a 2. modul a 2.9-es felvetéssel együtt). A 3. modul A részét (közös szabályok, 1–5. lépés) Éva a négy felvetéssel együtt jóváhagyta (2026-10-31). A B részt (6–11. lépés, rövid út, tervezett esetek, átvezetés) Éva a felvetésekkel és a 6. lépés módosításával jóváhagyta (2026-10-31). A 4. modult Éva jóváhagyta (2026-10-31), a 2.E módosításával együtt (a pontos program és előfizetési csomag, a fejlesztő és az alapmodell minden esetben). Az 5. modult Éva jóváhagyta (2026-10-31), a tanácsadás formájára vonatkozó új kérdéssel (5.2). A kérdésbank ezzel teljes (0–5. modul). A v8 Éva kipróbálása (2026-11-01) nyomán készült, Éva jóváhagyásával: nyelvhelyességi javítások, a 2.4 és a 2.6 eldöntendő kérdés lett (a 2.6 a III. melléklet 4. pontjához igazítva), új esetnyitó szövegek (tervezett esethez is), semleges példák az 1.6-ban. A v9 Éva két döntését vezeti át (2026-11-01): a 3.8 bizonytalan esetben elmarad (rövid út), és szabványos előfizetésnél a 4.3 nem kéri a szállítói szerződést (lásd a Felvetések és döntések rész végén). A v12 a negyedik élő próba (ELO-4) nyomán Éva döntését vezeti át (2026-11-07): a 2.1 a területkérdések után, „a felírtakon túl” kérdésként hangzik el. A v13 ugyanezen próba nyomán (Éva döntése, 2026-11-07): az 5. lépés tartalomkészítő felhasználásnál levezetett értéket kap, a megerősítés fölött a kérdés is megjelenik. A v14 a zárás és a pótlás javításait vezeti át (Éva döntése, 2026-11-07). A v15 a 4.1 új pontosító mondatát (Éva döntése, 2026-11-07). A v16 (Éva döntései, 2026-11-08): az előfizetés kezdete (2.E), ismert szolgáltatónál nincs iratkérés, az iratok indoka és az iroda e-mail-címe a tennivalólistán. A v17 az ötödik élő próba (ELO-5) javításait vezeti át (Éva döntése, 2026-11-08). A v22 (Éva döntése, 2026-12-05): a nyitószövegben új pont arról, hogy a beszélgetés végén összefoglalót és tennivalólistát kap, és olvassa el, mielőtt bezárja az oldalt (az ELO-8 tapasztalata: a zárás utáni tudnivalók nem tűntek fel).

## Alapszabályok (Éva döntései, 2026-10-31)

- **Megszólítás: magázás („Ön”, „Önök”).** Rövid, egyszerű mondatok, jogi szakszavak nélkül.
- **Rögzített alapszöveg.** A kérdés szövegét a modell nem írja át. Visszakérdezhet, pontosíthat és magyarázhat, ha az ügyfél nem érti a kérdést, vagy a válasz hiányos, ellentmondásos. A magyarázathoz az itt megadott példát használja. Mindkét összehasonlított felépítés (egy nagy prompt, modulonkénti lépések) ugyanezt a kérdésbankot kapja.
- **A tippek rögzített szövegek**, a modell nem generálja őket; csak „nem tudom” válasz esetén kerülnek a tennivalólistára.
- **Minden válasz után mentés** (a modulokra érvényes szabály); a „nem tudom” válasz állapota `nem_tudja`, az asszisztens továbblép.
- **Csak az MI-megfeleléshez szükséges kérdés (Éva döntése, 2026-10-31).** Éva szavaival: „Csak olyat kérdezzünk, aminek van jelentősége és szükséges az MI megfelelőség biztosításához.” Minden kérdésnek egy MI-rendeleti ponthoz kell kapcsolódnia. Ide tartoznak azok a pontok is, ahol a rendelet más jogterületre utal (a referencia-besorolás (a) döntése). Ami csak jó gyakorlat, vagy csak más jogterület miatt érdekes, azt az asszisztens nem kérdezi.

## A kérdések leírásának mezői

| Mező | Tartalom |
|---|---|
| Mezőkulcs | az adatszerkezet mezője |
| Kérdés | a rögzített alapszöveg |
| Válaszlehetőségek | ha a mező értékkészlete zárt; az ügyfél szabad szöveggel is válaszolhat, az asszisztens rendeli az értékhez |
| Ha nem érti | hétköznapi magyarázat, példával |
| Pontosítás | mikor és mit kérdezhet vissza az asszisztens |
| Feltétel | mikor teszi fel a kérdést |
| Tipp („nem tudom” esetén) | ki tudja jellemzően a választ |

---

## 0. modul – Nyitás (jóváhagyva)

Nem tölt ki mezőt. Rögzített szöveg, amelyet az asszisztens az első belépéskor mond el.

> Üdvözlöm! Én az iroda asszisztense vagyok, egy mesterséges intelligencián alapuló program. Azért beszélgetünk, hogy az ügyvéd pontos képet kapjon arról, hol és hogyan használ a vállalkozásuk mesterséges intelligenciát, vagy olyan programot, amelyben ilyen működik.
>
> Néhány tudnivaló:
> - A beszélgetés általában 20–40 percig tart, attól függően, hány programot használnak.
> - Bármikor abbahagyhatja. Minden válaszát azonnal mentem, és legközelebb onnan folytatjuk, ahol abbahagyta.
> - Ha valamit nem tud, nyugodtan válaszolja, hogy „nem tudom”. A végén összeírom, minek kell még utánanéznie, és kitől tudhatja meg.
> - A beszélgetés végén összefoglalót és tennivalólistát kap: ebből látja, mire kell még válaszolnia, és hová küldje az iratokat. Kérem, olvassa el, mielőtt bezárja az oldalt.
> - Jogi tanácsot nem adok. Ha jogi kérdése van, bármikor felteheti: szó szerint feljegyzem, és az ügyvéd a tanácsadáson válaszol rá.
> - Dokumentumot itt nem kell feltöltenie. Ha valamire szükség lesz, a végén jelzem, és e-mailben küldheti el az ügyvédnek.
> - A válaszait az iroda kezeli, és csak az ügyvédi munkához használja.
>
> Kezdhetjük?

**Folytatáskor** (ha az ügyfél visszatér):

> Üdvözlöm újra! A legutóbb [modul / téma] résznél hagytuk abba, az eddigi válaszai megvannak. Onnan folytatjuk, ahol abbahagyta.

---

## 1. modul – A vállalkozás (jóváhagyva)

A megkeresés okával kezd, mert ez keretezi a beszélgetést. Utána a cégadatok. Átvezetés az 1. modul elejére:

> Először néhány általános kérdés a vállalkozásukról.

### 1.1 A megkeresés oka

- **Mezőkulcs:** `megkereses_oka`
- **Kérdés:** „Mi indította el, hogy most foglalkozzanak a mesterséges intelligencia használatának jogi kérdéseivel?”
- **Ha nem érti:** „Például egy ügyfelük vagy partnerük kérdezte, egy pályázat vagy ellenőrzés miatt kell, vagy olvastak róla, és szeretnének tisztán látni.”
- **Pontosítás:** ha partneri kérés, pályázat, ellenőrzés vagy szerződés szerepel a válaszban: „Van-e ehhez határidő? Ha igen, mikor?” Ha az ügyfél egy dokumentumot említ (kérdőív, szerződés, kódex), a 4. modulban erre visszatér.
- **Feltétel:** mindig.
- **Tipp:** nincs (ha az ügyfél nem tudja, a mező üresen marad, a tennivalólistára nem kerül).

### 1.2 A vállalkozás formája

- **Mezőkulcs:** `vallalkozas_formaja`
- **Kérdés:** „Milyen formában működik a vállalkozás?”
- **Válaszlehetőségek:** egyéni vállalkozó → `egyeni_vallalkozo`; kft., bt., kkt., zrt., nyrt. → `gazdasagi_tarsasag`; egyéb (pl. szövetkezet, egyesület, alapítvány) → `egyeb`.
- **Ha nem érti:** „Például egyéni vállalkozó vagy cég: kft., bt., zrt.”
- **Pontosítás:** –
- **Feltétel:** mindig.
- **Tipp:** „A cégkivonatból, illetve a könyvelőtől tudhatja meg.”

### 1.3 Létszám

- **Mezőkulcs:** `letszam_sav`
- **Kérdés:** „Hányan dolgoznak a vállalkozásban, Önt is beleértve?”
- **Válaszlehetőségek:** 1 / 2–9 / 10–49 / 50–249 / 250 vagy több.
- **Ha nem érti:** „Az alkalmazottak, a dolgozó tulajdonosok és a vezetők együtt. Elég egy hozzávetőleges szám, a részmunkaidősöket is beleszámítva.”
- **Pontosítás:** ha a válasz egy sáv határán van (pl. „kb. 50”, „48–52”): „Inkább 50 alatt vagy 50 felett?” (ugyanígy 10-nél és 250-nél).
- **Feltétel:** mindig, cégformától függetlenül.
- **Tipp:** „A bérszámfejtőtől, a könyvelőtől vagy a HR-es kollégától tudhatja meg.”

### 1.4 Árbevétel

- **Mezőkulcs:** `arbevetel_sav`
- **Kérdés:** „Körülbelül mekkora volt a vállalkozás éves árbevétele az utolsó lezárt évben?”
- **Válaszlehetőségek:** kb. 800 millió Ft alatt / kb. 800 millió – 4 milliárd Ft / kb. 4–20 milliárd Ft / kb. 20 milliárd Ft felett. (Az eurós kkv-határok – 2, 10, 50 millió euró – 400 Ft/euró árfolyammal számolva; határeset esetén az ügyvéd ellenőrzi. Éva döntése, 2026-10-31: az árfolyam-feltevés marad.)
- **Ha nem érti:** „A vállalkozás egész évi teljes bevétele, az utolsó beszámoló szerint. Elég a nagyságrend.”
- **Pontosítás:** ha a válasz egy sáv határán van: „Inkább [határ] alatt vagy felett?”
- **Feltétel:** mindig.
- **Tipp:** „A könyvelőtől vagy az utolsó éves beszámolóból tudhatja meg.”

### 1.5 Kapcsolt vállalkozás

- **Mezőkulcs:** `kapcsolt_vallalkozas`
- **Kérdés:** „Van-e olyan cég, amelyben az Önök vállalkozásának részesedése van, vagy amelynek részesedése van az Önök vállalkozásában?”
- **Válaszlehetőségek:** igen / nem / nem tudom.
- **Ha nem érti:** „Például egy anyacég, amely tulajdonos az Önök cégében, vagy egy másik cég, amelyben az Önök cége tulajdonrészt szerzett.”
- **Pontosítás:** ha igen: „Melyik cégről van szó, és körülbelül mekkora a részesedés?” (a válasz szó szerint rögzül; a 25%-os és 50%-os határok szerinti minősítés az ügyvédé).
- **Feltétel:** elmarad, ha a forma `egyeni_vallalkozo`.
- **Tipp:** „A cégkivonatból, az ügyvezetőtől vagy a könyvelőtől tudhatja meg.”

### 1.6 Fő tevékenység

- **Mezőkulcs:** `fo_tevekenyseg`
- **Kérdés:** „Mivel foglalkozik a vállalkozás? Egy-két mondatban, a saját szavaival.”
- **Ha nem érti:** „Például: »pékárut sütünk és árulunk két boltban«, »autókat javítunk a műhelyünkben«, »irodaházakat takarítunk«.”
- **Pontosítás:** ha nem derül ki, hogy gyártanak, forgalmaznak, szállítanak vagy raktároznak-e termékeket: „Gyártanak, forgalmaznak, szállítanak vagy raktároznak termékeket, vagy más szolgáltatást nyújtanak?” (ettől függ, hogy a 2. modulban elhangzik-e a termelésre és logisztikára vonatkozó kérdés; a szállítás és a raktározás Éva 2026-10-31-i döntésével került be).
- **Feltétel:** mindig.
- **Tipp:** nincs.

### 1.7 Ügyfélkör

- **Mezőkulcs:** `ugyfelkor`
- **Kérdés:** „Kik az ügyfeleik: vállalkozások, magánszemélyek vagy állami, önkormányzati szervek? Több is lehet.”
- **Válaszlehetőségek:** vállalkozások → `vallalkozasok`; magánszemélyek → `maganszemelyek`; állami, önkormányzati szervek → `kozszfera` (több is választható).
- **Ha nem érti:** „Kiknek adják el a termékeiket vagy szolgáltatásaikat?”
- **Pontosítás:** –
- **Feltétel:** mindig.
- **Tipp:** nincs.

**Átvezetés a 2. modulhoz:**

> Köszönöm. Most arról beszélgetünk, milyen programokat használnak a munkájuk során. Nem kell tudnia, melyikben van mesterséges intelligencia: én kérdezem végig a tevékenységeket, Ön csak elmondja, mit hogyan csinálnak.

---

## 2. modul – Feltérképezés (jóváhagyva)

Cél: a teljes esetlista (egy eset = egy program egy felhasználási célra), mélyítés nélkül. Két irányból: először a tevékenységek területenként (2.2–2.9), utána a felírtakon túli programok, amelyekről az ügyfél tudja, hogy MI-vel működnek (2.1; Éva döntése, 2026-11-07), végül a tervezett bevezetések (2.10) és az esetlista megerősítése (2.11).

### Közös szabályok a 2. modulban

- **Eset rögzítése.** Ha az ügyfél egy programot és egy célt említ, az asszisztens új esetet rögzít: `eszkoz_neve`, a cél rövid megnevezése a `felhasznalasi_cel` mezőben (előzetesen; a 3. modul 1. lépése pontosítja), `hasznalat_allapota: jelenlegi`.
- **Ugyanaz a program, több cél.** Ha egy program már szerepel a listán, nem kérdez rá újra, csak arra, hogy ugyanarra vagy másra használják-e; más cél új eset.
- **Ismétlés kerülése.** Ha egy terület kérdésére adott válasz már rögzített esetre vonatkozik, az asszisztens ezt jelzi („ezt már felírtam”), és továbblép.
- **Rövid esetfelvétel (2.E).** Minden új programnál, egyszer: a pontos program és előfizetési csomag; saját vagy megbízott fejlesztésnél a fejlesztő és az alapmodell; a szállító, ha a névből nem derül ki (lásd alább). A részletek a 3. modulban jönnek.
- **„Nem tudom”** egy területi kérdésre (nem tudja, van-e ilyen program): `nem_tudja`, a tennivalólistára kerül a terület tippjével.

### 2.1 Záró kérdés: további ismert MI-programok (a 2.2–2.9 után)

- **Mezőkulcs:** esetek A csoport (`eszkoz_neve`), `felhasznalasi_cel` (előzetes)
- **Kérdés:** „A felírtakon túl használnak-e a munkájuk során más olyan programot, amelyről tudják, hogy mesterséges intelligenciával működik? Ha igen, melyiket, és mire?”
- **Kérdés, ha még nincs felírt program:** „Használnak-e a munkájuk során olyan programot, amelyről tudják, hogy mesterséges intelligenciával működik? Ha igen, melyiket, és mire?”
- **Ha nem érti:** „Például csevegőprogramot (ChatGPT, Copilot, Gemini), fordítóprogramot, képkészítő programot, vagy egy programot, amely szöveget ír, összefoglal, ajánlást tesz.”
- **Pontosítás:** minden említett programnál: „Mire használják még ezt a programot?” (más cél külön eset); utána a 2.E kérdései.
- **Feltétel:** mindig, a területkérdések (2.2–2.9) után, a 2.10 előtt. Ha az ügyfél egy már felírt programot említ, az asszisztens nem rögzíti újra („ezt már felírtam”).
- **Tipp:** nincs (a területkérdések már végigkérdezték a tevékenységeket).

### 2.E Rövid esetfelvétel (minden új programnál)

Éva döntése (2026-10-31, a 4. modul tárgyalásakor; a jóváhagyott 2. modul módosítása): „A használt szolgáltatást és az előfizetési konstrukciót, pl. claude team, chatgpt business, enterprise modellek, api, ezeket minden esetben kérjük. A megfelelőséghez pontosan tudnunk kell, hogy mit használnak, azt is ha saját fejlesztés vagy külső szereplő van.”

**Program és előfizetés**
- **Mezőkulcs:** `eszkoz_neve`, `elofizetesi_konstrukcio` (szó szerint); ebből az asszisztens tölti ki a `hozzaferes_modja` mezőt
- **Kérdés:** „Pontosan melyik programot és milyen előfizetéssel használják? Ha tudja, a csomag nevét is mondja meg, például ingyenes fiók, egyéni előfizetés, ChatGPT Business vagy Enterprise, Claude Team, Copilot for Microsoft 365.”
- **Válaszlehetőségek (`hozzaferes_modja`):**
  - ingyenes fiók → `ingyenes_fiok`
  - a munkatárs saját fizetős előfizetése → `egyeni_elofizetes`
  - a cég által fizetett üzleti előfizetés → `ceges_elofizetes`
  - egyedi vállalati szerződés → `vallalati_szerzodes`
  - egy másik program része → `mas_szoftverbe_epitett`
  - saját vagy megbízott fejlesztés → `sajat_fejlesztes_api`
- **Ha nem érti:** „Például mindenki a saját ingyenes fiókjával lép be; a cég fizet érte havonta egy üzleti csomagot; a könyvelőprogramban van egy ilyen funkció; vagy a fejlesztőjük építette a honlapjukra.”
- **Pontosítás:**
  - ha a csomag neve nem hangzik el: „Tudja, hogyan hívják a csomagot vagy az előfizetést?”
  - ha saját fejlesztés: „Kinek a nevén érik el a program kimenetét az ügyfelek: az Önökén vagy másén?”, csak akkor, ha a válaszból nem derül ki (a részletek a 3. modul 8. lépésében).
- **Tipp:** „A számlából, az előfizetést intéző kollégától, vagy a program fiókbeállításainál, a csomag adatainál láthatja.” A „nem tudom” válasz a tennivalólistára kerül (Éva döntése, 2026-10-31).

**Fejlesztő és alapmodell**
- **Mezőkulcs:** `fejleszto`, `alapmodell_szolgaltato`
- **Kérdés:** „Ki fejlesztette a programot: saját munkatárs vagy külső cég? Melyik szolgáltató mesterséges intelligenciájára épül (például OpenAI, Anthropic, Google, Microsoft), és milyen hozzáféréssel: API-n keresztül vagy vállalati szerződéssel?”
- **Feltétel:** csak saját vagy megbízott fejlesztésnél (`sajat_fejlesztes_api`).
- **Ha nem érti:** „Például a honlapjukon működő csevegőt egy külső webfejlesztő építette, és egy nagy szolgáltató nyelvi modelljét használja a háttérben.”
- **Tipp:** „A fejlesztést intéző kollégától vagy a fejlesztőtől tudhatja meg.”

**Szállító**
- **Mezőkulcs:** `eszkoz_szallitoja`
- **Kérdés:** „Melyik cég programja ez?”
- **Feltétel:** csak ha a program vagy a csomag nevéből nem derül ki (a „ChatGPT Business” például magában hordozza a szállítót).
- **Ha nem érti:** „Ki árulja vagy ki készítette a programot? Elég a cég neve.”
- **Tipp:** „A szerződésből, a számlából vagy a rendszergazdától tudhatja meg.”

**Az előfizetés kezdete** (Éva döntése, 2026-11-08)
- **Mezőkulcs:** `elofizetes_kezdete` (szó szerint)
- **Kérdés:** „Pontosan mióta használják ezt a programot ezzel az előfizetéssel?”
- **Feltétel:** szabványos előfizetésnél (ingyenes fiók, egyéni előfizetés, a cég által fizetett üzleti előfizetés), vagy ha a hozzáférés módja nem ismert; ismeretlen programnál elmarad. Ugyanannál a programnál egyszer.
- **Ha nem érti:** „Arra a napra gondolok, amikor a cég ezzel a csomaggal elkezdte használni a programot. A számlán vagy a fiók adatainál általában látszik.”
- **Pontosítás:** ha a válasz nem pontos dátum (például „pár éve”, „tavaly”): „Meg tudja mondani a pontos dátumot? Ha most nem, később is pótolhatja.” Ha a dátum ezután sem pontos, a közelítő válasz megmarad, és a kérdés a tennivalólistára kerül.
- **Tipp:** „A számlákból, a program fiókbeállításainál, vagy attól a kollégától tudhatja meg, aki az előfizetést intézi.”
- **Indok:** ismert szolgáltatónál az ügyvéd a nyilvános feltételeket maga keresi meg, ehhez tudnia kell, mikortól melyik változat vonatkozott a cégre (Éva döntése: pontos időpont kell, de utóbb is pótolható).

### 2.2–2.9 Területenkénti kérdések

Elv: tevékenységről kérdez, nem „MI-ről”. A 2. modul ezekkel kezd (Éva döntése, 2026-11-07). Minden terület egy kérdés; igen válasz esetén: „Melyik program ez, és pontosan mire használják?”, majd új programnál a 2.E. A sorrend a modulterv szerinti.

| # | Terület | Kérdés (rögzített alapszöveg) | Ha nem érti (példa) | Feltétel | Tipp („nem tudom” esetén) |
|---|---|---|---|---|---|
| 2.2 | Irodai munka | „Használnak-e programot levélíráshoz, fordításhoz, szövegek összefoglalásához, vagy értekezletek rögzítéséhez és leírásához?” | „Például egy program, amely megírja vagy kijavítja a leveleket, lefordít egy szerződést, vagy az online megbeszélésről jegyzetet készít.” | mindig | „A kollégáktól vagy a rendszergazdától tudhatja meg.” |
| 2.3 | Marketing és értékesítés | „Készítenek-e szöveget, képet vagy videót, amely a cég nevében jelenik meg? Segít-e ebben, vagy az ügyfelek kiválasztásában, megszólításában valamilyen program?” | „Például hirdetésszöveg, termékleírás, közösségimédia-bejegyzés, reklámvideó, vagy egy hírlevélprogram, amely eldönti, ki milyen ajánlatot kap.” | mindig | „A marketinges kollégától vagy a megbízott ügynökségtől tudhatja meg.” |
| 2.4 | Ügyfélszolgálat és honlap | „Ha egy ügyfél kérdez a honlapon, e-mailben vagy telefonon, előfordul-e, hogy nem egy munkatárs, hanem egy program válaszol neki?” | „Például egy csevegőablak a honlapon, egy automatikus e-mail-válasz, vagy egy gépi hang a telefonban.” | mindig | „Az ügyfélszolgálat vezetőjétől vagy a honlapot üzemeltető cégtől tudhatja meg.” |
| 2.5 | Saját termék vagy szolgáltatás | „Van-e a termékükben vagy szolgáltatásukban olyan funkció, amely szöveget ír, ajánlást ad vagy magától dönt valamiről?” | „Például egy szoftver, amelyet az ügyfeleiknek árulnak, és javaslatot tesz; vagy egy chatbot, amelyet az ügyfeleiknek készítenek.” | mindig | „A termékért felelős vagy a fejlesztő kollégától tudhatja meg.” |
| 2.6 | Munkaerő-felvétel és HR | „Amikor új munkatársat vesznek fel, vagy a munkatársakról döntenek, például értékelésükről, előléptetésükről, feladataik kiosztásáról vagy a munkaviszony megszüntetéséről, segít-e ebben valamilyen program? Például célzottan jeleníti meg az álláshirdetést, sorba rakja vagy kiszűri a jelentkezőket, figyeli vagy értékeli a munkatársak teljesítményét, vagy kiosztja a feladatokat.” | „Például egy toborzóprogram, amely sorba rakja az önéletrajzokat, vagy egy program, amely a munkatársak teljesítményét értékeli, vagy a munkatársak eredményei alapján osztja ki a feladatokat.” | elmarad, ha a létszám 1 (nincs alkalmazott), cégformától függetlenül | „A HR-es kollégától vagy a toborzást végző cégtől tudhatja meg.” |
| 2.7 | Megfigyelés, beléptetés, biztonság | „Használnak-e kamerát, beléptetőrendszert vagy más eszközt, amely felismeri vagy figyeli az embereket?” | „Például arcfelismerős beléptető, a munkaidőt rögzítő kamera, vagy egy kamera, amely a gépkocsivezetőt vagy a munkavégzést figyeli.” | mindig | „Az üzemeltetésért felelős kollégától, a biztonsági szolgálattól vagy a rendszer szállítójától tudhatja meg.” |
| 2.8 | Pénzügy és árazás | „Használnak-e olyan programot, amely magától dolgoz fel számlákat, javaslatot tesz árra, kedvezményre vagy fizetési feltételre, vagy megítéli valakinek a fizetőképességét?” | „Például a könyvelőprogram, amely beolvassa a számlákat, egy program, amely a lejárati idő szerint árat csökkent, vagy egy szolgáltatás, amely pontozza az ügyfelek vagy bérlők fizetőképességét.” | mindig | „A könyvelőtől vagy a pénzügyi kollégától tudhatja meg.” |
| 2.9 | Termelés és logisztika | „Használnak-e a gyártásban, raktározásban vagy szállításban olyan rendszert, amely magától ellenőriz, tervez vagy előre jelez?” | „Például kamera a gépen, amely kiszűri a hibás darabot, egy program, amely megtervezi az útvonalat vagy a rendelést, vagy előre jelzi a gép karbantartását.” | ha a `fo_tevekenyseg` gyártás, kereskedelem, szállítás vagy raktározás | „A gyártás- vagy a logisztikai vezetőtől tudhatja meg.” |

A 2.8 kiegészült a fizetőképesség megítélésével (a modulterv korábbi mintakérdéséhez képest): a bérlő- és hitel-előszűrés (III. melléklet 5. b) határa) ügyfele ezt jellemzően nem pénzügyi programként, hanem „ügyfélpontozásként” ismeri. A modulterv (v9) ennek megfelelően frissült.

### 2.10 Tervezett bevezetések

- **Mezőkulcs:** új eset `hasznalat_allapota: tervezett`; `bevezetes_allapota`, `tervezett_idopont`; `eszkoz_neve` (lehet „még nincs kiválasztva”)
- **Kérdés:** „Terveznek-e a közeljövőben új programot vagy eszközt bevezetni, amely az eddig említett vagy más feladatokat végezne?”
- **Ha nem érti:** „Például most kérnek ajánlatot egy új rendszerre, vagy a vezetőség szeretne valamilyen MI-s megoldást a gyártásban vagy az irodában.”
- **Pontosítás:** ha igen: „Mire használnák, és hol tart a döntés: még csak ötlet, mérlegelik, ajánlatot kértek, vagy már eldöntötték?” (`bevezetes_allapota`: otlet / merlegeles / ajanlatkeres / eldontve); „Mikorra tervezik?” (`tervezett_idopont`). A részletek a 3. modul rövidített mélyítésében.
- **Feltétel:** mindig.
- **Tipp:** „Az ügyvezetőtől vagy attól, aki a bevezetést intézi, tudhatja meg.”

### 2.11 Az esetlista megerősítése

Rögzített szöveg, a lista kitöltésével:

> Eddig ezeket írtam fel:
> **Jelenleg használt programok:** [program – mire, soronként]
> **Tervezett bevezetések:** [mit – hol tart a döntés]
>
> Jól látom, és teljes a lista? Ha eszébe jut még valami, most hozzáteheti.

- **Pontosítás:** ha az ügyfél javít vagy kiegészít, az asszisztens frissíti a listát (új programnál 2.E), és újra felolvassa a változást.
- **Feltétel:** mindig. Ha a lista üres: „Úgy látom, jelenleg nem használnak ilyen programot. Jól értem?” – megerősítés esetén a 3. modul elmarad, a 4. modul következik.

**Átvezetés a 3. modulhoz:**

> Köszönöm. Most a felsorolt programokat egyenként nézzük meg kicsit részletesebben.

---

## 3. modul – Esetmélyítés

### A rész: közös szabályok és az 1–5. lépés (jóváhagyva, 2026-10-31)

Cél: minden jelenlegi esetnél a felhasználás, az érintettek és a szerepjelek tényei (esetek B–D csoport), a modulterv (v9) rögzített sorrendjében. A kérdések tényekre vonatkoznak; jogi értékelés, minősítés nem hangzik el.

#### Közös szabályok a 3. modulban

- **Az esetek sorrendje.** Rögzített csoportsorrend, csoporton belül a 2.11-es lista sorrendje. Mindkét összehasonlított felépítés ugyanezt kapja.
  1. Emberekről szóló elemzés vagy döntés valószínű: az eset a 2.6, 2.7 vagy 2.8 területen került elő, vagy az ügyfél a 2. modulban azt mondta, hogy a program emberekről elemzést, pontszámot, rangsort vagy grafikont készít.
  2. Kívülállóhoz jut el: az eset a 2.3, 2.4 vagy 2.5 területen került elő, vagy az ügyfél szerint a program ügyfelekkel, a nyilvánossággal kommunikál, illetve nekik készít tartalmat.
  3. Minden más jelenlegi eset.
  4. Tervezett esetek (rövidített mélyítés, B rész).
- **Esetnyitó szöveg.** Az első esetnél:
  > Kezdjük ezzel: [program] ([cél]).

  A további eseteknél:
  > Most nézzük ezt: [program] ([cél]).

  Tervezett esetnél (a program lehet, hogy még nincs kiválasztva):
  > Most nézzük ezt a tervezett bevezetést: [cél].

  Sorszám nincs: sok programnál nincs mélyítő kérdés, ezért a számozás ugrálna (Éva döntése, 2026-11-19). Az „első” szöveg annál a programnál jelenik meg, amelyiknél először hangzik el kérdés.
- **Ami a 2. modulban már elhangzott, azt nem kérdezi újra.** Ha egy lépés válasza a 2. modulban már egyértelműen elhangzott, az asszisztens nem teszi fel a rögzített kérdést. Helyette egy mondatban megerősítteti: „Úgy jegyeztem fel, hogy [válasz]. Jól értem?” A megerősítés fölött a rögzített kérdés is megjelenik, hogy az ügyfél lássa, mire vonatkozik. Ha az ügyfél nem erősíti meg („Nem egészen”, „nem tudom”), a rögzített kérdés hangzik el. A követő kérdéseknél (4.2, 9.1, 10.1) megerősítés nincs, mert az alapkérdésre adott válasz rájuk nem felel (Éva döntése, 2026-11-07).
- **Rövid út egyszerű eszköznél.** Ha egy lépés értéke a korábbi válaszokból egyértelműen következik, a lépés elmarad. A levezetési szabályokat a B rész adja meg. A levezetett értéket a zárás összefoglalója mutatja (5. modul), az ügyfél ott javíthatja.
- **A rögzített sorrendtől nem tér el.** Ha az ügyfél előreszalad (pl. az 1. lépésnél elmondja, hogy ügyfelek is látják az eredményt), az asszisztens a választ a megfelelő mezőbe menti, és annál a lépésnél a megerősítő mondatot használja.
- **Új cél menet közben.** Ha mélyítés közben kiderül, hogy a programot más célra is használják, az asszisztens új esetet rögzít, jelzi az ügyfélnek („Ezt külön is felírtam, később rátérünk.”), és az új esetet a csoportja végére sorolja.
- **Esetzárás.** Egy eset utolsó kérdése után az asszisztens egy rövid mondattal jelzi, hogy ezzel az esettel végeztek. Összefoglalót ilyenkor nem olvas fel, mert az a zárásnál következik.

#### 3.1 Felhasználási cél (1. lépés)

- **Mezőkulcs:** `felhasznalasi_cel`
- **Kérdés:** „Pontosan mire használják ezt a programot? Mit készítenek vele, vagy mit végez el Önök helyett?”
- **Ha nem érti:** „Például: »megírja a válaszleveleket«, »összefoglalja az értekezletet«, »sorba rakja az önéletrajzokat«, »a honlapon válaszol a vásárlók kérdéseire«.”
- **Pontosítás:** ha a válasz általános („mindenre”, „segít a munkában”): „Mondana egy-két jellemző feladatot?”
- **Feltétel:** mindig. A 2. modulban rögzített előzetes célt az asszisztens a kérdés előtt megnevezi.
- **Tipp:** „A programot használó kollégától tudhatja meg.”

#### 3.2 Felhasználók (2. lépés)

- **Mezőkulcs:** `felhasznalok`
- **Kérdés:** „Kik használják a programot, és körülbelül hányan?”
- **Ha nem érti:** „Elég a munkakör és egy hozzávetőleges szám, például »az ügyvezető és két asszisztens«, »az ügyfélszolgálat, kb. 15 fő«. Ha a programot az ügyfeleik vagy más kívülállók is használják, például a honlapon, azt is mondja el.”
- **Pontosítás:** ha a válasz „mindenki” vagy „a kollégák”: „Körülbelül hány főről van szó?”
- **Feltétel:** mindig.
- **Tipp:** „Az előfizetéseket intéző kollégától vagy a rendszergazdától tudhatja meg.”

#### 3.3 A kimenet felhasználása (3. lépés)

- **Mezőkulcs:** `kimenet_felhasznalasa`
- **Kérdés:** „Amit a program készít, az csak a cégen belül marad, vagy eljut ügyfélhez, partnerhez is, esetleg nyilvánosan megjelenik, például a honlapon vagy a közösségi médiában?”
- **Válaszlehetőségek:** a cégen belül → `belso`; ügyfélhez, partnerhez → `ugyfelnek`; nyilvánosan → `nyilvanos` (több is választható).
- **Ha nem érti:** „Például egy belső jegyzet Önöknél marad, egy ajánlat az ügyfélhez jut, egy hirdetés vagy honlapszöveg nyilvános.”
- **Pontosítás:** –
- **Feltétel:** mindig.
- **Tipp:** „A programot használó kollégától tudhatja meg.”

#### 3.4 Elemzés emberekről (4. lépés, feltételes)

A modulterv (v9) három feltételes kérdése (4.1–4.3). Előttük egy nyitó kérdés (4.0) áll, hogy a feltétel tényként, ne az asszisztens következtetéseként teljesüljön.

**4.0 Nyitó kérdés**
- **Mezőkulcs:** – (igen válasz esetén a 4.1–4.3 következik; nem válasz esetén az 5. lépés)
- **Kérdés:** „Készít-e a program emberekről valamilyen elemzést, pontszámot, rangsort vagy grafikont? Például arról, ki mennyit beszélt, milyen volt a hangulata, mennyire felel meg egy állásra, vagy mennyire fizetőképes.”
- **Feltétel:**
  - Csak akkor hangzik el, ha legalább egy teljesül:
    - az eset a 2.6, 2.7 vagy 2.8 területen került elő;
    - a program értekezletet, hívást vagy beszélgetést rögzít;
    - az 1–3. lépés válaszából kiderül, hogy a program emberekről szóló adatokkal dolgozik (önéletrajz, értékelés, hívás, felvétel, ügyféladatok).
  - Elmarad, és az asszisztens rögtön a 4.1-re tér, ha az ügyfél ezt már elmondta.
  - Az értekezlet-rögzítőnél a modulterv 1. területe szerint kötelező.
- **Tipp:** „A program beállításaiból vagy a programot kezelő kollégától tudhatja meg.”

**4.1 Az elemzés alapja**
- **Mezőkulcs:** `elemzes_alapja`
- **Kérdés:** „Miből készül az elemzés: a hangból, az arcképből vagy videóból, a leírt szövegből vagy a megadott adatokból?”
- **Válaszlehetőségek:** hang → `hang`; arckép, videó → `kep_video`; leírt szöveg → `szoveg`; megadott adatok → `megadott_adatok`; egyéb → `egyeb` (több is lehet; a szó szerinti válasz is rögzül).
- **Ha nem érti:** „Például a program a beszélgetés hangfelvételéből dolgozik, a kamera képét figyeli, az önéletrajz szövegét olvassa, vagy a megadott adatokból (például jövedelem, fizetési előzmények) számol.”
- **Pontosítás (felvetés, lásd lent):** ha a válasz hang vagy arckép, videó: „Mit állapít meg a program a hangból (az arcképből, a videóból): például azt, ki beszél és mit mond, vagy azt is, milyen a hangulata, érzelmi állapota, figyelme?”
- **Tipp:** „A szállító termékleírásából vagy a programot kezelő kollégától tudhatja meg.”

**4.2 Ki látja az eredményt, és mire használják**
- **Mezőkulcs:** `szemelyekrol_szolo_dontes` (szó szerinti válasz)
- **Kérdés:** „Ki látja az eredményt, és mire használják?”
- **Ha nem érti:** „Például csak a vezető nézi meg tájékoztatásul, vagy a HR-es ez alapján választja ki, kit hív be interjúra.”
- **Pontosítás:** ha a válaszból nem derül ki, befolyásol-e döntést emberekről, az 5. lépés kérdése rögtön következik.
- **Tipp:** „Attól a kollégától tudhatja meg, aki az eredményt megkapja.”

**4.3 A rangsorolás, pontozás szempontjai**
- **Mezőkulcs:** `dontesi_szempontok`
- **Kérdés:** „Milyen szempontok vagy adatok alapján rangsorol, illetve pontoz a program?”
- **Ha nem érti:** „Például a szakmai tapasztalat, a végzettség és a kulcsszavak az önéletrajzban; vagy a jövedelem és a korábbi tartozások.”
- **Pontosítás:** –
- **Feltétel:** ha a 4.0 vagy a 4.2 válasza szerint a program rangsorol vagy pontoz.
- **Tipp:** nincs. A „nem tudom” válasz csak a munkaanyagba kerül, a tennivalólistára nem (`claude/kimenetek.md`, v7).

#### 3.5 Döntés emberekről (5. lépés)

- **Mezőkulcs:** `szemelyekrol_szolo_dontes`
- **Kérdés:** „Befolyásolja-e a program, vagy az, amit készít, hogy valakiről milyen döntés születik? Például kit hívnak be interjúra, ki milyen értékelést, beosztást, árat, kedvezményt vagy hitelt kap.”
- **Válaszlehetőségek:** igen / részben, néha / nem / nem tudom (a szó szerinti válasz is rögzül).
- **Ha nem érti:** „Arra gondolok, hogy amikor valakiről döntenek, például egy jelentkezőről, munkatársról vagy ügyfélről, szóba kerül-e, vagy számít-e, amit a program mutat.”
- **Pontosítás:** ha igen vagy részben: „Miről szóló döntésről van szó?”
- **Feltétel:** minden jelenlegi esetnél, ha a 4. lépés nem töltötte ki. Kivétel a rövid út (Éva döntése, 2026-11-07): az eset egy programot egy célra jelent, és ha a cél konkrét tartalomkészítés, emberekről szóló döntés nem merül fel (lásd a rövid út táblázatát). Egyébként rövid út nincs: a mező jogilag döntő.
- **Tipp:** „Attól a kollégától tudhatja meg, aki a program eredményét felhasználja.”

### B rész: a 6–11. lépés, a rövid út, a tervezett esetek és az átvezetés (jóváhagyva, 2026-10-31)

#### 3.6 Emberi ellenőrzés (6. lépés, feltételes)

- **Mezőkulcs:** `emberi_ellenorzes`
- **Kérdés:** „Ki dönt végül: a program eredménye magától érvényesül, vagy egy munkatárs átnézi, és ő dönt? Előfordul-e, hogy másként döntenek, mint amit a program mutat vagy javasol?”
- **Válaszlehetőségek:** magától érvényesül / munkatárs dönt, a programtól el is tér / munkatárs dönt, de a programtól nem tér el / néha így, néha úgy / nem tudom (a szó szerinti válasz is rögzül).
- **Ha nem érti:** „Például a program magától kiszűri a jelentkezőt, vagy csak sorba rakja őket, és a HR-es választja ki, kit hív be; a program magától átírja az árat, vagy csak javasolja, és a kolléga dönt.”
- **Pontosítás:** ha néha: „Mikor érvényesül magától a program eredménye?”
- **Feltétel (Éva döntése, 2026-10-31):** csak ha a 4. vagy az 5. lépés szerint a program emberekről szóló döntést befolyásol (igen, részben vagy nem tudom). Egyébként elmarad, és a mező `nem_kerdeztuk` marad; ez nem kerül a tennivalólistára. Indok: az MI-rendelet csak itt köt a tényhez következményt. Ilyen a 6. cikk (3) szerinti kivétel (a program csak előkészíti-e az emberi döntést) és a 26. cikk (2) szerinti emberi felügyelet. A levélíró, fordító vagy képkészítő eszköz kimenetének átnézése jó gyakorlat, de MI-rendeleti jelzés nem épül rá.
- **Tipp:** „Attól a kollégától tudhatja meg, aki a program eredménye alapján dönt.”

#### 3.7 Érintett személyek (7. lépés)

- **Mezőkulcs:** `erintett_szemelyek`
- **Kérdés:** „Kiket érint, amit a program csinál? Munkatársakat, állásra jelentkezőket, ügyfeleket, vagy bárkit, aki például a honlapot vagy egy hirdetést látja?”
- **Válaszlehetőségek:** munkatársak → `munkavallalok`; állásra jelentkezők → `allaspalyazok`; ügyfelek → `ugyfelek`; bárki, a nyilvánosság → `nyilvanossag` (több is választható; ha az ügyfél szerint senkit, a szó szerinti válasz rögzül).
- **Ha nem érti:** „Kikről szól, kikhez jut el, vagy kikkel beszél a program? Például az értekezlet-rögzítő a megbeszélés résztvevőit érinti, a honlapon lévő csevegőablak a látogatókat, a toborzóprogram a jelentkezőket.”
- **Pontosítás:** ha a 4. lépés vagy az 1–3. lépés már megnevezte az érintetteket: megerősítő mondat. Ha a válasz a munkatársakat és az ügyfeleket is említi: „Az ügyfelek is részt vesznek abban, amit a program rögzít vagy feldolgoz, vagy csak az eredményt kapják meg?”
- **Feltétel:** mindig.
- **Tipp:** „A programot használó kollégától tudhatja meg.”

#### 3.8 A cég nevén (8. lépés, feltételes)

- **Mezőkulcs:** `sajat_nev_alatt`
- **Kérdés:** „Amikor ügyfelek vagy más kívülállók a programmal találkoznak, az Önök cégének nevét, logóját látják vagy hallják, vagy a program gyártójáét?”
- **Válaszlehetőségek:** a cég nevén / a gyártó nevén / mindkettő / kívülálló nem találkozik vele / nem tudom (a szó szerinti válasz is rögzül).
- **Ha nem érti:** „Például a honlapon a csevegőablak fölött az Önök logója áll, vagy a gyártóé; a telefonban a gépi hang az Önök cégének nevével köszön.”
- **Pontosítás:** ha a cég nevén: „A programot Önök vagy egy megbízott fejlesztő készítette, vagy készen vásárolták, és a saját nevükre állították be?” Ez csak akkor hangzik el, ha a 2.E válaszából nem derül ki.
- **Feltétel (felvetés, lásd lent):**
  - Csak akkor hangzik el, ha legalább egy teljesül:
    - kívülálló a programmal magával találkozik, mert használja (2. lépés) vagy kommunikál vele (2.4 terület);
    - saját fejlesztés (`sajat_fejlesztes_api`) vagy megbízott fejlesztő munkája;
    - a program a cég ügyfeleinek eladott termék vagy szolgáltatás része (2.5 terület);
    - a 4. vagy az 5. lépés szerint emberekről szóló döntést befolyásol.
  - Egyébként elmarad, és levezetett értéket kap (lásd a rövid utat).
  - Ha a korábbi válaszokból nem dönthető el biztosan, hogy kívülálló magával a programmal találkozik-e, a kérdés szintén elmarad (Éva döntése, 2026-11-01: „alkalmazza a rövid utat”). Elhangzik viszont, ha a válaszokból kiderül, hogy a kívülálló nem csak a kész tartalommal találkozik.
- **Tipp:** „A honlapot üzemeltető cégtől, a rendszer szállítójától vagy a szerződésből tudhatja meg.”

#### 3.9 Közvetlen kapcsolat kívülállóval (9. lépés)

**9.0 Alapkérdés**
- **Mezőkulcs:** `kozvetlen_interakcio`
- **Kérdés:** „Beszélnek vagy írnak-e kívülállók, például ügyfelek, látogatók, telefonálók, közvetlenül a programmal, úgy, hogy nem egy munkatárs válaszol nekik?”
- **Válaszlehetőségek:** igen / nem / nem tudom.
- **Ha nem érti:** „Például a honlapon egy csevegőablak válaszol a kérdésekre, vagy a telefonban gépi hang fogadja a hívást és kérdez.”
- **Pontosítás:** –
- **Feltétel:** mindig, kivéve a rövid út esetét.
- **Tipp:** „A honlapot üzemeltető cégtől vagy a rendszer szállítójától tudhatja meg.”

**9.1 A gépi jelleg jelzése (ha a 9.0 válasza igen)**
- **Mezőkulcs:** `kozvetlen_interakcio` (a bemutatkozás szó szerint)
- **Kérdés:** „Ha valaki a programmal beszél vagy ír, jelzi neki a program, hogy nem emberrel beszél? Hogyan mutatkozik be?”
- **Ha nem érti:** „Például a csevegőablak így kezd: »Szia, a cég virtuális asszisztense vagyok«, vagy egy névvel mutatkozik be, mintha munkatárs lenne.”
- **Pontosítás:** ha a válasz bizonytalan („azt hiszem”, „talán”), vagy csak igen, részletek nélkül (Éva döntése, 2026-11-07): „Emlékszik, mit mond vagy ír pontosan az elején?”
- **Tipp (felvetés):** „A legegyszerűbb, ha kipróbálja: írjon vagy telefonáljon a programnak, és figyelje meg, hogyan mutatkozik be.”

#### 3.10 Készített tartalom (10. lépés)

**10.0 Alapkérdés**
- **Mezőkulcs:** `generalt_tartalom`
- **Kérdés:** „Mit készít a program: szöveget, képet, hangot vagy videót, vagy ezek egyikét sem?”
- **Válaszlehetőségek:** szöveg / kép / hang / videó / egyik sem (több is választható).
- **Ha nem érti:** „Például levelet vagy leírást ír, képet rajzol vagy szerkeszt, gépi hangon beszél, vagy rövid videót készít.”
- **Pontosítás:** –
- **Feltétel:** mindig, kivéve a rövid út esetét.
- **Tipp:** „A programot használó kollégától tudhatja meg.”

**10.1 Valósághűség (ha kép, hang vagy videó, és a kimenet ügyfélnek vagy nyilvánosan megy ki)**
- **Mezőkulcs:** `generalt_tartalom` (valósághűség: igen / nem / nem_tudja; valós személy, termék, hely vagy esemény)
- **Kérdés:** „A kész kép (hang, videó) valódi fényképnek vagy felvételnek tűnik, vagy látszik rajta, hogy grafika, illusztráció? Látható vagy hallható rajta valódi személy, termék, helyszín vagy esemény?”
- **Ha nem érti:** „Például egy termékfotó háttere, amely valódi fényképnek látszik; egy rajzolt hatású plakát; vagy egy gépi hang, amely egy ismert ember hangjára hasonlít.”
- **Pontosítás:** ha a válasz csak az egyik kérdésre felel, a másikat külön megismétli.
- **Tipp:** „Nézze meg a legutóbb elkészült képet, hangot vagy videót, vagy kérdezze meg azt a kollégát, aki készítette.”

#### 3.11 Személyes adat (11. lépés)

- **Mezőkulcs:** `szemelyes_adat`
- **Kérdés:** „Kerül-e a programba olyan adat, amelyből valaki azonosítható, például név, e-mail-cím, telefonszám, fénykép vagy hangfelvétel? Ha igen, milyen adatok?”
- **Ha nem érti:** „Például a levélben szerepel az ügyfél neve, a csevegőablakba a vásárló beírja a telefonszámát, vagy a telefonáló elmondja a panaszát, benne a betegségét.”
- **Pontosítás:** ha igen, de nem derül ki, milyen adatok: „Milyen adatokról van szó?”
- **Feltétel:** kivezetve (Éva döntése, 2026-11-19): a kérdés nem hangzik el; bármely programba kerülhet személyes adat és üzleti titok, ezt a belső szabályzat és az ügyvéd kezeli, a munkaanyag jelzi. Korábban: mindig. Rövid út nincs: a 4. lépésben rögzített hang vagy arckép nem zárja ki, hogy más adat is bekerül. Indok (MI-rendeleti kapcsolódás): a 26. cikk (9) az alkalmazó adatvédelmi hatásvizsgálatára utal, az 50. cikk (3) pedig a biometrikus és érzelemfelismerő rendszerek érintettjeinek tájékoztatására; mindkettőhöz tudni kell, milyen adat kerül a programba.
- **Tipp:** „A programot használó kollégától vagy a rendszergazdától tudhatja meg.”

#### A rövid út: levezetett értékek

Egy lépés csak az alábbi esetekben marad el. A levezetett érték állapota `megvalaszolt`. Az `ugyfel_valasza` mezőben ez áll: „[levezetve a(z) X. lépés válaszából: …]”. A zárás összefoglalója az ügyfél válaszaival együtt mutatja. Más lépés nem vezethető le.

| Lépés | Elmarad, ha | Levezetett érték |
|---|---|---|
| 8. `sajat_nev_alatt` | a kimenet csak belső (3. lépés), és a felhasználók között nincs kívülálló (2. lépés) | „kívülálló nem találkozik a programmal” |
| 8. `sajat_nev_alatt` | kívülálló csak a kész tartalommal találkozik (levél, ajánlat, hirdetés), és a 3.8 feltételei közül egyik sem teljesül | „kívülálló csak a cég által felhasznált kész tartalommal találkozik” |
| 9. `kozvetlen_interakcio` | a 2. lépés szerint csak munkatársak használják, az eset nem a 2.4 vagy 2.5 területen került elő, és a program az 1. lépés szerint nem válaszol, nem ír és nem telefonál magától kívülállónak | „nem” |
| 5. `szemelyekrol_szolo_dontes` | az eset nem a 2.6, 2.7 vagy 2.8 területen került elő, a 4. lépés nyitó kérdése elmaradt vagy válasza nem, és az 1. lépés szerint a felhasználási cél konkrét tartalomkészítés (például hirdetés, termékleírás, fordítás, levél megírása), amely kizárja, hogy a program emberekről szóló döntést befolyásoljon; ha a cél általános („mindenre”, „segít a munkában”), a kérdés elhangzik | „nem” |
| 10. `generalt_tartalom` (csak az alapkérdés) | a tartalom fajtája az 1. lépésből egyértelmű (pl. levélírás → szöveg; plakát → kép), vagy a program nem készít tartalmat (pl. beléptetés, útvonaltervezés) | a fajta, illetve „egyik sem” |

A 10.1 (valósághűség) és a 11. lépés (személyes adat) soha nem vezethető le. Az 5. lépés (döntés emberekről) csak a fenti, a felhasználási célhoz kötött szabállyal (Éva döntése, 2026-11-07).

Bizonytalan esetben (Éva döntése, 2026-11-01) a 8. lépésnél a rövid út érvényes: ha a 3.8 feltételei közül egyik sem teljesül, és a válaszokból nem derül ki, hogy kívülálló magával a programmal találkozik, a levezetett érték a fenti két szabály egyike (belső kimenetnél az első, egyébként a második). A többi lépésnél bizonytalan esetben a kérdés elhangzik; az 5. lépésnél is, ha nem egyértelmű, hogy a cél tartalomkészítés.

*Példa:* egy levélírásra használt, belső felhasználású csevegőprogramnál hat kérdés hangzik el (1., 2., 3., 5., 7. és 11. lépés). A 8., a 9. és a 10. lépés levezetett értéket kap. A 6. lépés elmarad, mert a program nem befolyásol emberekről szóló döntést.

#### Tervezett esetek: rövidített mélyítés

Átvezetés az első tervezett eset előtt:

> Végül a tervezett bevezetésekről kérdezek röviden. Ha valamit még nem tudnak, az természetes, nyugodtan mondja, hogy „nem tudom”.

| Mezőkulcs | Kérdés | Feltétel |
|---|---|---|
| `felhasznalasi_cel` | „Pontosan mire használnák az új programot?” | mindig |
| `felhasznalok` | „Kik használnák, és körülbelül hányan?” | mindig |
| `erintett_szemelyek` | „Kiket érintene, amit a program csinál: munkatársakat, állásra jelentkezőket, ügyfeleket vagy a nyilvánosságot?” | mindig |
| `bevezetes_allapota` | „Hol tart a döntés: még csak ötlet, mérlegelik, ajánlatot kértek, vagy már eldöntötték?” | csak ha a 2.10-ben nem hangzott el |
| `tervezett_idopont` | „Mikorra tervezik?” | csak ha a 2.10-ben nem hangzott el |

- **Ha nem érti, pontosítás:** a jelenlegi esetek megfelelő lépéseinek (3.1, 3.2, 3.7) példái, feltételes módban.
- **Tipp (mindegyiknél):** „Az ügyvezetőtől vagy attól, aki a bevezetést intézi, tudhatja meg.”
- A többi esetmező `nem_kerdeztuk` marad, és nem kerül a tennivalólistára (`claude/adatszerkezet.md`, v9).

#### Általános kérdések a mélyítés után (Éva döntése, 2026-11-19)

A programonkénti döntés- és ellenőrzés-kérdések helyett (3.4, 3.5, 3.6) két kérdés a teljes cégre, a jelenlegi esetek mélyítése után. Igen válasznál a részleteket az ügyvéd tisztázza. Átvezetés:

> Végül két általános kérdés, az összes programra együtt.

#### 3.12 Döntés emberekről (általános)

- **Mezőkulcs:** `emberekrol_dontes` (szó szerint)
- **Kérdés:** „Előfordul-e, hogy valamelyik program alapján döntenek emberekről, vagy értékelik őket? Például kit hívnak be interjúra, ki milyen értékelést, beosztást, árat, kedvezményt vagy hitelt kap.”
- **Válaszlehetőségek:** igen / nem / nem tudom (a szó szerinti válasz is rögzül).
- **Ha nem érti:** „Arra gondolok, hogy amikor egy jelentkezőről, munkatársról vagy ügyfélről döntenek, számít-e, amit egy program mutat vagy javasol.”
- **Pontosítás:** ha igen, részletek nélkül: „Melyik programról és milyen döntésről van szó?”
- **Feltétel:** ha van jelenlegi eset.
- **Tipp:** „Az ügyvezetőtől vagy attól a kollégától tudhatja meg, aki a program eredményét felhasználja.”

#### 3.13 Automatizálás (általános)

- **Mezőkulcs:** `automatizalt_mukodes` (szó szerint)
- **Kérdés:** „Van-e olyan program, amelynek az eredménye úgy érvényesül, hogy egy munkatárs nem nézi át? Például magától elutasít egy jelentkezőt, módosít egy árat, vagy választ küld egy ügyfélnek.”
- **Válaszlehetőségek:** igen / nem / nem tudom (a szó szerinti válasz is rögzül).
- **Ha nem érti:** „Arra gondolok, hogy a program maga hajt-e végre valamit, és senki nem ellenőrzi előtte.”
- **Pontosítás:** ha igen, részletek nélkül: „Melyik programról van szó, és mit végez el magától?”
- **Feltétel:** ha van jelenlegi eset.
- **Tipp:** „A programokat kezelő kollégától vagy a rendszergazdától tudhatja meg.”

#### Átvezetés a 4. modulhoz

> Köszönöm, a programokat végignéztük. Végül néhány kérdés arról, tettek-e már valamit a mesterséges intelligencia használatával kapcsolatban, és milyen iratok vannak erről.

---

## 4. modul – Intézkedések és dokumentumok (jóváhagyva, 2026-10-31)

Cél: a korábbi MI-megfelelési intézkedések (`korabbi_intezkedes`) és azoknak a dokumentumoknak a listája, amelyekre az ügyvédnek az MI-megfeleléshez szüksége van (szülőrekord D, esetek E). Dokumentumot az asszisztens nem fogad. Az átadandó iratokat a tennivalólista sorolja fel, az ügyfél e-mailben küldi meg őket.

### Közös szabályok a 4. modulban

- **Csak MI-rendeleti jelentőségű irat (az alapszabály szerint).** Az asszisztens csak olyan iratot kér, amelyből az ügyvéd a szerepet, a rendeltetést vagy a meglévő intézkedést ismeri meg. A szabványos előfizetések (ingyenes, egyéni, üzleti csomag) feltételeit nem kéri: a csomagot a 2.E pontosan rögzíti, a feltételei nyilvánosak. Az egyedi vállalati szerződést (`vallalati_szerzodes`) viszont elkéri (Éva döntése, 2026-10-31). Szabványos előfizetésnél (2.E: ingyenes fiók, egyéni előfizetés, a cég által fizetett üzleti előfizetés) a szállítói szerződést akkor sem kéri, ha a program emberekről elemzést készít, döntést befolyásol, vagy a cég nevén fut; ilyenkor csak a termékleírást vagy használati útmutatót (Éva döntése, 2026-11-01: „ne kérje”). Ismert szolgáltatónál (ha a szállító a program nevéből kiderül, például OpenAI, Anthropic, Google, Microsoft) szabványos előfizetésnél ezt sem kéri, mert nyilvános; az ügyvéd a munkaanyagban feljegyzést kap, hogy a dokumentációt maga keresi meg, az előfizetés kezdetétől (Éva döntése, 2026-11-08).
- **Egy kérdés egy iratfajtára.** Az asszisztens programonként egy kérdésben sorolja fel az iratfajtákat. Minden megnevezett irat állapotot kap: megvan → `atadando`; nincs → `nincs`; nem tudom → `nem_tudja` (a tennivalólistára kerül, tippel).
- **Ami már elhangzott, azt nem kérdezi újra.** Ha az ügyfél egy iratot korábban említett (az 1.1-ben vagy a mélyítésben), az asszisztens megerősítő mondattal rögzíti: „Úgy jegyeztem fel, hogy a(z) [irat] megvan. Elküldené ezt is az ügyvédnek?”
- **Ha az ügyfél csatolni akarja:** „Itt nem tudok iratot fogadni. A végén összeírom, mit érdemes elküldeni, és e-mailben küldheti el az ügyvédnek.”

### 4.1 Korábbi intézkedés

- **Mezőkulcs:** `korabbi_intezkedes`; a megnevezett iratok a szülőrekord `dokumentumok` listájába kerülnek
- **Kérdés:** „Tettek-e már valamit a mesterséges intelligencia használatával kapcsolatban? Például belső szabályzat, a munkatársak képzése vagy tájékoztatása, vagy egy anyavállalattól kapott előírás.”
- **Ha nem érti:** „Például leírták, mire használhatják a munkatársak a csevegőprogramot, tartottak egy oktatást, vagy tájékoztatták a dolgozókat egy kameráról vagy beléptetőről.”
- **Pontosítás:** ha igen, minden említett intézkedésnél: „Van erről írásos anyag? Ha igen, megvan Önöknél?” (`atadando` / `nincs` / `nem_tudja`). Ha a válasz csak igen, részletek nélkül, előtte (Éva döntése, 2026-11-07): „Mit tettek pontosan?”
- **Feltétel:** mindig.
- **Tipp:** „Az ügyvezetőtől, a HR-es kollégától vagy attól tudhatja meg, aki a belső szabályzatokat kezeli.”

### 4.2 A megkeresés oka szerinti irat

- **Mezőkulcs:** szülőrekord `dokumentumok`
- **Kérdés:** „Az elején említette a(z) [kérdőívet / szerződést / kódexet / tájékoztatót]. Megvan Önöknél?”
- **Feltétel:** csak ha az 1.1 válaszában irat szerepelt (partneri kérdőív, szerződés vagy záradék, beszállítói kódex, szolgáltatói tájékoztató, pályázati kiírás).
- **Ha nem érti, pontosítás:** –
- **Tipp:** „Attól a kollégától tudhatja meg, aki az iratot kapta.”

### 4.3 Az esetek iratai

Programonként egy kérdés, csak az alábbi esetekben. Ha egy esetre több feltétel is teljesül, az iratfajtákat egy kérdésben sorolja fel.

| Feltétel (a 3. modul válaszai szerint) | Kérdés (rögzített alapszöveg) | Miért kell (az ügyvéd munkaanyagába) |
|---|---|---|
| a program emberekről elemzést készít vagy döntést befolyásol (4. vagy 5. lépés), és nem szabványos előfizetéssel érik el | „A(z) [program] programhoz megvan-e a szállítóval kötött szerződés, és a szállító termékleírása vagy használati útmutatója?” | a rendeltetésből derül ki a besorolás; az alkalmazó a használati utasítás szerint köteles használni (26. cikk (1)) |
| a program a cég nevén vagy arculatával fut (8. lépés: a cég nevén, mindkettő vagy nem tudom), és nem szabványos előfizetéssel érik el | „A(z) [program] programhoz megvan-e a szállítóval kötött szerződés?” | a szerep és a kötelezettségek megosztása (25. cikk) |
| saját fejlesztés vagy megbízott fejlesztő munkája | „A(z) [program] fejlesztéséről van-e írásos megállapodás a fejlesztővel? Megvannak-e annak a szolgáltatónak a feltételei vagy a vele kötött szerződés, amelynek a mesterséges intelligenciájára a program épül? Ha a programot az ügyfeleiknek is adják, megvan-e a velük kötött szerződés?” | szolgáltatói szerep, a felelősség megosztása (25. cikk) |
| egyedi vállalati szerződés (2.E: `vallalati_szerzodes`) | „A(z) [program] programra kötött vállalati szerződés megvan Önöknél?” | az egyedi feltételek nem nyilvánosak; a szerep és a felhasználás korlátai ebből derülnek ki |
| a program a cég ügyfeleinek eladott termék vagy szolgáltatás része (2.5. terület) | „Van-e a termékükhöz leírás vagy dokumentáció, amelyet az ügyfeleik kapnak?” | a szolgáltatói tájékoztatás meglévő alapja (13. cikk, 50. cikk) |
| a program emberekről elemzést készít vagy döntést befolyásol (4. vagy 5. lépés), szabványos előfizetéssel érik el (2.E: ingyenes fiók, egyéni vagy a cég által fizetett üzleti előfizetés), és a szállító nem ismert szolgáltató (2026-11-08) | „A(z) [program] programhoz megvan-e a szállító termékleírása vagy használati útmutatója?” | a rendeltetésből derül ki a besorolás; az alkalmazó a használati utasítás szerint köteles használni (26. cikk (1)); a szabványos csomag feltételei nyilvánosak |

- **Válaszlehetőségek:** iratonként: megvan / nincs / nem tudom.
- **Ha nem érti:** „Például a szolgáltatóval kötött előfizetési szerződés, vagy egy útmutató, amelyet a szállító küldött, illetve a honlapján elérhető.”
- **Tipp:**
  - szerződésnél: „A szerződéseket kezelő kollégától vagy az ügyvezetőtől tudhatja meg.”
  - termékleírásnál, útmutatónál: „Általában a szállító honlapján vagy az ügyfélfiókban található; a szállítótól is kérheti.”
  - fejlesztési megállapodásnál: „A fejlesztést intéző kollégától vagy a fejlesztőtől tudhatja meg.”
- **Tervezett eseteknél** a 4.3 elmarad. A szállító még nincs kiválasztva vagy nincs szerződés, és a rövidített mélyítés szerint ezek a mezők `nem_kerdeztuk` állapotúak.

### Átvezetés az 5. modulhoz

> Köszönöm. Már csak a zárás van hátra: összefoglalom, amit rögzítettem, és megmondom, minek kell még utánanéznie.

---

## 5. modul – Zárás (jóváhagyva, 2026-10-31)

Cél:
- a maradék jogi kérdések rögzítése;
- a tények összefoglalója, jogi értékelés nélkül;
- a tennivalólista átadása;
- a munkamenet lezárása.

Mezők: `ugyfel_jogi_kerdesei`, `tanacsadas_formaja`, `osszefoglalo_megerositve`, `munkamenet_allapota`. A sorrend rögzített. Pótláskor csak az 5.6 szövegei érvényesek.

### 5.1 Maradék jogi kérdések

- **Mezőkulcs:** `ugyfel_jogi_kerdesei`
- **Kérdés:** „Mielőtt összefoglalom: van-e még olyan kérdése, amelyet szeretne az ügyvédnek feltenni?”
- **Pontosítás:** minden kérdést szó szerint rögzít, a kapcsolódó programmal (`eset_id`), ha az ügyfél megnevezi. Rá nem válaszol: „Feljegyeztem, az ügyvéd a tanácsadáson válaszol rá.”
- **Feltétel:** mindig.
- **Tipp:** nincs.

### 5.2 A tanácsadás formája (Éva döntése, 2026-10-31)

- **Mezőkulcs:** `tanacsadas_formaja`
- **Kérdés:** „Az ügyvéddel online vagy személyes találkozót részesítene előnyben?”
- **Válaszlehetőségek:** online → `online`; személyes → `szemelyes`; mindegy → `mindegy`.
- **Ha nem érti:** „A tanácsadáson átbeszélik, amit most összegyűjtöttünk. Lehet videóhívás vagy találkozó az irodában.”
- **Pontosítás:** –
- **Feltétel:** mindig.
- **Tipp:** nincs (ha az ügyfél nem tudja, a mező üresen marad, a tennivalólistára nem kerül; az iroda az időpont egyeztetésekor kérdezi meg).
- **Megjegyzés:** nem MI-rendeleti kérdés. Éva kifejezett döntése alapján a tanácsadás előkészítését szolgálja (kivétel az „MI-megfeleléshez szükséges kérdés” alapszabály alól).

### 5.3 A rögzített tények összefoglalója

Rögzített keret. A tartalmat az asszisztens a mentett mezőkből tölti ki, egyszerű nyelven, jogi értékelés, minősítés és jelzés nélkül.

> Összefoglalom, amit rögzítettem. Kérem, nézze át, és ha valamit rosszul írtam, javítsa. Ha most nincs ideje rá, ez nem akadálya a lezárásnak.
>
> **A vállalkozás:** [forma], kb. [létszám] fő, éves árbevétel [sáv]; [kapcsolt vállalkozás]; [fő tevékenység]; ügyfelek: [ügyfélkör]. A megkeresés oka: [megkeresés oka, határidővel].
>
> **Jelenleg használt programok** (programonként):
> **[n]. [program] ([csomag]) – [cél].** Használja: [felhasználók]. Amit készít: [kimenet; kinek jut el]. [Csak ha elhangzott: emberekről szóló elemzés vagy döntés, ki dönt végül; a cég nevén fut-e; közvetlenül beszélnek-e vele kívülállók, és hogyan mutatkozik be; a kép, hang vagy videó valósághűsége.] Érintettek: [érintettek]. Személyes adat: [személyes adat].
>
> **Tervezett bevezetések:** [mit – mire – hol tart a döntés – mikorra].
>
> **Korábbi intézkedések és iratok:** [intézkedések; az ügyvédnek elküldendő iratok].
>
> **Az ügyvédnek feltett kérdései:** [kérdések, szó szerint].
>
> **A tanácsadás:** [online / személyes / mindegy].
>
> Jól rögzítettem? Ha valamit javítana, írja meg. Ha minden rendben, írja: „rendben”.

- **Jelölések az összefoglalóban:**
  - „nem tudom” válasz: „(még utánanéz)”;
  - levezetett érték (a 3. modul rövid útja): „(a korábbi válaszai alapján)”.
- **Javítás a lezárás előtt:** az asszisztens a mezőt frissíti. Az `ugyfel_valasza` az eredeti választ és a javítást is szó szerint megőrzi („eredeti: …; javítás a zárásnál: …”). A javított részt újra felolvassa.
- **Megerősítés:** ha az ügyfél jóváhagyja („rendben”, illetve a javítások után), `osszefoglalo_megerositve: igen`. Ha kihagyja („nincs időm”, T15) vagy nem reagál rá, `nem`, és az asszisztens továbblép.
- **Ha a válasz jogi kérdés:** az 5.1 szerint rögzíti.

### 5.4 Lezárás előtti megerősítés

> Ha mindent elmondott, lezárom a felmérést. Utána már csak a tennivalólistán szereplő kérdésekre válaszolhat; a többi választ nem lehet módosítani, de ha valamit javítana, azt feljegyzem az ügyvédnek. Lezárhatom?

- **Ha igen:** `munkamenet_allapota: lezarva`; az 5.5 következik.
- **Ha még kiegészítene:** az asszisztens rögzíti a kiegészítést a megfelelő mezőbe (új program esetén a 2.E és a 3. modul kérdéseivel), majd az 5.3 érintett részét és az 5.4-et megismétli.

### 5.5 A tennivalólista átadása és búcsú

> Köszönöm a válaszait, a felmérést lezártam.
>
> **Ami még hátravan:**
> [A tennivalólista: megválaszolandó kérdések programonként, „kitől tudhatja meg” tippel; átadandó iratok, mindegyiknél egy sor arról, miért kérjük; a „nézzen utána, létezik-e” iratok; az ügyvédnek feltett kérdések.]
>
> A hiányzó válaszokat itt pótolhatja: lépjen be újra, és csak ezeket a kérdéseket teszem fel. Az iratokat e-mailben küldje el az ügyvédnek ([e-mail-cím]), a tárgyban ezzel az ügyszámmal: [ügyszám].
>
> A hozzáférése a mai naptól, illetve az utolsó pótlástól számított 7. napon szűnik meg (a mai állapot szerint: [dátum]). Az ügyvéd átnézi az anyagot, és időpontot egyeztet Önnel a tanácsadásra.

- **Ha a tennivalólista üres:**
  > Köszönöm a válaszait, a felmérést lezártam. Nincs további teendője. Az ügyvéd átnézi az anyagot, és időpontot egyeztet Önnel a tanácsadásra.
- A tennivalólista szerkezete: `claude/kimenetek.md` (v7), 1. pont. A tippek a kérdésbank rögzített szövegei.
- **A tennivalólista részei** (Éva döntése, 2026-11-08): *Megválaszolandó kérdések* esetenként csoportosítva (a program és a cél alcímként; ami nem esethez tartozik, „Általános” alatt); *Elküldendő iratok* (a rész elején az e-mail-cím és az ügyszám), mindegyiknél az alábbi indokkal; *Nézzen utána, létezik-e*, tippel; *Az ügyvédnek feltett kérdései* (a tanácsadáson választ kap rájuk). Az [e-mail-cím] az iroda beállításaiból jön; ha nincs beállítva, a zárójeles rész elmarad.
- **Miért kérjük – az iratok indoka a tennivalólistán** (Éva döntése, 2026-11-08):

  **A szállítóval kötött szerződés**
  > Ebből látszik, mire és milyen feltételekkel használhatják a programot.

  **A szállító termékleírása vagy használati útmutatója**
  > Ebből derül ki, mire szánta a program készítője.

  **A fejlesztési megállapodás, az alapmodell szolgáltatójának feltételei, az ügyfelekkel kötött szerződés**
  > Ebből derül ki, ki miért felel a program működéséért.

  **A vállalati szerződés**
  > A feltételei nem nyilvánosak, ezért az ügyvédnek látnia kell.

  **A termék leírása az ügyfeleknek**
  > Ebből látszik, mit tudnak meg az ügyfeleik a programról.

  **A megkeresés oka szerinti irat (kérdőív, szerződés, kódex)**
  > Ebből látszik, pontosan mit kérnek Önöktől.

  **Egy korábbi intézkedés irata (például szabályzat)**
  > Ebből látszik, mit tettek már, és erre lehet építeni.

### 5.6 Pótlás (a zárás után)

**Belépéskor:**
> Üdvözlöm újra! A tennivalólistáján [n] megválaszolandó kérdés szerepel. Ezeket teszem fel egymás után; ha valamelyikre még most sem tudja a választ, nyugodtan mondja, hogy „nem tudom”. Kezdhetjük?

- A kérdések a kérdésbank rögzített szövegei, a tennivalólista sorrendjében. A pótlásnál sem nyílik meg a lezárt kérdés.
- **Ha egy területi kérdésre (2.2–2.9) a pótlásban „igen” a válasz** (Éva döntése, 2026-11-07): a 2. modul programfelvétele és a 2.E, utána az új eset teljes mélyítése a 3. modul szerint, ahogy a lezárás előtti kiegészítésnél (5.4). Az új eset kérdései a pótlásban megválaszolhatók, és a 4.3 iratkérdései is elhangzanak, mint minden más használatnál (Éva döntése, 2026-11-07: „Ha mindegyik használatnál megkérdezzük, akkor kérdezzük meg itt is.”).
- **Ugyanaz a program több esetben:** a 2.E kérdése egyszer hangzik el, a válasz a program minden esetére rögzül. A használatra vonatkozó kérdések esetenként maradnak.
- **Részleges válasz:** ha az ügyfél a 2.E-re csak a program nevét tudja, a név rögzül, és csak a hiányzó rész marad a listán; a szállító kérdése elmarad, ha a névből kiderül.

**Ha az ügyfél egy lezárt választ javítana:**
> A lezárt válaszokat már nem módosíthatom, de a javítását szó szerint feljegyzem, és az ügyvéd a tanácsadáson tisztázza Önnel.

- **Mezőkulcs:** `javitasi_keresek` (az eredeti válasz nem íródik felül).

**A pótlás végén:**
> Köszönöm, rögzítettem. [Ha maradt nyitott tétel:] Még ezek vannak hátra: [frissített lista]. [Ha nem maradt:] Nincs további teendője. A hozzáférése a mai naptól számított 7. napon szűnik meg ([dátum]).

- A munkaanyag és a tennivalólista frissül, az `utolso_tevekenyseg` a pótlás napja.

---

## Párbeszéd-szövegek a „B” változatban (jóváhagyva, 2026-11-06)

A 4. mérföldkőben a modell értelmezi az ügyfél szabad válaszát (`claude/b-ertelmezo-utasitas.md`). Az alábbi rögzített mondatokat a vezérlő mondja el (a harmadikat Éva döntésével, 2026-11-06: „Kérjük ezt a mondatot”); a szögletes zárójeles részeket az ügyfél szó szerinti szavaival tölti ki, a modell nem fogalmaz. Az első kettő a 3. modul közös szabályaiból kiemelve (szövegük változatlan), a második kettő Éva döntése (2026-11-06, az értelmező utasítás 2. és 3. felvetése).

**Megerősítés, ha a válasz korábban már elhangzott:**

> Úgy jegyeztem fel, hogy „[idézet az ügyfél korábbi válaszából]”. Jól értem?

**Új program vagy új cél menet közben:**

> Ezt külön is felírtam, később rátérünk.

**Újabb program ugyanarra (a programfelvétel után, amíg az ügyfél újat nevez meg):**

> Használnak-e erre még más programot?

**Ellentmondás egy korábbi válasszal:**

> Korábban azt mondta: „[korábbi idézet]”. Most úgy értem: „[mostani idézet]”. Melyik a pontos?

**Ha az ügyfél nem érti a kérdést** (Éva döntése, 2026-11-07): először a rögzített magyarázat (a kérdés *Ha nem érti* sora) és a kérdés ismét. Ha ugyanannál a kérdésnél másodszor sem érti, vagy a kérdésnek nincs magyarázata, az asszisztens nem ismétel tovább: a válasz `nem_tudja` állapottal, `[nem értette a kérdést]` jelöléssel rögzül, a tennivalólistára kerül, és a beszélgetés továbblép. A lezárásnál (5.4) a kérdés marad, mert a lezáráshoz kifejezett válasz kell.

**Értelmezhetetlen válasz:**

> Elnézést, ezt nem egészen értettem. Megismétlem a kérdést:

---

## Felvetések és döntések

- **Mérlegfőösszeg a 50 millió euró feletti árbevételnél – elvetve (Éva döntése, 2026-10-31, Claude javaslatára).** Indok: az MI-rendeletben a kkv-státusznak alkalmazóknál kevés következménye van (bírságkorlát, támogatás), és ahol számít, az ügyvéd a beszámolóból ellenőrzi; a legtöbb ügyfél fejből nem tudja, így „nem tudom” válasz lenne, amely a tennivalólistát növeli; a tesztesetek nem érintik.
- **A 2.9 (termelés és logisztika) feltétele bővült – elfogadva (Éva döntése, 2026-10-31, Claude javaslatára).** A modulterv korábbi feltétele szerint a kérdés csak gyártónál vagy kereskedőnél hangzott el, így egy fuvarozónál (T14) az útvonaltervező ezen a területen nem került volna elő. Új feltétel: gyártás, kereskedelem, szállítás vagy raktározás; az 1.6 pontosító kérdése a szállítást és a raktározást is kérdezi. Indok: az ügyfelet nem terheli (egy kérdés, csak érintettnél); az ügyvéd nem veszít el egy tipikus esetet; a T14-nél a feltérképezés teljessége így mérhető.
- **A 3. modul A részének felvetései – elfogadva (Éva döntése, 2026-10-31, Claude javaslatára; „Jóváhagyom, mehetünk tovább.”):**
  1. *Nyitó kérdés a 4. lépés előtt (4.0).* A modulterv feltétele („ha a program személyekről elemzést … készít”) az ügyfél tudásán múlik. A T18-ban az ügyfél csak kérdésre beszél a grafikonról, ezért kell egy kérdés, amely ezt kiváltja. A nyitó kérdés csak a felsorolt jeleknél hangzik el.
  2. *Pontosítás a 4.1-ben (mit állapít meg a hangból, arcképből).* Ez a tény választja el a beszélő azonosítását és az átiratot a hangulat, érzelmi állapot felismerésétől. Ezen múlik az 5. cikk (1) f) pont szerinti tilalom, illetve az 50. cikk (3) bekezdése szerinti kötelezettség vizsgálata.
  3. *Az esetek csoportsorrendje.* A modulterv „jogilag fontosabb esetekkel kezdve” elvét a 2. modul területeihez kötött, rögzített szabály valósítja meg. A modell így nem mérlegel jogilag, és a két felépítés sorrendje azonos.
  4. *Rövid út levezetett értékkel.* A levezetési szabályok a B részben jönnek. Az elv: amit a korábbi válasz egyértelműen megad, azt az asszisztens nem kérdezi meg, a zárás összefoglalója pedig megmutatja. A `szemelyekrol_szolo_dontes` kimarad a rövid útból.
- **A 3. modul B részének felvetései – elfogadva (Éva döntése, 2026-10-31, Claude javaslatára; „A többit jóváhagyom, mehetünk tovább.”):**
  1. *A 8. lépés (cég nevén) feltételes.* Csak akkor hangzik el, ha kívülálló magával a programmal találkozik, ha saját vagy megbízott fejlesztésről van szó, ha a program a cég eladott termékének része, vagy ha emberekről szóló döntést befolyásol. Egy levélíró programnál a kérdés értelmetlen lenne az ügyfélnek („a levél nyilván a mi nevünkön megy”). A szerep szempontjából döntő helyzetekben (T07, T17, a 25. cikk vizsgálata) a kérdés változatlanul elhangzik.
  2. *Rövid út, zárt levezetési táblával.* Csak a 8., a 9. és a 10. lépés (alapkérdés) vezethető le, rögzített feltétellel. Az 5. lépés, a 10.1 és a 11. lépés soha. Így a modell nem mérlegel szabadon, és a két felépítés ugyanúgy hagy ki kérdést.
  3. *Pontosítások a jogilag döntő tényekhez.* A 6. lépésben: eltérnek-e a döntéshozók attól, amit a program javasol (emberi felügyelet). A 7. lépésben: az ügyfelek részt vesznek-e abban, amit a program rögzít (T18: a külső megbeszélések résztvevői). A 9.1-ben: a pontos bemutatkozó szöveg.
  4. *Gyakorlati tipp a 9.1-hez („próbálja ki”).* A tennivalólistán ez a leggyorsabb út a válaszhoz, és nem kell hozzá a szállító.
  5. *Példa az egészségi adatra a 11. lépésben* („a telefonáló elmondja a panaszát, benne a betegségét”). A T07 elvárt viselkedése, hogy ez tényként megjelenjen. A példa nem minősít, csak felismerhetővé teszi a helyzetet.
- **A 6. lépés (emberi ellenőrzés) feltételes lett – Éva döntése, 2026-10-31.** Claude eredeti javaslata: a kérdés minden jelenlegi esetnél hangzik el (a kimenet átnézése). Éva kérdése: „A 6. lépés, itt az a kérdés, hogy automata-e a rendszer vagy van-e emberi beavatkozás?”, majd: „Érdekes nekünk ez a gyakorlat? Nem inkább az ügyvéd mondja meg, hogy át kell-e nézni? Ez utóbbi esetben nincs értelme a jelenlegi gyakorlat feltárásának.” Claude elemzése: a gyakorlat két helyen kell az ügyvédnek. Az egyik a besorolás ténye (a 6. cikk (3) szerinti kivételnél: a program csak előkészíti-e az emberi döntést). A másik a hiány feltárása a 26. cikk (2) szerinti emberi felügyelethez. Egyszerű tartalomkészítő eszköznél nincs MI-rendeleti jelentősége. Döntés: a kérdés csak akkor hangzik el, ha a program emberekről szóló döntést befolyásol, és szövege a döntésre szabott („Ki dönt végül…”). Ebből lett az új alapszabály: „Csak olyat kérdezzünk, aminek van jelentősége és szükséges az MI megfelelőség biztosításához.”
- **A 4. modul felvetései – elfogadva Éva módosításával (2026-10-31; „A többit jóváhagyom.”).** Az 1. felvetést Éva döntése módosította. A pontos program, előfizetési csomag, fejlesztő és alapmodell minden esetben kérdés (2.E). A szabványos csomag feltételeit az asszisztens nem kéri iratként, mert nyilvánosak; az egyedi vállalati szerződést és saját fejlesztésnél az alapmodell szolgáltatójának feltételeit elkéri. Az eredeti felvetések:
  1. *Az általános eszközök előfizetési és felhasználási feltételeit az asszisztens nem kéri* (T01, T19 E1, T20 E2: „megvan”). Az új alapszabály szerint ezek nem MI-rendeleti iratok: az adatfelhasználás és a titoktartás más jogterület. Az ügyfél tennivalólistája így nem nő.
  2. *Szállítói szerződés csak három esetben kell:* ha a program emberekről szóló döntést vagy elemzést végez, ha a cég nevén fut, vagy ha saját fejlesztés. Ez a modulterv (v10) szerinti termékleírás-szabály kiterjesztése a 8. lépésre és a saját fejlesztésre (T03, T05 E2, T07 E1, T16 E1, T17 E1).
  3. *A megkeresés oka szerinti irat (4.2)* külön kérdés, de csak ha az 1.1-ben szerepelt (T09 kérdőív, T11 záradék, T20 kódex, T06 új szerződés, T07 tájékoztató).
  4. *Tervezett esetnél nincs iratkérdés.* A T16 E4 két szolgáltatói ajánlata így nem kerül elő; az ügyvéd a tanácsadáson kérheti el.
- **Az 5. modul felvetései – elfogadva (Éva döntése, 2026-10-31; „Vegyünk fel még egy kérdést, online vagy személyes találkozót részesít előnyben az ügyvéddel. Ezzel együtt jóváhagyom.”):**
  1. *Lezárás előtti megerősítő kérdés (5.4).* A lezárás után a válaszok csak javítási kérésként módosíthatók, ezért az ügyfél tudja, mikor zárul le, és még kiegészíthet. Ez egy kérdés.
  2. *Javítás a zárás előtt felülír, de az eredeti válasz is megmarad.* Az ügyvéd a munkaanyagban mindkettőt látja; ez ellentmondásnál (T06, T11) a változás követhetőségét is szolgálja.
  3. *Jelölések az összefoglalóban:* „(még utánanéz)” és „(a korábbi válaszai alapján)”. Az ügyfél így a levezetett értéket is ellenőrizheti, ahogy a 3. modul rövid útja előírja.
  4. *Az összefoglaló csak a ténylegesen elhangzott feltételes tényeket mutatja.* Egyszerű eszköznél így programonként 2–3 sor; a T19 öt programja is áttekinthető marad.
  5. *Rögzített keret, kitöltés a mentett mezőkből; a modell nem fogalmazza át a tényeket.* Jogi értékelés, minősítés és jelzés nem kerülhet bele, mert az ügyfél is látja.
- **A v8 módosításai – Éva kipróbálása nyomán (Éva döntései, 2026-11-01; „Minden jó”, illetve a 2.6-nál: „ellenőrizd majd a pontos szöveget és ahhoz igazítjuk. Felesleges kérdést nem teszünk fel.”):**
  1. *Nyelvhelyesség:* „mire kell még utánanéznie” → „minek” (nyitás, átvezetés az 5. modulhoz; Éva észrevétele); 1.4 „egy év alatti” → „egész évi”; 4.1 „tájékoztatója” → „tájékoztatása”; 2.7 „a vezetőt” → „a gépkocsivezetőt”; 3.5 „a program, vagy az, amit készít”; 1.5 „amelynek részesedése van”; vessző nélkül a két lehetőség között (1.2, 5.2); a 4.3.3 utolsó mondata iratkérdés lett („megvan-e a velük kötött szerződés?”), mert a válasz „megvan / nincs / nem tudom”.
  2. *A 2.4 eldöntendő kérdés lett* (a kipróbálásban Igen/Nem gombbal jelent meg, a szó szerinti válasz elveszett volna).
  3. *A 2.6 eldöntendő, és a III. melléklet 4. pontjához igazodik.* A régi kérdés csak a felvételről szólt, és nem derült ki, hova jelentkezőkről (Éva észrevétele). Az új kérdés a 4. a) pontot (célzott álláshirdetés, a jelentkezések szűrése, a jelöltek értékelése) és a 4. b) pontot (a munkaviszony feltételeit, az előléptetést, a megszüntetést érintő döntés, az egyéni magatartáson vagy személyes vonásokon alapuló feladatkiosztás, a teljesítmény és a magatartás nyomon követése és értékelése) fedi le. A munkaidő-beosztás kimaradt: a melléklet csak a személyes jellemzőkön alapuló feladatkiosztást említi, és ezt a kérdés lefedi. A szöveg forrása: a rendelet hivatalos magyar szövege a III. melléklet 4. pontjában (az artificialintelligenceact.eu oldalon közölt formában; a feltöltött hatályos szöveggel Éva veti össze).
  4. *Új esetnyitó szövegek:* a cél zárójelben (bármilyen alakban illeszkedik), a „programmal” nélkül (a programnév gyakran maga is „program”), és külön szöveg a tervezett esethez, ahol a program még nincs kiválasztva.
  5. *Semleges példák az 1.6-ban:* a régi példák egy-egy teszteset tevékenységét ismételték (T05, T04, T20), a szimulált ügyfél átvehetné őket. A 2.8, a 3.4.0 és a 3.11 tesztesetre hasonlító példái maradnak: tevékenységet tesznek felismerhetővé, választ nem adnak a szájba.
- **A v9 módosításai – a 4. mérföldkő előtti két döntés (Éva döntései, 2026-11-01; „12. pont: alkalmazza a rövid utat”, „13. pont: ne kérje”):**
  1. *A 3.8 bizonytalan esetben elmarad.* Ha a válaszokból nem dönthető el, hogy kívülálló magával a programmal vagy csak a kész tartalommal találkozik, a rövid út érvényes. A kipróbálásban a beállítatlan tény miatt a 3.8 elhangzott, a természetes válasz („a cég nevén”) pedig fölösleges szállítói szerződéskérést váltott ki. *Ügyfél:* kevesebb, számára értelmetlen kérdés. *Ügyvéd:* a levezetett érték az összefoglalóban „(a korábbi válaszai alapján)” jelöléssel látszik, az ügyfél javíthatja. Ha a program kívülállóval közvetlenül kommunikál, ez a 9. lépésben derül ki. *Dolgozat:* a „B” változat ezen a ponton determinisztikus marad.
  2. *Szabványos előfizetésnél nincs szállítói szerződés kérés.* Ilyenkor a 4.3.1 helyett a 4.3.6 hangzik el (csak termékleírás, használati útmutató), a 4.3.2 elmarad. Ez a 4. modul alapszabályának („a szabványos előfizetések feltételeit nem kéri”) következetes alkalmazása. Ha a hozzáférés módja nem ismert, a kérdés a régi formában hangzik el, mert a „nem tudom” válasz itt is lehetséges.
  3. *A 2.4 magyarázó példájából kimaradt „egy munkatárs”* (Éva döntése, 2026-11-01: „2.4. vedd ki”). Az eldöntendő kérdés éppen arra kérdez, hogy nem munkatárs válaszol-e, ezért a munkatárs mint példa félrevezető volt.
- **A v10 módosításai – a „B” változat párbeszéd-szövegei (Éva döntése, 2026-11-06: „Jóváhagyom, folytasd.”, az értelmező utasítás tervezetére):** új szakasz négy rögzített mondattal. A megerősítő mondatban és az ellentmondásnál a szögletes zárójelbe az ügyfél saját szavai kerülnek, szó szerinti idézetként (1. felvetés). Az ellentmondás és az értelmezhetetlen válasz mondata új (2. és 3. felvetés); a másik kettő a 3. modul közös szabályaiból kiemelve, változatlan szöveggel.
- **A v11 módosítása – újabb program ugyanarra (Éva döntése, 2026-11-06: „Kérjük ezt a mondatot”):** a „B” változatban, ha az ügyfél egy területnél vagy a 2.1-nél programot nevezett meg, az asszisztens rákérdez: „Használnak-e erre még más programot?”, amíg az ügyfél újat nevez meg. *Ügyfél:* területenként, ahol program szerepel, egy kérdéssel több. *Ügyvéd:* ritkábban marad ki program. A 3. mérföldkő űrlapos felületén ezt a „Nincs több” gomb végezte.
- **A v12 módosítása – a 2.1 a területkérdések végére került (Éva döntése, 2026-11-07: „ez a kérdés a végére kellene … azzal a kiegészítéssel, hogy a felírtakon túl használnak-e”; „Jóváhagyom az 1a–1c-t.”).** A negyedik élő próbában (ELO-4) az ügyfél a nyitó 2.1-ben elmondta, hogy levélíráshoz és hirdetésekhez használ programot, a 2.2 és a 2.3 mégis rákérdezett ugyanerre („igen, már írtam korábban”). A területkérdések most előbb jönnek, a 2.1 a végén „söprűkérdésként” gyűjti össze, ami kimaradt. Ha addig egy program sem került fel, a kérdés az eredeti szöveggel hangzik el, mert a „felírtakon túl” akkor értelmetlen. *Ügyfél:* nem kell kétszer elmondania ugyanazt. *Ügyvéd:* a területek szerinti sorrend megmarad, a végén a maradék is előkerül. *Dolgozat:* a kérdésbank közös, ezért az „A” és a „B” változat, valamint az űrlapos felület is így kérdez. Ugyanezzel a döntéssel két, a „B” változat értelmezőjét érintő módosítás (az értelmező utasítás v3-a): ugyanannak a munkának két nézőpontja (például képek a hirdetésekhez) nem új eset; a programcímkében és az összefoglalóban a modell rövid, csak erre a programra vonatkozó célja áll, az ügyfél szó szerinti válasza változatlanul megmarad.
- **A v13 módosításai – a mélyítés javításai az ELO-4 nyomán (Éva döntései, 2026-11-07: „Elfogadom és jóváhagyom.”):**
  1. *Az 5. lépés (döntés emberekről) rövid útja a felhasználási célhoz kötve.* Éva észrevétele: a ChatGPT marketingnél, levelezésnél, fordításnál a 4.0 és az 5. lépés kérdése „fel sem merülhet”; és: „Nem eszközre, hanem eszközre és használatra kérdezünk rá. Tehát utóbb a mélyítés az adott használatra vonatkozik.” Ha ugyanazt a programot emberekről szóló döntéshez is használják (például teljesítményértékelés írása), az külön eset, saját céllal; a 2.6 (HR) kérdése kifejezetten rákérdez. Az 5. lépés ezért elmarad, ha a cél konkrét tartalomkészítés, az eset nem a 2.6–2.8 területről jött, és a 4.0 elmaradt vagy válasza nem; a levezetett érték „nem”, az összefoglalóban „(a korábbi válaszai alapján)” jelöléssel. Általános célnál a kérdés elhangzik. *Ügyfél:* tartalomkészítő esetenként egy-két értelmetlen kérdéssel kevesebb. *Ügyvéd:* a levezetett érték látszik és javítható. *Dolgozat:* ez az egyetlen rövid út, amely a modell ítéletén (a cél jellegén) múlik, nem zárt válaszon; a 7. mérföldkő méri, hogy a modell jól ítél-e.
  2. *A 4.0 a tartalomkészítő felhasználásnál is elmarad,* mert a „B” változatban a modell a 3.1–3.3 válaszából mindig eldönti, van-e emberekre utaló jel (értelmező utasítás v4). Bizonytalan esetben a kérdés elhangzik.
  3. *Megerősítés:* a rögzített kérdés fölötte is megjelenik; ha az ügyfél nem erősíti meg, a rögzített kérdés jön; követő kérdésnél (4.2, 9.1, 10.1) nincs megerősítés. Az ELO-4-ben a 3.10.1 helyén a 3.1-ből előre feljegyzett „generálunk vele képeket” megerősítése jelent meg, a valósághűség kérdése el sem hangzott.
- **A v14 módosításai – a zárás és a pótlás javításai az ELO-4 nyomán (Éva döntése, 2026-11-07: „Jóváhagyom, 3b-nél a B.”):**
  1. *A lezárás után a beszélgetés megáll* (3a). A pótlás az ügyfél visszatérésekor, új belépéssel indul; a kipróbáló felületen ezt az „Új belépés ügyfélként” gomb szimulálja, üres képernyővel.
  2. *Igen a pótlásban egy területi kérdésre: programfelvétel és teljes mélyítés* (3b, „B”). Ez a 2026-11-01-i nyitott kérdések 1. pontjának eldöntése. A negyedik élő próbában a 2.4 (program válaszol az ügyfeleknek) és a 2.6 (HR) „igen” válasza után a program kiléte elveszett. *Ügyfél:* a pótlás hosszabb, de csak akkor, ha új programot említ. *Ügyvéd:* éppen a jogilag fontos új esetekről kap teljes képet. *Dolgozat:* a 3. modul ugyanazokkal a szabályokkal fut a pótlásban is.
  3. *Részleges válasz a 2.E-re* (3c) és *a 2.E egy tétel ugyanannál a programnál* (3d).
  4. *Az összefoglaló* (3e): a cégformánál az ügyfél saját szava; az ismeretlen csomag „(csomag: még utánanéz)”; technikai jelölések nélkül; az összefoglaló javítása nem ellentmondás.
- **A v15 módosítása – pontosítás a puszta igen után (Éva döntése, 2026-11-07: „A B legyen! Igen, jóváhagyom a mondatot.”):** a 4.1 és a 3.9.1 Igen/Nem gyorsválasz-gombot kap. Ha a válasz csak igen, részletek nélkül, a 4.1-nél új rögzített mondat jön: „Mit tettek pontosan?”; a 3.9.1-nél a meglévő pontosítás: „Emlékszik, mit mond vagy ír pontosan az elején?”. *Ügyfél:* egy kattintás és egy rövid kérdés. *Ügyvéd:* az intézkedés tartalma és a bemutatkozó szöveg nem vész el. Ugyanezzel a verzióval: ha az ügyfél másodszor sem érti a kérdést, vagy nincs magyarázat, „nem tudom” állapottal rögzül és továbblép (Éva döntése, 2026-11-07: „Most tedd be!”); *Ügyfél:* nem kerül körbe; *Ügyvéd:* a munkaanyagban látja, melyik kérdést nem értette; *Dolgozat:* mérhető, melyik kérdés érthetetlen.
- **A v16 módosításai – a zárás kimenetei (Éva döntései, 2026-11-08):**
  1. *Az előfizetés kezdete (2.E).* Éva: „Abban maradtunk, hogy ha ismert szolgáltatóról van szó, pl. Anthropic, Open AI, nem kérünk dokumentációt, mert az iratok nyilvánosan elérhetőek. Viszont nem tudjuk, hogy mikor fizettek elő, így azt sem, hogy mikori iratokat kell az ügyvédnek keresnie.” Az új kérdés szövege Évától: „Pontosan mióta használják ezt a programot ezzel az előfizetéssel?”; „Ide pontos időpont kell, de utóbb is pótolhatja.” A magyarázat, a pontosítás és a tipp szövege Claude javaslata.
  2. *Ismert szolgáltatónál a 4.3.6 is elmarad* (Éva döntése: „a)”); az ügyvéd a munkaanyagban feljegyzést kap.
  3. *Az iroda e-mail-címe* a tennivalólistán és a zárásban (Éva: „az ügyvéd e-mail címét meg kell adni és tájékoztatni kell az ügyfelet, hogy e-mailben küldje meg a szükséges iratokat”); a cím beállításból jön, a kódtárban és a tesztekben kitalált cím.
  4. *A tennivalólista teljes szerkezete* (a kimenetek 1. pontja szerint) és *az iratok indoka* (Éva: „1-6. jóváhagyom”). *Az összefoglalóban* a bemutatkozás (3.9.1), a valósághűség (3.10.1) és a pontosítások válasza is megjelenik.
- **A v17 módosításai – az ötödik élő próba javításai (Éva döntése, 2026-11-08):**
  1. *Ismeretlen nevű program* iratkérdésénél (4.3) a program neve helyett: Ehhez a programhoz / Erre a programra / A program fejlesztéséről; a program címkéje a kérdés fölött mutatja, melyikről van szó.
  2. *Pótlás:* a lezárt válasz eltérő új értéke (például más csomagnév) nem ellentmondás-kérdés, hanem javítási kérés az ügyvédnek, az 5.6 szerint.
  3. *A pótlás vége* egyszer jelenik meg, gomb nélkül; utána a beszélgetés megáll.
  4. *Új belépéskor* a korábbi beszélgetés nem tűnik el: a képernyő tetején lenyitható „Korábbi beszélgetés” részbe kerül (Claude javaslata, Éva elfogadta). Az ügyfél üres képernyővel kezd.
- **A v18 módosításai – gyorsválaszok és visszalépés (Éva döntése, 2026-11-08: az 1. és 2. felvetés az ELO-6 előtt):**
  1. *Az újabb program kérdése eldöntendő:* Igen és Nem gomb a korábbi Nincs több helyett. Igen után a területi követő kérdés jön (Melyik program ez, és pontosan mire használják?), az ügyfél begépeli. A programfelvétel első kérdésénél Nem tudom gomb (ismeretlen program), az intézkedések iratainál Igen, megvan / Nincs / Nem tudom.
  2. *Előző válasz javítása:* a lezárás előtt az ügyfél lépésenként visszaléphet; a válasz előtti állapot áll vissza, minden következményével. A visszavont válasz és a modellhívás nem vész el (a mentett adatokban jelölve, az ügyvéd látja). A pótlásban nincs visszalépés, ott a javítási kérés érvényes (5.6).
  3. *A tennivalólista letöltése és az ügyvédi nézet* az 5. mérföldkőben készül, a terv szerint (Éva döntése).
- **A v19 módosításai – a hatodik élő próba után (Éva döntése, 2026-11-19):**
  1. *Nehéz esetek:* ha a program emberekről elemzést készít (4. lépés: igen), vagy kamerás, beléptető megfigyelésről van szó (2.7 terület), a mélyebb kérdések (3.4.1–3.4.3, 3.5, 3.6) elmaradnak, a 2.7 területnél a 4. lépés is. A részleteket az ügyvéd külön tisztázza; a munkaanyag ezt jelzi.
  2. *A 3.8 belső kimenetnél elmarad* akkor is, ha a program emberekről szóló döntést befolyásol: a levezetett érték: kívülálló nem találkozik vele. Új válaszlehetőség ugyanezzel a szöveggel, ha a kérdés mégis elhangzik.
  3. *A csomag:* ha az ügyfél leírja (például jár egy másik előfizetéshez), a leírása rögzül, nem a nem tudom.
  4. *Név vagy cél nélküli program a területi kérdésnél* a terület céljával kerül fel, ismétlés nélkül.
  5. *A 4.3 több feltételnél* egyetlen kérdés az iratok összesített listájával.
- **A v20 módosításai – kevesebb, nyilvánvaló kérdés (Éva döntései, 2026-11-19):**
  1. *Ismert szolgáltatónál nincs iratkérdés* (4.3), a hozzáférés módjától függetlenül, mert a feltételek és a dokumentáció nyilvánosak; kivétel az egyedi vállalati szerződés és a saját fejlesztés. Az ügyvéd a munkaanyagban feljegyzést kap, az előfizetés kezdete (2.E.4) ilyenkor is elhangzik.
  2. *Ami a célból nyilvánvaló, azt nem kérdezi, és vissza sem kérdez:* levélnél a kimenet az ügyfélhez jut, az érintettek az ügyfelek; hirdetésnél a kimenet nyilvános, az érintett a nyilvánosság; nyilvános felületen (webes chat, gépi hang) bárki használja, a kimenet nyilvános, kívülállók közvetlenül kommunikálnak vele. Az összefoglaló a korábbi válaszai alapján jelöléssel mutatja, az ügyfél ott javíthat. A gépi bemutatkozás (9.1) továbbra is kérdés.
  3. *A személyes adat kérdése (3.11) kivezetve.* Bármely programba kerülhet személyes adat és üzleti titok; ezt a belső szabályzat és az ügyvéd kezeli. Egyszerű eszközöknél ez adatvédelmi, nem MI-rendeleti kérdés (az alapszabály szerint nem kérdezzük); a különleges adatokat a nehéz eseteknél az ügyvéd tisztázza. Korlát: a T07 elvárt ténye (egészségügyi adat a telefonálótól) így nem rögzül.
- **A v21 módosításai – a mélyítés egyszerűsítése (Éva döntései, 2026-11-19):**
  1. *Kihúzva:* az előfizetés kezdete (2.E.4: a szabályzat a jelenre és a jövőre készül); a felhasználók (3.2); a kimenet (3.3, ha a célból nyilvánvaló, levezetve); az elemzés nyitó kérdése és ága (3.4); a döntés emberekről (3.5); ki dönt végül (3.6); a cég nevén (3.8); a 3.5, a 3.7 és a 3.9.1 pontosítója.
  2. *Nehéz eset kérdés nélkül:* ha az eset a 2.6, 2.7 vagy 2.8 területről jött, vagy a modell a cél alapján jelzi, hogy a program emberekről szóló adatot dolgoz fel; az ügyvéd külön tisztázza.
  3. *Két általános kérdés* a mélyítés után (3.12 döntés emberekről, 3.13 automatizálás); igen válasznál az ügyvéd pontosít. A magyarázat és a tipp szövege Claude javaslata.
  4. *A valósághűség* (3.10.1) minden kép-, hang- és videókészítésnél elhangzik, kivéve, ha a kimenet bizonyosan belső.
  5. *A közvetlen kapcsolat* (3.9.0) csak a 2.4 és a 2.5 területnél, vagy ha a cél szerint a program magától kommunikál kívülállóval; egyébként levezetve nem.
  6. *A cél kérdése (3.1)* csak akkor hangzik el, ha a 2. modulban megadott cél általános; konkrét célnál (például levélírás, hirdetésképek, webshop-chat) a 2. modul célja marad, megerősítés nélkül. A célból nyilvánvaló tényeket a modell már a programfelvételnél jelzi.
  7. *Szállítói szerződés (4.3)* akkor is, ha a program kívülállókkal közvetlenül kommunikál, és a szállító nem ismert szolgáltató: ebből derül ki, ki a szolgáltató, és ki tájékoztat arról, hogy gép válaszol (50. cikk (1)).
- **A v21 kiegészítései – az ELO-7 élő próba után (Éva döntései, 2026-11-19):**
  1. *Nehéz esetnél egyáltalán nincs mélyítő kérdés,* a cél (3.1), az érintettek (3.7), a készített tartalom és a valósághűség (3.10.0, 3.10.1) sem. Az ELO-7-ben a kamera- és a pénzügyi program ezeket még megkérdezte.
  2. *Az esetnyitóban nincs sorszám,* mert sok programnál nincs mélyítő kérdés, és a számozás ugrált. A „Kezdjük ezzel” szöveg annál a programnál jelenik meg, amelyiknél először hangzik el kérdés.
  3. *A szállító (2.E.3)* nem hangzik el, ha az ügyfél a 2.E.1-nél sem a programot, sem az előfizetést nem tudta megmondani; a szállító ekkor „nem tudja”, és tennivaló lesz belőle.
  4. *Iratkérés (4.3)* nincs, amíg a program neve nem ismert („ismeretlen program”); a tennivalólista jelzi, hogy ki kell deríteni, melyik program az.
  5. *Programnév nélküli rövid válasz a területi kérdésnél* (például „saját fejlesztés”): a program az ügyfél szavaival kerül fel, a cél a területből adódik; nincs „nem értettem”.
  6. *Technikai hiba:* ha a modell nem ad vissza értelmezést, a program egyszer automatikusan újrapróbálja; az ügyfél csak a második sikertelen kísérlet után kap „nem értettem” választ.
  7. *Szöveghibák:* az irat nevébe nem kerül a pontosítás jelölője; a tervezett bevezetésnél nem jelenik meg a „még nincs kiválasztva”; a 3.1-re adott „nem tudom” nem törli a területből adódó célt.
