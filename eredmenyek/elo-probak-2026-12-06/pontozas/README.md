# A pontozás segédszkriptjei (2026. december 6.)

A kilenc élő futás pontozásához (a projekt `claude/pontozas-2026-12-06.md` dokumentuma). Az alkalmazás kódját nem
használják és nem módosítják; csak a mentett ügyeket és a munkaanyagokat olvassák.

- `kivonat.py` – futásonként: hívások, tokenek, a kérdések száma, a vállalkozásszintű mezők, a területi lépések,
  esetenként a kilenc kulcsmező állapota, a munkaanyag jelzései, MI-nyilvántartása és nyitott tételei.
  Kimenete: `kivonat-kimenet.txt`.
- `tenyhuseg.py` – minden „megválaszolt” mező „az ügyfél szavai” részét összeveti a beszélgetés ügyfélválaszaival;
  kilistázza, ami nem található és nincs „levezetve” jelölése (kézi átnézésre). Kimenete: `tenyhuseg-kimenet.txt`.

Futtatás: `python3 -I eredmenyek/elo-probak-2026-12-06/pontozas/kivonat.py`.
