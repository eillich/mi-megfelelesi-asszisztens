"""Az asszisztens kipróbálható felülete: a „B” változat vezérlése.

Indítás:  streamlit run app.py

Két felület (a tesztelői panelen választható):
- Beszélgetés (4. mérföldkő): az ügyfél gépel vagy gyorsválasz-gombot nyom; a választ a modell értelmezi
  (Claude API, ha a titkos beállításokban van `ANTHROPIC_API_KEY`), kulcs nélkül egy szabályalapú bemutató
  értelmező. Az ügyfélnek szóló minden mondat a kérdésbankból jön.
- Űrlapok (3. mérföldkő): modell nélkül, a válaszlehetőségek űrlapon.
- „A” változat (a panelen új ügyhöz választható): egy nagy prompt, a modell maga vezeti a beszélgetést, a végén
  eszközhívással rögzít (`asszisztens/a_valtozat.py`); csak a Claude API-val.

- Főoldal: amit az ügyfél lát. Minden kérdés a jóváhagyott kérdésbankból jön; a válaszlehetőségek
  gombok, „Nem tudom” és „Nem értem a kérdést” mindig van; minden válasz azonnal mentődik.
- Oldalsáv: tesztelői panel (a valódi ügyfél nem látná): az ügy kiválasztása, az értelmezett
  tények (amelyeket a 4. mérföldkőben a modell tölt ki), az idő előretekerése, a mentett adatok.

Csak kitalált tesztadattal használható.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

from asszisztens.a2_valtozat import A2Beszelgetes, AnthropicA2Beszelgeto
from asszisztens.a2_valtozat import statisztika as a2_statisztika
from asszisztens.a_valtozat import ABeszelgetes, AnthropicBeszelgeto, statisztika, tennivalolista
from asszisztens.adatmodell import ESET_MEZOK, VALLALKOZAS_MEZOK
from asszisztens.bemutato_ertelmezo import bemutato_kliens
from asszisztens.docx_kimenet import DOCX_MIME, markdown_docx
from asszisztens.beszelgetes import Beszelgetes
from asszisztens.ertelmezo import MODELL, AnthropicKliens, Ertelmezo
from asszisztens.munkaanyag import munkaanyag
from asszisztens.munkamenet import LezartKerdes, Munkamenetkezelo, NincsHozzaferes
from asszisztens.tarolo import JsonTarolo
from asszisztens.vezerlo import (
    CIMKEK,
    IRAT_VALASZOK,
    TENYEK,
    Lepes,
    Valasz,
    Vezerlo,
    cimke,
    magyar_datum,
)

ADATMAPPA = Path(os.environ.get("ASSZISZTENS_ADATMAPPA", Path(__file__).resolve().parent / "adatok"))
IDOZONA = ZoneInfo("Europe/Budapest")
NINCS = "– nincs beállítva –"
CSOPORTOK = {1: "emberekről szóló elemzés vagy döntés", 2: "kívülállóhoz jut el", 3: "egyéb", 4: "tervezett"}
ESEMENYEK = {"lezaratlan_munkaanyag_es_elso_emlekezteto": "lezáratlan munkaanyag és első emlékeztető",
             "masodik_emlekezteto": "második emlékeztető", "hozzaferes_megszunt": "a hozzáférés megszűnt"}

st.set_page_config(page_title="MI-megfelelési asszisztens", page_icon="⚖️", layout="centered")


# --- állapot -----------------------------------------------------------------------------

def beallitas(nev: str) -> str | None:
    """Beállítás a Streamlit titkos beállításaiból vagy környezeti változóból (nem a kódban)."""
    try:
        ertek = st.secrets.get(nev)
    except Exception:  # nincs secrets.toml
        ertek = None
    return ertek or os.environ.get(nev) or None


@st.cache_resource
def rendszer() -> tuple[Munkamenetkezelo, Vezerlo]:
    kezelo = Munkamenetkezelo(JsonTarolo(ADATMAPPA))
    # az iroda e-mail-címe a tennivalólistán (Éva döntése, 2026-11-08): beállításból, a kódtárban nincs cím
    return kezelo, Vezerlo(kezelo, iroda_email=beallitas("IRODA_EMAIL"))


kezelo, vezerlo = rendszer()
ss = st.session_state
ss.setdefault("ugy_id", None)
ss.setdefault("eltolas_nap", 0)
ss.setdefault("naplo", {})          # ügyenként a beszélgetés: [(szerep, szöveg)]
ss.setdefault("naplo_hossz", {})    # ügyenként: a beszélgetés hossza az egyes válaszok előtt (visszalépéshez)
ss.setdefault("korabbi", {})        # ügyenként a korábbi belépések beszélgetései (lenyitható, csak megtekintésre)
ss.setdefault("belepve", set())     # mely ügyekbe lépett már be ebben a böngészőmunkamenetben
ss.setdefault("befejezve", None)    # a zárás vagy a pótlás végén kiírt szöveg
ss.setdefault("magyarazat", None)   # a „Nem értem” gomb után megjelenő magyarázat (lépéskulcs)
ss.setdefault("szamlalo", 0)        # a beviteli elemek kulcsához: minden válasz után új elemek
ss.setdefault("esemenyek", [])
ss.setdefault("fuggo_valasz", None)  # a feldolgozásra váró válasz (v1.1: közben a gombok tiltva)
ss.setdefault("felulet", "Beszélgetés")
ss.setdefault("nezet", "Ügyfél")
ss.setdefault("ertelmezo", None)
ss.setdefault("valtozat", "B")      # az új ügyek változata; a megkezdett ügyé a mentett (Éva döntése, 2026-11-19)


def api_kulcs() -> str | None:
    """Az API-kulcs a Streamlit titkos beállításaiból vagy környezeti változóból; soha nem a kódban."""
    return beallitas("ANTHROPIC_API_KEY")


CLAUDE = f"Claude API ({MODELL})"
BEMUTATO = "Bemutató értelmező (szabályalapú, kulcs nélkül)"


@st.cache_resource
def beszelgetes_rendszer(ertelmezo_neve: str) -> Beszelgetes:
    kliens = AnthropicKliens(api_kulcs()) if ertelmezo_neve == CLAUDE else bemutato_kliens()
    return Beszelgetes(vezerlo, Ertelmezo(vezerlo, kliens))


@st.cache_resource
def a_rendszer() -> ABeszelgetes:
    """Az „A” változat (egy nagy prompt): csak a Claude API-val fut."""
    return ABeszelgetes(vezerlo, AnthropicBeszelgeto(api_kulcs()))


@st.cache_resource
def a2_rendszer() -> A2Beszelgetes:
    """Az „A2” változat (az „A” a lezárásnál kódbeli ellenőrzéssel; Éva döntései, 2026-12-05): csak Claude API-val."""
    return A2Beszelgetes(vezerlo, AnthropicA2Beszelgeto(api_kulcs()))


def ugy_valtozata(ugy) -> str:
    """A megkezdett ügy változata nem változik: a mentett érték, vagy „B”, ha a „B” beszélgetés már elindult."""
    if ugy.beszelgetes.get("valtozat"):
        return ugy.beszelgetes["valtozat"]
    if ugy.lepesek or ugy.beszelgetes.get("a_uzenetek") is None and ugy.modell_naplo:
        return "B"
    return ss.valtozat


def most() -> datetime:
    """A szimulált idő: a valódi budapesti idő, a tesztelői panelen beállított napokkal eltolva."""
    return datetime.now(IDOZONA).replace(tzinfo=None, microsecond=0) + timedelta(days=ss.eltolas_nap)


def naplo() -> list:
    return ss.naplo.setdefault(ss.ugy_id, [])


def kulcs(nev: str) -> str:
    return f"{nev}_{ss.szamlalo}"


# --- tesztelői panel (oldalsáv) ------------------------------------------------------------

MEGEROSITVE = {True: "igen", False: "nem"}


def esedekes_esemenyek():
    """Az esedékes határidők (lezáratlan munkamenet, emlékeztetők) a szimulált idő szerint. A panel előtt
    fut, hogy az esemény és az új állapot már ugyanabban a megjelenítésben látsszon."""
    if ss.ugy_id is None:
        return
    ugy = kezelo.tarolo.betoltes(ss.ugy_id)
    for e in kezelo.idozites(ugy, most().date()):
        ss.esemenyek.append(f"Esemény ({magyar_datum(e.datum)}): {ESEMENYEK.get(e.tipus, e.tipus)}")


def tesztelo_panel():
    sb = st.sidebar
    sb.title("Tesztelői panel")
    sb.caption("Ezt a valódi ügyfél nem látja. Csak kitalált tesztadat!")

    with sb.expander("Ügy", expanded=ss.ugy_id is None):
        ugyek = kezelo.tarolo.ugyek()
        if ugyek:
            valasztott = st.selectbox("Meglévő ügy megnyitása", [NINCS] + ugyek,
                                      index=([NINCS] + ugyek).index(ss.ugy_id) if ss.ugy_id in ugyek else 0)
            if valasztott != NINCS and valasztott != ss.ugy_id:
                ss.ugy_id, ss.befejezve, ss.magyarazat = valasztott, None, None
                st.rerun()
        with st.form("uj_ugy", clear_on_submit=True):
            st.markdown("**Új tesztügy** (az iroda rögzíti)")
            azon = st.text_input("Ügyszám", placeholder="pl. TESZT-001")
            nev = st.text_input("Cégnév (kitalált)", placeholder="pl. Minta Webshop Kft.")
            if st.form_submit_button("Ügy létrehozása") and azon.strip():
                try:
                    kezelo.uj_ugy(azon.strip(), nev.strip() or "Kitalált Kft.", most().date())
                    ss.ugy_id, ss.befejezve, ss.magyarazat = azon.strip(), None, None
                    st.rerun()
                except ValueError as hiba:
                    st.error(str(hiba))

    with sb.expander("Idő (emlékeztetők kipróbálásához)"):
        st.write(f"Szimulált idő: **{magyar_datum(most().date())}** {most():%H:%M}")
        uj = st.number_input("Eltolás napokban", min_value=0, max_value=120, value=ss.eltolas_nap, step=1)
        if uj != ss.eltolas_nap:
            ss.eltolas_nap = int(uj)
            st.rerun()
        st.caption("Az 5 munkanapos határidő és az emlékeztetők a munkanaptár szerint számítódnak. "
                   "E-mail nem megy ki; az esemény itt jelenik meg.")
        for e in ss.esemenyek:
            st.info(e)

    with sb.expander("Felület és értelmező", expanded=False):
        ss.felulet = st.radio("Felület", ["Beszélgetés", "Űrlapok"], index=["Beszélgetés", "Űrlapok"].index(
            ss.felulet), help="Beszélgetés: 4. mérföldkő, a modell értelmez. Űrlapok: 3. mérföldkő, modell nélkül.")
        lehetosegek = ([CLAUDE] if api_kulcs() else []) + [BEMUTATO]
        if ss.ertelmezo not in lehetosegek:
            ss.ertelmezo = lehetosegek[0]
        ss.ertelmezo = st.radio("Értelmező", lehetosegek, index=lehetosegek.index(ss.ertelmezo))
        ss.valtozat = st.radio(
            "Változat (új ügyhöz)", ["B", "A", "A2"], index=["B", "A", "A2"].index(ss.valtozat), horizontal=True,
            help="B: a kód vezérli a kérdezést, a modell értelmez (modulonkénti lépések). "
                 "A: egy nagy prompt, a modell maga vezeti a beszélgetést (csak Claude API-val, csak Beszélgetés "
                 "felületen). A2: mint az A, de gombokkal, és a lezárást a kód ellenőrzi (kötelező területek, "
                 "forrásjelölés, megerősítés). A megkezdett ügy változata nem változik.")
        if not api_kulcs():
            st.caption("Nincs API-kulcs a titkos beállításokban, ezért csak a bemutató értelmező érhető el. "
                       "Ez rövid, egyértelmű válaszokat ért (gombok, „igen”, „nem tudom”, „ChatGPT – levélírásra”).")

    if ss.ugy_id is None:
        return
    ugy = kezelo.tarolo.betoltes(ss.ugy_id)

    # 5. mérföldkő: az ügyvédi munkaanyag külön nézetben (Éva döntése, 2026-11-19)
    ss.nezet = sb.radio("Nézet", ["Ügyfél", "Ügyvédi munkaanyag"], index=["Ügyfél", "Ügyvédi munkaanyag"].index(
        ss.nezet), horizontal=True)

    if sb.button("Új belépés ügyfélként", help="Mintha az ügyfél később visszatérne (folytatás, pótlás)."):
        ss.belepve.discard(ss.ugy_id)
        ss.befejezve, ss.magyarazat = None, None
        # új belépés: üres képernyő, mint egy valódi visszatérésnél (ELO-4: dupla üdvözlés); a korábbi beszélgetés
        # nem vész el, lenyitható részbe kerül (Éva döntése, 2026-11-08)
        if ss.naplo.get(ss.ugy_id):
            ss.korabbi.setdefault(ss.ugy_id, []).append(ss.naplo[ss.ugy_id])
        ss.naplo[ss.ugy_id] = []
        st.rerun()

    with sb.expander("Értelmezett tények", expanded=False):
        st.caption("A beszélgetésben ezeket a modell állapítja meg a szabad válaszokból; itt felülbírálhatók. "
                   "Ha nincs beállítva, a vezérlő a jóváhagyott alapértelmezés szerint jár el.")
        valtozott = False
        for t in [t for t in TENYEK if t.szint == "ugy"]:
            valtozott |= teny_valaszto(ugy, t.kulcs, t)
        for e in ugy.esetek:
            st.markdown(f"**{e.eset_id} – {e.mezok['eszkoz_neve'].ertek}** ({e.hasznalat_allapota})")
            if e.hasznalat_allapota == "tervezett":
                st.caption("Tervezett esetnél nincs értelmezett tény.")
                continue
            for t in [t for t in TENYEK if t.szint == "eset"]:
                valtozott |= teny_valaszto(ugy, f"{e.eset_id}/{t.kulcs}", t)
        if valtozott:
            st.rerun()

    if ugy_valtozata(ugy) == "A":
        sb.info(f"Ez az ügy az „A” változat (egy nagy prompt).")
    elif ugy_valtozata(ugy) == "A2":
        sb.info("Ez az ügy az „A2” változat (egy nagy prompt, ellenőrzött lezárással).")
    with sb.expander("A modell értelmezése"):
        if ugy_valtozata(ugy) in ("A", "A2"):
            s = statisztika(ugy) if ugy_valtozata(ugy) == "A" else a2_statisztika(ugy)
            st.markdown(f"- „{ugy_valtozata(ugy)}” változat: az asszisztens kérdései **{s['kerdesek']}**, "
                        f"időtartam **{s['perc']} perc**")
        hasznalat = [n.get("hasznalat") or {} for n in ugy.modell_naplo]
        st.markdown(f"- Hívások: **{len(ugy.modell_naplo)}**, ebből érvénytelen: "
                    f"{sum(not n['ervenyes'] for n in ugy.modell_naplo)}\n"
                    f"- Tokenek: bemenet {sum(h.get('bemenet', 0) for h in hasznalat)}, "
                    f"gyorsítótárból {sum(h.get('gyorsitotar_olvasas', 0) for h in hasznalat)}, "
                    f"kimenet {sum(h.get('kimenet', 0) for h in hasznalat)}")
        for n in reversed(ugy.modell_naplo[-15:]):
            h = n.get("hasznalat") or {}
            st.markdown(f"**{n['kulcs']}** – {n['szandek']}{'' if n['ervenyes'] else ' (érvénytelen)'}"
                        f"{' · nyersen rögzítve' if n.get('nyersen_rogzitve') else ''}  \n"
                        f"„{n['ugyfel_valasza'][:200]}”  \n"
                        + (f"*{n['megjegyzes']}*  \n" if n.get("megjegyzes") else "")
                        + f"tokenek: {h.get('bemenet', 0)} + {h.get('kimenet', 0)}")
            if n.get("hibak"):
                st.caption("Elvetve: " + "; ".join(n["hibak"]))
            with st.popover("A modell kimenete"):
                st.json(n.get("kimenet") or {})

    with sb.expander("Mentett adatok"):
        mm = ugy.munkamenet
        st.markdown(
            f"- Munkamenet: **{mm.munkamenet_allapota}** (utolsó kérdés: {mm.utolso_kerdes or '–'})\n"
            f"- Utolsó mentés: {mm.utolso_mentes or '–'}\n"
            f"- Emlékeztetők: {mm.emlekezteto_1_datuma or '–'} / {mm.emlekezteto_2_datuma or '–'}\n"
            f"- A hozzáférés megszűnése: {mm.hozzaferes_megszunese or '–'}\n"
            f"- Összefoglaló megerősítve: {MEGEROSITVE.get(mm.osszefoglalo_megerositve, '–')}")
        if ugy.esetek:
            st.markdown("**Az esetek mélyítési sorrendje**")
            for n, e in enumerate(vezerlo.esetek_sorrendje(ugy), 1):
                st.markdown(f"{n}. {e.eset_id} {e.mezok['eszkoz_neve'].ertek} – "
                            f"{CSOPORTOK[vezerlo.eset_csoportja(ugy, e)]}")
        sorok = [{"szint": "vállalkozás", "mező": m, "érték": str(v.ertek), "állapot": v.allapot,
                  "szó szerint": v.ugyfel_valasza or ""} for m, v in ugy.mezok.items()]
        for e in ugy.esetek:
            sorok += [{"szint": e.eset_id, "mező": m, "érték": str(v.ertek), "állapot": v.allapot,
                       "szó szerint": v.ugyfel_valasza or ""} for m, v in e.mezok.items()
                      if v.allapot != "nem_kerdeztuk"]
        st.dataframe(sorok, hide_index=True, width="stretch")
        tennivalok = vezerlo.tennivalok(ugy)
        st.markdown(f"**Tennivalók:** {len(tennivalok)}")
        for t in tennivalok:
            st.markdown(f"- {t.tipus}: {t.eset_id or ''} {t.szoveg[:80]}")
        st.download_button("Az ügy letöltése (JSON)", json.dumps(ugy.szotarra(), ensure_ascii=False, indent=2),
                           file_name=f"{ugy.ugy_azonosito}.json", mime="application/json")


def teny_valaszto(ugy, tkulcs: str, t) -> bool:
    """Egy értelmezett tény a panelen. Csak akkor ír, ha a tesztelő ténylegesen átállítja: különben a választó
    korábbi állapota felülírná azt, amit a modell közben megállapított (élő próba, 2026-11-06)."""
    jelenlegi = ugy.ertelmezes.get(tkulcs)
    wkulcs = f"teny_{tkulcs}"
    if t.tobbes:
        cimkek = [c for c, _ in t.ertekek]
        ss[wkulcs] = [c for c, k in t.ertekek if jelenlegi and k in jelenlegi]
        st.multiselect(t.leiras, cimkek, key=wkulcs, help=t.hatas, on_change=teny_mentese, args=(ugy, tkulcs, t))
    else:
        cimkek = [NINCS] + [c for c, _ in t.ertekek]
        ss[wkulcs] = next((c for c, k in t.ertekek if k == jelenlegi), NINCS)
        st.selectbox(t.leiras, cimkek, key=wkulcs, help=f"{t.hatas}. Ha nincs beállítva: {t.ha_nincs}.",
                     on_change=teny_mentese, args=(ugy, tkulcs, t))
    return False


def teny_mentese(ugy, tkulcs: str, t):
    valasztott = ss[f"teny_{tkulcs}"]
    if t.tobbes:
        uj = [k for c, k in t.ertekek if c in valasztott] or None
    else:
        uj = None if valasztott == NINCS else dict(t.ertekek)[valasztott]
    kezelo.ertelmezes_beallitasa(kezelo.tarolo.betoltes(ugy.ugy_azonosito), tkulcs, uj)


# --- ügyfélnézet ---------------------------------------------------------------------------

def rogzit(ugy, lepes: Lepes, valasz: Valasz, kijelzett: str | None = None):
    """A válasz rögzítése (azonnali mentéssel) és a beszélgetésnaplóba írása."""
    try:
        uzenet = vezerlo.rogzit(ugy, lepes, valasz, most())
    except (LezartKerdes, NincsHozzaferes, ValueError) as hiba:
        st.error(str(hiba))
        return
    kerdes = "\n\n".join([*lepes.bevezeto, lepes.szoveg]) if lepes.tipus not in ("osszefoglalo",) else \
        "*(az összefoglaló, lásd fent)*"
    naplo().append(("assistant", kerdes))
    naplo().append(("user", kijelzett if kijelzett is not None else (valasz.szoveg or "")))
    if uzenet:
        naplo().append(("assistant", uzenet))
        if lepes.tipus in ("lezaras", "potlas_vege"):
            ss.befejezve = uzenet
    ss.szamlalo += 1
    ss.magyarazat = None
    st.rerun()


def nem_ertem_gomb(lepes: Lepes):
    if lepes.magyarazat and st.form_submit_button("Nem értem a kérdést"):
        ss.magyarazat = lepes.kulcs
        st.rerun()


def magyarazat(lepes: Lepes):
    if ss.magyarazat == lepes.kulcs and lepes.magyarazat:
        st.info(lepes.magyarazat)


def ugyfelnezet():
    st.title("MI-megfelelési asszisztens")
    if ss.ugy_id is None:
        st.info("Kezdéshez hozzon létre egy kitalált tesztügyet a bal oldali tesztelői panelen "
                "(mobilon a bal felső nyíllal nyitható).")
        return
    ugy = kezelo.tarolo.betoltes(ss.ugy_id)
    st.caption(f"Ügyszám: {ugy.ugy_azonosito} · {ugy.vallalkozas_neve} · kitalált tesztadat")

    # visszatérő ügyfél: „Üdvözlöm újra!”
    if ss.ugy_id not in ss.belepve:
        ss.belepve.add(ss.ugy_id)
        folytatas = vezerlo.folytatas_szovege(ugy)
        if folytatas:
            naplo().append(("assistant", folytatas))

    # lezárás után a tennivalólista a lap tetején, lezárt ügynél kinyitva, a beszélgetés előtt (Éva döntése,
    # 2026-12-05): az ELO-8-ban a zárás után a képernyő a bevezetőhöz ugrott, és a beszélgetés alatti, csukott
    # tennivalólista nem tűnt fel; az ELO-7-ben a „B” kimenetei elkészültek, de nem voltak szem előtt
    if ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas"):
        lezarva = ugy.munkamenet.munkamenet_allapota == "lezarva"
        lista = (tennivalolista(vezerlo, ugy) if ugy_valtozata(ugy) in ("A", "A2")   # az „A”-ban nincs pótlás
                 else vezerlo.tennivalolista_szovege(ugy))
        if lezarva:
            st.success("A felmérés lezárult. Alább olvashatja, mire kell még válaszolnia, és hová küldje az iratokat.")
        with st.expander("Tennivalólista", expanded=lezarva):
            st.markdown(lista)
        # v1.1 (D9, 2026-12-06): Word-fájl az ügyfélnek, mindhárom változatban
        st.download_button("A tennivalólista letöltése (Word)",
                           markdown_docx(lista, f"Tennivalólista – {ugy.ugy_azonosito}"),
                           file_name=f"tennivalok_{ugy.ugy_azonosito}.docx", mime=DOCX_MIME,
                           key=kulcs("tennivalo_le"))
        if lezarva:
            st.caption("Tesztelőnek: az ügyvédi munkaanyag elkészült; a tesztelői panelen a „Nézet: Ügyvédi "
                       "munkaanyag” választással nyitható meg.")

    for i, regi in enumerate(ss.korabbi.get(ss.ugy_id, []), start=1):
        with st.expander(f"Korábbi beszélgetés ({i}.)", expanded=False):
            for szerep, szoveg in regi:
                with st.chat_message(szerep):
                    st.markdown(szoveg)
    for szerep, szoveg in naplo():
        with st.chat_message(szerep):
            st.markdown(szoveg)

    if ss.befejezve:
        st.success("A beszélgetés véget ért. Visszatéréshez: „Új belépés ügyfélként” a tesztelői panelen.")
        return

    if ugy_valtozata(ugy) in ("A", "A2"):
        if not api_kulcs():
            st.warning(f"Az „{ugy_valtozata(ugy)}” változat csak a Claude API-val fut; nincs API-kulcs a titkos "
                       "beállításokban.")
            return
        beszelgetes_nezet(ugy, a_rendszer() if ugy_valtozata(ugy) == "A" else a2_rendszer())
        return
    if ss.felulet == "Beszélgetés":
        beszelgetes_nezet(ugy)
        return

    lepes = vezerlo.kovetkezo(ugy, most())
    with st.chat_message("assistant"):
        for b in lepes.bevezeto:
            st.markdown(b)
        st.markdown(lepes.szoveg)
        magyarazat(lepes)
        lepes_urlap(ugy, lepes)

    if lepes.tipus not in ("vege", "nincs_hozzaferes"):
        with st.expander("Jogi kérdésem van"):
            with st.form(kulcs("jogi")):
                szoveg = st.text_area("Írja le a kérdését. Szó szerint feljegyzem az ügyvédnek.")
                if st.form_submit_button("Feljegyzés") and szoveg.strip():
                    valasz = vezerlo.jogi_kerdes(ugy, szoveg.strip(), most(), lepes.eset_id)
                    naplo().extend([("user", szoveg.strip()), ("assistant", valasz)])
                    ss.szamlalo += 1
                    st.rerun()


def beszelgetes_nezet(ugy, b=None):
    """4. mérföldkő: az ügyfél gépel vagy gyorsválasz-gombot nyom; a választ a modell értelmezi.
    Az „A” változat (`b`: ABeszelgetes) ugyanezt a nézetet használja."""
    a_valtozat = b is not None
    b = b or beszelgetes_rendszer(ss.ertelmezo)
    f = b.kerdes(ugy, most())
    if f.lepes.tipus == "potlas_vege":
        # a pótlás vége egyszer, gomb nélkül jelenik meg, és a beszélgetés megáll (ELO-5: kétszer jelent meg)
        b.valasz(ugy, "Befejezés", most())
        naplo().append(("assistant", "\n\n".join(f.uzenetek)))
        ss.befejezve = f.uzenetek[-1]
        ss.szamlalo += 1
        st.rerun()
    # v1.1 (T05-A2v1, 2026-12-06): a válasz feldolgozása külön futásban, a régi kérdés és aktív gombjai nélkül;
    # a záró rögzítés kb. egy percig tart, és közben az ügyfél a régi gombokra kattinthatott
    fuggo = ss.get("fuggo_valasz")
    if fuggo and fuggo.get("ugy_id") == ss.ugy_id and fuggo.get("lepes") == f.lepes.kulcs:
        valasz_feldolgozasa(ugy, b, f, fuggo["szoveg"], a_valtozat)
        return
    ss.fuggo_valasz = None
    if ss.get("feldolgozasi_hiba"):
        st.error(ss.pop("feldolgozasi_hiba"))
    with st.chat_message("assistant"):
        for u in f.uzenetek:
            st.markdown(u)
    if f.vege:
        return
    gombok = list(f.gombok)
    if f.lepes.magyarazat and f.lepes.tipus not in ("nyitas", "potlas_belepes"):
        gombok.append("Nem értem a kérdést")
    valasztott = None
    if gombok:
        oszlopok = st.columns(min(len(gombok), 4))
        for i, g in enumerate(gombok):
            if oszlopok[i % 4].button(g, key=kulcs(f"gomb{i}"), width="stretch"):
                valasztott = g
    # „Előző válasz javítása” a lezárás előtt (Éva döntése, 2026-11-08)
    if b.visszaleheto(ugy) and st.button("← Előző válasz javítása", key=kulcs("vissza")):
        b.vissza(ugy, most())
        hosszak = ss.naplo_hossz.get(ss.ugy_id) or [0]
        del naplo()[hosszak.pop():]
        ss.szamlalo += 1
        st.rerun()
    beirt = st.chat_input("Írja be a válaszát…", key=kulcs("chat"))
    szoveg = valasztott or beirt
    if not szoveg:
        if not a_valtozat:   # az „A”-ban a jogi kérdést a modell jegyzi fel a beszélgetésből
            jogi_kerdes_doboz(ugy, f.lepes)
        return
    ss.naplo_hossz.setdefault(ss.ugy_id, []).append(len(naplo()))
    naplo().append(("assistant", "\n\n".join(f.uzenetek)))
    naplo().append(("user", szoveg))
    ss.fuggo_valasz = {"ugy_id": ss.ugy_id, "lepes": f.lepes.kulcs, "szoveg": szoveg}
    st.rerun()


ZARO_LEPESEK = ("lezaras", "a2_javitas")


def valasz_feldolgozasa(ugy, b, f, szoveg: str, a_valtozat: bool):
    """A függő válasz feldolgozása: a gombok és a beviteli mező tiltva, felirattal (v1.1, mindhárom változat)."""
    zaro = f.lepes.kerdes_id == "5.2" or f.lepes.tipus in ZARO_LEPESEK
    felirat = ("Az összefoglaló készül… Ez egy percig is eltarthat, kérem, várjon." if zaro else "Rögzítem…")
    st.info(felirat)
    st.chat_input("Írja be a válaszát…", key=kulcs("chat"), disabled=True)
    try:
        with st.spinner("Kérem, várjon…"):
            uzenetek = b.valasz(ugy, szoveg, most())
    except (LezartKerdes, NincsHozzaferes) as hiba:
        ss.fuggo_valasz = None
        ss.feldolgozasi_hiba = str(hiba)
        st.rerun()
    except Exception as hiba:  # noqa: BLE001 – a váratlan hiba ne vesszen el (ELO-4: egy válasz nyom nélkül eltűnt)
        hibas_valasz_naplozasa(ugy, f.lepes, szoveg, hiba)
        ss.fuggo_valasz = None
        ss.feldolgozasi_hiba = ("A válasz rögzítése nem sikerült, kérem, válaszoljon újra. (A hiba a modellnaplóban "
                                "látszik.)")
        st.rerun()
    ss.fuggo_valasz = None
    for u in uzenetek:
        naplo().append(("assistant", u))
    # a lezárás és a pótlás vége után a beszélgetés megáll; a pótlás az „Új belépés ügyfélként”-tel indul,
    # mintha az ügyfél később visszatérne (Éva döntése, 2026-11-07, 3a)
    if a_valtozat and ugy.munkamenet.munkamenet_allapota == "lezarva":
        ss.befejezve = uzenetek[-1] if uzenetek else "lezárva"
    elif f.lepes.tipus in ("lezaras", "potlas_vege") and uzenetek and (
            ugy.munkamenet.munkamenet_allapota in ("lezarva", "potlas")
            or vezerlo.kovetkezo(ugy, most()).tipus in ("vege", "nincs_hozzaferes")):
        ss.befejezve = uzenetek[-1]
    ss.szamlalo += 1
    st.rerun()


def hibas_valasz_naplozasa(ugy, lepes: Lepes, szoveg: str, hiba: Exception) -> None:
    """A váratlan hiba a modellnaplóba kerül a mentett (hiba előtti) ügyön, hogy a JSON-ból kiderüljön az oka."""
    import traceback

    friss = kezelo.tarolo.betoltes(ugy.ugy_azonosito)
    friss.modell_naplo.append({"idopont": most().isoformat(timespec="seconds"), "kulcs": lepes.kulcs,
                               "ugyfel_valasza": szoveg, "ervenyes": False, "szandek": None,
                               "hibak": [f"programhiba: {hiba!r}"],
                               "nyomkovetes": traceback.format_exc(limit=6)[-1500:], "kimenet": None})
    kezelo.tarolo.mentes(friss)


def jogi_kerdes_doboz(ugy, lepes: Lepes):
    with st.expander("Jogi kérdésem van"):
        with st.form(kulcs("jogi")):
            szoveg = st.text_area("Írja le a kérdését. Szó szerint feljegyzem az ügyvédnek.")
            if st.form_submit_button("Feljegyzés") and szoveg.strip():
                valasz = vezerlo.jogi_kerdes(ugy, szoveg.strip(), most(), lepes.eset_id)
                naplo().extend([("user", szoveg.strip()), ("assistant", valasz)])
                ss.szamlalo += 1
                st.rerun()


def lepes_urlap(ugy, lepes: Lepes):
    t = lepes.tipus
    if t in ("vege", "nincs_hozzaferes"):
        return
    if t in ("nyitas", "potlas_belepes"):
        if st.button("Kezdhetjük", key=kulcs("kezd"), type="primary"):
            rogzit(ugy, lepes, Valasz("kezdhetjuk", "Kezdhetjük"))
        return
    if t == "potlas_vege":
        if st.button("Befejezés", key=kulcs("vege"), type="primary"):
            rogzit(ugy, lepes, Valasz(muvelet="tovabb"), kijelzett="")
        return
    urlapok = {"zart": zart, "tobbes": tobbes, "szabad": szabad, "igen_nem": igen_nem,
               "programfelvetel": programfelvetel, "esetfelvetel": esetfelvetel, "fejleszto": fejleszto,
               "tervezett_felvetel": tervezett_felvetel, "esetlista": esetlista, "iratok": iratok,
               "intezkedes_iratok": intezkedes_iratok, "jogi_kerdesek": jogi_kerdesek,
               "osszefoglalo": osszefoglalo, "lezaras": lezaras}
    urlapok[t](ugy, lepes)


def zart(ugy, lepes):
    with st.form(kulcs(lepes.kulcs)):
        cimkek = [c for c, _ in lepes.valaszok]
        valasztott = st.radio("Válasz", cimkek, index=None, label_visibility="collapsed")
        k1, k2, k3 = st.columns(3)
        with k1:
            kuld = st.form_submit_button("Válasz", type="primary")
        with k2:
            nem_tudom = st.form_submit_button("Nem tudom")
        with k3:
            nem_ertem_gomb(lepes)
    if kuld and valasztott:
        rogzit(ugy, lepes, Valasz(dict(lepes.valaszok)[valasztott], valasztott))
    elif kuld:
        st.warning("Válasszon egy lehetőséget, vagy nyomja meg a „Nem tudom” gombot.")
    if nem_tudom:
        rogzit(ugy, lepes, Valasz(nem_tudja=True, szoveg="nem tudom"))


def tobbes(ugy, lepes):
    with st.form(kulcs(lepes.kulcs)):
        st.caption("Több is választható.")
        jelolt = [c for c, _ in lepes.valaszok if st.checkbox(c, key=kulcs(f"{lepes.kulcs}_{c}"))]
        k1, k2, k3 = st.columns(3)
        with k1:
            kuld = st.form_submit_button("Válasz", type="primary")
        with k2:
            nem_tudom = st.form_submit_button("Nem tudom")
        with k3:
            nem_ertem_gomb(lepes)
    if kuld and jelolt:
        kodok = [dict(lepes.valaszok)[c] for c in jelolt]
        rogzit(ugy, lepes, Valasz(kodok, ", ".join(jelolt)))
    elif kuld:
        st.warning("Jelöljön meg legalább egy lehetőséget, vagy nyomja meg a „Nem tudom” gombot.")
    if nem_tudom:
        rogzit(ugy, lepes, Valasz(nem_tudja=True, szoveg="nem tudom"))


def szabad(ugy, lepes):
    with st.form(kulcs(lepes.kulcs)):
        szoveg = st.text_area("Válasz", label_visibility="collapsed", placeholder="Írja ide a válaszát…")
        oszlopok = st.columns(4 if lepes.extra.get("nem_gomb") else 3)
        with oszlopok[0]:
            kuld = st.form_submit_button("Válasz", type="primary")
        with oszlopok[1]:
            nem_tudom = st.form_submit_button("Nem tudom")
        nem = False
        if lepes.extra.get("nem_gomb"):
            with oszlopok[2]:
                nem = st.form_submit_button("Nem")
        with oszlopok[-1]:
            nem_ertem_gomb(lepes)
    if kuld and szoveg.strip():
        rogzit(ugy, lepes, Valasz(None, szoveg.strip()))
    elif kuld:
        st.warning("Írja be a válaszát, vagy nyomja meg a „Nem tudom” gombot.")
    if nem:
        rogzit(ugy, lepes, Valasz("nem", "Nem"))
    if nem_tudom:
        rogzit(ugy, lepes, Valasz(nem_tudja=True, szoveg="nem tudom"))


def igen_nem(ugy, lepes):
    with st.form(kulcs(lepes.kulcs)):
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            igen = st.form_submit_button("Igen", type="primary")
        with k2:
            nem = st.form_submit_button("Nem")
        with k3:
            nem_tudom = st.form_submit_button("Nem tudom")
        with k4:
            nem_ertem_gomb(lepes)
    if igen:
        rogzit(ugy, lepes, Valasz("igen", "Igen"))
    if nem:
        rogzit(ugy, lepes, Valasz("nem", "Nem"))
    if nem_tudom:
        rogzit(ugy, lepes, Valasz(nem_tudja=True, szoveg="nem tudom"))


def _program_urlap(azon: str, gomb: str) -> tuple[bool, str, str]:
    with st.form(kulcs(azon), clear_on_submit=True):
        program = st.text_input("A program neve", placeholder="pl. csevegőprogram, könyvelőprogram")
        cel = st.text_input("Mire használják?", placeholder="pl. levélírásra")
        return st.form_submit_button(gomb, type="primary"), program, cel


def programfelvetel(ugy, lepes):
    felvett = lepes.extra.get("felvett", [])
    if felvett:
        st.markdown("Felírtam: " + "; ".join(
            f"{ugy.eset(e).mezok['eszkoz_neve'].ertek} – {ugy.eset(e).mezok['felhasznalasi_cel'].ertek}"
            for e in felvett))
    st.caption(lepes.extra.get("segitseg", ""))
    meglevok = [(e, p, c) for e, p, c in lepes.extra.get("meglevok", []) if e not in felvett]
    if meglevok:
        with st.form(kulcs(f"{lepes.kulcs}_meglevo")):
            st.markdown("**Ha egy már felírt programról van szó, válassza ki itt:**")
            valasztott = st.selectbox("Már felírt program", [f"{e}: {p} – {c}" for e, p, c in meglevok],
                                      index=None, placeholder="Válasszon…", label_visibility="collapsed")
            if st.form_submit_button("Ez az, már említettem") and valasztott:
                eset_id = valasztott.split(":")[0]
                rogzit(ugy, lepes, Valasz(muvelet="meglevo", szoveg=valasztott, adatok={"eset_id": eset_id}))
        st.markdown("**Ha új program, írja be:**")
    hozzaad, program, cel = _program_urlap(lepes.kulcs, "Felírom")
    if hozzaad:
        if program.strip() and cel.strip():
            rogzit(ugy, lepes, Valasz(muvelet="hozzaad", szoveg=f"{program.strip()} – {cel.strip()}",
                                      adatok={"program": program, "cel": cel}))
        else:
            st.warning("Adja meg a program nevét, és azt is, mire használják.")
    if st.button("Nincs több", key=kulcs("nincs_tobb")):
        rogzit(ugy, lepes, Valasz(muvelet="kesz", szoveg="nincs több"))


def esetfelvetel(ugy, lepes):
    st.caption(f"Program: **{lepes.extra.get('program')}**")
    hianyzo = lepes.extra.get("hianyzo")  # pótláskor csak a korábban „nem tudom” rész
    with st.form(kulcs(lepes.kulcs)):
        program = lepes.extra.get("program", "") if hianyzo else \
            st.text_input("A program pontos neve", value=lepes.extra.get("program", ""))
        csomag, csomag_nt, hozzaferes = "", False, "–"
        if not hianyzo or "elofizetesi_konstrukcio" in hianyzo:
            csomag = st.text_input("A csomag vagy előfizetés neve", help=lepes.extra.get("csomag_pontosito"))
            csomag_nt = st.checkbox("A csomag nevét nem tudom")
        cimkek = [c for c, _ in lepes.valaszok] + ["nem tudom"]
        if not hianyzo or "hozzaferes_modja" in hianyzo:
            hozzaferes = st.radio("Hogyan érik el?", cimkek, index=None)
        k1, k2 = st.columns(2)
        with k1:
            kuld = st.form_submit_button("Válasz", type="primary")
        with k2:
            nem_ertem_gomb(lepes)
    if kuld:
        kell_csomag = not hianyzo or "elofizetesi_konstrukcio" in hianyzo
        if not hozzaferes or (kell_csomag and not csomag.strip() and not csomag_nt):
            st.warning("Adja meg a csomag nevét (vagy jelölje, hogy nem tudja), és válassza ki a hozzáférés módját.")
            return
        adatok = {"program": program, "csomag": csomag, "csomag_nem_tudja": csomag_nt}
        if hozzaferes == "–":
            pass
        elif hozzaferes == "nem tudom":
            adatok["hozzaferes_nem_tudja"] = True
        else:
            adatok["hozzaferes"] = dict(lepes.valaszok)[hozzaferes]
        rogzit(ugy, lepes, Valasz(adatok=adatok), kijelzett=f"{program}; {csomag or 'nem tudom'}; {hozzaferes}")


def fejleszto(ugy, lepes):
    hianyzo = lepes.extra.get("hianyzo")
    with st.form(kulcs(lepes.kulcs)):
        f, f_nt, a, a_nt = "", False, "", False
        if not hianyzo or "fejleszto" in hianyzo:
            f = st.text_input("Ki fejlesztette?")
            f_nt = st.checkbox("Nem tudom, ki fejlesztette")
        if not hianyzo or "alapmodell_szolgaltato" in hianyzo:
            a = st.text_input("Melyik szolgáltató MI-jére épül, milyen hozzáféréssel?")
            a_nt = st.checkbox("Nem tudom, melyik szolgáltatóra épül")
        k1, k2 = st.columns(2)
        with k1:
            kuld = st.form_submit_button("Válasz", type="primary")
        with k2:
            nem_ertem_gomb(lepes)
    if kuld:
        rogzit(ugy, lepes, Valasz(adatok={"fejleszto": f, "fejleszto_nem_tudja": f_nt or not f.strip(),
                                          "alapmodell_szolgaltato": a,
                                          "alapmodell_szolgaltato_nem_tudja": a_nt or not a.strip()}),
               kijelzett=f"{f or 'nem tudom'}; {a or 'nem tudom'}")


def tervezett_felvetel(ugy, lepes):
    st.caption(lepes.extra.get("idopont_kerdes", ""))
    with st.form(kulcs(lepes.kulcs), clear_on_submit=True):
        cel = st.text_input("Mire használnák?")
        program = st.text_input("A program neve (ha már tudják)", placeholder="még nincs kiválasztva")
        allapot = st.radio("Hol tart a döntés?", [c for c, _ in lepes.valaszok] + ["nem tudom"], index=None)
        idopont = st.text_input("Mikorra tervezik?")
        hozzaad = st.form_submit_button("Felírom", type="primary")
    if hozzaad and cel.strip():
        adatok = {"cel": cel, "program": program, "idopont": idopont}
        if allapot == "nem tudom":
            adatok["bevezetes_nem_tudja"] = True
        elif allapot:
            adatok["bevezetes"] = dict(lepes.valaszok)[allapot]
        rogzit(ugy, lepes, Valasz(muvelet="hozzaad", szoveg=f"{cel}; {program}; {allapot or ''}; {idopont}",
                                  adatok=adatok))
    if st.button("Nincs több", key=kulcs("nincs_tobb_terv")):
        rogzit(ugy, lepes, Valasz(muvelet="kesz", szoveg="nincs több"))


def esetlista(ugy, lepes):
    if st.button("Igen, jól látja" if not lepes.extra.get("ures") else "Igen, jól érti",
                 key=kulcs("lista_ok"), type="primary"):
        rogzit(ugy, lepes, Valasz(muvelet="rendben", szoveg="igen"))
    felvett = [e for e in ugy.esetek]
    if felvett:
        with st.expander("Javítanék vagy törölnék egy felírt programot"):
            with st.form(kulcs(f"{lepes.kulcs}_javit")):
                valasztott = st.selectbox(
                    "Melyik?", [e.eset_id for e in felvett], index=None, placeholder="Válasszon…",
                    format_func=lambda i: f"{ugy.eset(i).mezok['eszkoz_neve'].ertek} – "
                                          f"{ugy.eset(i).mezok['felhasznalasi_cel'].ertek or ''}")
                uj_program = st.text_input("Helyesen a program neve (ha javítaná)")
                uj_cel = st.text_input("Helyesen: mire használják (ha javítaná)")
                k1, k2 = st.columns(2)
                with k1:
                    javit = st.form_submit_button("Javítom")
                with k2:
                    torol = st.form_submit_button("Töröljük, ezt kétszer írtam fel / nem használjuk")
            if javit and valasztott and (uj_program.strip() or uj_cel.strip()):
                rogzit(ugy, lepes, Valasz(muvelet="javit", szoveg=f"javítás: {uj_program} {uj_cel}".strip(),
                                          adatok={"eset_id": valasztott, "program": uj_program, "cel": uj_cel}))
            if torol and valasztott:
                rogzit(ugy, lepes, Valasz(muvelet="torol", szoveg=f"törlés: {ugy.eset(valasztott).mezok['eszkoz_neve'].ertek}",
                                          adatok={"eset_id": valasztott}))
    with st.expander("Még hozzátennék egy jelenleg használt programot"):
        hozzaad, program, cel = _program_urlap(f"{lepes.kulcs}_uj", "Felírom")
        if hozzaad and program.strip() and cel.strip():
            rogzit(ugy, lepes, Valasz(muvelet="hozzaad", szoveg=f"{program.strip()} – {cel.strip()}",
                                      adatok={"program": program, "cel": cel}))
        elif hozzaad:
            st.warning("Adja meg a program nevét, és azt is, mire használják.")
    with st.expander("Még hozzátennék egy tervezett bevezetést"):
        with st.form(kulcs(f"{lepes.kulcs}_terv"), clear_on_submit=True):
            cel = st.text_input("Mire használnák?")
            program = st.text_input("A program neve (ha már tudják)")
            allapot = st.radio("Hol tart a döntés?", [c for c, _ in lepes.valaszok] + ["nem tudom"], index=None)
            idopont = st.text_input("Mikorra tervezik?")
            if st.form_submit_button("Felírom") and cel.strip():
                adatok = {"cel": cel, "program": program, "idopont": idopont}
                if allapot == "nem tudom":
                    adatok["bevezetes_nem_tudja"] = True
                elif allapot:
                    adatok["bevezetes"] = dict(lepes.valaszok)[allapot]
                rogzit(ugy, lepes, Valasz(muvelet="hozzaad_tervezett", szoveg=f"{cel}; {program}", adatok=adatok))


def iratok(ugy, lepes):
    with st.form(kulcs(lepes.kulcs)):
        valaszok = {}
        program = ugy.eset(lepes.eset_id).mezok["eszkoz_neve"].ertek if lepes.eset_id else None
        for nev, _ in lepes.extra["iratok"]:
            felirat = f"{program}: {nev}" if program and not lepes.extra.get("potlas") else nev[0].upper() + nev[1:]
            valaszok[nev] = st.radio(felirat, [c for c, _ in IRAT_VALASZOK], index=None,
                                     horizontal=True, key=kulcs(f"{lepes.kulcs}_{nev}"))
        k1, k2 = st.columns(2)
        with k1:
            kuld = st.form_submit_button("Válasz", type="primary")
        with k2:
            nem_ertem_gomb(lepes)
    if kuld:
        if any(v is None for v in valaszok.values()):
            st.warning("Minden iratnál válasszon: megvan, nincs vagy nem tudom.")
            return
        kodok = dict(IRAT_VALASZOK)
        rogzit(ugy, lepes, Valasz(adatok={n: kodok[v] for n, v in valaszok.items()}),
               kijelzett="; ".join(f"{n}: {v}" for n, v in valaszok.items()))


def intezkedes_iratok(ugy, lepes):
    felvett = ugy.lepesek.get(lepes.kulcs, {}).get("iratok", [])
    for i in felvett:
        st.markdown(f"- {i['megnevezes']}: {dict((k, c) for c, k in IRAT_VALASZOK)[i['allapot']]}")
    with st.form(kulcs(lepes.kulcs), clear_on_submit=True):
        nev = st.text_input("Az írásos anyag megnevezése", placeholder="pl. belső szabályzat a csevegőprogramról")
        allapot = st.radio("Megvan Önöknél?", [c for c, _ in IRAT_VALASZOK], index=None, horizontal=True)
        hozzaad = st.form_submit_button("Felírom", type="primary")
    if hozzaad and nev.strip() and allapot:
        rogzit(ugy, lepes, Valasz(muvelet="hozzaad", szoveg=f"{nev}: {allapot}",
                                  adatok={"megnevezes": nev, "allapot": dict(IRAT_VALASZOK)[allapot]}))
    if st.button("Nincs (több) írásos anyag", key=kulcs("nincs_irat")):
        rogzit(ugy, lepes, Valasz(muvelet="kesz", szoveg="nincs több"))


def jogi_kerdesek(ugy, lepes):
    with st.form(kulcs(lepes.kulcs), clear_on_submit=True):
        szoveg = st.text_area("Kérdése az ügyvédnek")
        programok = ["–"] + [f"{e.eset_id}: {e.mezok['eszkoz_neve'].ertek}" for e in ugy.esetek]
        program = st.selectbox("Melyik programhoz kapcsolódik? (ha valamelyikhez)", programok)
        hozzaad = st.form_submit_button("Feljegyzés", type="primary")
    if hozzaad and szoveg.strip():
        rogzit(ugy, lepes, Valasz(muvelet="hozzaad", szoveg=szoveg.strip(),
                                  adatok={"eset_id": None if program == "–" else program.split(":")[0]}))
    if st.button("Nincs több kérdésem", key=kulcs("nincs_kerdes")):
        rogzit(ugy, lepes, Valasz(muvelet="kesz", szoveg="nincs több kérdésem"))


def osszefoglalo(ugy, lepes):
    k1, k2 = st.columns(2)
    with k1:
        if st.button("Rendben", key=kulcs("rendben"), type="primary"):
            rogzit(ugy, lepes, Valasz(muvelet="rendben", szoveg="rendben"))
    with k2:
        if st.button("Most nincs időm átnézni", key=kulcs("kihagy")):
            rogzit(ugy, lepes, Valasz(muvelet="kihagy", szoveg="most nincs időm"))
    with st.expander("Javítanék valamit"):
        lehetosegek = [(None, m) for m in VALLALKOZAS_MEZOK if ugy.mezok[m].allapot != "nem_kerdeztuk"]
        for e in ugy.esetek:
            lehetosegek += [(e.eset_id, m) for m in ESET_MEZOK if e.mezok[m].allapot != "nem_kerdeztuk"]
        with st.form(kulcs("javitas")):
            valasztott = st.selectbox("Mit javítana?", range(len(lehetosegek)),
                                      format_func=lambda i: f"{lehetosegek[i][0] or 'vállalkozás'}: {lehetosegek[i][1]}")
            szoveg = st.text_input("A helyes válasz, a saját szavaival")
            if st.form_submit_button("Javítom") and szoveg.strip() and lehetosegek:
                eset_id, mezo = lehetosegek[valasztott]
                adatok = {"mezo": mezo, "eset_id": eset_id}
                rogzit(ugy, lepes, Valasz(muvelet="javitas", szoveg=szoveg.strip(), adatok=adatok),
                       kijelzett=f"Javítás ({mezo}): {szoveg.strip()}")
            st.caption("Zárt értékű mezőnél (pl. létszám) a javítás szó szerint rögzül, az ügyvéd látja; "
                       "a 4. mérföldkőben a modell rendeli az értékhez.")


def lezaras(ugy, lepes):
    if st.button("Igen, lezárhatja", key=kulcs("lezar"), type="primary"):
        rogzit(ugy, lepes, Valasz(muvelet="lezar", szoveg="igen"))
    with st.expander("Még kiegészítenék egy programmal"):
        hozzaad, program, cel = _program_urlap(f"{lepes.kulcs}_kieg", "Felírom")
        if hozzaad and program.strip():
            rogzit(ugy, lepes, Valasz(muvelet="kiegeszit", szoveg=f"{program.strip()} – {cel.strip()}",
                                      adatok={"program": program, "cel": cel}))


def ugyvedi_nezet():
    st.title("Ügyvédi munkaanyag")
    if ss.ugy_id is None:
        st.info("Előbb válasszon vagy hozzon létre ügyet a tesztelői panelen.")
        return
    ugy = kezelo.tarolo.betoltes(ss.ugy_id)
    szoveg = munkaanyag(vezerlo, ugy)
    st.download_button("A munkaanyag letöltése (Word)",
                       markdown_docx(szoveg, f"Ügyvédi munkaanyag – {ugy.ugy_azonosito}"),
                       file_name=f"munkaanyag_{ugy.ugy_azonosito}.docx", mime=DOCX_MIME,
                       key=kulcs("munkaanyag_le"))
    st.markdown(szoveg)


esedekes_esemenyek()
tesztelo_panel()
if ss.nezet == "Ügyvédi munkaanyag":
    ugyvedi_nezet()
else:
    ugyfelnezet()
