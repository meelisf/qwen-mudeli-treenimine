# Kurrent OCR treeninguandmestikud

**Viimati uuendatud:** 2026-07-08 (allpool olev nimekiri kirjeldab 2026-06-03 seisu)
**Kogumahu** (data/kurrent/metadata.csv, tollal): **16 579 lehekülge**

**Treeningu seis:** hetkel aktiivne käsikirjaline mudel on `models/qwen3.5-ocr-kurrent-20260602`
(checkpoint kirjutatud 03.06.2026 kell 17:34). Allpool loetletud 13 allikat vastavad
täpselt sellele, mis treeningusse läks. `data/kurrent/metadata.csv` muudeti aga
**04.06.2026 kell 11:57** — pärast treeningu lõppu — kui lisati kaks uut allikat:
**dresdner_1665** (241 lk, TEI XML, `build_dresdner_tei_dataset.py`) ja
**senatsprotokolle** (229 lk, `build_senatsprotokolle_dataset.py`). Need kaks
**EI OLE** praeguses mudelis kasutatud, vaid ootavad järgmist treeningvooru.
(Vt ka eraldiseisev, väiksem `dresdner_hofdiarium_1673`, 20 lk, allpool #13 —
see OLI treeningus sees.)

Kõik andmestikud on töödeldud `data/kurrent/` formaati: JPEG pildid + `metadata.csv` (veergud: `failinimi`, `transkriptsioon`, `allikas`).

---

## Tööriistad

| Skript | Eesmärk |
|--------|---------|
| `scripts/filter_dataset.py --stats` | Vaata allikate jaotust |
| `scripts/filter_dataset.py --max-per-source 1000 --out data/kurrent/metadata_balanced.csv` | Tasakaalustatud treening-CSV |
| `scripts/filter_dataset.py --exclude kurrent_xix --out ...` | Jäta allikas välja |
| `scripts/add_allikas_column.py` | Üks kord: lisab `allikas` veeru olemasolevale CSV-le |

---

## Litsentsid — kurrent v8 (kontrollitud 2026-12-13)

Mudeli avaldamiseks (HF). Allikas: `docs/allikad-register.tsv` (`litsents`), käsitsi kontrollitud väärtused
skriptis `scripts/allikad_otsing.py` → `LITSENTS_KASITSI`. Vastuolu korral kehtib rangem.

| Litsents | v8 allikad (lk) | Märkus |
|---|---|---|
| CC0 / avalik | ra_et 1460, sbb_frauen 173, senatsprotokolle 151 (ubtue/Ground-Truth) | — |
| MIT | xix_read_* ~5600 + kurrent_xix_zurich 1, aaeb 1578, bullinger 634, koenigsfelden 29 (dh-unibe), hanse XVI 1106 + XVII 1260 (fgho) | HF-i kaart |
| CC BY 4.0 | leibniz 275, read_bozen 384, sbb_fanny 105, dta_kosmos 2448, dta_geusau 696 | DTA: TEI `<licence>` |
| CC BY 2.0 (märgendus) | fondue_de18 51 | pildid „kuuluvad digiraamatukogudele" |
| **CC BY-SA 4.0** | mkn_herrnhut 583 (LICENSE.md; README ütleb PDM 1.0), dta_sanders 361 | ShareAlike |
| **CC BY-NC 4.0** | gwalther_1540 142 | repo LICENSE; HTR-United ütleb CC BY |
| **CC BY-NC 3.0 DE** | dta_sanders: schliemann2_1881 6 | ainus NC-kiri Sandersi hulgas |
| **CC BY-NC-SA 4.0** | dresdner_1665 157 | Zenodo 14356190 |
| **märkimata** | Riksarkivet 7 × `_seg` ≈ 3255 | HF kaart ja laadimisskript ilma litsentsita; küsida |
| oma | truk_vutt 995, vutt_kasikiri 72, vutt_vennaste 190, vutt_horedad 27, vasar_jbc88t 32, jogever_ilias 232 | TÜ raamatukogu |
| oma pilt + avalik editsioon | kantiana_vutt 388 (AA X–XII, korpora.org), klinger_vutt 155 (Rieger) | korpora.org tingimusi lehel pole |

NC kokku 305 lk (1,4 %): gwalther, dresdner_1665, sanders_schliemann2. Ilma nendeta ja Riksarkiveti vastusega
oleks rangeim tingimus CC BY-SA.

Trükimudel (`print-base-r64-mi-vl-20261102`, logi `train-print-f-3327919`): `data/vutt` (VUTT Valmis) +
`data/lehekyljed` `--valitud-lehekyljed` (Gezeliuse leksikon 21–440 = 420 lk, Gezelius/Comenius Ianua 273 lk;
PUT 132 / Helleno-Nordica, PI J. Päll). Väliseid andmestikke ei ole.

## Andmestikud

### 1. kurrent_xix — 8 000 lk
**Allikas:** [dh-unibe/image-text_kurrent-xix](https://huggingface.co/datasets/dh-unibe/image-text_kurrent-xix)  
**Keel:** Saksa  
**Periood:** XIX sajand  
**Stiil:** Saksa Kurrent, XIX sajandi kantseleikirjutus  
**Formaat:** Parquet (PIL pildid + PAGE XML string)  
**Litsents:** MIT (HF-i kaart, kontrollitud 13.12; varem siin ekslikult CC BY 4.0)  
**Skript:** `scripts/build_kurrent_dataset.py`  
**Märkus:** 33 projekti, max 250 lk/projekt. Domineerib praeguses andmestikus (48%).

---

### 2. aaeb_xiv_xvii — 1 992 lk
**Allikas:** [dh-unibe/image-text_aaeb-xiv-xvii](https://huggingface.co/datasets/dh-unibe/image-text_aaeb-xiv-xvii)  
**Keel:** Saksa  
**Periood:** XIV–XVII sajand  
**Stiil:** Varane Kurrent, gooti kirjutus  
**Formaat:** Parquet  
**Litsents:** MIT (HF-i kaart, kontrollitud 13.12; varem siin ekslikult CC BY 4.0)  
**Skript:** `scripts/build_kurrent_dataset.py --dataset dh-unibe/image-text_aaeb-xiv-xvii`

---

### 3. bullinger_autoren — 1 837 lk
**Allikas:** [dh-unibe/image-text_bullinger-autoren](https://huggingface.co/datasets/dh-unibe/image-text_bullinger-autoren)  
**Keel:** Saksa / ladina  
**Periood:** XVI sajand  
**Stiil:** Humanistlik kirjutus, Kurrent, Bullinger-Briefwechsel  
**Formaat:** Parquet  
**Litsents:** MIT (HF-i kaart, kontrollitud 13.12; varem siin ekslikult CC BY 4.0)  
**Skript:** `scripts/build_kurrent_dataset.py --dataset dh-unibe/image-text_bullinger-autoren`

---

### 4. bergskollegium_rel_seg — 1 439 lk
**Allikas:** [Riksarkivet/bergskollegium_relationer_och_skrivelser_seg](https://huggingface.co/datasets/Riksarkivet/bergskollegium_relationer_och_skrivelser_seg)  
**Keel:** Rootsi / saksa  
**Periood:** XVII–XVIII sajand  
**Stiil:** Rootsi kantseleikirjutus, kaevanduskolleegium dokumendid  
**Formaat:** tar.gz (JPG pildid + PAGE XML)  
**Skript:** `scripts/build_riksarkivet_dataset.py --dataset bergskollegium_relationer_och_skrivelser_seg`

---

### 5. hanse_kurrent_xvi — 1 144 lk
**Allikas:** [fgho/hanse-kurrent-xvi-rawxml](https://huggingface.co/datasets/fgho/hanse-kurrent-xvi-rawxml)  
**Keel:** Saksa  
**Periood:** 1505–1595 (XVI sajand)  
**Stiil:** Hansaliidu Kurrent (Lübeck, Stralsund, Köln, Hamburg jt)  
**Formaat:** Parquet (image dict + PAGE XML string)  
**Litsents:** MIT  
**Skript:** `scripts/build_hanse_dataset.py`  
**Märkus:** Varaseima perioodi saksa Kurrent andmestikus.

---

### 6. svea_hovratt_seg — 847 lk
**Allikas:** [Riksarkivet/svea_hovratt_seg](https://huggingface.co/datasets/Riksarkivet/svea_hovratt_seg)  
**Keel:** Rootsi  
**Periood:** XVII–XVIII sajand  
**Stiil:** Rootsi kantseleikirjutus, Svea hovrätt kohtudokumendid  
**Formaat:** tar.gz (JPG + PAGE XML); raw failid: `data/raw/svea_hovratt_seg_*.tar.gz`  
**Skript:** `scripts/build_svea_dataset.py` (lokaalsetest failidest) või `scripts/build_riksarkivet_dataset.py`

---

### 7. trolldomskommissionen_seg — 761 lk
**Allikas:** [Riksarkivet/trolldomskommissionen_seg](https://huggingface.co/datasets/Riksarkivet/trolldomskommissionen_seg)  
**Keel:** Rootsi  
**Periood:** XVII sajand  
**Stiil:** Rootsi kantseleikirjutus, nõiaprotsesside dokumendid  
**Formaat:** tar.gz (JPG + PAGE XML)  
**Skript:** `scripts/build_riksarkivet_dataset.py --dataset trolldomskommissionen_seg`

---

### 8. krigshovrattens_seg — 343 lk
**Allikas:** [Riksarkivet/krigshovrattens_dombocker_seg](https://huggingface.co/datasets/Riksarkivet/krigshovrattens_dombocker_seg)  
**Keel:** Rootsi  
**Periood:** XVII–XVIII sajand  
**Stiil:** Rootsi kantseleikirjutus, sõjakohtu doomiraamatud  
**Formaat:** tar.gz (JPG + PAGE XML)  
**Skript:** `scripts/build_riksarkivet_dataset.py --dataset krigshovrattens_dombocker_seg`

---

### 9. jonkopings_seg — ~57 lk (sh ~18 duplikaati)
**Allikas:** [Riksarkivet/jonkopings_radhusratts_och_magistrat_seg](https://huggingface.co/datasets/Riksarkivet/jonkopings_radhusratts_och_magistrat_seg)  
**Keel:** Rootsi  
**Periood:** XVII–XVIII sajand  
**Stiil:** Rootsi kantseleikirjutus, raekohtu ja magistraadi dokumendid  
**Formaat:** tar.gz (JPG + PAGE XML); raw failid: `data/raw/jonkopings_*.tar.gz`  
**Skript:** `scripts/build_riksarkivet_dataset.py --dataset jonkopings_radhusratts_och_magistrat_seg`  
**Märkus:** ~18 duplikaati skripti kahekordsest käivitamisest – tühine mõju.

---

### 10. bergskollegium_adv_seg — 53 lk
**Allikas:** [Riksarkivet/bergskollegium_advokatfiskalskontoret_seg](https://huggingface.co/datasets/Riksarkivet/bergskollegium_advokatfiskalskontoret_seg)  
**Keel:** Rootsi / saksa  
**Periood:** XVII–XVIII sajand  
**Stiil:** Rootsi kantseleikirjutus, advokaadifiskaali kantselei  
**Formaat:** tar.gz (JPG + PAGE XML)  
**Skript:** `scripts/build_riksarkivet_dataset.py --dataset bergskollegium_advokatfiskalskontoret_seg`

---

### 11. gota_hovratt_seg — 51 lk
**Allikas:** [Riksarkivet/gota_hovratt_seg](https://huggingface.co/datasets/Riksarkivet/gota_hovratt_seg)  
**Keel:** Rootsi  
**Periood:** XVII–XVIII sajand  
**Stiil:** Rootsi kantseleikirjutus, Göta hovrätt dokumendid  
**Formaat:** tar.gz (JPG + PAGE XML)  
**Skript:** `scripts/build_riksarkivet_dataset.py --dataset gota_hovratt_seg`

---

### 12. koenigsfelden_adhr — 34 lk
**Allikas:** [dh-unibe/image-text_koenigsfelden-adhr-colmar](https://huggingface.co/datasets/dh-unibe/image-text_koenigsfelden-adhr-colmar)  
**Keel:** Saksa  
**Periood:** XIX sajand  
**Stiil:** Saksa Kurrent  
**Formaat:** Parquet  
**Litsents:** MIT (HF-i kaart, kontrollitud 13.12; varem siin ekslikult CC BY 4.0)  
**Skript:** `scripts/build_kurrent_dataset.py --dataset dh-unibe/image-text_koenigsfelden-adhr-colmar`

---

### 13. dresdner_hofdiarium_1673 — 20 lk
**Allikas:** [Zenodo 10.5281/zenodo.15303243](https://zenodo.org/records/15303243)  
**Keel:** Saksa  
**Periood:** 1673 (XVII sajand)  
**Stiil:** Saksoni Kanzleikurrent, Dresdner Hofdiarium (SLUB Mscr.Dresd.K.117)  
**Formaat:** JPG + ALTO XML v4 (Zenodost otse, eraldi failidena)  
**Litsents:** CC BY-NC-SA 4.0  
**Skript:** `scripts/build_dresdner_dataset.py`  
**Märkus:** Väike aga kvaliteetne; ainus ALTO XML formaadis andmestik meil.

---

## Ülevaatus 2026-10-02: mis on uut ja mis jäi kasutamata

Taust: VUTT-i võrdlus (VUTT repo `docs/reviews/2026-10-02-htr-mudelite-vordlus.md`)
näitas, et `kurrent-20260829` loeb selget kätt Gemini 3.8 Flashiga samal
tasemel, aga isiklikke ja õpetlaste käsi (nt Morgensterni XIX saj algus)
oluliselt kehvemini.

### kurrent_xix = AINULT Zürichi valitsusprotokollid

`build_kurrent_dataset.py` voogedastab andmestikku shard'ide järjekorras ja
lõpetab 8000 lehe juures (250 lk/projekt). Esimesed projektid on `MM_1_001…`:
**kõik meie 8000 kurrent_xix lehte on 33 köidet Zürichi Regierungsratsprotokolle
(1803–1883)** — üks arhiivisari, puhtand, kantseleikäsi, 47 % kogu korpusest.
Kontrollitud: failinimede eesliited `083605…083661` = `MM_1_001…MM_1_033`
(HF rows-API: offset 0 = `MM_1_001`, `083605_…`).

Andmestikus on praegu 321 projekti / 144 533 lk (muudetud viimati 2026-04-25,
ainult duplikaat-shard'ide kustutamine). Kasutamata on 121 mitte-Zürichi
projekti (~78 GB): READ/CITlab Kurrendi GT (`TRAIN_CITlab_*`, `TEST_CITlab_*`,
`TRAINING_TESTSET_*`) + `hufeland_privatbesitz_1829`, `nn_msgermqu2124_1827`,
`nn_msgermqu2345_1827`, `parthey`, `semper_20_MS`.

Pisteline kontroll (alla laaditud `~/.cache/huggingface/hub/datasets--dh-unibe--image-text_kurrent-xix`):

| projekt | lk | read/lk | märkus |
|---|---|---|---|
| `TRAIN_CITlab_GrimmBriefe` | 7 | 20 | 1830–40ndad, Grimmide kirjad — õige tüüp, aga tilluke |
| `TRAIN_CITlab_Tagebuch_Arnold_v1` | 89 | 20 | **1940ndad** (II maailmasõda), mitte XIX saj |
| `TRAIN_CITlab_Minutes_of_Estonian_Knighthood` | 130 | 60 | **1900–1915**, kalligraafiline puhtand, kahelehelised laotused |
| `nn_msgermqu2124_1827` | 175 | mediaan 0 | 115/175 lehte < 5 rea — **valdavalt transkribeerimata** |
| `parthey` | 801 | mediaan 0 | 523/801 lehte < 5 rea — **valdavalt transkribeerimata** |

Järeldused:
- Nimi „xix" ei taga perioodi — iga projekt tuleb enne kasutamist dateerida.
- Paljud projektid on duplikaadid: `TRAIN_`/`TEST_`/`TRAINING_TESTSET_` on sama
  projekti eri jaotused; `Lotte1` = `Lotte_Tagebuecher` = `Lottes_Schrift`
  (kõik 613 MB), `Haeckermann_3+` = `Konzilsprotokolle_A_Haeckermann_3`,
  kaks `Protokoll_Hoftheater_1806-Vers_2018Nov` varianti. Dedup sisu järgi.
- Tühjad lehed (< `MIN_LINES`) filtreerib build-skript juba välja.
- Järgmisel ehitusel **piira Zürichi osakaalu ja võta mitte-MM projektid
  eraldi** — praegune voogedastus ei jõua nendeni kunagi.

### kurrent_xix mitte-Zürichi audit (2026-10-02, täielik)

Alla laaditud kõik 121 mitte-`MM_` projekti (73 GB, HF cache). Skript
`scripts/xix_audit.py` → `data/kurrent_xix_audit/`:
`pages.csv` (lehe kaupa: read, aastad, teksti- ja pildiräsi), `projects.csv`,
`dups.txt` (projektipaarid jagatud lehtedega), `samples/` (2 pisipilti/projekt),
**`unique_pages.csv` = dedup'itud, transkribeeritud lehtede kanooniline loend**.

**Dedup:** union-find kolme võtmega — teksti räsi (normaliseeritud, ≥ 5 rida),
pildi räsi, Transkribuse pageId (failinime viimane osa). Esindajaks `TRAIN_`
eelistatult, siis kõige rohkem ridu.

| | lehti |
|---|---|
| kõik read 121 projektis | 30 676 |
| unikaalseid lehti | 22 483 |
| **unikaalseid transkribeeritud (≥ 5 rida)** | **11 249** |

Duplikaate on massiliselt: `Haeckermann_3+` = `Konzilsprotokolle_A_Haeckermann_3`
(1 921 ühist), mõlemad ⊃ `Konzilsprotokolle_M4_HTR+` (1 655), `Todesurteile`
kaks varianti (768), `Konzilsprotkolle_B_Schwartz` ≈ `Schwartz_M6` (526),
Hoftheater variandid, Nekrolog ×4, Pyl M1–M5 kattuvad ahelana. `TEST_` ja
`TRAINING_TESTSET_` on enamasti `TRAIN_`-i alamhulgad.

**Perioodid** (projekti aasta nimest, muidu tekstis mainitud aastate mediaan;
`parthey` ja `semper_20_MS` parandatud käsitsi — vt allpool):

| periood | lk | peamised |
|---|---|---|
| **1750–99** | **2 566** | Haeckermann/Konzilsprotokolle 1 921 + 87 (Greifswaldi ülikooli konsiilium 1775–1811), Schwartz 542 + 14 (1755–86) |
| 1800–49 | 2 545 | Todesurteile 1849– 803, OEAW 460 (1847–49), Hoftheater 1806 286, Pyl 393, parthey 278, Müller 97, hufeland 52, nn_msgermqu 84 |
| 1850–99 | 4 606 | **Escher 3 819** (kirjad 1843–77), semper 260, Todesurteile 237, Gusbeth 114, Bassermann 106 |
| 1900+ | 1 429 | Roland 1941, Steiner, Nekrolog, Estonian Knighthood 1905–15, Kochbuch 1930ndad, Arnold 1940 |
| ? | 103 | Barlaam, Suppes, MargareteSick |

**Peamine leid: 18. sajandi saksa Kurrenti avalik GT ON olemas** — ~2 500 lehte
ülikooli konsiiliumi protokolle (Greifswald 1775–1811, Schwartz 1755–86),
täpselt Tartu ülikooli materjali žanr. Varasem väide („XVIII saj saksa
Kurrenti avalikke treeningandmeid ei eksisteeri", `docs/arhiiv/kurrent-strateegia.md`)
**ei kehti** — andmed olid kurrent_xix-is, aga voogedastus ei jõudnud nendeni.

Silmaga kontrollitud (näidised `samples/`):
- `Haeckermann_3+`: Greifswald, 5. aprill 1796, rektori ja professorite
  protokoll — akadeemiline kantseleikurrent, mitu kätt.
- `parthey`: Humboldti „Kosmose" loengute konspekt (Gay-Lussac, Quito) ≈ 1827–28,
  **ladina kirjas, mitte Kurrendis**. Tekstis mainitud aastad (mediaan 1783)
  eksitavad → periood käsitsi 1800–49.
- `semper_20_MS`: Gottfried Semper, 1850ndad; tekstiaastate mediaan 1761
  eksitav → käsitsi 1850–99.
- `Escher_M1`: Alfred Escheri kirjad (nt 21.08.1867), kiire isiklik käsi —
  just see mitmekesisus, mis Zürichi puhtandist puudub. NB: 13 538 lehest
  ainult 3 819 transkribeeritud.

**Järeldused järgmiseks Kurrendi treeninguks:**
- Uut 1750–1899 materjali on ~9 700 unikaalset lehte, eri kätest. See on
  suurem panus kui kogu hanse-xvii, ja just mitmekesisuse poolest.
- `Escher` (3 819) ja Zürich (8 000) kalduvad domineerima — piira
  projekti kohta (nt 500–1000).
- 1900+ (1 429) võib välja jätta või hoida väikesena — VUTT-il seda materjali
  peaaegu ei ole.
- Ehitusskript peab lugema `unique_pages.csv`-d (projekt + failinimi), mitte
  voogedastama andmestikku järjekorras.

### Ehitatud: andmestik v2 (2026-10-02)

`scripts/build_kurrent_v2.py` → `data/kurrent/` (vana kaust prügikastis).
Zürich ≤ 1 000 (holdout-lehed alati sees), Escher ≤ 1 000, 1900+ ≤ 50/projekt,
ülejäänud `unique_pages.csv` lehed kõik, hanse-xvii kõik; MIN_LINES nagu vanadel
skriptidel (xix 5, hanse 3), tekst samadest `parse_pagexml`-idest. Seed 3407.
Kontrollitud: 18 908 unikaalset faili, 0 vigast pilti, 0 orbu, 0 tühja teksti,
133 holdout-rida kõik CSV-s. Hõredaid (≤ 200 märki) 581 — VUTT-i 27
tühja/hõredat lehte piisab, hõreduse äratundmine on lihtne õppida.

### fgho/hanse-kurrent-xvii-rawxml — UUS (2026-07-09), alla laaditud

`~/.cache/huggingface/hub/datasets--fgho--hanse-kurrent-xvii-rawxml` (10,8 GB,
35 parquet-faili). **1 298 lk**, neist 12 < 5 rea. Dekaadid: 1600ndad 277,
1610ndad 629, 1620ndad 272, 1660ndad 120. Alamsaksa linnapäevade retsessid
(Lübecki, Kölni, Braunschweigi jt arhiivid), 19–44 rida lehel. Poolitus `¬`
(sama mis `KURRENT_INSTRUCTION`). Ladina sõnad antiikvas keset Kurrenti
(„Recesses", „deliberation", „contributionibus") — sama code-switching nagu
VUTT-i materjalis. Sama kuju kui `hanse_kurrent_xvi`, seega `build_hanse_dataset.py`
peaks sobima (andmestiku nimi on skriptis kõvakoodis, rida ~115).
NB: mitu retsessi on sama koosoleku eri arhiivide koopiad (nt 1669 viies
eksemplaris) — eri käed, sama tekst; pigem pluss kui duplikaat.

### Teised kandidaadid

- Zenodo 15303398 Dresdner Hofdiarium 1653–56: 12 lk, CC BY 4.0, ei ole veel
  kasutusel (meil 1665 ja 1673). `build_dresdner_dataset.py`.
- `fgho/hanse-kurrent-xv` (429 lk, XV saj) ja dh-unibe XIV–XVI saj kogud —
  liiga vara.
- Riksarkivet `goteborgs_poliskammare_fore_1900`, `frihetstidens_utskottshandlingar`
  (mitte-`_seg`): laadimisskriptiga, maht teadmata — kontrollida, kas kannab teksti.
- XVIII saj saksa Kurrent: vt kurrent_xix audit ülal — ~2 500 lehte
  ülikooli konsiiliumi protokolle (Greifswald, Schwartz). VUTT-i oma „Valmis"
  käsikirjamaterjal jääb siiski ainsaks Baltikumi-spetsiifiliseks allikaks.

## Ülevaatus 2026-10-04: osaline GT ja andmestik v4

Taust: GT kiirkontroll (SEIS §6.11 tee c, `scripts/gt_kontroll.py`, mudel
`kurrent-20261002` üle treeningkomplekti) näitas kandidaatide koondumist kahte
allikasse: Escher (50 % lehtedest) ja `bullinger_autoren` (30 %). Silmaga
kontrollitud: GT-st puuduvad read, mis pildil on olemas (nt Escher 4505: 7 rida
20-st), ja mudel on ridade vahelejätmist õppinud (17717, 7005).

### Põhjus: tühjad TextLine'id jäetakse vaikselt vahele

Kõik PAGE XML-i ehitajad (`build_kurrent_dataset`, `build_riksarkivet_dataset`,
`build_senatsprotokolle_dataset` jt) jätavad teksti(ta) TextLine'i vahele
(`if uc is None or not uc.text: continue`). Pilt näitab rida, GT-s seda pole.

Kust tühjad read tulevad:
- **CITlabi „Matcher"** (`<Creator>`-is `Matcher(net_0.sprnn…)`): editsioonitekst
  on automaatselt joondatud tuvastatud ridadele; kus joondus ebaõnnestus, jäi
  rida tühjaks. Matcher-projektid: **Zürich (kõik)**, Escher, `semper_20_MS`,
  `Pyl_M3–M5`, `parthey`, `hufeland_privatbesitz_1829`, `nn_msgermqu2124/2345`.
  Täidetud read võivad olla ka VALED (Zürich lk 308: „56." Transpordi real,
  lehenumber 308 → „200.").
- **Bullinger**: 80 % treeningulehtedest ≥ 2 tühja rida (Transkribus); lisaks on
  **sama fail HF-andmestikus mitmes versioonis eri XML-iga** — voogedastus
  võttis esimese, 100 lehel oli täielikum versioon olemas.

**GT-kontroll üksi seda viga EI püüa.** Zürichi mediaan-CER oli 0,5 % ja
kandidaate 0: mudel on 8 000 Zürichi lehelt õppinud samu ridu vahele jätma,
väljund ja GT jätavad sama vahele. Seepärast auditeeritakse KÕIK allikad XML-i
tasemel (allpool), GT-kontroll on teine kiht.

**Lävi on mõõdetud, mitte valitud.** GT-kontrolli kandidaatide osakaal
(normaliseeritud CER ≥ 10 % mudelil, mis on neid lehti treeningus näinud):

| tühje TextLine'e | xix: kandidaate | Escher | Bullinger (õige versioon) |
|---|---|---|---|
| 0 | 5 % | 1/8 | 11 % (0–1 kokku) |
| 1 | 3 % | 0/13 | |
| ≥ 2 | **58 %** | **62 %** | **35 %** |

Üksik tühi rida on enamasti müra (tempel, kriips) → lävi **≥ 2 tühja rida = välja**
(ka holdout'ist: katkine GT ei sobi ka mõõtmiseks).

### Audit: kõik 24 allikat

Tühjade ridade mõõtmine, väljundid `data/kurrent_xix_audit/tuhjad_read*.csv`
(veerud: ridu, tühje, `treeningus` = andmestiku failinimi). Kus failinimi on
lõigatud (Riksarkiv: 60 märki, lehe ID kaob), seotakse treeningrida XML-iga
**teksti järgi** (sama `parse_pagexml`). Mitme XML-versiooni korral valitakse
see, mille täidetud ridade arv = GT ridade arv.

| allikas | skript / kiht | tulemus v4-s |
|---|---|---|
| xix (5 perioodi) | `tuhjad_read_audit.py` (kohalik HF cache) | −1 684 (Escher, semper, Pyl, …) |
| Zürich | `audit_zurich.py` (HF, ainult xml-veerg) | **999/1 000 Matcher, ≥2 tühja → välja** (1 jääb) |
| Bullinger | `tuhjad_read_audit.py --kaug` | ehitatud uuesti (`build_bullinger_v3.py`), 709 |
| AAEB, Königsfelden | `--kaug` | AAEB puhas; Königsfelden −3 |
| Hanse XVI / XVII | `tuhjad_read_audit.py` | puhas |
| Svea, Krigshovrätt, Bergskollegium ×2, Göta, Jönköping | `audit_riksarkivet.py` (ainult page_xmls tar) | puhas, kõik read seotud |
| Trolldomskommissionen | `audit_riksarkivet.py` | −19 |
| Senatsprotokolle | ad hoc (ubtue GitHub sparse) → `tuhjad_read_senats.csv` | puhas 229/229 |
| Dresdner 1665 | silmaga + TEI | **vana ehitaja katki** → `build_dresdner_v2.py`, 166 |
| DTA Kosmos / Geusau / Sanders | TEI täistekst (pole TextLine'e) | gap/tabel/U+FFFC lehed välja; struktuurne sõelumine ootel |
| Escher-lisa | `tuhjad_read.csv` | ainult ≤1 tühi |
| vutt_horedad | VUTT „Valmis" (inimese kinnitatud) | — |

Toor-XML (kohalik): xix + hanse `hf_cache` kustutatud 11.10 (uuesti: HF-st alla),
`data/raw_xml/riksarkivet/` (HF cache), `data/raw_xml/ubtue-gt/`,
`data/raw_xml/hofdiarium1665.xml`, `data/raw_xml/dta_komplett/`,
`data/raw_xml/zh_rrb/` (Zürichi editsioon, vt allpool).

### Dresdner 1665: vana ehitaja oli katki

`build_dresdner_tei_dataset.py` lamendas TEI: tabeli veerud segunesid ühele
reale (lk 00000016), `pb` piiril lekkis järgmise lehe tekst sisse (`pb` on sageli
`persName`-i sees; lk 16 lõppes „Und ſchanckte vor S", mida lehel pole) ja
marginaalid (`note`, 296) visati ära. `build_dresdner_v2.py` kasutab DTA
konverteri `Lehed`-klassi (pb mis tahes sügavusel) ja:
`<ex>` (toimetaja laiend) → „." (lehel on laiendi kohal lühendusmärk: „Se. Churf.
durchl."; nii kirjutasid transkribeerijad ka tabelilahtrites); tabeliga leht välja
(84); ſ jääb (XVII saj allikates on ſ). 250 diaryEntry-lehest **166**.

### DTA käsikirjad: osalise GT asemel täistekst

Matcheri allikas on Deutsches Textarchiv (DTA). DTA TEI kannab sama käsikirja
**täielikku lehe teksti**; treenime lehe tasemel, nii et reajoondust ei ole
vaja. `<pb facs="#fNNNN">` = xix failinime lehenumber (parthey 801 = 801,
hufeland 172, nn_msgermqu 175/341 — kontrollitud silmaga parthey 673).

**Kosmos** (`--grupp kosmos` → `data/dta_kosmos/`, allikas `dta_kosmos_1827`):
loend HU Berlin „Nachschriften der Kosmos-Vorträge". 9 teost, CC BY 4.0:
`parthey_msgermqu1711_1828`, `hufeland_privatbesitz_1829`, `nn_msgermqu2124_1827`,
`nn_msgermqu2345_1827` (olid xix-is Matcheriga) + 5 uut kätt: `libelt_hs6623ii_1828`,
`patzig_msgermfol841842_1828`, `willisen_humboldt_1827`, `nn_oktavgfeo79_1828`,
`nn_n0171w1_1828`. 3 526 lehest **2 463**. `riess_f2e1853_1828` on DTAQ-s
(avalikult ei saa); Lohde ja Stenmark ei ole DTA-s.

**Lisa** (`--grupp lisa` → `data/dta_lisa/`): DTA täiskorpuse
(`dta_komplett_2026-02-10.zip`) käsikirjad — `basisformat_ms` / `handNote`:
- `geusau_reisetagebuchHeinrichxiReuss_1740` → `dta_geusau_1740`, **707** lk:
  Heinrich XI. Reußi reisipäevik, kiire isiklik Kurrent, prantsuse kohanimed
  antiikvas, marginaalid. Silmaga kontrollitud lk 423. Pildi allservas
  digiteerija URN-riba (GT-s pole — mudel õpib eirama).
- `sanders_*` (172 kirja) → `dta_sanders_1860`, **386** lk: Daniel Sandersi kirjad 1859–80.
- Humboldti kirjad Sömmerringile 1791/95: DTA-s pilte pole (404).

Allalaadimine: TEI `https://www.deutschestextarchiv.de/book/download_xml/<id>`
(küpsis `verified=1`) või täiskorpuse zip (`/download`); pildid
`https://media.dwds.de/dta/images/<id>/<id>_<NNNN>_1600px.jpg`.
Vahemälu `data/dta_tei/` (TEI + `img/`).

TEI → diplomaatiline tekst (`scripts/build_dta_kosmos.py`):
- `choice` → `abbr` | `orig` | `sic` (MITTE `expan`/`reg`/`corr` — muidu „u̅" → „uund");
  üksik `expan`/`reg`/`corr`/`supplied` välja
- `del rendition="#s"` (läbikriipsutus) jääb, `#ow`/`#erased` (ülekirjutatud) välja
- `add`, `unclear`, `hi`, `fw`, marginaal-`note` jäävad; `note type="editorial"` välja;
  `metamark` välja
- `ſ` → `s` (ülejäänud Kurrendi GT-s ſ-i ei ole); rea lõpu `-` jääb nagu DTA-s
  (korpus on niikuinii segi: `¬` ja `-`)
- **leht välja**, kui seal on `gap` (loetamatu/kadunud), tabel, U+FFFC
  (esitamatu lühendusmärk; enim Patzig) või < 5 rida
Proovida `--naita <id> <nr>`.

### Ehitatud: andmestik v4 (2026-10-04, lõplik)

Iga samm oma kausta (pildid hardlink'itud, sisend puutumata):

| samm | skript | kaust | lehti |
|---|---|---|---|
| v2 miinus ≥ 2 tühja reaga xix-lehed | `build_kurrent_v3.py` | `data/kurrent_v3/` | 18 908 → 17 224 |
| Bullinger: parim XML-versioon, ≤ 1 tühi rida | `build_bullinger_v3.py` | `data/bullinger_v3/` | 707 |
| DTA Kosmos | `build_dta_kosmos.py` | `data/dta_kosmos/` | 2 463 |
| DTA lisa (Geusau, Sanders) | `build_dta_kosmos.py --grupp lisa` | `data/dta_lisa/` | 1 093 |
| Escheri kõik puhtad unikaalsed lehed | `build_escher_lisa.py` | `data/escher_lisa/` | 567 |
| Dresdner uuesti | `build_dresdner_v2.py` | `data/dresdner_v2/` | 166 |
| koondamine + audit-filter | `build_kurrent_v4.py --uuesti` | **`data/kurrent_v4/`** | **18 973** |

Koondamisel: audit −2 363 (Bullinger 1 342, Zürich 999, Trolldom 19,
Königsfelden 3), vana Bullinger −493, vana Dresdner −238, Matcheri DTA-jäägid
−150; lisandub 707 + 2 463 + 1 093 + 567 + 164.

Escher: kasutaja vaatas pildid üle (04.10) — eri käed, VUTT-ile lähedased;
v2 Escheri lagi 1 000 kaotati. Unikaalseid transkribeeritud lehti 3 819, neist
puhtaid (≤ 1 tühi, ≥ 5 rida) 768 — rohkem ei ole (ülejäänud ~9 700 toorkirjet
on transkribeerimata lehed).

Allikad v4-s (lehti): xix_read_1750_99 2 564, **dta_kosmos_1827 2 463**,
aaeb 1 982, xix_read_1800_49 1 793, bergskollegium_rel 1 439, hanse_xvii 1 292,
xix_read_1850_99 1 287, hanse_xvi 1 144, svea 847, trolldom 742, bullinger 709,
**dta_geusau_1740 707**, xix_read_1900 559, **dta_sanders_1860 386**,
krigshovratt 343, senats 229, dresdner 166, dateerimata 101, jonkopings 57,
bergskollegium_adv 53, gota 51, koenigsfelden 31, vutt_horedad 27, zurich 1.

**Holdout 133 → 130**: v3 −5, v4 −18 (Zürich 10, Bullinger 7, Dresdneri tabel 1),
**+20 DTA** (kasutaja 04.10: muidu ei mõõdeta just VUTT-ile lähimaid käsi):
Geusau 10 + Kosmos 10, iga 9 käsikirja vähemalt korra (`lisa_holdout`, seed 3407,
≥ 200 märki nagu `make_holdout.py`). Treeninguks **18 843**.
Vana↔uue mudeli võrdluseks: vanad 73 miinus 10 Zürichi = 63 lehte.

Kontrollitud: 18 973 unikaalset failinime, 0 puuduvat pilti, 0 tühja teksti,
130/130 holdout-rida CSV-s.

### Lühendusmärk → makron (VUTT ADR 0062, #533)

`build_kurrent_v4.py` rakendab kõigile ridadele (sh holdout) `scripts/lyhend_makron.py`
`makroniks`-i: ladina tähe kohal U+0303 tilde ja U+0305 ülakriips → U+0304 makron,
topeltmakron → üks, väljund NFC. Puutumata: kreeka (U+0342), numbrite vinculum,
eraldiseisev „~". Muudetud 4 021 märki (Kosmos 2 338, Sanders 1 075, xix 1800–49 410,
Königsfelden 117, Geusau 40, xix 1850–99 22, Dresdner 19) + 55 rida ainult NFC-ga
(lahutatud „e + U+0304" Königsfeldenis, Hanses, Senatsis). Pärast: 0 tildet, kõik NFC.
Mõõtmises tilde ≡ makron: `eval_kurrent.py` (GT ja väljund läbi `makroniks`-i enne
CER-i) ja `textmetrics.normaliseeri` — vana mudel kirjutab tilde.
Test: `venv/bin/python scripts/lyhend_makron.py --test`. Kaart PEAB kattuma VUTT-i
korpuse teisendusega (#533 samm 2).

### Tootmismudel ja ridade vahelejätmine (PARANDATUD)

Esialgne väide „ridade vahelejätmise tõi alles v2" oli **vale**: 29.08
andmestikus oli 8 000 Zürichi lehte, kõik Matcheriga — viga on mõlemas mudelis.
Eval-väljunditest (GT rida ≥ 8 märki, mille parim vaste väljundis < 0,6): vanad
73 holdout-lehte — `kurrent-20260829` 29 puuduvat rida, `kurrent-20261002` 31 =
viik; kõigil 128-l 177 → 48. See võrdlus ise oli osaliselt vigase GT peal
(10 Zürichi lehte vanadest 73-st) → tagasivahetust ei ole vaja, aga mõlemad
mudelid jätavad tõenäoliselt ridu vahele just tabelites ja marginaalides.

### Zürich: täistekst on olemas (järgmine iteratsioon)

Zenodo 10517999 „TEI-XML Zürcher Regierungsratsbeschlüsse 1803–1887"
(CC BY-SA 4.0, 166 755 otsust, `data/raw_xml/zh_rrb/`): Wordi-transkriptid,
täielik tekst, tabelid rida-realt, `<pb n="308"/>` täpselt õiges kohas — lk 308
kõik 26 puuduvat rida on olemas. AGA: jooksvas tekstis reavahetusi pole,
marginaalpealkiri on päises `<title>` (normaliseeritud), kuupäevapäis ainult
`1807-05-28`. Taastamine: Matcheri õiged täidetud read ankruteks (proosa;
tabeliread on Matcheris valed → geomeetria järgi), ankrute vahe editsioonist
tühjadele ridadele; lehed, mida ei õnnestu üheselt taastada, välja. Kasutaja:
käsi on relevantne, ebatraditsiooniline lehekuju aitab. ~pool päeva + kontroll.
`dh-unibe/image-text_zh-regierungsratsprotokolle` (HF) on SAMA Matcheri materjal.

### Vaadatud 04.10, mitte kasutusel

- Zenodo 17252677 pages/: uusi lehti ~27 (Auerbach, Erbkam, Baieri Schriftkunde) — liiga vähe.
- ~~`DenisaBumba/htr_leibniz_dataset_v1`: … lehe tasemel treeningusse ei sobi otse.~~
  VALE (parandatud 09.10): lehepildid + PAGE XML on repos olemas, „clean" osa
  käsitsi parandatud → vt „Ladina käsikirja auk (2026-10-09)".
- dh-unibe 1848+ kogud (Bundesratsprotokolle jms): kantseleikäsi, sama ühekülgsus mis Zürich.

### GT-kontroll ja väljavõtt (05.–06.10, tehtud)

Tootmismudel (`kurrent-20261002-Q8_0`) üle kogu v4 treeningkomplekti (18 843 lk,
`scripts/gt_kontroll.py`, holdout väljas). CER ≥ 10 %: 1 403 kandidaati.

CER on ridade järjekorrale tundlik — mitmeveeruline leht, marginaalia või tabel
annab kõrge CER-i ka siis, kui sisu klapib. `scripts/gt_sonakate.py` võrdleb
sõnahulka (recall/precision) ja klassifitseerib: sisu klapib 931, piiripealne 307,
loop 37 (mudeli rike, GT korras) → jäävad; **välja 127**: erinev 82 (enamasti
parandamata HTR-GT, kasutaja kinnitas pildilt aaeb 16388), GT puudulik 37,
osaline GT 8. Väljavõtt: `scripts/kurrent_gt_valja.py --kirjuta` →
`metadata.csv` 18 973 → 18 846, treeningule **18 716** (varukoopia `metadata.csv.bak`).

Leiud allikate kaupa:
- **aaeb_xiv_xvii** on ~99 % prantsuse keeles; jääb sisse (ladina kiri esineb ka
  Kurrendi tekstides; 20261002 mudel loeb seda juba hästi, med 1,6 %). 59 lk välja.
- **dresdner_1665** med 16,4 % on MUDELI viga: v2 vana TEI-ehitaja laiendused
  („Churf ürstliche d urc hl aucht", tühik enne koma) on mudelis sees. GT õige;
  `gt_sonakate` erand „osaline GT"-st. Uus treening peaks harjumuse kaotama —
  vaata evalis.
- **bullinger_autoren v3**: aadresslehtede kõrge CER = arhiivimärgid („S.", „1.")
  GT-s, mida mudel ei loe. Toores HTR ainult 7 lehel (välja).
- **dta_kosmos_1827**: loengukonspektide ridadevahelised lisandused → järjekord.
- **vutt_horedad** kaitstud: tahtlikult peaaegu tühjad lehed (nt VUTT jbc88t lk 4
  „2v") hallutsineerimise vastu. Mudel jätab harilikuga foliandi lugemata.
- DTA holdout 20 lk (mudel vs GT, pikkused klapivad): CER 0,6–4,5 %, v.a
  libelt_0291 15,5 % — diplomaatiline GT lühenditega („ud", „Thren"), mudel
  laiendab. Kõik korras.

Toor-XML (`~/_kustutamiseks_20261002/hf_cache/`) kustutatud 11.10 pärast v4
treeningut ja evali. Vana v2: `~/_kustutamiseks_20261005/data_kurrent_v2`.

---

## Vaadatud aga mitte kasutusel

| Andmestik | Põhjus |
|-----------|--------|
| [Riksarkivet/frihetstidens_utskottshandlingar_seg](https://huggingface.co/datasets/Riksarkivet/frihetstidens_utskottshandlingar_seg) | Tühjad transkriptsioonid – segmenteeritud aga transkribeerimata |
| [Zenodo 10.5281/zenodo.17252677](https://zenodo.org/records/17252677) – German Kurrent HTR 9317 rida | Reataseme andmestik (lõigatud read), mitte täisleheküljed; kattub kurrent_xix-ga. **04.10:** sama DTA materjal on v4-s lehe tasemel otse DTA TEI-st (vt „Ülevaatus 2026-10-04“) |
| [Zenodo 10.5281/zenodo.19728926](https://zenodo.org/records/19728926) – BullingerDB 20 898 lk / 376 582 rida | **Binariseeritud** (must-valge) pildid – ei sobi värvilistel skaneeringatel treenitud mudelile; sama Bullinger XVI saj sisu mis meil juba `bullinger_autoren`-is; 99.8 GB allalaadimine; reataseme rekonstrueerimine keeruline. Vt artikkel: arxiv.org/abs/2605.30235 |
| [aarhus-city-archives/historical-danish-handwriting](https://huggingface.co/datasets/aarhus-city-archives/historical-danish-handwriting) – >11 000 lk, 15.2 GB, CC-BY-4.0 | Taani käsikiri 1841–1939. Tähekujud identsed saksa Kurrentiga, aga: (1) enamus lehekülgi on **ladina kirjas** (Taani loobus Kurrentist ~1875–1885, andmestik ulatub 1939-ni); (2) taani sõnavara treeninguandmetes segab mudeli keelemudelit – võib saksa/rootsi OCR-i halvemaks teha. Kasutatav ainult kui Kurrent-periood (1841–1880) oleks eraldatav. |

---

## Perioodide ja stiilide kaart

```
XVI saj    hanse_kurrent_xvi (Hansaliit, saksa Kurrent)
           bullinger_autoren (Šveitsi, saksa/ladina humanistlik)
           aaeb_xiv_xvii (lõpuosa)

XVII saj   aaeb_xiv_xvii (algusosa, kuni ~1650)
           dresdner_hofdiarium_1673 (Sakson, Kanzleikurrent)
           trolldomskommissionen_seg (Rootsi kantselei)
           krigshovrattens_seg (Rootsi kantselei)
           svea_hovratt_seg (Rootsi kantselei)
           bergskollegium_*_seg (Rootsi/saksa kantselei)
           jonkopings_seg (Rootsi kantselei)
           gota_hovratt_seg (Rootsi kantselei)

XVIII saj  svea_hovratt_seg, krigshovrattens_seg jt (Rootsi, jätkuvad)

XIX saj    kurrent_xix (Šveits/Saksamaa, 8 000 lk – suurim)
           koenigsfelden_adhr (34 lk)
```

## Pikk s → s (2026-10-06)

`metadata.csv` 445 lehel ſ → s (senatsprotokolle 229, dresdner_1665 165, xix_read_dateerimata 51;
muudes allikates ſ-i ei olnud — DTA ehitaja tegi ſ → s juba varem). Põhjus: Kurrendi juhis käskis
ſ-i, aga 97,6 % treeninglehtedest kirjutas s-i, mudel nägi vastuolu. Ühtlustus läheb koos juhise
muudatusega (`logs/prompt-kurrent-makron-v4.patch`) järgmisesse treeningusse. Varukoopia
`data/kurrent/metadata.csv.bak-pikk-s-20261006`; muutus kontrollitud: `sed s/ſ/s/g` varukoopiast = uus fail.
`build_kurrent_v4.py` teeb sama, `eval_kurrent.py` võrdsustab ſ ≡ s.

## Ladina käsikirja auk (2026-10-09)

### Keeleline koostis v4-s

Keel hinnatud lehe tekstist funktsioonisõnade järgi (metadata.csv-s keeleveergu
pole; skript `/tmp/keeled.py`, ligikaudne). Treening 18 716 lk:

| keel | lehti | % | põhiallikas |
|---|---|---|---|
| saksa | 12 555 | 67,1 | xix, DTA, hanse, senats, dresdner |
| rootsi | 3 451 | 18,4 | Riksarkivet (Svea, Göta, Bergskollegium, Trolldom…) |
| prantsuse | 1 866 | 10,0 | aaeb_xiv_xvii (1 848) |
| ladina | 514 | 2,7 | **bullinger_autoren (421)** — üks 16. saj ring |
| hollandi | 84 | 0,4 | hanse_kurrent_xvi |
| eesti | 4 | ~0 | — |

Holdout 130: saksa 91, rootsi 28, prantsuse 10, **ladina 1** → holdout-CER ei
näe ladina regressiooni üldse. Segalehti (teine keel ≥ 25 %) 466, sh de+la 50.

VUTT-i käsikirjad on suures osas ladinakeelsed (17. saj õpetlaste ladina
kursiiv, ladina sõnad antiikvas keset Kurrenti) — see osa jäi seni kahe silma
vahele. Kontrollitud VUTT-i ladina käsikirja-GT-d praktiliselt ei ole (Fischeri
kirjad osaliselt üle vaadatud, toored).

### Alla laaditud (09.10), `data/raw_xml/`

**Leibniz** — `DenisaBumba/htr_leibniz_dataset_v1` (HF; ka Zenodo 21622297),
CC BY 4.0. ERC PHILIUMM, 17. saj lõpp – 18. saj algus; filosoofia, füüsika,
kirjad, mustandid ja puhtandid. HF parquet on reatasemel, aga **lehepildid +
PAGE XML on samas repos** (`train/clean/`, `val/`) — 04.10 märge „lehe tasemel
ei sobi" oli vale. Võetud AINULT „clean" (käsitsi parandatud, eScriptorium);
„noisy" (735 lk) = editsiooni automaatjoondus FoNDUE-GD-v2 väljundile → Matcheri
risk, välja. Allalaadimine: `hf download … --include "train/clean/**" "val/*"`
(`train/clean/*` ei toiminud).

**Gwalther** — Zenodo 4780947, Ms D 152 ZB Zürich „Lateinische Gedichte"
1540–80, Peter Stotzi transkriptsioon e-manuscriptast, read käsitsi kopeeritud
Transkribuse joontesse. **CC BY-NC 4.0** (repo LICENSE; Zenodo kirje ütleb
„other-open") — mittekaubanduslik, akadeemiline kasutus sobib. Kaustas ka
`alto/`, `txt/`, `img/`.

### Audit (`scripts/audit_ladina.py` → `data/kurrent_xix_audit/ladina_audit.csv`)

| | Leibniz clean | Leibniz val | Gwalther |
|---|---|---|---|
| lehti / ridu | 248 / 18 261 | 27 / 1 878 | 142 / 4 040 |
| looja | eScriptorium | eScriptorium | Transkribus |
| tühje ridu (0 / 1 / ≥2) | 248 / 0 / 0 | 27 / 0 / 0 | 139 / 3 / 0 |
| keel | la 218, fr 30 | la 26, fr 1 | la 141 |
| marginaaliregiooniga lehti | 139 | 16 | 0 |
| pilt puudu | 0 | 0 | 0 |

Mõlemad puhtad. Ehitamisel lahendada:

- **Maha tõmmatud tekst** on Leibnizi GT-s märgendita sees („De De conversione",
  „vehe vehemens"); kordusheuristik leiab selle 163/248 lehel. **Kasutaja otsus
  09.10: sobib** — väljakirjutamine ei sega üleliia, VUTT-is saab käsitsi
  märgendada. Lehti välja EI võeta.
- **Regioonid:** `MarginTextZone` 440 (139 lehel) — lugemisjärjekord ja
  marginaalide paigutus nagu teistel allikatel; `DigitizationArtefactZone`
  (värviskaala, joonlaud) välja; `NumberingZone` (foliant) — sama reegel mis
  teistel allikatel.
- **Pikkus:** Leibnizi leht on tihe — mediaan 3 210 tähte (Kurrendi v4: 1 181,
  p99 3 437), p95 8 351, max 15 548; 34 lehte > 6 000 tähe. `train_kurrent.py`
  jätab `MAX_SEQ = 8192` ületavad välja — kontrolli ehitusel, mitu jääb.
- Leibniz val (27) → 10 holdout (ladina alam-CER) + 17 treeningusse (10.10), aga
  VUTT-i enda ladina eval (Fischeri kirjad, 15–20 lk käsitsi parandatud) on
  vajalik — välisallikas üksi ei näita, kas lapp VUTT-is aitab.

Mõju: +407 lk (248 + 17 val + 142; 10 val → ladina holdout, kasutaja 10.10) → ladina ~2,7 % → ~5 %, teine ja kolmas käsi
Bullingeri kõrval. Läheb v5-sse (v4 treening käib 09.–11.10).

### Otsitud 09.10, ladina käsikiri ≥ 1520

- **HTR-United kataloog** (138 kirjet, filter lat + notAfter ≥ 1520): uus ainult
  **Gasparo Sardi „Toponomasia"** (FoNDUE, 1561–70, 49 lk,
  github.com/PaulineJac/GasparoSardiToponomasia/tree/main/HTR) — kontrollimata,
  järgmine kandidaat. Ülejäänu trükis, keskaeg või meil juba olemas.
- **Bullingeri täiskogu** (`pstroe/bullinger-htr`, 165 673 rida, `la/` kaust):
  Text2Image automaatjoondus + ainult read → välja (sama risk mis Matcher).
- **CATMuS Modern**: käsitsi kirjutatud ladina ridu 0 → kasutu.
- HF otsing („latin handwrit/htr/manuscript", Riksarkivet, Kansallisarkisto):
  ladina käsikirja-GT-d ei ole.
- Transkribuse avalikud mudelid (Latin Humanistic 17th c. = Maieri 60 lk,
  Acta_17 de/nds/la) — GT ei ole avalik.
- **Edasi otsida: editsioon + faksiimile lehe kaupa** (nagu Bullinger, Gwalther):
  e-manuscripta.ch transkriptsioonid (ZB Zürich, palju ladina kirju), Clusiuse
  kirjavahetus (Huygens, 16. saj ladina), Linné kirjavahetus (Alvin, faksiimile +
  transkriptsioon, eksport teadmata).
  **NÕUE kõigile GT-allikatele:** treening on lehetasemel (mudel ei tee
  reatuvastust), aga GT säilitab pildi READ ja reavahetused — väljundi rida =
  pildi rida. Editsioon ilma diplomaatiliste reavahetusteta EI sobi otse
  (sama probleem mis Zürichi Zenodo täistekstil); vaja reajoondust või
  reavahetustega transkriptsiooni. Kontrolli seda iga kandidaadi puhul ESIMESENA.
  Gwalther (Stotzi e-manuscripta tekst kopeeriti rida-realt Transkribuse
  joontesse) viitab, et e-manuscripta transkriptsioonides võivad read olla
  säilinud — kontrollida.

### e-manuscripta.ch kontrollitud (09.10) — suurt ladina allikat EI OLE

Liides: lehe ALTO `/{inst}/download/fulltext/alto/{lehe-id}` (TextLine'id päris
reageomeetriaga), lihttekst `/{inst}/download/fulltext/plain/{id}`, lehe-ID-d
IIIF manifestist `/i3f/v21/{nimetuse-id}/manifest`. Otsingutahud kehtivad üksikult
(`?query=quod&facets=language%3D%22lat%22`, lehitsemine `&offset=11`), kombineerida
ei saa.

Ladina + täistekst: **773 nimetust** (Basel UB `bau` 718, Zürich ZB `zuz`/`zuzcmi` 46,
muud 9). AGA tahk „Transkriptionen vorhanden" (`ftmode=ocr`) EI tähenda inimese
transkriptsiooni: Baseli kirjad (Amerbach, Buxtorf, Rüeger) on **toores HTR**
(„nalitudinem", „Isso dunusui oxodunu"), samuti Scheuchzeri, Halleri ja Lavateri
kirjad Zürichis. Olekuvälja (parandatud/automaatne) ei ole.

Eristustunnus: inimese tekst, mis on käsitsi Transkribuse reakastidesse kopeeritud,
annab ALTO-s sõnakasti = reakasti (HPOS sama); HTR annab sõnapõhised kastid.
Klassifikaator (sessiooni scratchpad, mitte repos) 55 mitte-Baseli nimetusel:
inimese tunnusega ainult üksikud — Gwalther (juba käes), [Gebetbuch] 3033359
(keskaegne raamatukäsi, Vulgata), Musculuse kiri 3223071 (1 kiri, tekstis toimetaja
lisandid nagu „Argentinâ Strassburg"), Bodmer 1183251 (8 lk). Lihttekst liidab read
sageli üheks lõiguks; read on ainult ALTO-s.

Järeldus: e-manuscripta ei lappi ladina auku. Toores Baseli HTR (sadu ladina kirju,
16.–17. saj) võiks olla toorik käsitsi parandamiseks, aga see on sama töö mis
VUTT-i oma lehtede parandamine.

### Otsitud 14.10 (kaks agenti), ladina käsikiri — suurt puhast avalikku allikat EI OLE

| kandidaat | seis | otsus |
|---|---|---|
| **Bullinger, käsitsi parandatud diplomaatiline alamkogu** (2025 uurimus, Subset 2: 50 lk / 49 kirja / 1 486 rida; read, poolitused, lühendid säilitatud) | arXiv 2508.07904 (Peer, Scius-Bertrand, Fischer; Fribourg). Repo andreas-fischer-unifr/nntp (MIT) sisaldab ainult joonduskoodi + näidisandmeid — alamkogu EI OLE (kontrollitud 14.10). Kontakt andreas.fischer@unifr.ch, marco.peer@unifr.ch. Subset 1 (50 lk) = normaliseeritud lõigud, EI sobi | küsida autoritelt (Subset 2 + täislehepildid); kontrollida kattuvust meie Bullingeri treeningu/holdoutiga; kõik lehed ei pruugi olla ladina |
| **Gasparo Sardi „Toponomasia"** (1561–70, üks käsi, 49 ALTO, GT CC BY 4.0, diplomaatiline, read säilitatud) | pildid ainult küsides (README: Pauline Jacsont) | küsida pilte |
| **Newton Project** (17. saj lõpp / 18. saj algus, diplomaatiline XML, `<lb>` alles, faksiimileviited; proov NATP00369: 105 `<lb>`) | tekst CC BY-NC-ND 3.0, märgenduses parandused/kustutused/valemid; sobivate lehtede arv teadmata | järgmine uurimissuund: litsents + ladina, vähe valemeid, pildiga kaetud lehed |
| TRIDIS (HF `magistermilitum/Tridis`) | ladina keskaegne; 16. saj humanistlik = Bullinger (olemas), CODEA (hisp.) | ei |
| Nationaal Archief „Miscellaneous archives" (Zenodo 17610255, 1 879 lk PAGE, CC BY) | ainult hollandi | ei |
| Vrančić 1553 (GAMS, TEI `<lb>`, CC BY) | faksiimile = trükitud editsioon | ei |
| Greifswald Rechtsprechung (de+la, 17.–18. saj) | avalik ainult mudel | ei |
| ubtue/Ground-Truth | peale Senatsprotokolle ainult Hennigi päevikud (20. saj) | ei |

**Konsensusfilter** (v5 üle Bullingeri/Leibnizi automaat-GT, alles lehed madala CER-iga) = KANDIDAATIDE valik, mitte puhta GT
tõend: Zürichi auditis jätsid mudel ja GT samu ridu vahele ja CER oli ikka madal; v5 on samal allikaringil treenitud
(lugejad ei ole sõltumatud); Leibniz noisy jätab vasteta HTR-read tühjaks. Kui kasutada: kontrolli ka nähtava teksti
katvust (ridade arv vs pildi read), juhuvalim pildi järgi; ainult treeningusse, eval käsitsi kontrollitud GT-ga.

**VUTT ise (14.10):** ladina käsikirjalehti Toores 1 916, Töös 54, Parandatud 3, Valmis 16 (9 teost). Kõige väärtuslikum
lisand = 100–150 lehte eri kirjutajatelt/žanridest v5 + Gemini eel-OCR-iga, käsitsi parandatud; hindamiskomplekt eraldada
ENNE treeningut kirja/dokumendi kaupa. Riksarkivet `satrn_htr` kaart: „50–60 transcribed pages is enough to halve the CER
on 17th century documents", aga sama kaardi tabel näitab 17. saj 0,095 → 0,084 — EI ole lubadus meie Qweni ladinale.

## Plaan: Klingeri kirjad + Riegeri Briefbuch (2026-10-10, planeerimisel)

Idee: Tartu Klingeri kirjad VUTT-i (`klingeriana`, osa digiteerimata); Rieger 1896
„Briefbuch zu F. M. Klinger" (VUTT MCP kirjanduse kogu `FMG8W5MN`, 316 lk) annab teksti,
aga reavahetusi pole → mudel annab read, Riegeri tekst klapitatakse peale → Klingeri käe GT.

Proov (kiri 3.10.1816, VUTT `xcqbk3` lk 1 ↔ Briefbuch PDF 194–195, kiri CLXXVI):
- Rieger piisavalt diplomaatiline: lühendid alles (`Ew Hochw.`, `u`, `U.`, `Conf:` —
  ADR 0062-ga vastuolu pole), originaalortograafia, terviktekst koos P.S.-iga.
  Toimetaja lisandid eemaldatavad: `[Eingeflickt: …]`, `*`/`**` allmärkused, nr + päis.
- MCP-teksti fraktuuri-OCR katki: ſ → f süsteemselt (pöördumatu), prügi, poolitused,
  allmärkused põhiteksti vahel → Briefbuch OCR-ida UUESTI ſ-i eristava mudeliga.
- VUTT-i klingeriana on v1 OCR (väga vigane) → ankruteks v4+ väljund. Esimene samm
  pärast v4-t: 22 olemasolevat klingeriana teost üle → ka Klingeri käe CER.

Matcheri õppetund (vt „Ülevaatus 2026-10-04"): klapitus peab rikke NÄHTAVAKS tegema —
leht sisse ainult kui iga mudelirida sai vaste ja Riegeri lehe tekstist ei jäänud
midagi üle; reakaupa sarnasusskoor (Leibniz: ≥ 0,7, pikkus 80–100 %); mudel jätab
ridu vahele → naaberreale liimitud tekst püüda reapikkuse kontrolliga. Klingeri eval
(~20 käsitsi kontrollitud lehte) eraldada ENNE treeningut.

## v5 (2026-10-12): ladina + Klinger + DTA `<add>`

Ehitatud `scripts/build_kurrent_v5.py` → `data/kurrent_v5` (19 355 rida, holdout 145); detailid ja
treeningu eeltingimused SEIS §3.4f. Allikapõhised otsused:

- **DTA**: `build_dta_kosmos.py --add` (VUTT ADR 0067). Rea kohale/alla/veerisele kirjutatud lisandus
  `<add>` lisamiskohas; `<subst>`-i kustutatud osa välja (v4 kleepis „oderund"); pliiatsikäe
  (`hand` sisaldab „pencil") add/note/fw välja — DTA handNote järgi enamasti tundmatu hilisem käsi
  või arhivaar (Hufelandil autor ise — välja jäetud järjekindluse pärast). `across` = ülekirjutus,
  märgendita.
- **Leibniz** (eScriptorium PAGE): `InterlinearLine` 329 rida, mediaan 1 sõna — lisandused, aga
  sõnakoordinaate ei ole → omaette rida. Maha tõmmatud tekst on GT-s märgendita sees (kasutaja 09.10:
  sobib).
- **Klinger** (VUTT #576): käsitsi pildi järgi üle vaadatud VUTT-i „Valmis"-lehed, 55 `<add>`;
  `<m>` → tavatekst; ⸗ → ¬.

## v6 (2026-10-14): veeris `<m>` ja interlineaar `<add>` PAGE XML-ist

Ehitatud `scripts/build_kurrent_v6.py` → `data/kurrent_v6` (alus `data/kurrent_v5m`, pildid hardlink);
SEIS §3.4h. **18 238 lehte (v5m 19 355), holdout 132, `<m>`-ridu 12 128, `<add>` 2 176.**

**Miks:** v5-s kandis `<m>`-i ainult Leibniz + DTA; PAGE XML-i allikates olid veerise read lugemisjärjekorras
(sageli lehe alguses/lõpus) märgendita → mudel pani kantseleikäte veerise märgendita lõppu (VUTT agnp5i).

**Toorikud:** Riksarkivet 7 (`raw_xml/riksarkivet` tar.gz), senatsprotokolle (`ubtue-gt`), hanse XVI/XVII ja
kurrent-xix (sh Escher) HF-ist uuesti `scripts/fetch_raw_xml_v6.py`-ga (ainult `xml_content` veerg,
HfFileSystem + pyarrow, ~256 MB) → `raw_xml/{hanse_xvi,hanse_xvii,kurrent_xix}`. XML seotakse v5m reaga
normaliseeritud teksti järgi; **tekst tuleb v5m GT-st reaindeksi järgi** (makron, ſ→s jm teisendused jäävad;
XML↔GT ridade arv klappis KÕIGIL seotud lehtedel; `xml_sidumata` 88 = v5m-ist varem filtreeritud).

**Veerise tuvastus** (`veeris_tuvastus.analyysi`, reeglid kasutaja pildikontrolliga 14.10, `data/v6_veeris/KONTROLL.md`):
põhiplokid = laiad regioonid; veeru tuum = ridade mediaan x0..x1; regiooni keskpunkt tuumast väljas ja y kattub
mõne plokiga → veeris; tekst kõigi plokkide kohal → päis, all → jalus; number kohal → veeris (svea „1020.");
naaberleht = kaugus > 0,5 või (laius > 0,3 ja kaugus > 0,28); ploki viimane rida paremal = püüdsõna.

**Reeglid (SÜMMEETRILISED** — kasutaja: ühe poole eelistamine õpetaks teise poole veerist vahele jätma):
| juhtum | otsus | lehti |
|---|---|---|
| veeris eraldi regioonina | `<m>` iga rida omaette, peremeesploki ette esimese põhirea ette, mille keskpunkt on allpool | 2 549+ |
| ploki-sisene rida, ainult number | `<m>` | — |
| muu ploki-sisene kandidaat (taane, ületäie sõna, tabel või päris veeris) | leht välja | 586 |
| kahe lehekülje laotus ühes regioonis | leht välja | 122 |
| naaberlehe/dorsaali tekst | read GT-st välja (sama reegel mis VUTT Gemini juhis, PR #600) | 151 |
| tabel (≥ 15 veeriserida, > 40 % numbrid; xix 075047 metsatabelid) | leht välja | 18 |
| rööptekst (veerise tekst > 0,5 põhiteksti pikkusest; hanse17 237-0012/0013) | leht välja | 4 |

Rööptekst: ridade arv ja sõna/märgikattuvus EI erista (rüütelkonna teemaveerud 12–30 rida, svea veerised kordavad
nimesid 0,7–0,8); eristab pikkus (rööptekst ~0,8, päris veeris ≤ 0,45).

**Duplikaadid (identne pilt, md5):** sama tekst 45 → üks alles; erinev tekst 342 → KÕIK treeningliikmed välja
(aaeb part-2 `_4428135_` versioon on vigane: „Mille 1134 / Infermation fote des octes" vs „juillet 1579 /
Information faicte des actes" — lühim EI ole diplomaatiline); holdouti liige jääb alati → leke kaob.

**Interlineaarne lisandus → `<add>`** (6d8adaa; ADR 0067 vorm: lisamiskohas rea sees). Kandidaat = lühike rida
(< 0,5 ploki rea mediaanlaiusest), baasjoon kahe JÄRJESTIKUSE põhirea A ja B vahel (B−A < 1,4 × reasamm), kattub
x-is mõlemaga; lisandus läheb alumisse ritta B. Reaks jäävad (362): number/ordinaal („1:o"), < 2 tähte („╕"),
nimekiri (A, L, B samast x-ist), retsept/tabel (kõik algavad numbriga), tsentreeritud pealkiri („VORTRAG / des"),
A või B < 3 sõna. Koht: Riksarkiveti sõnakoordinaadid (kui sõnu sama palju kui GT-s; 47), lisamärk (`+ / #` jt;
L-i alguses või ainus eraldiseisev märk B-s; 15), muidu x-i osakaal → lähim sõnapiir (972). **1 020 B-rida.**
Enne filtrit juhuvalim 24: 14 õiget / 2 ebaselget / 8 vale; pärast juhuvalim 30: ~25 õiget. Teadaolevad vead:
eelmise rea ületäie sõna („werden dick / verrührt."), päiseread („a Parte / Praes. / a Parte"). Kustutatud sõna
kohal olev parandus jääb `<add>`-iks (GT-s kustutatud sõna enamasti puudub). Leibnizi `InterlinearLine` on
endiselt omaette rida (sõnakoordinaate ei ole). Analüüs `scripts/v6_interlin.py`, valim `data/v6_veeris/interlin_add/`.

**`<m>`-ridu allikati:** svea 3 918, Leibniz 1 976, hanse XVII 1 793, hanse XVI 941, DTA 847, krigs 636,
xix_1900 590, xix_1800_49 381, bergskoll 313, trolldom 273, xix_1850_99 233, senats 158, muud ~70.

**Kontrollid ehitusel:** `<m>`/`<add>` paaris kõigil lehtedel, pesastust ja reavahetust märgendi sees ei ole,
ridu = pilte. Holdout 132 (−13), neist `<m>`-iga 26 lehte / 128 rida, `<add>` 14.

**Lahtine:** SEIS §6 p 14.

## Klapitused editsiooniga (2026-10-15)

### Klingeri kirjad: katvus Riegeri vastu

VUTT-i kirjateosed `671arc` (44 lk), `ffqg7z` (10), `t9zd42` (153) = 207 lehte (üksikkirjade teosed on duplikaatidena
kustutatud 11.10). **Valmis + GT-s 92**; Riegeri vastega, aga ülevaatusest välja jäänud **38** (lipuread > 3, Riegeri
järjekord, kuupäevarida, toimetaja sulud — klapitusskriptidega uuesti); **Riegeri vasteta 77** — ~14 lühikest
(aadress/ümbrik), ~63 täislehte ~28 kirjast, mida Riegeri VALIMIKUS ei ole (Riegeril 65 Morgensterni kirja, osa
katkenditena „— —"; t9zd42 puuduvad nt 18.02./27.08./24.10./18.11.1813, 1814 juuli–dets, 1815 jaan/juuni/aug/okt,
1817, 12.01.1822, 09.01.1823) → ainult käsitsi v5 OCR-i pealt. Lehtede nimekiri: tööriistakäsk vestluses 15.10
(staatused serverist, `joondus_kokkuvote.txt`, `klinger_ulevaatus.json`).

### Academia Gustaviana põhikiri `jbc88t` ↔ Vasar 1932 (`tvh4im`)

Vasar, *Tartu Ülikooli ajaloo allikaid I a* (1932), põhikiri trükk lk 39–73 = VUTT `tvh4im` lk 131–165 (VUTT-i
trükimudeli OCR, puhas: æ, qv, joonealused). Vasari alus on SAMA käsikirja tekst (Baumanni ärakiri `jbc88t`, 39 skann):
„MDXXX", „MDXCIII", „verbali", „Castellaneo (arcis præfecto)" klapivad rida-realt.

- `scripts/vasar_ocr_jbc88t.py` — jbc88t v5-ga (8081, V5 juhis, fit_to_grid+PNG) → `data/vasar/ocr_v5/` (VUTT-i ei kirjuta).
  v5 normaliseerib: käsikirja `&` → „et", qv → qu, æ → ae; reajaotus õige.
- `scripts/vasar_klapitus.py` — mudeli READ + Vasari TEKST (Riegeri `joonda`/`lev`). Vasari teisendused tagasi:
  joonealune „N) Msc.: X" → märgiga sõna(d) → X (käsikirja lugem; joonealused algavad alati „1)"-ga, põhiteksti
  punktid on samal kujul — lk 153); `[toimetaja lisand]` välja; sõnasisene `[laiendus]` („J[uris]c[onsul]ti",
  „v[ero]") välja + lipp. Ankur iga lehe jaoks märgi-5-grammidega kogu Vasari tekstist (järjekord erineb);
  vasteta leht (mediaan cer > 0,4: tiitel, raamatukogu, „15 Octobr Ao 1632" ees) positsiooni ei nihuta;
  sidekriipsuta poolitus („fa / cultatum") ei nihuta lõiget tühikuni.
- **Tulemus** `data/vasar/klapitus.{json,md}`: 35 sisulehte, **1 165 rida**, lipuga 83 (Vasari teisendus, mis
  mudeliga lahkneb 64; cer > 0,35 19). Teisendusega ridadest 148/215 klapib mudeliga (cer ≤ 0,10) = Msc.-lugemi
  taastamine kinnitatud. Lehed 25–30 kesk cer 2–7 %; nõrgemad 31 (nimed: mudel vigane, Vasar õige), 36, 38–39
  (teine käsi, marginaalsed punktinumbrid). **Vahe:** Vasari ~1 600 märki (Cap. XXI V–VI, Cap. XXII algus) ei vasta
  ühelegi skannile — käsikirjast puudub leht või skann.
- **LAHTI (kasutaja otsus):** (1) käsikirja `&` — Vasar ja v5 annavad „et"; diplomaatiline GT vajaks `&`-i
  (treeningus Leibniz 58, hanse17 89) → käsitsi ülevaatusel või aktsepteerida; (2) VUTT-i kirjutamine (Klingeri
  muster: tekst + lehesilt + kommentaar lipuridadega → ülevaatus → „Valmis" → GT) — ootab luba.
