# Qwen3.5-9B OCR – juhised

Ajalooliste dokumentide OCR (ladina, kreeka, fraktuur, Kurrent käsikiri)
koos VUTT XML markup'iga. Suhtlus ja kommentaarid **eesti keeles**.

## Loe kõigepealt SPIKKER.md ja docs/SEIS.md

**`docs/SEIS.md` on elav dokument selle kohta, MIDA ME TEAME** – mis mudel on
tootmises, mis on kindlaks tehtud, mis varasemates märkmetes on ümber lükatud,
ja mis on lahtine. Loe see enne, kui kordad mõnest vanemast failist järeldust:
28.08 kordas mudel ühest failist väidet, mille teine oli juba ümber lükanud.
Lõpetatud uurimused on `docs/arhiiv/` – neid ei uuendata ja osa järeldusi seal
EI KEHTI.


**`SPIKKER.md` on täielik juhend** – käivitamine, torujuhe, andmete
puhastusahel, mudeli testimine ja aktiveerimine, temperatuuri jälgimine,
pärast-reebooti seadistused. Ära dubleeri seda infot siia; kui midagi
muutub, uuenda SPIKKER-it.

Andmestike sisukirjeldused: `docs/kurrent-andmestikud.md`,
`docs/truki-andmestikud.md`, `docs/masina-parameetrid.md`.

## Keskkond

Venv on `venv/`, pakid paigaldatakse **uv-ga**:

```bash
VIRTUAL_ENV=venv venv/bin/uv pip install <pakk>
```

Python 3.12, torch cu128 (RTX 5090). Pikk treening käib **tmux-is**.

## Kettad ja `data/` paigutus (alates 07.12.2026)

Suured andmed on teisel kettal **`/data`** (Samsung 990 PRO 4TB, ext4, fstab `nofail`):
`/data/models` (`models/` = sümlink), `/data/datasets`, `/data/hf-cache`
(`~/.cache/huggingface` = sümlink), `/data/backups/vutt` (VUTT öine backup;
`~/vutt-backups` = sümlink sinna, skriptide vaikimisi teed töötavad).

- **`data/` on PÄRIS kaust, mitte sümlink.** Gitis jälgitud failid (skriptid, LOEMIND,
  metadata.csv, holdout.txt) on päris failid; kõik muu on sümlink `/data/datasets/...` alla.
  Põhjus: git ei käi sümlingist läbi — kui `data/` oli tervikuna sümlink, nägi git
  jälgitud faile kustutatuna ja `git commit -a` oleks need repost eemaldanud.
- **Uus suur andmekaust** → loo `/data/datasets/<nimi>`, tee `ln -s /data/datasets/<nimi> data/<nimi>`
  ja lisa rida `/data/<nimi>` faili `.git/info/exclude`. Muidu satub ta /home kettale.
- Ära tee `data/`-st uuesti terviklikku sümlinki ega kustuta `.git/info/exclude` sümlingiridu.
- `data.old/` (91 GB) ja `models.old/` on kolimiseelsed koopiad /home all — kustutamine on kasutaja otsus.
- GPU võimsuspiir on **400 W** (vt `docs/masina-parameetrid.md`); 16-pin juhtme vaatas
  ülikooli IT üle (12.2026): õige ja korras.

## Kõvad reeglid – neid on lihtne valesti teha

- **Käsikirju ei tohi ajada trükimudeliga** ega vastupidi. Käsikiri
  trükimudelis jookseb tokenilakke – ~8 minutit raisku lehe kohta.
  Testpildid on lahus: `data/test/print/` ja `data/test/hand/`.
- **Treenitud checkpointist laadimisel ei kutsuta `get_peft_model()`
  uuesti** – LoRA adapterid on juba küljes.
- **Inferentsil bf16, mitte 4-bit.** 4-bit on treeningu mälusääst,
  inferentsil ainult aeglustab (mõõdetud: bf16 1.5x kiirem).
- **Image processor'i `longest_edge` on KOGU pikslite arv**, mitte serva
  pikkus. Vaikeväärtus 16M px tähendab OOM-i; kasuta 5 120 000.
  Valem: visuaaltokeneid ≈ pikslid / 1024.
- **Enne treeningut peata ocr-service** (`sudo systemctl stop ocr-service`),
  muidu GPU mälu ei jätku.

## Git

- `.env` sisaldab HF_TOKEN-it – **ei lähe kunagi repositooriumi**.
- `data/kurrent/*.csv` (41 MB) ja pildid on gitignore's: ilma piltideta
  pole CSV-dest kasu.
- SSH võti on parooliga; pärast reebooti tuleb see agenti laadida, muidu
  `git push` ja `vutt_sync.py` ei tööta. Käsk on SPIKKER-is.

## Andmete puhastus – oluline taust

`build_vutt_dataset.py` ja `train_markup.py` **muudavad transkriptsiooni
automaatselt** (märgendite lahtipakkimine, ristuva pesastuse parandus,
tühjade märgendite eemaldus). Treeningandmed ei ole seega bait-bait samad
mis VUTT-is. Ahela kirjeldus on SPIKKER-is, sammu 2 all.
