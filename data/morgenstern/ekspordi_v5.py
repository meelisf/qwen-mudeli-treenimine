"""Morgensterni lehed, mida Riegeri klapitus ei kata (vasteta või CER-läve taga) → morgenstern_v5.json:
VUTT-i läheb ainult uus lugem (kurrent-20261013), mudel = kettal olev v4 tekst (turvakontroll)."""
import json
from pathlib import Path
ALL = Path(__file__).resolve().parent
TSYKKEL = {"t9zd42-118"}   # v5 tsükkel (ocr_v5.log LOOP) → vana tekst jääb
tehtud = {o["leht"] for o in json.loads((ALL / "morgenstern_vutti.json").read_text())}
valja = []
for f in sorted((ALL / "vutt").glob("*/*.txt")):
    lid = "-".join(f.stem.rsplit("-", 2)[-2:])
    v5 = ALL / "ocr_v5" / f.name
    if lid in tehtud or not v5.exists() or lid in TSYKKEL:
        continue
    valja.append({"leht": lid, "kiri": "", "mudel": f.read_text(encoding="utf-8"),
                  "uus": v5.read_text(encoding="utf-8"), "lipud": []})
(ALL / "morgenstern_v5.json").write_text(json.dumps(valja, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"lehti {len(valja)}, muutusteta {sum(1 for o in valja if o['uus'].strip() == o['mudel'].strip())}")
