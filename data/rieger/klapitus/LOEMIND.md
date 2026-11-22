# Klingeri Riegeri-klapitus (#576) — skriptide seis 22.11.2026

KASUTUSES (teegina — Parroti/Morgensterni ehitajad impordivad):
- `rieger_parse.py` — Riegeri Briefbuchi parser → `rieger_kirjad.json` (põhiosa; lisa: `data/parrot/parrot_parse.py`)
- `vastavus.py` — lehe ↔ kirja vastavus 5-grammidega (`RIEGER_KIRJAD` keskkonnamuutuja valib kirjade faili)
- `joonda2.py` — `puhas_tekst` (Riegeri teksti puhastus)
- `ehita_gt_vutt.py` — `klinger_vutt` treeningallikas VUTT-i „Valmis" lehtedest (`kurrendi_kuju`)

ASENDATUD (oktoobri vana torustik — ära kasuta; tekitas reapiiri nihkeid, nt t9zd42-052):
- `joonda.py`, `ehita_gt.py`, `vali2.py`, `rieger_vutti.py`, `klinger_ulevaatus.py`
Uus torustik = `data/aa_kant` mall (SPIKKER „Editsiooniga klapitus"), koopiad `data/parrot`, `data/morgenstern`.
