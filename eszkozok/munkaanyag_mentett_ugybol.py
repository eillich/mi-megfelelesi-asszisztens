"""A mentett ügyből (JSON) a munkaanyag és a tennivalólista előállítása a kódtár aktuális kódjával.

Használat: python eszkozok/munkaanyag_mentett_ugybol.py <ugy.json> ... --kimenet <mappa> [--cimke <szöveg>]
A beszélgetést nem ismétli meg: a munkaanyag a mentett adatokból áll össze (ugyanaz a kód, mint az ügyvédi nézetben).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from asszisztens.adatmodell import Ugy  # noqa: E402
from asszisztens.munkaanyag import munkaanyag  # noqa: E402
from asszisztens.munkamenet import Munkamenetkezelo  # noqa: E402
from asszisztens.munkanaptar import Munkanaptar  # noqa: E402
from asszisztens.tarolo import JsonTarolo  # noqa: E402
from asszisztens.vezerlo import Vezerlo  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("ugyek", nargs="+")
    p.add_argument("--kimenet", required=True)
    p.add_argument("--cimke", default="")
    a = p.parse_args()
    ki = Path(a.kimenet)
    ki.mkdir(parents=True, exist_ok=True)
    kod = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        v = Vezerlo(Munkamenetkezelo(JsonTarolo(Path(tmp)), Munkanaptar()))
        for f in a.ugyek:
            ugy = Ugy.szotarbol(json.loads(Path(f).read_text(encoding="utf-8")))
            fej = (f"> Előállítva a mentett ügyből (`{Path(f).name}`), a kódtár `{kod}` állapotával"
                   f"{' (' + a.cimke + ')' if a.cimke else ''}. A beszélgetés nem ismétlődött meg.\n\n")
            (ki / f"munkaanyag-{ugy.ugy_azonosito}.md").write_text(fej + munkaanyag(v, ugy), encoding="utf-8")
            (ki / f"tennivalok-{ugy.ugy_azonosito}.md").write_text(fej + v.tennivalolista_szovege(ugy),
                                                                    encoding="utf-8")
            print(ugy.ugy_azonosito, "kész")


if __name__ == "__main__":
    main()
