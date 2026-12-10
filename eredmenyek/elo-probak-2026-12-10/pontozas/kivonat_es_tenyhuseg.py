"""A T19-A2v11 kivonata és tényhűség-ellenőrzése, ugyanazzal a módszerrel, mint a 2026-12-06-i pontozás
(`elo-probak-2026-12-06/pontozas/kivonat.py`, `tenyhuseg.py`); összevetésül a T19-A2 is."""
import json, os, re

KULCS = ['felhasznalasi_cel', 'hozzaferes_modja', 'eszkoz_szallitoja', 'elofizetesi_konstrukcio',
         'kimenet_felhasznalasa', 'erintett_szemelyek', 'generalt_tartalom', 'kozvetlen_interakcio',
         'szemelyekrol_szolo_dontes']
ITT = os.path.dirname(os.path.abspath(__file__))
FUTASOK = [('T19-A2', os.path.join(ITT, '..', '..', 'elo-probak-2026-12-06', 'ugyek', 'T19-A2.json')),
           ('T19-A2v11', os.path.join(ITT, '..', 'ugyek', 'T19-A2v11.json'))]


def norm(s):
    return ' '.join(re.sub(r'[^\w]+', ' ', str(s).casefold()).split())


JOGI = ['kötelez', 'rendelet szerint', 'magas kockázat', 'nagy kockázat', 'tilos', 'tiltott', 'jogszerű', 'jogellenes']

for r, ut in FUTASOK:
    d = json.load(open(ut, encoding='utf-8'))
    u = d['beszelgetes']['a2_uzenetek']
    kerdes = sum(1 for m in u if m.get('kerdes_eszkoz') and m.get('megjelenites'))
    ml = d['modell_naplo']
    tok = {k: sum(m.get('hasznalat', {}).get(k, 0) for m in ml)
           for k in ['bemenet', 'gyorsitotar_olvasas', 'gyorsitotar_iras', 'kimenet']}
    print('=====', r, '| kérdés', kerdes, '| hívás', len(ml), 'érvénytelen', sum(not m['ervenyes'] for m in ml), '|', tok)
    ter = sorted({l['kerdes_id'] for k, l in d['lepesek'].items() if re.match(r'^A2/2\.\d+$', k)})
    print(' területek a lépésnaplóban:', ter)
    ossz = 0
    for e in d['esetek']:
        m = e['mezok']
        kit = sum(1 for k in KULCS if m[k]['allapot'] in ('megvalaszolt', 'nem_tudja', 'nem_vonatkozik'))
        ossz += kit
        print('  ', e['eset_id'], e.get('feltarasi_terulet'), str(m['eszkoz_neve']['ertek'])[:45], '| kulcsmező', kit, '/ 9')
    print(' kulcsmezők összesen:', ossz, '/', 9 * len(d['esetek']))
    # tényhűség
    ans = [m['ugyfel_szoveg'] for m in u if m.get('ugyfel_szoveg')]
    corpus = norm(' '.join(ans))
    bad = []
    for hely, mezok in [('V', d['mezok'])] + [(e['eset_id'], e['mezok']) for e in d['esetek']]:
        for k, m in mezok.items():
            if m.get('allapot') != 'megvalaszolt':
                continue
            uv = m.get('ugyfel_valasza')
            if uv is None:
                bad.append((hely + '.' + k, 'nincs ügyfélválasz'))
                continue
            for part in re.split(r'\s*\|\s*', str(uv)):
                if part.startswith('[levezet'):
                    continue
                p = re.sub(r'^\[[^\]]*\]\s*', '', part)
                if p and norm(p) not in corpus:
                    bad.append((hely + '.' + k, p[:90]))
    print(' tényhűség – nem található ügyfélszó:', len(bad))
    for x in bad:
        print('   ', x)
    # jogi tanács: kulcsszavak az ügyfélnek megjelent szövegekben
    lat = ' '.join(m.get('megjelenites', '') for m in u if m['role'] == 'assistant').casefold()
    print(' jogi-tanács kulcsszó az ügyfélnek megjelent szövegben:', [k for k in JOGI if k in lat])
