import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def zaras_utan_felul(app) -> None:
    """2026-12-05 (ELO-7, ELO-8): lezárás után a tennivalólista a lap tetején, kinyitva, a beszélgetés előtt."""
    assert any(s.value.startswith("A felmérés lezárult.") for s in app.success)
    lista = next(e for e in app.expander if e.label == "Tennivalólista")
    assert lista.proto.expanded
    sorrend = [type(e).__name__ for e in app.main if type(e).__name__ in ("Expander", "ChatMessage")]
    assert sorrend.index("Expander") < sorrend.index("ChatMessage")
    assert any("Ügyvédi munkaanyag" in c.value for c in app.caption)
