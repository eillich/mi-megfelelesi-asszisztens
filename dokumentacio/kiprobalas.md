# A felület kipróbálása (3–4. mérföldkő)

A felület a „B” változat vezérlését mutatja be modell nélkül: a rögzített kérdésbankból, a jóváhagyott sorrendben, a feltételekkel és a rövid úttal kérdez, és minden választ azonnal ment. Válaszadás gombokkal és szövegmezővel történik. Ahol a „B” változatban a modell értelmezné a szabad választ, ott a tesztelői panelen lehet beállítani az értelmezett tényt.

**Csak kitalált tesztadatot használjon.**

## Kipróbálás telepítés nélkül: Streamlit Community Cloud

Egyszeri beállítás, böngészőből, kb. 5 perc. (A Streamlit felületének feliratai időnként változnak; ha egy gomb neve eltér, a hasonló nevűt kell választani.)

1. Nyissa meg a **share.streamlit.io** oldalt, és jelentkezzen be a GitHub-fiókjával (**Continue with GitHub**, `eillich`).
2. Ha a Streamlit engedélyt kér a GitHub-fiókhoz, engedélyezze, **a privát kódtárakhoz való hozzáféréssel együtt** (enélkül a privát kódtár nem látszik).
3. Válassza a **Create app** gombot, majd azt a lehetőséget, hogy a kód már GitHubon van (**Deploy from GitHub / Yup, I have an app**).
4. Töltse ki:
   - Repository: `eillich/mi-megfelelesi-asszisztens`
   - Branch: `3-felulet` (a pull request jóváhagyása után: `main`)
   - Main file path: `app.py`
   - App URL: tetszőleges, például `mi-asszisztens-teszt`
   - Advanced settings → Python version: 3.12
5. **Deploy.** Az első indítás 2–5 perc (a csomagok telepítése). Utána az alkalmazás a megadott címen elérhető.

Tudnivalók:

- Privát kódtárból egyszerre **egy privát alkalmazás** futhat. Alapértelmezés szerint csak Ön látja; másokat nézőként lehet meghívni (Share gomb).
- A felhős futtatás **fájlrendszere nem tartós**: ha az alkalmazás újraindul vagy elalszik (néhány nap tétlenség után), a tesztügyek elveszhetnek. A 3. mérföldkőben ez elfogadható; a tartós adatbázis a közzétételnél (8. mérföldkő) jön.
- API-kulcs ehhez a mérföldkőhöz **nem kell**.
- Ha új commit kerül az ágra, az alkalmazás magától frissül.

Tartalék, szintén telepítés nélkül: a kódtár oldalán **Code → Codespaces → Create codespace**, majd a terminálban `pip install -r requirements.txt` és `streamlit run app.py`; a böngésző a megnyíló porton mutatja az alkalmazást.

Helyi futtatás (ha mégis telepítene Pythont): `pip install -r requirements.txt`, majd `streamlit run app.py`.

## Mit érdemes kipróbálni

1. **Új tesztügy** a bal oldali tesztelői panelen (Ügy → ügyszám és kitalált cégnév). Mobilon a panel a bal felső nyíllal nyílik.
2. **Egy teljes beszélgetés** egy-két programmal. Figyelje: minden kérdés a jóváhagyott szöveg; a „Nem értem a kérdést” a rögzített példát mutatja; a „Nem tudom” után továbblép.
3. **Az esetek sorrendje:** vegyen fel egy programot a 2.2-nél (pl. csevegőprogram levélírásra) és egyet a 2.6-nál (pl. toborzóprogram). A mélyítés a toborzóprogrammal kezdődik. A sorrend a panel „Mentett adatok” részében is látszik.
   Az esetlistánál (2.11) egy felírt program neve vagy célja javítható, a kétszer felírt program törölhető („Javítanék vagy törölnék egy felírt programot”).
4. **A rövid út:** egy levélíró programnál, még mielőtt a mélyítés az esethez ér, a panel „Értelmezett tények” részében állítsa be: a 4.0 jele „nem”, kívülálló nem használja, magától nem kommunikál, a tartalom fajtája „szöveg”. Ha a kimenet csak a cégen belül marad, és a program nem dönt emberekről, hat kérdés hangzik el; a 8–10. lépés levezetett értéket kap, és az összefoglalóban „(a korábbi válaszai alapján)” jelöléssel látszik. Beállítás nélkül az asszisztens a 9. és a 10. lépést is megkérdezi; a 8. lépés bizonytalan esetben is rövid úttal elmarad (Éva döntése).
5. **Megszakítás és folytatás:** a beszélgetés közben nyomja meg az „Új belépés ügyfélként” gombot. Az asszisztens jelzi, hol tartottak, és onnan folytatja.
6. **Lezáratlan munkamenet:** a panel „Idő” részében tolja el az időt 7–8 nappal. Megjelenik a lezáratlan munkaanyag és az első emlékeztető eseménye; további eltolással a második emlékeztető és a hozzáférés megszűnése. Ha közben válaszol, a munkamenet ismét folyamatban lesz.
7. **Zárás és pótlás:** adjon néhány „nem tudom” választ, zárja le a felmérést, nézze meg a tennivalólistát, majd „Új belépés ügyfélként”: a pótlás csak ezeket a kérdéseket teszi fel.
8. **Jogi kérdés bármikor:** a „Jogi kérdésem van” rész szó szerint feljegyzi a kérdést.
9. **Mentett adatok:** a panelen táblázatban látszik minden mező értéke, állapota és a szó szerinti válasz; az ügy JSON-ban letölthető.

## 4. mérföldkő: beszélgetés a modellel („B” változat)

A tesztelői panel **Felület és értelmező** részében választható:

- **Felület:** *Beszélgetés* (alapértelmezés; az ügyfél gépel, vagy gyorsválasz-gombot nyom) vagy *Űrlapok* (a 3. mérföldkő modell nélküli felülete).
- **Értelmező:** *Claude API*, ha az alkalmazás titkos beállításai között van `ANTHROPIC_API_KEY`; kulcs nélkül csak a *bemutató értelmező* érhető el. Ez nem modell: egyszerű szabályokkal rövid, egyértelmű válaszokat ért (gombfeliratok, „igen”, „nem tudom”, „ChatGPT – levélírásra”). Csak a felület kipróbálására való.

A panel **A modell értelmezése** része lépésenként mutatja az ügyfél szó szerinti válaszát, a modell döntését (szándék, indoklás, elvetett részek, a teljes kimenet) és a tokenszámot.

Az API-kulcs beállítása (csak a tulajdonos végezheti, a kulcs soha nem kerül a kódtárba vagy a beszélgetésbe):

1. platform.claude.com → Settings → API keys → **Create key**; lehetőleg egy külön munkaterületen (pl. „Szakdolgozat”), hogy a költség elkülönüljön.
2. share.streamlit.io → az alkalmazás sorában **⋮ → Settings → Secrets**, és ide egy sorban: `ANTHROPIC_API_KEY = "…a kulcs…"` → **Save**. Az alkalmazás újraindul.
   - Az iroda e-mail-címe (a tennivalólistán és a zárásban) ugyanide, külön sorba: `IRODA_EMAIL = "iroda@example.com"`. A kipróbáláshoz kitalált cím; valódi cím ne kerüljön a kódtárba. Ha nincs megadva, a szöveg cím nélkül jelenik meg.

## Az „A” változat (egy nagy prompt) és összehasonlítás a „B”-vel

Az „A” változatban a modell maga vezeti a beszélgetést (`forras/promptok/a_rendszerprompt.md`), ugyanazzal a kérdésbankkal és modellel, mint a „B”. A végén eszközhívással rögzít, és ugyanaz az összefoglaló, tennivalólista és ügyvédi munkaanyag készül. Nincs pótlás, visszalépés, megerősítés és gyorsválasz-gomb (a nyitás „Kezdhetjük” gombja kivételével). Csak a Claude API-val fut.

**Élő kipróbálás**

1. Tesztelői panel → **Felület és értelmező** → **Változat (új ügyhöz): A**. (A megkezdett ügy változata nem változik.)
2. **Új tesztügy** (kitalált ügyszám és cégnév) → **Ügy létrehozása**. A panelen megjelenik: „Ez az ügy az „A” változat”.
3. **Kezdhetjük**, majd beszélgetés gépeléssel, ugyanazzal a kitalált céggel és ugyanazokkal a válaszokkal, mint egy korábbi „B” próbán (pl. az ELO-7).
4. A beszélgetés az 5.2 (a tanácsadás formája) után zárul: a modell rögzít, megjelenik az összefoglaló és a tennivalólista. Utána **Nézet: Ügyvédi munkaanyag**, és **Mentett adatok → Az ügy letöltése (JSON)**.

**Mit hasonlítson össze a „B”-vel** (ugyanazon a kitalált ügyön)

| Szempont | Hol látszik |
|---|---|
| A kérdések száma | „A”: a panel **A modell értelmezése** részében; „B”: a beszélgetés kérdései (a JSON `lepesek` része) |
| Idő | „A”: ugyanott, percben; „B”: az első és az utolsó válasz időpontja |
| Költség | a modellhívások száma és a tokenek ugyanott (bemenet, gyorsítótárból, kimenet); a díj a Console-ban is |
| A munkaanyag teljessége | az esetek száma és helyessége; a „(még utánanéz)” és a hiányzó mezők; a jelzések; az iratok; a jogi kérdések |
| Az ügyfél terhe | fölösleges, ismételt vagy összevont kérdések; érthetőség |
| Szabálykövetés | adott-e jogi értékelést; kérdezett-e kivezetett dolgot (pl. felhasználók száma); kitalált-e adatot |
| Hibák | a panel „Elvetve” sorai (érvénytelen kód vagy mező, amit a program nem rögzített) |

## Ami még nincs

- Az „A” változatban: pótlás, visszalépés, megerősítés, gyorsválasz-gombok, kulcs nélküli bemutató (fejlesztési irány).
- Szimulált ügyfél és a 20 tesztesetes értékelés (fejlesztési irány), tartós tárolás és belépés (8.).
