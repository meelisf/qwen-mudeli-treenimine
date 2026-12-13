# Seis: mida me teame

**Elav dokument.** Uuenda seda, ära tee uut kuupäevaga faili — just
kuupäevaliste paralleeldokumentide kuhjumine tekitas 28.08 segaduse, kus
kordasin ühest failist järeldust, mille teine oli juba ümber lükanud.

Tööjaotus: **`SPIKKER.md` = kuidas asju käivitada.** **See fail = mida me
teame ja mis seisus oleme.** Lõpetatud uurimused: `docs/arhiiv/` — neid ei
uuendata ja osa järeldusi seal EI KEHTI.

Viimati uuendatud: **09.12.2026** (v8 tootmisse, §1 + §3.4n); enne 03.12 (§2.8 resolutsioonisond + merger treenimata)

**Praegu (09.12):** käsikiri **v8** `kurrent-20261207` tootmisse viidud 09.12 (kasutaja otsus pärast evali, §3.4n; juhis jääb `KURRENT_INSTRUCTION_V7`, vahetus ainult `llama-server-hand.service`-is; v7 `kurrent-20261124` tagasivõtuks alles). Jälgida: kantiana 495 tüüpi vahelejäetud lõik (vaikne tekstikadu). Käsil **kitsas v8 — §3.4n**
(tähtaeg: treening Rocketis jooksnud enne 24.12, aasta arve; tootmine võib jääda jaanuari). Abidokumendid:
`docs/allikad-register.tsv` (kõik vaadatud välisallikad + olek, v8 kandidaadid ⭐), `docs/gt-stiil.md` (GT tavad —
mis on lukus, mis v8-s ühtlustada). Neid SIIN ei korrata, ainult viidatakse.

---

## 1. Mis praegu tootmises jookseb

> Trükipool `print-base-r64-mi-vl-20261102` alates 03.11 (absoluutne `<f>`, VUTT ADR 0077, juhis `INSTRUCTION`),
> käsikirjapool **v8 `kurrent-20261207`** (andmestik `kurrent_v8`, §3.4n) alates 09.12 12:05, juhis
> `KURRENT_INSTRUCTION_V7` (sama mis v7: `<add>` + `<m>` + lehenumber `<fw>`).

| teenus | port | mudel | alates |
|---|---|---|---|
| `llama-server-print` | 8080 | **`print-base-r64-mi-vl-20261102-Q8_0`** | 03.11 |
| `llama-server-hand` | 8081 | **`kurrent-20261207-Q8_0`** (v8) | 09.12 |
| `ocr-service` | — | klient mõlemale, `ENGINE_CONFIGS` = llamacpp | — |

GPU ~26 / 32,6 GB (kumbki server ~12,7 GB, `-c 65536 -np 4`). Mõlemal serveril **`--image-max-tokens 5000`**, klient teeb
**`fit_to_grid` + PNG**. Kõik kolm on kohustuslikud — §2.1.

**Käivitamine pärast treeningut / reebooti (nõuab sudo-t):**

```bash
cd /home/mf/Dokumendid/LLM/qwen3.5
sudo cp systemd/llama-server-{print,hand}.service /etc/systemd/system/  # kui unit muutus
sudo systemctl daemon-reload
sudo systemctl start llama-server-print llama-server-hand
curl -s http://127.0.0.1:8080/health && curl -s http://127.0.0.1:8081/health
sudo systemctl start ocr-service
```

**Tagasiteed** (unit-failis `-m`/`--mmproj`, siis `daemon-reload` + `restart`):

| mudel | varukoopia |
|---|---|
| käsikiri → `kurrent-20261124` (v7) | GGUF + mmproj kettal; ainult unit'is `-m`/`--mmproj` (juhis sama V7) |
| käsikiri → `kurrent-20261009` (v4) | GGUF kettal; unit'is `-m`/`--mmproj` JA juhis tagasi: `git revert b0ac210` (teenus + `reocr_vutt` V5) + VUTT `server/ocr_prompts.py` (PR #599/#600) |
| käsikiri → `kurrent-20260829` | GGUF kettal; muuda unit'is `-m`/`--mmproj` |
| trükk → `print-base-r64-mi-vl-20260828` | `/etc/systemd/system/llama-server-print.service.bak-20261006` + `git revert 8165e49` (makronijuhis) |
| trükk → `print-base-r64-20260827` | GGUF kettal; `.bak-20260828` on veel vanem (`markup-20260722`) |

**Serverit sondeerides pane `"chat_template_kwargs": {"enable_thinking": false}`
päringusse.** Ilma selleta läheb mudel mõtlemisrežiimi, põletab 4 096 tokenit ja
tagastab **tühja `content`-i** `finish_reason: "length"`-iga — näeb välja nagu
katkine mudel, aga on päringu viga. Kõik meie kliendid saadavad lipu; ad-hoc
curl/python sond ei saada.

### 1.1 Kettal hoitakse ainult seda, mida server loeb

Server loeb ainult `*-Q8_0.gguf` + `mmproj-*-F16.gguf`. **Vaheastmed**
(`models/merged/*-bf16/`, `models/gguf/*-BF16.gguf`) on kustutatavad — kogu ahel
adapterist Q8_0-ni võtab ~2,5 min. 29.08 koristati nii 103 GB (`models/` 160 →
56 GB). LoRA adapterid (`models/qwen3.5-ocr-*`, ~300 MB tk) on tõeallikas ja
jäävad alati.

02.10.2026: vaheastmed, kõik `checkpoints-*` ja `markup-20260722` GGUF tõsteti
`~/_kustutamiseks_20261002/` alla (kustutab kasutaja).
`models/checkpoints-*` (~9 GB) on treeningu jätkamispunktid, lõppadapterid on
neist eraldi; suuresti surnud kaal, kustutamine on eraldi otsus.

### 1.2 Masina seis: draiver ja CUDA (09.10.2026)

**Üks draiver, üks toolkit.** Ubuntu `nvidia-driver-580-open` **580.178.04**
(kernel `7.0.0-38`), CUDA toolkit **12.8** kaustas `/usr/local/cuda-12.8`
(`.bashrc` PATH, `ld.so.conf` järjekorras esimene). Seda kasutavad KÕIK:
llama.cpp (`CMAKE_CUDA_COMPILER=/usr/local/cuda-12.8/bin/nvcc`), treeningu venv
(torch `2.10.0+cu128`, unsloth 2026.5.8) ja ocr-service.

**Mis oli valesti.** Draiver ja 12.8 olid omal ajal paigaldatud NVIDIA CUDA
repost (RTX 5090 vajas alguses 570+ ja CUDA 12.8-t), kõrval Ubuntu
`nvidia-cuda-toolkit` 12.4 (omas `/usr/bin/nvcc`-d, keegi ei kasutanud).
Repo oli välja lülitatud, paketid jäid. Ubuntu 580.178 pakend jagab faile
teisiti: `apt upgrade` jättis NVIDIA kinni (kept back), `full-upgrade` kukkus
kaks korda —
- `libnvidia-opticalflow.so.1`: CUDA repos `libnvidia-compute`, Ubuntus
  `libnvidia-decode` → `--force-overwrite`;
- uus `libnvidia-gl-580` **Conflicts** `libnvidia-egl-gbm1` (CUDA repo) →
  `dpkg -r --force-depends libnvidia-egl-gbm1`, siis `dpkg -i --force-overwrite`.
- **`apt --fix-broken install` pakkus `nvidia-driver-580-open` EEMALDAMIST**
  (järgmine `autoremove` oleks viinud ka DKMS-i) — keelduda, paigaldada
  vahemälu `.deb`-id otse dpkg-ga.

**Koristatud 09.10:** 12.4 toolkit + runtime-teegid, `nvidia-settings`/
`libxnvctrl0` 610, vanad EGL/gpucomp/püsivara 159, `cuda-keyring`,
`cuda-ubuntu2404-x86_64.list.disabled`. Alles: 12.8 toolkit (44 paketti,
„local" — väljalülitatud repost, aga draiveriga konfliktita), `nvidia-modprobe`
610 (`apt-mark manual`; loob `/dev/nvidia-uvm`-i, Ubuntus asendust pole).
`rc`/`ic` konfijäägid (vanad kernelimoodulid, `nvidia-persistenced` 610) kahjutud.

**Persistence mode on nüüd VÄLJAS** — Ubuntu `nvidia-persistenced` käivitub
`--no-persistence-mode`-ga (CUDA repo oma lülitas sisse). Teenustele/treeningule
ükskõik (töötav protsess hoiab GPU lahti); tagasi = systemd drop-in.

**Järgmine samm: draiver 595-open** (`ubuntu-drivers devices` soovitab
`nvidia-driver-595-open`; saadaval ka 580/595/615 + server). 580 on pika toega
haru ja toetab CUDA 13.0-ni — torch `cu128` + llama.cpp 12.8 jaoks pole
595-st sisulist kasu (kiiruse määravad CUDA teegid, mitte draiveri haru).
Vahetama peaks (a) enne CUDA 13.x torch/llama.cpp peale minekut, (b) et püsida
Ubuntu soovitatud rajal. **Teha pärast Kurrendi v4 treeningut + hindamist, mitte
enne/ajal.** Käik: teenused maha → `sudo apt install nvidia-driver-595-open`
(peab eemaldama 580 metapaketi, MITTE midagi `cuda-*-12-8`) → reboot → kontroll:
`nvidia-smi` draiver = moodul, `loss-voimsuspiirid` (450 W, `no_turbo=1`),
torch GPU-arvutus, `import unsloth`, llama-teenused käivituvad + `/health`,
üks OCR-proov. Vana/uue mudeli holdout-võrdlus samal draiveril.

**Kontrollimata 09.10:** kas llama-teenused **käivituvad** puhastatud
süsteemiga (jooksid mällu laetud teekidega; `ldd` ahel terve). Esimene
käivitus pärast treeningut on see kontroll.

---

## 2. Kindlaks tehtud

### 2.1 llama.cpp pildipiir oli kogu segaduse põhjus

`clip.cpp: set_limit_image_tokens(8, 4096)` kärpis pilti **vaikides** ~8 % ja
kaotas marginaaliveeru. See, mitte mootor. Ahelaga PNG + `--image-max-tokens
5000` + `fit_to_grid()` on GGUF transformersiga pariteedis **mõlemal poolel**:

| | CER | muu | kiirus |
|---|---|---|---|
| trükk, 20 GT-lehte | 1,9 % vs 2,0 % | `<m>` 169 vs 170 | 6,2 vs 30,8 s/lk |
| käsikiri, 73 lehte | 4,1 % vs 4,1 % (mediaan) | — | 4,5 vs 20,8 s/lk |

**Kontroll, et kärbet pole:** tekstipäringu `prompt_tokens` lahutada pildiga
päringu omast. Peab tulema ~pikslid/1024, meil ~4 950. Alla ~4 100 = lipp puudub.
Mõõdetud 31.08 tootmisserveritel: 4 930 (print) ja 4 932 (hand). Täisjuurdlus:
`docs/arhiiv/llamacpp-juurdlus-20260827.md` (**selle põhijäreldus on surnud**).

### 2.2 `<m>` ja `<i>` on kaks telge, mitte alternatiivid

`<m>` = roll ja asukoht. `<i>` = tüpograafia. Toores VUTT: **4 985 / 8 505
(58,6 %) marginaalidest on `<m><i>…</i></m>`**, sest need ON lehel kursiivis.
41 teost on iseendaga vastuolus.

`strip_italics_in_marginalia()` võttis need maha → mudelile öeldi „marginaal ei
ole kunagi kursiiv", aga lehel ta on. Lipp: `keep_marginalia_italics=True`.

**Lõks: lipp on KAHES kohas ja mõlemas on vaja.** `build_vutt_dataset.py` kutsub
`clean_markup`'i juba andmestikku ehitades — kui seal lippu ei ole, on `<i>`
CSV-st juba kadunud ja `train_markup.py --keep-m-italics` ei saa neid tagasi.
Mõõdetud: ilma liputa kaob **4 851 `<i>`** (14 527 → 9 676).

### 2.3 Menii vealiik ja märgenduskatvuse katse

Vealiik: mudel **loeb** ääreveeru, aga ei nimeta seda — marginaaliread on
väljundis ~87 % ulatuses olemas, kas `<i>` sees või sildita. **See ei ole
nägemisprobleem.** Lehe kaupa on see puhas kas-või.

Katse 28.08 (`--keep-m-italics --valitud-lehekyljed`, 1 793 näidet) vastas
küsimusele „kas märgendamata lehed õpetasid `<m>` ära jätma?" — **jah**:

| telg | vana (20260827) | uus (mi-vl) |
|---|---|---|
| Menii sond, `<m>` 13 lehel | 70 | **207** |
| holdout `<m>` (GT 185) | 170 | **181** |
| holdout `<m>` sisu-CER | 13,1 % | **9,5 %** |
| holdout `cer_plain` | 0,9 % | 0,8 % |
| fraktuur, märke/lk | 1 669 | 1 663 |

Menii 10 „kadunud" lehest **6 taastus täielikult**. Tootmisahelas 98 → 205 `<m>`.
Lai A/B 147 lehel: `<m>` 590 → 635. **Fraktuur ei kannatanud** 132 märgendamata
Beckeri lehe väljajätmisest.

CER-i pealkirjanumbrit (3,4 → 1,4 %) **ei tohi võtta puhta võiduna** — see tuleb
valdavalt muutujast endast. Aus telg on `cer_plain`: muutumatu.
Täisraport: `docs/arhiiv/markup-katvus-20260828-tulemused.md`.

### 2.4 Noatera on lehepõhine ja pöördub mootorit vahetades mõlemat pidi

Trükipoolel: `<m>` on mõlemal mootoril 3 lehel, **aga eri lehtedel**.
Käsikirjapoolel sama, tugevamalt: leht `16590_senatsp_UAT_047_19_017` loobib
transformersil (ratio 4,88) ja on Q8_0-l korras; leht
`15116_trolldomskommiss…` loobib **kõigis viies jooksus**, mõlemas mudelis,
mõlemal mootoril.

**Kumbki mootor ei ole „see õige"**, ja treeninguga sama ahel ei ole
automaatselt parem. Loobid on **lehe**, mitte mudeli omadus — vt §3.

### 2.5 Treeningkomplekti märgenditihedus (trükk)

2 578 näidet: mediaan **0** `<m>`, p90 17, p95 23, p99 31, max 40.
`<i>` : `<m>` = 22 151 : 8 320. `data/lehekyljed/metadata_markup.csv` on kogu
toores 1500 lk ja seal on `<m>` arv **0**:

| grupp | lk | tag'idega | `<i>` |
|---|---|---|---|
| Gezeliuse Lexicon 21–440 | 420 | 420 | 12 493 |
| Comenius Ianua 1–274 | 273 | 0 | 0 |
| Becker 1644 (fraktuur) | 140 | 0 | 0 |
| muu (disputatsioonid jm) | 640 | 0 | 0 |

**Ainult see 640 on vale signaal** — ääremärkused ON neil lehtedel olemas ja
transkriptsioonis sildita. Lexicon ja Ianua on ausad nullid.

**Becker 1644** on aus `<m>`-null (üks veerg, ääremärkusi ei ole), aga **vale
`<cs>`-null**: ta vahetab pea igal lehel fraktuuri ja antiikva vahel, sildita.
Ta on ühtlasi ainus tõsine fraktuuriallikas (138 lehte `⸗`-ga). Kasutaja otsus
28.08: **sildita Becker jääb VÄLJA**, ta tuleb ainult `data/vutt` kaudu.

**Sama leht kahes allikas** on halvim signaal: duplikaadiotsing leidis
`data/lehekyljed` ↔ `data/vutt` vahel **40 identset lehte**, kus VUTT-i versioon
on märgendatud ja 1. etapi oma mitte (ühel paaril `<m>` 23 vs 0). Kõik 40 on
„muu" grupis; kui „muu" kunagi tagasi tuleb, tuleb see enne puhastada.

`data/vutt` ehitatakse VUTT-i **öisest** backupist (03:15, seis 00:15) — samal
päeval tehtud töö on snapshot'is alles järgmisel hommikul. `SOURCE.txt` hoiab
kuupäeva; 28.08 avastati, et CSV oli 24 päeva vana.

### 2.6 Tokenieelarve

Max järjend **7 999 / 8 192** (`--keep-m-italics`-iga). Halvim teoreetiline
kombinatsioon 8 127. **Kärbet ei ole, `max_seq_length` ei vaja tõstmist.**

### 2.7 Mis on VALE varasemates märkmetes

- „llama.cpp mtmd ei näe marginaaliveergu" → §2.1, ümber lükatud.
- „trükipoolel GGUF-i ei kasuta" → §2.1, ümber lükatud.
- „`loop_detect.py` annab `D. D. D.`-le valehäire" → **ei anna.** `is_looped()`
  viskab viimase sõna ära, sabaks jääb `D. D.` = 2 kordust < 3. Alles neljas
  kordus annab häire. Väide sündis teoreetilisest arutlusest ja rändas kahte
  dokumenti. Päris probleem on §6.4.
- „`<cs>` regressioon holdoutil (16 → 11)" → 147 lehe peal 166 → 160, müra.
- „`print-base-r64` näeb marginaali paremini" → §2.3, nägemine ei ole telg.
- „Teenuse juhise parandamine (`INSTRUCTION` → `KURRENT_INSTRUCTION`) on tasuta
  võit" → **CER-i võitu EI OLE** (mõõdetud 31.08, 0,1 pp). Juhis on siiski
  01.09 mudelipõhiseks tehtud — selguse, mitte täpsuse pärast, §3.3.
- „Uus Kurrendi mudel kaotab lühendi `u.`, see on regressioon" → **ei ole
  viga**, kasutaja otsus 31.08: lühend võib olla nii või naa, sisu on tähtis.
- „Tokenivaru on 50" → tegelik 343 (193 lipuga).

### 2.8 Pildi resolutsioon ei ole käsikirja pudelikael (sond 03.12.2026)

**Sama v7 checkpoint** (`kurrent-20261124-Q8_0`) v7 holdoutil (270 lk) nelja pildieelarvega
(`scripts/res_sond.sh`, võrdlus `scripts/res_sond_vordle.py`, `eval_kurrent.py --pixels=N`; kärbet ei olnud,
visuaaltokeneid = px/1024 igal eelarvel). Keskmine CER:

| | 3,07 MP | **5,12 MP** (praegu) | 6,55 MP | 8,19 MP |
|---|---|---|---|---|
| KOKKU 270 | 6,56 | 6,57 | 5,98 | 6,08 |
| ilma leibniz_val, 260 | 4,96 | **4,81** | 4,82 | 4,84 |
| kontroll (≤5,12 MP lähtepilt, 56) | 5,02 | 4,91 | 4,90 | 4,91 |
| s/lk (llama.cpp) | 3,0 | 4,5 | 5,6 | 6,8 |

- **Praegune 5,12 MP on platool.** Ülespoole: 0 võitu (suurtel lehtedel 17 paremaks / 15 halvemaks >1 pp =
  müra). Allapoole: väike kahju (+0,15 pp, 35 halvemaks / 11 paremaks).
- **KOKKU võit tuleb ainult leibniz_val-ist** (52 → 36 %): ladina käsikiri, **kahelehelised pildid** (`…r-…v`,
  13–23 MP), kus iga lehekülg saab pool eelarvest; kaalub ühe tsükliga leht 0006 (318 → 192 %).
  → sihitud lahendus = topeltlehe pilt pooleks enne OCR-i, mitte üldine resolutsioonitõus.
- Mälu: 8,19 MP lisab teenusele ~0,5 GB (25,6 → 26,1 GB koos trükiserveriga) — mahuks, aga pole põhjust.
- **Järeldus v8 jaoks:** kõrgema resolutsiooniga treening (GPT soovitus 03.12, E1) **ei ole prioriteet** —
  sisendinfo jõuab mudelini; vead on valdavalt keelelised / GT-st (vrd Klinger §3.4k). Hoiatus: >5,12 MP oli
  treeningjaotusest väljas, aga 3,07 MP tulemus (pea muutumatu) näitab sama: mudel on resolutsiooni suhtes tundetu.
- Korduvus: 25.11 jooks vs 03.12 5,12 MP, sama seadistus: 7/270 lehte erinevad >1 pp (-np 4 batch'i mittedeterminism).

**Kõrvalleid (03.12, adapteri võtmed):** v7 LoRA katab keelemudeli (Gated DeltaNet `in_proj_qkv/z/a/b`, `out_proj`,
täistähelepanu `q/k/v/o`, MLP; 173 M) ja ViT 27 plokki (`qkv`, `proj`, `linear_fc1/2`; 31 M), **aga mitte
`visual.merger`-it ega patch embed'i** — Unslothi regex nõuab teekonnas `attn|mlp`. Rocketi keskkond = LOSS
(unsloth 2026.5.8, transformers 5.2.0, peft 0.18.1). §3.4m p 0c „külmutatud keelemudel + projektor" eeldab, et
merger treenib — tuleb lisada (`target_modules` või `modules_to_save`).

---

## 3. Kurrendi (käsikirja) mudel — versioonid ajajärjestuses

§3.1–3.4 = esimene oma mudel `kurrent-20260829`; §3.4b–g = v2, v4, v5 (v5 tootmises); §3.4h–k = v6, v7;
§3.4l–m = v8 plaan. Ajaloolised jaotised on alles põhjenduste pärast — **kehtiv seis on päises ja §3.4k/m-s**.

**`kurrent-20260829`:** treening 29.08 14:15 → 31.08 02:35 (**36,3 h**, 4244 sammu, 2 epohhi,
16 971 näidet, baas `unsloth/Qwen3.5-9B`, r=64, loss 0,132).
Täisnumbrid: `docs/kurrent-20260829-tulemused.md`.

### 3.1 Võit on selge — aga vaata mediaani, mitte keskmist

| jooks | med-CER (loopideta) |
|---|---|
| vana bf16 (20260602) | 6,5 % |
| **uus bf16** | **4,1 %** |
| **uus Q8_0** | **4,1 %** |
| uus 1. epohh | 4,9 % |

**Uue mudeli koond-CER bf16-l on 13,9 % — täpselt sama mis vanal. See on
juhus**, mitte tulemus: mõlemal veab sama üks loopinud leht keskmise üles.
Keskmine on paksusabaline, otsustav mõõdik on mediaan loopideta lehtedel.

**23 lehel, mida vana mudel treeningul ei näinud** (aaeb, hanse, dresdner_1665,
senatsprotokolle): mediaan **8,6 % → 4,0 %**. See on ausaim võrdlus — puuduvate
andmete parandus (20260602 vaikne piltide-puudumise viga, +4 259 lk) tasus end
ära.

**Teine epohh tasus end ära** — erinevalt 20260602-st: mediaan 4,9 % → 4,1 % ja
kadus katastroofiline loop (1. epohh läks ühel bullingeri lehel lõhki,
ratio 27,07). Jooksu poole lühemaks lõigata ei tasu.

### 3.2 Kaks asja, mida treening EI parandanud

**Loobid ei ole andmete puudus.** senatsprotokolle'i 229 lk lisamine parandas
allika mediaani 20,0 % → 7,2 %, aga just see üks leht, mille pärast neid muu
hulgas lisati, loobib transformersi teel edasi ja **läks hullemaks**. Õppimine
toimus; loop on lehe omadus (§2.4). Lahendus on kliendipoolne loobituvastus.

**`bullinger_autoren` +2,0 pp halvemaks** (9 lk, 8,1 % → 10,1 %) — ainus
tõsiseltvõetav regressioon. Hüpotees (KONTROLLIMATA): andmestikku ei
tasakaalustatud, rootsi ametkonnamaterjali mass kasvas. Enne midagi ette
võtta: vaata neid 9 lehte silmaga.

### 3.3 Teenuse juhis on nüüd sama, millega treeniti (01.09)

Kuni 01.09.2026 saatis teenus käsikirjamudelile `INSTRUCTION`-i, mitte
`KURRENT_INSTRUCTION`-it. **Mõõdetud 31.08, sama 73 lehte, sama server:**

| | CER | sõnaalguliste suurtähtede osakaal | `u.` osakaal |
|---|---|---|---|
| ground truth | — | 19,7 % | 2,0 % |
| `KURRENT_INSTRUCTION` | 7,6 % | 19,8 % | 3,3 % |
| `INSTRUCTION` (teenuse oma) | 7,5 % | 19,7 % | 3,3 % |

**CER-is eristamatud** — juhise vahetamine ei ole kvaliteedivõit ja seda ei
tohi sellisena esitleda. **Muudetud siiski 01.09 kasutaja otsusega, ja põhjus ei
ole CER:** juhis oli treeningus sees kogu aeg, seega on ta osa mudeli
sisendjaotusest. Teistsuguse juhisega päring on definitsiooni järgi jaotusest
väljas, ka siis kui 73 lehte seda juhuslikult välja ei too. Peale selle tekitasid
kaks lahknevat konfiguratsiooni (teenus üht juhist, `eval_kurrent.py` vaikimisi
teist) segadust: mõõdetud seis ei olnud kunagi see, mis tootmises jooksis.

Teenuses on nüüd `INSTRUCTIONS = {"print": INSTRUCTION, "hand":
KURRENT_INSTRUCTION}`; `get_instruction()` ja `get_chat_template()` võtavad
tüübi. **Nähtav muutus väljundis:** reavahetuse sidekriips `-` → `¬` (VUTT-i
käsikirjakokkulepe, `KURRENT_INSTRUCTION` p 3) ja käsikirjaväljundis ei ole enam
XML-märgendeid isegi juhuslikult — trükijuhis neid nõuab, Kurrendi oma keelab.
Sondeeritud `data/test/hand/1689-2_lk004.jpg` peal, mõlemad juhised sama serveri
vastu.

### 3.4 Holdout ei sisalda VUTT-i päris žanre

VUTT `crx9xb/1` („kirjad Kambjast", herrnhutlaste eestlastest vendade kiri)
võrdlus näitas, et **uus mudel loeb sisu selgelt paremini** — vana andis mõttetu
„mit meiner *hohen* darinnen leben", uus loeb „Herzen"; samuti dich/das,
Wunden/Munden, Gemeine/Gemeinde (7×), sie/Sir, den/die. Uue vead: „Edo" pro
„Lodo"; mõlemad jätsid kohanime „Cambij" transkribeerimata.

Aga: Kambja kirjad ja XVII saj Tartu ladina protokollid **ei ole korpuses
esindatud**. §3.1 numbrid kehtivad **arhiivikorpuste** kohta ja ei ütle VUTT-i
kasulikkuse kohta midagi. Enne järgmist treeningut lisa holdouti päris VUTT-i
materjali, muidu jääb iga järgmine jooks sama nurga taha.

Vana diagnoos on siin endiselt elus ja nüüd kinnitust saanud: **herrnhutlaste
lühendisüsteem ja eesti kohanimed saksa kujul** on mudelile võõrad. Vt
`docs/arhiiv/kurrent-strateegia.md` ja mälu `kurrent-korpuse-keeleline-auk`.

### 3.4b Andmestik v2 (02.10.2026)

`data/kurrent/` on ümber ehitatud (`scripts/build_kurrent_v2.py`), **18 908 rida**:
vana 17 044-st jäi 10 044 (Zürich 8 000 → 1 000), lisandus 7 571 dedup'itud
kurrent_xix mitte-Zürichi lehte (sh **2 566 XVIII saj saksa**, Greifswaldi
konsiilium) ja 1 292 `hanse_kurrent_xvii`. `vutt_horedad` 27 (värskeim VUTT).
Põhjus ja audit: `docs/kurrent-andmestikud.md` „Ülevaatus 2026-10-02".

- Uued allikanimed: `kurrent_xix_zurich` (endine `kurrent_xix`),
  `xix_read_1750_99/1800_49/1850_99/1900/dateerimata`, `hanse_kurrent_xvii`.
  Vanad allikata read (aaeb, jonkopings) said sildi. Täpne projekt:
  `data/kurrent/projektid.csv`.
- **Holdout 133** = vanad 73 MUUTMATA (vana↔uue mudeli võrdlus) + 10 iga uue
  allika kohta. Vana mudeli võrdluseks filtreeri eval vanade 73 peale.
- Vana andmestik ja ehitamise lähteandmed (HF cache) on
  `~/_kustutamiseks_20261002/` all — kustutab kasutaja.
- Treeninguks: `train_kurrent.py` ilma muudatusteta; ~11 % rohkem näiteid →
  ~40 h 2 epohhiga.

### 3.4c Treening 02.10.2026 — kolm muudatust retseptis

Võrreldes 29.08 jooksuga muutus lisaks andmestikule (§3.4b) kolm asja.
Puhast A/B-d ei tehtud, sest üks jooks võtab ~35–40 h:

1. **`train_on_responses_only`.** Juhis (375 tokenit, identne igas näites)
   oli 47 % kaotokenitest. Kontrollitud collatoriga: treenitav osa on nüüd
   `<think>\n\n</think>\n\n` + transkriptsioon + `<|im_end|>`.
   **Kadu ei ole 29.08 numbriga (0,132) võrreldav**, võrdle holdouti CER-i.
2. **Üle 8192 tokeni näited välja** (2 koenigsfelden_adhr lehte, kuni 15 754
   tokenit). Pikkuse hinnang on tegelikust +16 tokenit (kontrollitud 6 näitel).
3. **Baas bf16, mitte 4-bit** (`--16bit`). Mõõdetud `--test`-iga 20 PIKIMA
   näite peal (6 987–7 737 tokenit): 4-bit 19,7 GB / 160 s, **bf16 28,0 GB /
   129 s** (−19 %). Kaart 32 GB.
   **Päris jooksus kiirusevõitu EI OLE:** 32,7 s/samm vs 29.08 4-bit
   30,8 s/samm, ETA ~42 h. −19 % kehtis ainult pikimatel näidetel.
   nvidia-smi näitab jooksu ajal 30,9 / 32,6 GB — varu ~1,7 GB, OOM-i korral
   `--resume --16bit`.
   **Ainus põhjus** on treeningu ja inferentsi kooskõla: QLoRA adapter õpib
   osaliselt kompenseerima NF4 kvantiseerimisviga, mida tootmise bf16 → Q8_0
   baasis ei ole. Oodatav võit on VÄIKE (QLoRA artikkel: NF4 ≈ 16-bit LoRA).
   Ainus otsene vihje: testis sama 20 näite ja seemnega oli bf16 kadu igal
   5 sammul 0,07–0,15 madalam (1,66 vs 1,76) — 5 sammu, mitte tõend.
   Kui see jooks ei ole 29.08-st parem, ei tea me, kas süü on andmetel või
   siin — kolm muudatust korraga on teadlik kompromiss.

LoRA r=64/alpha=64 jäi: vead on tähekuju-lugemisvead, mitte mahupiirang
(arutelu 02.10).

**Holdouti kontroll (02.10, enne võrdlust loe):** vanad 73 on uues
`holdout.txt`-is alles, GT-tekst ja pilt baithaaval identsed vana andmestikuga
(`~/_kustutamiseks_20261002/data_kurrent_vana_17044/`). Vana mudeli väljundid:
`data/kurrent/eval/kurrent-20260829-Q8_0/`. Teksti duplikaate holdout↔treening
ei ole. **Pildi duplikaate on 3, kõik vanade 73 seas ja olid ka 29.08
treeningus** (leke oli mõlemas jooksus ühesugune):

- `11771_bullinger_au_1209460_0002_49174186.jpg` — sama pilt treeningus 6×
  (11741/46/50/60/66/76), eri transkriptsioonidega
- `16441_aaeb_xiv_xvi_3680035_0013_76516926.jpg` — 3× (15236, 16375, 16515)
- `15464_aaeb_xiv_xvi_1627450_0002_60945177.jpg` — 1× (16494)

**Aus võrdlus = 70 lehte**, need 3 mõlemast välja. Uued 60 on puhtad; vana
mudel tuleb nende peal eraldi läbi lasta.

**Kõrvalleid, `bullinger_autoren`:** sama pilt esineb eri ID-dega mitu korda ja
eri GT-ga, üks neist rämps-HTR (`11766`: „lo illis oii m coditit detit…").
Kandidaat §3.2 bullingeri regressiooni seletuseks — kontrollimata, kui
laialt see allikas levib.

### 3.4d Andmestik v4 (04.10.2026) — iga allikas auditeeritud

GT-kontroll (§6.11 c) leidis, et PAGE XML-i ehitajad jätavad **tühja
TextLine-i vaikselt vahele** → GT-st puuduvad pildil olevad read. Allikas:
CITlabi „Matcher" automaatjoondus — **kogu Zürich** (999/1 000), Escher,
semper, Pyl, parthey, hufeland, nn_msgermqu — ja Bullinger (lisaks mitu
XML-versiooni sama faili kohta). ≥ 2 tühja reaga lehtedest 58 % on
GT-kontrolli kandidaadid, 0–1-ga 3–5 %. GT-kontroll üksi seda ei püüa
(Zürich: CER 0,5 %, mudel õppis samad read vahele jätma) → kõik allikad
auditeeritud XML-i tasemel; Dresdneri vana TEI-ehitaja oli eraldi katki.

**`data/kurrent_v4/` = 18 973 rida** (treeninguks 18 843): v2 − osalise GT-ga
lehed (xix 1 684, Zürich 999, Bullinger, Trolldom 19, Königsfelden 3);
Bullinger 1 837 → 709 (parim XML-versioon); Dresdner 241 → 166 (uus ehitaja);
+2 463 DTA Kosmos-Nachschriften (9 kätt 1827–29), +707 Geusau reisipäevik 1740,
+386 Sandersi kirjad (DTA TEI täistekst); Escher 201 → 768.
**Holdout 133 → 130**: −23 katkist, +20 DTA (Geusau 10, Kosmos 10). Detailid, auditi tabel ja
skriptid: `docs/kurrent-andmestikud.md` „Ülevaatus 2026-10-04".

Parandus: ridade vahelejätmine EI tulnud alles v2-ga — 29.08 andmestikus oli
8 000 Zürichi Matcheri-lehte. Vanade 73 holdout-lehe võrdlus (29 vs 31 rida)
oli osaliselt vigase GT peal. Tagasivahetust pole vaja; järgmine treening v4-ga
(nädalavahetus 10.–11.10). Zürichi täistekst on olemas (Zenodo 10517999),
taastamine järgmises iteratsioonis.

**Kontrollnimekiri: kohe kui GT-kontroll on valmis (~05.10 17:00)** — sammud 1–6 TEHTUD 05.–06.10 (vt `kurrent-andmestikud.md` „GT-kontroll ja väljavõtt"); lahti ainult 7.

1. Jooks lõppenud? `tail logs/gt-kontroll-20261004-1535.log`
   (viimane rida `[18775/18775]`), siis `venv/bin/python scripts/gt_kontroll.py --aruanne`.
2. Kandidaadid allikate kaupa üle (`--naita <tüvi>`, paar näidet allika kohta):
   GT viga vs raske käsi. v2-st pärit lehti on mudel treeningus näinud →
   CER ≥ 10 % on tugev GT-vea märk, aga ära viska tervet allikat silmaga
   vaatamata välja.
3. **Vahetus** (enne seda EI tohi `data/kurrent`-i puutuda — jooks loeb seda):
   ```bash
   K=~/_kustutamiseks_20261005; mkdir -p $K
   mv data/kurrent $K/data_kurrent_v2          # vabaneb ~5 GB (v4-st välja jäänud lehed)
   mv data/kurrent_v4 data/kurrent
   # tööriistade väljundid kaasa — gt_kontroll jätkab tüve järgi, eval/oesel loevad siit
   mv $K/data_kurrent_v2/{gt_kontroll,eval,oesel} data/kurrent/
   rm -rf data/kurrent_v3 data/bullinger_v3 data/dta_kosmos data/dta_lisa data/escher_lisa data/dresdner_v2 data/dta_tei/img
   ```
   Vahekaustad on ainult CSV-d + hardlinkid (kokku ~40 MB) ja skriptidega
   uuesti ehitatavad. `data/dta_tei/*.xml` JÄÄB (TEI vahemälu, 9 MB).
4. **Uued lehed läbi sama mudeli:** `venv/bin/python scripts/gt_kontroll.py --paralleel 3`
   — jätkab tüve järgi, st teeb ainult `dta_*`, `esch_*`, `blv3_*`, `dresdner1665_*` (~5 000 lk, ~7 h).
   NB: gt_kontroll jätab holdout'i vahele → 20 DTA holdout-lehte vaata silmaga
   (`build_dta_kosmos.py --naita <id> <nr>` vs pilt).
   Siin sõelu AINULT struktuurselt (väljund GT-st > 1,3× pikem, loop, GT algab
   keset lehte) — mudel ei ole neid käsi näinud, kõrge CER ei tõenda GT viga.
5. Kandidaadid (2 + 4) välja `data/kurrent/metadata.csv`-st (skript on veel
   kirjutamata; holdout jääb puutumata), dokumenteeri `kurrent-andmestikud.md`-sse.
6. `venv/bin/python scripts/train_kurrent.py --test --16bit` — NB: `--test` võtab ALATI 20 pikimat
   näidet, rida `Andmestik:` näitab siis 20. Kontrolli, et `Hoiatus`/`Üle … tokeni` ridu ei ole ja
   `Holdout: 130`; täisandmestik = metadata.csv 18 846 − 130 = **18 716**. Jõudega OCR-teenus hoiab
   GPU-l ~26,5 GB → mudeli laadimine kukub `meta tensor`-iga; see on oodatav, testi treeningupäeval.
7. Treening v4-ga nädalavahetusel 10.–11.10 (retsept §3.5; OCR-teenus maas, teavita kasutajaid).
   **Enne `train_kurrent`-i** (teenus on juba maas): `scripts/prompt.py` `KURRENT_INSTRUCTION`-isse
   reegel „lühendusmärk (rõhtjoon tähe kohal, nasaal/geminatsioon) = makron U+0304, mitte tilde"
   — GT on v4-s juba makroniga (VUTT ADR 0062). **Valmis patch:** `git apply logs/prompt-kurrent-makron-v4.patch`
   (06.10; v4 kontrollitud: 18 846 rida, holdout 130, tilde 0, makron 5 135, NFC, pilte puudu 0).
   Patch muudab ka pika s-i rea: „ſ – transcribe as ſ" → „long s (ſ) – transcribe as round s".
   **Pikk s ühtlustatud 06.10:** ſ oli ainult 445 lehel (senatsprotokolle 229, dresdner_1665 165,
   xix_read_dateerimata 51), juhis käskis ſ-i, ülejäänud 18 400 lehte s-iga → `metadata.csv` ſ → s
   (varukoopia `metadata.csv.bak-pikk-s-20261006`), `build_kurrent_v4.py` teeb sama, `eval_kurrent.py`
   võrdsustab ſ ≡ s (holdoutis 7 ſ-lehte; vanad jooksud jäävad võrreldavaks). Kasutaja: kurrentkirjas
   on pikk s niikuinii reegel, VUTT-i toimetajad käsikirjas seda ei erista. Teenus laeb juhise käivitusel `prompt.py`-st →
   juhis ja mudel lähevad tootmisse KOOS (§3.3); varem muutes saaks vana mudel uue juhise.
   NB: trüki-`INSTRUCTION` ütleb veel „ũ, ñ, õ – keep as is (tilde preserved)" — see muutub
   trükimudeli järgmise treeninguga (VUTT #533 samm 4), mitte nüüd.
   `~/_kustutamiseks_20261002/hf_cache/` kustutatud 11.10 pärast evali.

### 3.4e Treening v4 (09.–11.10.2026) — tootmises 11.10

Treening 09.10 13:21 → 11.10 07:05, 4 680 sammu, 18 716 näidet, holdout 130, retsept §3.5
(bf16, responses-only, makron + ſ→s juhis). train_loss 0,261 (v2 0,296; koostis erineb, ei ole
otse võrreldav). Eval `scripts/kurrent_v4_eval.sh` (v2 skripti koopia), logi
`logs/kurrent-v4-eval-20261011-0926.log`, väljundid `data/kurrent/eval/kurrent-20261009-Q8_0`.

Q8_0, 127 lk (3 pildileket väljas), loopideta: mediaan 3,1 → **2,4 %**, keskmine 5,7 → 4,3 %;
leht-lehelt parem 29 / halvem 13 / ±1 pp 82. Oesel lk 3: CER norm 1,6 → 1,5 %, WER 8,4 → 8,0 %,
„Eresparre" 3× → 0× (Ekesparre õige). Suurimad võidud: dresdner_1665 20,4 → 1,6 (v2 kordas vana
katkise TEI-ehitaja laiendusi), dta_geusau 3,2 → 1,6, dta_kosmos 2,1 → 1,2, krigshovratt 7,2 → 4,1.
Regress ≤ 0,3 pp (xix_read 1750–1900, hanse17; n 8–10) — müra piires.
Loope tabelis 1 → 3, päris loop ainult üks: hanse17 `25791` (lõik 20×, ratio 4,5). 13220 ja 15116
on osalise GT lävendiartefakt (v2 samadel 1,39 / 1,48).
NB: `vordle_kurrent.py` rühmasildid („vanad 70", „uued 60") on v2 holdouti järgi — v4 holdoutiga
loe rida „kõik". 04.10 eval-kaust jooksis enne makroni/ſ→s juhist, seega „vana vs vana" rida
mõõdab juhise mõju, mitte determinismi.

### 3.4f Andmestik v5 (12.10.2026) — treenitud 14.10, tootmises (§3.4g)

`data/kurrent_v5` (`scripts/build_kurrent_v5.py`, kuivkäivitus `--dry-run`, uuesti `--uuesti`):
**19 355 rida, holdout 145** (v4 130 + Leibniz val 10 + Klinger 5). Alus `data/kurrent` (v4 pärast
GT-kontrolli väljavõttu). Pildid hardlink-itud. Commitimata (ka `build_dta_kosmos.py --add`).

| | lehti | märkus |
|---|---|---|
| Leibniz clean | 248 | eScriptorium; `DigitizationArtefactZone`/`GraphicZone` välja, `MarginTextZone` sees |
| Leibniz val | 27 | 10 holdout (ladina, eri dokumentidest, seed 3407) + 17 treeningusse |
| Gwalther | 142 | CC BY-NC 4.0 |
| Klinger (VUTT #576) | 92 | `data/rieger/klapitus/klinger_gt_vutt` (`ehita_gt_vutt.py`); holdout 5 = üks leht kirja kohta (CXXXI, CXXXVIII, CLII, CXC, CXCVIII) |
| DTA Kosmos/Geusau/Sanders | 3 555 | tekst asendatud `data/dta_{kosmos,lisa}_v5`-ga (vt allpool) |

**Interlineaarne lisandus = `<add>…</add>` lisamiskohas** (VUTT ADR 0067, PR #578). GT-s 1 144 `<add>`
(DTA 1 089, Klinger 55). `build_dta_kosmos.py --add`: `place` superlinear/sublinear/left/right →
`<add>` (mitmerealine lisandus märgendita); `across` (DTA-s ülekirjutus `<subst><del #ow>…<add across>`)
ja intralinear märgendita; **`<subst>`-is kustutatud osa alati välja**, ka `del #s` — v4-s olid
kustutatud ja uus sõna kokku liimitud („oderund", „ThierPilz", „nichtnirgend"; 675 lehte muutus
peale `<add>`-i); **pliiatsikäe** (`hand="#…pencil…"`, enamasti „unbekannter Schreiber"/arhivaar)
add/note/fw välja, pliiatsi del/hi jätavad tindis teksti. Leibnizi `InterlinearLine` (329, mediaan
1 sõna) jääb omaette reaks — sõnakoordinaate ei ole, lisamiskohta ei saa (ADR 0067: PAGE XML jääb).
Klingeri `<m>` → tavatekst, rea lõpu ⸗ → ¬ (Kurrendi juhis; VUTT-is jääb ⸗).
Mudeli eval peab mõõtma `<add>`-i: CER sama etaloni vastu, lisamiskoha õigsus eraldi (ADR 0067).

**v5m (13.10, kasutaja otsus): veeris `<m>`-ina.** `build_dta_kosmos.py --add --marg` → `data/dta_{kosmos,lisa}_v5m`
(note place left/right/margin → iga rida omaette `<m>` ankurrea ette; v5-s lõikas märkus põhirea kaheks ja jäi
märgendita), `build_kurrent_v5.py --marg` → **`data/kurrent_v5m`**: Leibnizi MarginTextZone read kõrguse järgi
peremeestsooni ridade vahele, Klingeri `<m>` alles. **437 lehte / 2 825 `<m>`-rida** (DTA 304, Leibniz 131, Klinger 2);
muud read v5-ga identsed; holdout sama (145, neist `<m>`-iga 8). `KURRENT_INSTRUCTION_V5` p 7 + `<m>` reegel
(trükijuhise p 10 sõnastus); `train_kurrent.py --data-dir` vaikimisi `data/kurrent_v5m`. Pikkuse audit: välja 13, kärbitakse 0.
Põhjus: senatiprotokollides jms on professorid ja otsused veerisel — ilma `<m>`-ita sulas see põhiteksti.

**ENNE TREENINGUT (avatud):**
1. **Juhis.** `KURRENT_INSTRUCTION` p 7 „Do not add any XML tags" on `<add>`-iga vastuolus. Teenus
   (`kataloogi-jalgimine-ja-ocr.py`) impordib SAMA konstandi → selle muutmine viiks uue juhise v4
   mudeliga tootmisse järgmise restardiga. Ettepanek: `prompt.py`-sse `KURRENT_INSTRUCTION_V5`
   (p 7: „Insertions written above or below the line, or in the margin with a mark showing where they
   belong: transcribe them at that point as <add>text</add> … No other XML tags"), `train_kurrent.py`
   + `eval_kurrent.py` kasutavad seda; teenus lülitub `_V5`-le alles uue mudeli tootmisse viimisel.
   **TEHTUD 13.10 (kasutaja otsus):** `KURRENT_INSTRUCTION_V5` prompt.py-s, train_kurrent.py kasutab seda,
   eval_kurrent.py `--prompt kurrent_v5`. Teenus jääb vana juhise peale — v5 mudeli tootmisse viimisel
   lülitada teenus (`kataloogi-jalgimine-ja-ocr.py` "hand") JA VUTT-i `server/ocr_prompts.py` hand-juhis koos.
   Treening jookseb TÜ HPC Rocketis (H200), mitte LOSSis.
2. **Vahetus** `data/kurrent` → varukoopia, `data/kurrent_v5` → `data/kurrent` (gt_kontroll/eval/oesel
   kaasa, nagu v4 vahetusel). `train_kurrent.py` loeb fikseeritud teed. Siis `--test --16bit`.
3. **MAX_SEQ**: 43 lehte > 6 000 tähe (Leibniz clean 34, val 2, xix 6, trolldom 1) — `--test` näitab, mitu
   ületab 8 192 tokenit ja jääb välja.
4. **Tootmisse viimine** eeldab VUTT-i redaktoris `<add>`-i tuge (ADR 0067 lahtine: välimus) — praegu
   näitab redaktor täge toorena.
5. VUTT-i Klingeri lehed on osaliselt AJUTISELT „Valmis" (76 lk, VUTT /data `git log --grep "ajutiselt Valmis"`)
   → hiljem tagasi „Parandatud"-ks; GT ehitada uuesti, kui lehti parandatakse.

### 3.4g Treening v5 (13.–14.10.2026, TÜ HPC Rocket) — tootmises 14.10

Rocket H200, töö 2265702: 17 h 24 min, 4 800 sammu, train_loss 0,2655 (lõpukadu ~0,15–0,17), ~39 €.
Adapter `models/qwen3.5-ocr-kurrent-20261013` (sha256 klapib Rocketiga; epohh-1 adapterit EI toodud),
GGUF `models/gguf/kurrent-20261013-{BF16,Q8_0}.gguf` + `mmproj-kurrent-20261013-F16.gguf`.

Eval `scripts/kurrent_v5_eval.sh` (v5m holdout 145, Q8_0, CER märgenditeta; `eval_kurrent.py`/`vordle_kurrent.py`
`--data-dir`, väljad gt_m/out_m/gt_add/out_add/cer_raw). Loopideta mediaan v4 2,6 % / v5 2,8 % (müra piires),
**keskmine 13,4 → 7,1 %, loope 6 → 3**; Leibniz 23,7 → 18,0, Klinger 16,1 → 6,6. Halvemad: xix_read_1850_99
2,9 → 5,9 (üks leht 17281 — GT lugemisjärjekord, veeris on XML-is ees), koenigsfelden 1,8 → 3,1, aaeb 2,9 → 3,5.
Oesel lk 3 1,5 → 1,4 %. `<m>` GT 72 / v5 100 (v4 0), `<add>` GT 10 / v5 6. Nimekontroll holdoutil
(nimekuju GT-s ja väljundis): v5 õige 648 vs v4 275.

Tootmisse 14.10: `llama-server-hand` → `kurrent-20261013` (unit, kasutaja sudo); teenus + `reocr_vutt.py`
`KURRENT_INSTRUCTION_V5` (b0ac210). VUTT: PR #599 (Gemini käsikirjajuhis p 7 = V5 p 7 + tekstinäide),
PR #600 (naaberlehe tekst servas ei ole veeris). Tagasitee §1.

### 3.4h Andmestik v6 (14.10.2026) — ei treenitud eraldi, sai v7 aluseks (§3.4k)

`data/kurrent_v6` (`scripts/build_kurrent_v6.py`, tuvastus `scripts/veeris_tuvastus.py`; LOSS 219c2c6,
9a106bb, 6d8adaa): **18 238 lehte, holdout 132**, `<m>`-ridu 12 128 (v5m 2 825), `<add>` 2 176 (v5m 1 144).
Veeris `<m>`-ina ja interlineaarsed lisandused `<add>`-ina KÕIGIS PAGE XML-i allikates, duplikaadid ja
naaberlehe tekst välja. Reeglid, numbrid ja teadaolevad vead: `kurrent-andmestikud.md` „v6 (2026-10-14)".

**Treeningul:** Rocketis on v5m pildid olemas → üles ainult `metadata.csv`, `holdout.txt`, `projektid.csv`,
pildid hardlink v5m-ist; `train_kurrent.py --data-dir data/kurrent_v6`. Holdouti GT muutus (`<m>`, `<add>`,
välja võetud lehed) → v6 eval EI ole v5 numbritega võrreldav; baasiks jooksuta v5 mudel v6 holdoutil.
Kasutaja 14.10: treeninguga ootame, enne otsitakse veel materjali (eriti ladina). Arutelus: Gemini lagi
v6 holdoutil mõõta; 27B käsikirjamudel (2 × 27B Q4 ei mahu 5090-sse, 27B Q4 + trükk 9B Q6 napilt).

### 3.4i v7 uued allikad (22.11.2026) — v7-s sees (§3.4k)

**Reegel (kasutaja 22.11): VUTT „Valmis" = treeningus.** Editsiooniga klapitud lehed (segu-GT: read,
`¬`, foliatsioon meie mudelist; sõnad editsioonist) kirjutati VUTT-i ja edukalt klapitud lehed märgiti
skriptiga „Valmis" (kommentaar igal lehel). Treeningu GT ehitatakse VUTT-ist; lipuga lehed on VUTT-is
ülevaatusgrupis ja tulevad kaasa, kui keegi need „Valmis"-iks märgib → allikas uuesti + topeltkontroll.

| allikas | kaust | lehti | holdout | ehitaja (`<VUTT-i kaust>`) | ülevaatusel VUTT-is |
|---|---|---|---|---|---|
| `klinger_vutt` | `data/rieger/klapitus/klinger_gt_vutt` | 155 | 17 | `rieger/klapitus/ehita_gt_vutt.py` | „Klingeri ülevaatus": szbnsm 15 + Morgenstern 27 |
| `kantiana_vutt` | `data/aa_kant/gt_vutt` | 388 | 61 | `aa_kant/ehita_gt_vutt.py` | „Kantiana ülevaatus" 123 |
| `vasar_jbc88t` | `data/vasar/gt` | 32 | 3 | `vasar/ehita_gt_vutt.py` | jbc88t lk 36/38/39 (teine käsi), Toores |
| `jogever_ilias` | `data/jogever_ilias` | 232 | 23 (terve 12. laul) | `raw_xml/jogever_ilias/ehita_gt.py` | — (Transkribus FINAL, laulud 1, 2, 3, 5, 6, 12, 16; **eesti keel**, ladina kursiiv; mudel CER mediaan 5,0 %; välja: 3. laul 0022 (GT 4 rida, lehel 39), 16. laul 0012 (tiitel), 0042 (sama lehe teine foto); pildid EXIF järgi püsti) |

- **`klinger_vutt` ASENDAB v6 `klinger_vutt` read** (92 → 155: + szbnsm/Parrot 56, + Morgenstern 7; 11 vana
  lehte said 19.10 arhiivifoliatsiooni). Holdout = Klingeri eval-kirjad (CXXXI, CXXXVIII, CLII, CXC, CXCVIII)
  + Parroti 3 kirja (szbnsm-001/093/094/117/118/119). Lähe 22.11: `rieger/klapitus/vutt_valmis_20261122`.
- `kantiana_vutt` = 65fgpj ↔ Akademie-Ausgabe X–XII (#860, VUTT PR #866); holdout üks kiri kirjutaja kohta
  (ülevaatuselt lisanduvad samast kirjast → holdout, `parts_65fgpj.txt`). Lähe: `aa_kant/vutt_20261122`.
- `vasar_jbc88t` = Academia Gustaviana põhikiri (Vasari klapitus + kasutaja ülevaatus + `&` Gemini 3.8
  Flashiga, VUTT PR #862). **Ainus ladina käsikirjamaterjal praegu** (kasutaja 22.11); lk 3 on vutt_horedad-is.
- Segu-GT kaustad `aa_kant/gt`, `parrot/gt`, `morgenstern/gt` = vahetulemus, **v7-sse EI lähe** (topelt).
- **Teisendus VUTT → kurrent** (`kurrendi_kuju` igas ehitajas): `clean_markup` (trükipoole funktsioon
  teeb `¬` → `-`, seepärast `¬` kaitstud), rea lõpu `⸗`/`=` → `¬`, `<catch>` märgend maha (sisu jääb).
  ~~`<fw>` maha~~ — **24.11 muudetud: `<fw>` jääb lehenumbrina** (`gt-stiil.md`, §6 p 14b). Kontrollitud 22.11:
  VUTT-ist ehitatud tekst = segu-GT tekst. v8: üks ühine teisendusmoodul (§3.4m p 1).
- **Parandus 22.11 õhtul (kasutaja leidis t9zd42-052/058):** teise ringi vaste haaras naaberrea sõna (kordus),
  korpora.org kaotab „ß" (51 kohta GT-s; nüüd toorväljundist), ringide koosmõju (65fgpj-477, 707). Ehitajates
  `servad()`, ß-taastus (ainult AA), `lopp_kontroll` (rida toorrea vastu: CER > 0,45, kordab eelmist, AA sulg,
  sõnatükk servas → lipp). VUTT-is `klapitus_uuendus.py` (PR #867): 126 lehte, 36 Valmis → ülevaatus.
  Kontroll: `scripts/piirivead.py <segmendid.json> <metadata.csv> <eesliide>`.
- **Käsikirja ortograafia (22.11):** mudeli ja editsiooni sõnaerinevuses jääb editsioon, v.a `orto_valik`: mudelil
  „ß" ja editsioonil „ss" (Rieger normaliseerib; AA vastupidi EI) ja märgiga lühend (AA kirjutab lahti: „öffentl.",
  „Wohlgeb:") → mudeli kuju; 147 kohta, VUTT-is uuendatud. Märgita lühend jäi välja („kein"/„keinen" on vorm).
- **Gemini pildikohtunik katsetatud ja LOOBUTUD (22.11):** pistekontrollis eksis lugemises (szbnsm-043 „nicht" pro
  „jetzt"); kasutaja: Gemini lugemiskvaliteet on kehvem kui meie mudelil. `data/kohtunik*.py` alles, ei kasutata.
- **Topelt:** `scripts/kontrolli_topelt.py` (võti = VUTT teos + leht; ka identne tekst) peab andma 0/0.
  22.11 kooslus (v6 ilma klinger_vutt + kolm allikat): 0/0. Rocket: v5/v5m-s ainult vana `klinger_vutt` 92.
  **Ära kasuta üldist `build_vutt_dataset.py --type hand` teed** — tooks samad lehed teise nime all.
  (v8 `vutt_kasikiri` kasutab seda AINULT omaallikaga teoste väljajätmisega + topelt 0/0, §3.4m p 5a.)
- **xix_read topelt PARANDATUD 22.11:** READ dokumendid 091290 (`xix_read_1800_49`) ja 091222
  (`xix_read_1850_99`) sisaldavad 37 sama skanni (tekst 1889–90 → 1850_99 õige). v6-st eemaldatud
  (nimekiri `data/kurrent_v6/topelt_eemaldatud_20261122.txt`, varukoopia `metadata.csv.enne-xix-topelt-20261122`),
  v6 = 18 201 lehte; v5 treeningus oli 33 neist (0,2 %). v6 ehitaja eemaldab kordused ainult allika sees.
- **Õppetunnid 22.11** (töövoog: SPIKKER „Editsiooniga klapitus"):
  1. Editsioon ei ole tõde: korpora.org kaotab „ß", Rieger normaliseerib ß → ss, kuupäevi ja lühendeid ning jätab
     lõike välja, Vasar kirjutab „&" lahti, AA kirjutab lühendid lahti. Käsikirja ortograafia tuleb mudelist.
  2. Kõige ohtlikumad vead on reapiiril (sõna kahel real, nihe, tükk) — neid tekitas nii vana (t9zd42-052) kui ka
     uus torustik (058); kasutaja leidis need, mitte automaatkontroll. Nüüd: `lopp_kontroll` + `piirivead.py`.
  3. „Valmis" skriptiga ainult pärast kontrolli ja pistelist pildivaatlust; muidu läheb viga kohe treeningusse.
  4. Ainult tekstivõrdlusega ei saa eristada editsiooni toimetamist (lk 143 „mich sehr" pro „Ew. Hochw.", CER 0,31)
     mudeli veast — see jääb inimese pistekontrolli. Gemini kohtunikuna ei aita (eksib lugemises).
  5. Katkestatud tööriistakäsk võib olla siiski käivitunud (kahel korral 22.11) — kontrolli seisu enne jätkamist.
- **Pildinimed:** `klinger_<teos>-NNN` (ka `klinger_szbnsm-NNN`), `kantiana_65fgpj-NNN`, `vasar_jbc88t-<tüvi>`.

### 3.4j Struktuurikontroll v6-l (22.11.2026) — otsused tehtud, v7-s rakendatud

`scripts/struktuur_kontroll.py` (v6 GT vs v4 mudeli lugem gt_kontrollist, sõnajoondus üle lehe; tsükliga/kärbitud
väljundid välja) → `data/kurrent_v6/struktuur/{kokkuvote.md, lehed.tsv, v7_valja_gt_puudu.txt}`. Kasutaja 22.11:
**ortograafia (ß/ss, lühendite lahtikirjutus) = stiil, ei muretse; olulised on topeltsõnad, valed/puuduvad read.**
- **gt_puudu = päris GT viga** (pildi järgi 2/2): GT-st puudub rida (esch_048133_12027) või kahe lehe laotuse teine pool
  on transkribeerimata (xixr_091222_0091 „Entwurf…"). 389 lk (2,1 %), holdoutis 0: xix_read_1850_99 143 (esch 15 %,
  xixr 9 %), xix_read_1800_49 46, bullinger 27, hanse_xvi 26, trolldom 24, aaeb 21, dta_sanders 18, dta_kosmos 15.
  Õpetab mudelit teksti vahele jätma. **TEHTUD 22.11 (kasutaja otsus pärast 10 näidet):** pildi/teksti järgi
  ~7/10 päris (puuduv rida, kuupäeva-/allkirjarida), 3/10 valehäire (rida GT-s lühenditega / veeris vahel / mudel
  luges läbikumavat teksti) → kõik 389 v6-st eemaldatud (varukoopia `metadata.csv.enne-gt-puudu-20261122`),
  v6 = 17 812 lehte. Bullingeri poolituse normaliseerimine jääb (kasutaja: talutav, mujal poolitused korras).
- **topelt** (sõna kahel real): võrguallikates ~0 (veeris `<m>` kordab nime — Svea — ei ole viga).
- **nihe**: bullinger 9 % = GT normaliseeris poolituse (käsikiri „ob- / angezeigte", GT tõstis terve sõna järgmisele
  reale) — kerge; dresdner_1665 45 % = **v4 mudeli artefakt, mitte GT viga** (22.11 pildi järgi 3 lk: v6 GT reajaotus klapib
  käsikirjaga; v4 õppis vanast GT-st lahtikirjutused teksti sisse „S e ine … d urc hl aucht" ja sulas read kokku).
  **Dresdner jääb v7-sse.** Oktoobri gt_kontrolli 76 % kandidaati selle allika kohta on aegunud.
- **gt_lisa ei ole GT signaal**: v4 jättis lehe alguse/veerise vahele (blv3_1193882_0234: GT õige, mudel alustas r 21-st).
- v6-s 626 lehte (hiljem lisatud) on mudeli lugemita — kontrollimata.

### 3.4k v7 (24.11.2026) — ehitatud, treening käib

**Rahvusarhiiv vastas 23.11 (variant A):** GT on avalik CC0 — HF `Rahvusarhiiv/et_handwriting_complete` → allikas `ra_et`.
Allolev 22.11 tegevusjuhend (A/B/C) on sellega **ajalugu**; tegelik ehitus:

`data/kurrent_v7` = v6 + kantiana/klinger/vasar (22.11 seis) + jogever_ilias +
`ra_et` (`data/ra_et_v7`, 1 460 kärbet, §6 p 17 / ehitaja `scripts/ra_et_gt.py`, ahel `scripts/ra_et_jarel2.sh`):
**19 987 lehte, holdout 270**, topelt 0/0, lehenumber `<fw>` (§6 p 14b). Trükilehed (§3.4l) EI ole sees (kasutaja: järgmine
ring). Rocket: `train_v7.sbatch` (v5 retsept muutmata, `--data-dir=data/kurrent_v7`, runs/v7), test 3914161 OK
(tipp 28,5 GB, >8192 välja 14), **täistreening töö 3914228** (24.11 õhtul samm 1860/4926, loss ~0,22–0,31, lõpp ~25.11 11:00). Lähtetase (CER lehtede keskmine, märgenditeta, täitekriips samaväärne): KOKKU 8,4 %, ra_et 15,3 %, jogever 6,3 %,
kantiana 4,1 %, klinger 5,3 %, vasar 2,9 % → tootmismudel 8081 v7 holdoutil →
`kurrent-20261013-Q8_0-v7holdout` (`--prompt kurrent_v5`). Hinnata segmentide kaupa (rootsi, saksa, ladina, eesti):
ükski oluline segment ei tohi halveneda (kasutaja 24.11). ra_et lähtetase (kontrolli CER, märgenditeta): 12,0 %,
holdout 12,9 %.

**ra_et GT kvaliteet (kasutaja 25.11) — HOIATUS:** holdouti ülevaatus VUTT-is (kogu `rahvusarhiiv-gt`) ei ole
paljutõotav: Rahvusarhiivi GT on üsna vigane, eriti **nimede ja muude tähtsate kohtade** juures palju eksitusi.
Sama GT läks v7 treeningusse (1 460 kärbet, kontrollimata) — v7 on osaliselt õppinud vigasest eesti GT-st.
Järgmises ringis: ra_et treeningosa vähemalt pistekontroll pildi järgi (nimed!) või kaal alla / välja, kuni
kontrollitud osa on olemas. v7 eval 25.11: holdouti 39 ra_et lehe GT võeti VUTT-ist (6 Valmis, 33 Töös, 7 lehel
parandusi; vana `data/kurrent_v7/metadata.csv.enne-vutt-ra-20261125`), lähtetase hinnati sama GT vastu uuesti.

**v7 TULEMUS (25.11, `scripts/kurrent_v7_eval.sh`, `kurrent-20261124-Q8_0`, `--prompt kurrent_v7`) → TOOTMISES 25.11**
(kasutaja otsus; teenus + `reocr_vutt.py` → `KURRENT_INSTRUCTION_V7`, unit'is `-m`/`--mmproj` 20261124; tagasi: 20261013 + V5).
Herrnhut 20 lk: CER 3,93 → 2,97 % (tavad samastatud 2,84 → 2,24), ükski leht >1 pp halvem.
v7 holdout 270: KOKKU 8,4 → 6,7 % (med 2,8). Eesti: ra_et 15,3 → 6,9, jogever 6,3 → 1,5. Rootsi: svea −6,7, krigshovrätt −2,0,
trolldom −1,9, göta +0,3. Saksa: hanse −2,1/−1,9, kantiana −0,2, xix ±0,7, **klinger +0,9** (6/17 lk +3…8 pp, t9zd42).
Ladina: bullinger 54 → 12; leibniz +13,3 = ÜKS kordusleht (leibniz_val_0006, ka lähtetasemel tsükkel), ülejäänud 9 lk 23,8 → 22,5.
Baasjoon uue ra_et GT vastu: `eval/kurrent-20261013-Q8_0-v7holdout-gt1125` (ra_et 15,28 → 15,22).
**Klingeri halvenemine:** v7 vead on usutavad valed sõnad („Hohn Europas“ → „Hohen Socrates“, „Tarnow“ → „Toman“) +
kaasajastus (ietzt → jetzt, mögte → möchte); eestistamist ei näe. Põhjus (kasutaja hüpotees, kinnitatud szbnsm-005 pildil):
`klinger_vutt` GT-s on Riegeri kujusid — „July“ ← pildil „Juny“, „Müssen“ ← „Müsten“, „und“ ← „u“, „friedlichen“ ← „freundlichen“,
„vorgeschlagenen“ ← „vorgeschlagnen“, Riegeri lisandus „ich“ → mudel õpib oletama. Märgendaja `scripts/klinger_gt_margi.py`
(GT ≠ treeningus nägemata lugem [szbnsm: v5, Morgenstern: VUTT „Originaal OCR“], GT kuju positsiooniliselt Riegeris, ümbrus klapib):
120/138 treeninglehte, 1017 kohta (722 „lähedane kuju“, 295 „erinev sõna“) → `data/klinger_gt_kontroll/`, VUTT-i
tekstisiseste annotatsioonidena (VUTT PR #873). v8: klinger_vutt alles pärast kontrolli.

**22.11 tegevusjuhend — AJALUGU, ei kehti (ehitus läks variandiga A, ra_et HF-ist):**

**Seis 22.11:** kõik allikad valmis, `scripts/build_kurrent_v7.py --kuiv` läbib vigadeta: **18 527 lehte, holdout 231**
(v6 alles 17 720 + `kantiana_vutt` 388, `jogever_ilias` 232, `klinger_vutt` 155, `vasar_jbc88t` 32). Ootab ainult
Rahvusarhiivi vastust eestikeelse vallakohtu GT kohta (§6 p 17; kasutaja tahab eesti kurrenti v7-sse).

**A. Rahvusarhiiv saadab Transkribuse GT (176 lk PAGE XML + pildid):**
1. Eksport → `data/raw_xml/ra_vallakohus/` (zip lahti eraldi kausta; skriptid väljaspool).
2. `python3 scripts/page_gt.py data/raw_xml/ra_vallakohus --allikas ra_vallakohus --valja data/ra_vallakohus
   --holdout-dok <üks raamat/dokument> --kontroll` — olekud FINAL/DONE/GT, pildid EXIF järgi püsti, mudeli
   lugem + struktuurikontroll → `data/ra_vallakohus/kontroll.tsv`. Meie mudel loeb eesti kurrenti ~20–25 % CER-iga
   (vallakohtute piloot) — kõrge CER on siin OOTUSPÄRANE, ei ole GT viga; vaata **gt_puudu/topelt** leide ja ridade
   arvu vahet (mudel ≫ GT = pooleli leht, Jõgeveri 3. laul 0022). Kahtlased pildi järgi üle → uuesti `--jata`-ga.
3. Kurrendi kuju: PAGE-st märgendeid ei tule. Vaata paar lehte: poolitus (`¬`? Transkribuse GT sageli `-`/`=` → `¬`),
   veerised (vallakohtu vormil „Tähendused" veerg → `<m>`?), trükitud vormi tekst (kas GT-s on? kui jah, jääb).
3b. Trükilehed (§3.4l): `data/truk_kurrendiks` ehitada (valik ~1 000 lk, teisendus kurrendi kujule) → lisa `--lisa`-ga.
4. `python3 scripts/build_kurrent_v7.py --kuiv --lisa data/ra_vallakohus` → kontrollid rohelised →
   `python3 scripts/build_kurrent_v7.py --lisa data/ra_vallakohus` → `data/kurrent_v7` (topelt peab olema 0/0).
5. Treening: Rocketisse `metadata.csv`, `holdout.txt`, `projektid.csv` + UUED pildid (v5m pildid on Rocketis olemas;
   uued: kantiana/klinger/vasar/jogever/ra — kokku ~1 000 + 176); `train_kurrent.py --data-dir data/kurrent_v7`.
   **Rocketis juba olemas (22.11):** `qwen3.5/data/jogever_ilias/` (232 pilti + metadata.csv + holdout.txt,
   sha256 klapib LOSSiga) — staatiline, ei muutu. Kantiana/Klinger/vasar viia alles v7 ehitusel (VUTT-i ülevaatus
   võib neid muuta). Rocketis v7 kokkupanek: v5m pildid + uute allikate `images/` hardlink `data/kurrent_v7/images`-isse.
   Eval eraldi: eesti (jogever 12. laul + ra holdout), Klinger, Kantiana, ladina (jbc88t) — §3.5 retsept.
6. Pärast treeningut: vallakohtute piloot uuesti (`data/vallakohus/piloot/`); kui eesti CER < ~10 % → segu-GT
   ühistranskribeerimise peal (228 077 protokolli; vorm/päis/kohtunikud transkriptsioonis puudu — reegel vaja).

**B. Luba ainult ühistranskribeerimisele (vallakohtud.ra.ee + Saaga), GT-d mitte:** v7 ilma ra-allikata (eesti =
jogever 232 lk); vallakohtute segu-GT alles pärast v7 treeningut (punkt A6). Saaga pildid: kasutaja Chrome-sessioon
(VAU), allalaadimine `explorer.php` pisipiltide kaudu (vt `data/vallakohus/piloot/LOEMIND.md`).

**C. Vastust ei tule / keeldutakse:** ehita v7 kohe (`build_kurrent_v7.py` ilma `--lisa`), treeni; eesti = jogever.

**Ära unusta:** `kontrolli_topelt.py` 0/0 peab olema KÕIGI allikatega koos; VUTT-is „Valmis" märgitud
ülevaatuslehtede (Klinger 42, Kantiana 123, jbc88t 3) jaoks ehita vastav allikas enne v7-t uuesti (§3.4i tabel).

### 3.4l Trükilehed käsikirjamudeli treeningusse (otsus 22.11.2026; v7-st välja jäetud → v8, ehitamata)

**Mõte (kasutaja):** kaks mudelit jäävad (trükk 8080, käsikiri 8081), aga käsikirjamudel õpib ka varauusaegset
trükki → **segalehed** (trükitud vorm käsitsi täidetuna — vallakohtu protokoll; käsitsi märkustega trükis) loeb
käsikirjamudel korralikult. Trükimudel jääb puutumata (oht selle ~0,4 % tulemusele = 0). Trükiandmeid on vähe
(`data/vutt` 1 836 lk vs kurrent v7 ~20 000) → käsikirja ei sega; ülesanne lihtsam.

**Valik ~1 000 lk `data/vutt`-ist (tasakaalustatud):** profiil 22.11: antiikva-enamus 1 665, fraktuur-enamus 169,
kreeka tähtedega 436 (kreeka-enamus 5), `<m>`-iga 979. → **kõik fraktuurilehed (~169)** + **antiikva ~830**, valim
kihitatult teose ja keele (ladina/saksa/rootsi) järgi (seed 3407), kreeka-enamusega lehed välja, `<m>`-iga lehti
proportsionaalselt (veeris on mõlemal poolel sama `<m>`). **Trüki holdout (20 lk) EI tohi valikusse** — see on
käsikirjamudeli trükieval.

**Teisendus kurrendi kujule** (KOHUSTUSLIK — muidu kaks vastuolulist tava sama juhise all): `ſ` → `s`; rea lõpu `-`
sõna järel → `¬` (trükis 20 048 korda; `⸗`/`=` samuti); `<f> <i> <b> <catch> <sig> <fw> <rh> <fn>` märgend maha,
sisu jääb (**NB lehenumber:** kurrendi GT-s on v7-st `<fw>N</fw>` esimese reana — trüki `<fw>` (päis + number)
ühtlusta `gt-stiil.md` reegliga, mitte ära võta pimesi); `<pb/>` maha; `<m>` jääb (kurrendi `<m>` = sama tähendus). Laienda `kurrendi_kuju` (vt `aa_kant/
ehita_gt_vutt.py`) → `data/truk_kurrendiks/` (allikas `truk_vutt`, `metadata.csv` + `holdout.txt` + `images/`
hardlink) → v8 ehitaja.

**Mõõtmine (v8):** (1) kurrendi holdout allikate kaupa EI tohi halveneda (peamine tingimus); (2) käsikirjamudel
trüki holdoutil (20 lk) — „loeb talutavalt", trükimudeli tasemele ei pea jõudma; (3) väike segalehtede test:
vallakohtu vormilehed (`data/vallakohus/piloot/`) + paar käsitsi märkustega trükist VUTT-ist.
**Marsruutimine:** VUTT valib mudeli teose `type` Q-koodi järgi → arhiivivormid (käsikiri) võidavad kohe; märkustega
trükised (trükis) lähevad endiselt trükimudelile — lahendus = lehe/osa tasemel „trükis + käsikiri" märge
(VUTT issue **#552**, arutatud, teostamata) või re-OCR käsitsi valitud mudeliga.

### 3.4m v8 tööjärjekord (kasutaja 24.11.2026) — täisplaan; praegu tehakse kitsas osa §3.4n

**Fookus:** 16.–19. saj **ladina, saksa, rootsi, eesti**; **prantsuse** veidi (Kanti kirjad, valgustusaja Tartu
ülikooli kirjavahetus). Ükski üksik sari ei tohi domineerida → kvoodid sarja kohta. Maht ~35 000 lk on mudelile
OK (9B + LoRA r=64; b-straub 1B treenis 21 000 lk), risk on tasakaal ja hind (~8 700 sammu ≈ 40 h ≈ 80 €, Rocketi
töö limiit 48 h → vahepunktid/--resume; v7 kaokõvera järgi kaaluda 1–1,5 epohhi; alatreeningu korral r=128).

**Abidokumendid:** allikate valik ja olek → `docs/allikad-register.tsv` (⭐ = v8 kandidaat koos pistekontrolli
tulemusega; uus allikas → sinna, mitte siia); GT tavad → `docs/gt-stiil.md` (lukus reeglid + v8-s ühtlustatavad).

**Tava (kasutaja 24.11): iga uus allikas läbi meie mudeli ENNE ehitust, kehvad lehed välja.** Võrgust kogutud GT-s
on alati vigu (osaline GT, vale rea järjekord, kirjavead, toimetaja lisandused). Mall: `gt_kontroll.py` (§6 p 11,
§3.4d) + struktuurikontroll (§3.4j) + `ra_et_puudu`. Kõrge CER ≠ automaatselt GT viga (raske käsi) — otsus pildi järgi.

0. **v7 tulemus** (töö 3914228, ~25.11 lõuna):
   a) GGUF, eval v7 holdoutil segmentide kaupa (rootsi, saksa kurrent, ladina, eesti) vs lähtetase
      `kurrent-20261013-Q8_0-v7holdout` (§3.4k); eesti CER; kaokõver → epohhide otsus.
   b) **Herrnhuti test (24.11, kasutaja: holdouti KÕRVALE sihtmaterjal, mida kumbki mudel ei näinud):** `data/mkn_test`
   (`scripts/mkn_test.py`, 20 lk, päris GT) → `eval_kurrent.py --data-dir=data/mkn_test` mõlema mudeliga, kumbki oma
   juhisega. Dokumendid **GN_1771_4_GN_A_158 + GN_1806_4_GN_A_354 = v8 mkn holdout** — v8 ehitaja EI TOHI neid
   treeningusse panna. Vaata ka, kas v7 (ra_et) „eestistab" saksa teksti.
   **Lähtetase (tootmine 8081, `kurrent-20261013-Q8_0`, 24.11):** eval CER 3,9 % / WER 13,0 %, suhe 0,99;
   tavad samastatud (`scripts/mkn_tavad.py`: ¬/-, ⸗/=, I/J, ‘/', jooksev päis „No: …" välja) **2,84 %**. GT-s on ka
   vigu (lk 553: „Jich", „8 Brüder", rea järjekord) — mudel kohati õigem. Käivitus: v7 server →
   `eval_kurrent.py --data-dir=data/mkn_test --endpoint … --prompt kurrent_v7 <nimi>`, siis
   `mkn_tavad.py kurrent-20261013-Q8_0 <nimi>`. 20 lk → alla ~0,5 pp vahe on müra; vaata vealiike.
   c) **v7 vigade liigitus → v8 suund (24.11, pärast Gemini mudelisoovituste ülevaatust):** hinda v7 vigu ka LIIGI
   järgi, mitte ainult CER-i: (a) **visuaalsed** (tähekujud, raske käsi, pleekinud tint) → rohkem/mitmekesisemat
   materjali (v8) või suurem visuaalne enkooder; (b) **keelelised** (hallutsineerimine, normaliseerimine, eesti sõnavara,
   kordused) → katse **külmutatud keelemudeliga** (treenitakse ainult visuaalset enkooderit + projektorit, nagu
   b-straub LightOnOCR-3-1B Historic German — kaitseb alusmudeli keeleteadmisi; odav katsetada meie retseptiga) või
   pilootkatse teise alusmudeliga. Meil JUBA tehtud: `finetune_vision_layers=True`, `enable_thinking=False`, lehepõhine.
   Alusmudeli vahetus ainult pilootprotokolliga (2–3k lk, sama holdout, ~2 h/katse). Piirangud: teenindus ühel 32 GB
   5090-l koos trükimudeliga (27B Q4 + 9B napilt, 2 × 27B ei mahu), 27B lugemine ~3× aeglasem, treening ~3× kallim
   (35k lk ~200 €/jooks); Inklingi test (#858): alusmudeli eelteadmised trükil ei kandunud kurrendile. Gemini nimetatud
   2026 II poole mudelid (Qwen3.8-27B, Gemma 4 12B, LightOnOCR-3 4B jt) kontrolli HF-ist enne plaanimist — kontrollimata.
   d) **TULEMUS 03.12: v7 retsept jääb — merger (B) ja Base (C) mõlemad halvemad (KOKKU 18,7 vs A 12,6 %, rohkem tsükleid); A epohh-1 22,8 %. Raport `docs/arhiiv/piloodid-abc-20261203.md`.** Piloodid A/B/C (KÄIVITATUD 03.12 ~18:15, Rocket tööd A 4259153 / B 4259154 / C 4259155, lõpp ~21:30; testid 4259073/4259074 rohelised: B +1 146 880 param, C template OK, tipp 28,6 GB, 16,8 s/samm):** `data/kurrent_pilot` = 2 500 lk proportsionaalne valim
   v7 treeningosast (`scripts/build_kurrent_pilot.py`, seed 3407), holdout = v7 270. Rocketis `pilot.sbatch A|B|C`
   (koopia `scripts/rocket/pilot.sbatch`), väljund `runs/pilot-x/models/qwen3.5-ocr-kurrent-<kuup>-pilot-x`.
   **A** = v7 retsept; **B** = + `--merger` (merger LoRA, regex kontrollitud: +2 moodulit 356-le); **C** =
   `--base=unsloth/Qwen3.5-9B-Base` (chat template instruct-mudelilt; eritokenite normid Base'is = instruct, ehk
   treenitud). Prognoos: 625 sammu × 16,8 s ≈ 3,2 h ≈ 7 € piloot, kolm ≈ 22 € (hind v5 järgi ~2,2 €/h). Hindamine
   LOSSis GGUF-iga (`res_sond`-iga sama ahel). Otsus segmentide kaupa; 2,5k lk mudelid on v7-st nõrgemad — võrreldakse
   ainult omavahel. Epohh-1 adapterid salvestuvad eraldi (tasuta lisapunkt).
1. **Stiil lukku** (`docs/gt-stiil.md`): täitekriips `—`, u-kaar `ū`→`u`, toimetaja märkused välja, `<fw>`, `ſ`→`s`,
   makron. **Üks ühine teisendusmoodul** kõigile ehitajatele (praegu `kurrendi_kuju` igas ehitajas eraldi → triiv).
2. **Ehitajad ühe malli järgi** (metadata.csv, holdout.txt terved dokumendid, images/, kontroll.tsv):
   a) üldine PAGE/ALTO ehitaja (`scripts/gt_read.py` alus): READ Bozen (1. prioriteet), mkn Herrnhut, Leopold I,
      FONDUE-DE-MSS-18, Frauen* im Fokus, Fanny, lassberg (topeltlehed välja), Frihetstiden, Göteborg (kvoot);
   b) kärpiv (ra_et_gt mall): Soome kohtud sub500 (kahelehepildid, IN_PROGRESS välja);
   c) editsioonipõhine lehe-GT (TEI → leht, build_dta_kosmos mall): Escher (13k, asendab Matcheri-Escheri),
      Humboldt, Nägeli — eraldi samm, stiiliteisendus + kvoot.
3. **Kontrollid igale allikale:** mudeli pikkuse suhe (osaline GT), puuduvad read (`ra_et_puudu`), topelt-GT,
   sõnavead; **silmaga pistekontroll** (`piste.html`, 20–40 lk allika kohta) — allikas läheb sisse alles pärast
   kasutaja ülevaatust.
4. **Tasakaal:** kvoot sarja kohta (nt ≤ ~1 500 lk; ka olemasolevad xix_read, dta_kosmos ~2 500), ajastu- ja
   keelejaotuse tabel enne ehitust; uutele allikatele oma holdout.
5. **VUTT:** (a) üldine allikas `vutt_kasikiri` = KÕIK VUTT-i Valmis käsikirjalehed (`build_vutt_dataset.py --type
   hand` + ühine teisendus), v.a teosed, millel on oma allikas (klinger/kantiana/vasar) — v7-st jäi nt EMIL-i
   sedelkataloogi 57 Valmis lehte välja, sest kurrendi poolel automaatset teed polnud; topelt 0/0 kohustuslik;
   (b) trükilehed (§3.4l); (c) ra_et holdout VUTT-ist (kogu `rahvusarhiiv-gt`, töökollektsioon `ws_66glk8`,
   üliõpilase kontroll, VUTT PR #872).
   GT on vigane (nimed jm, §3.4k hoiatus) — sama käib ra_et treeningosa kohta.
6. **Prantsuse:** registrist 17.–18. saj prantsuse kirjad/käsikirjad (HTR-United, FoNDUE FR-MSS, CATMuS modern) —
   väike osa (~3–5 %).
7. Kuiv ehitus → topelt 0/0 → lähtetase uuel holdoutil → treening.

**Teadaolevad GT-vead v8 kandidaatides** (filtreerida ülaltoodud tava järgi, mitte usaldada):
- **mkn Herrnhut** (`raw_xml/mkn-kurrent-gt`): GT-s on vigu, kuigi registri pistekontroll näitas CER 1–5 % — 24.11
  20 lk testis lk GN_1771_4 553: „Jich" pro „dich", „8 Brüder" pro „o Bruder", „Jedem" pro „Indem", luuletuse
  viimane rida vales kohas. Tavad erinevad (I/J, ⸗ sõna sees, ‘, jooksev päis „No: X. Der Gem. …" GT-s) → teisendus.

### 3.4n Kitsas v8 — TÖÖSEIS (alates 07.12.2026; uuenda iga etapi järel)

**Miks kitsas:** treening peab Rocketis jooksma **enne 24.12.2026** (aasta arve; kasutaja 07.12). Tootmisse viimine
ja täishindamine võivad jääda jaanuari. Ajakava tagantpoolt: treening ~30 h + järjekord → **viimane ohutu start
19.–20.12**; andmestik + kasutaja pistekontrollid enne seda. Kui midagi venib, **kärbi ulatust, mitte tähtaega**.
§3.4m on täisplaan; siin on see, mis sellest PRAEGU tehakse.

**Ulatus (kasutaja 07.12):** v7 andmestik (19 987 lk) + `vutt_kasikiri` + trükilehed (§3.4l) + READ Bozen +
mkn Herrnhut (GN_1771_4_GN_A_158, GN_1806_4_GN_A_354 = holdout, mitte treening) + väikesed saksa (FONDUE-DE-MSS-18,
Frauen* im Fokus, Fanny — kui pistekontroll lubab). Hinnang ~24–26k lk.
**Välja (→ v9):** Escher, Humboldt, Nägeli (editsioonipõhised), prantsuse, Leopold I, lassberg, Soome kohtud;
Frihetstiden/Göteborg ainult kui aega jääb; `klinger_vutt` uus versioon ainult kasutaja kontrolli järel (muidu v7 oma).
**Retsept:** v7 muutmata (piloodid A/B/C 03.12, §3.4m p 0d) — merger ja Base ei tule.

**Etapid ja olek** (✅ tehtud · 🔄 käsil · ⏳ ootel · 👤 vajab kasutajat):

| # | Etapp | Olek | Kus / märkus |
|---|---|---|---|
| 1 | Ühine teisendusmoodul (`scripts/kurrent_kuju.py`) + testid; v7 ehitajad kasutavad seda | ✅ 07.12 | 3 `kurrendi_kuju` koopiat + `fw_kuju` → moodul; v7 `--kuiv` identne enne/pärast; reeglid `gt-stiil.md` „Teostus" |
| 2a | `vutt_kasikiri` ehitaja (`scripts/build_vutt_kasikiri.py`) | ✅ 07.12 | **98 lk / 33 teost** (24 tühja lehte), snapshot 07.12; välja oma allikaga teosed (kantiana/klinger/vasar) + kogu `rahvusarhiiv-gt` + 4 õ→ō lehte (vt logi); ADR 0077 trüki poolitusväravat EI rakendata; holdout puudub |
| 2b | Trükilehed käsikirjamudelile (`scripts/build_truk_kurrendiks.py`, allikas `truk_vutt`) | ✅ 07.12 | **1 000 lk**: fraktuur 160 (kõik), antiikva 821 (≤7/teos, 153 teost), holdout 19 (trüki holdout; 1 kukkus kreeka/noodi filtrist); noodid 10 + kreeka 5 välja. ⚠ 140/160 fraktuurilehest = `1644-becker-linteum` (plaan: kõik fraktuurilehed) — kasutaja võib lae panna |
| 2c | Välisallikad (`scripts/build_gt_allikad.py --allikas X`) | 🔄 | read_bozen 384 (ho 10) ✅, fondue_de18 55 (ho 5) ✅, mkn_herrnhut 640 (ho = mkn_test 20; ülejäänud 2 holdout-dok. lehte välja), sbb_frauen 177 (ho 13), sbb_fanny 106 (ho 10) — pildid alla (`/data/datasets/raw_img/`), logi `logs/ehita-2c-20261207.log` |
| 2d | `vutt_vennaste` (`build_vutt_kasikiri.py --vennaste`): vennastekoguduse **Parandatud** lehed | ✅ 07.12 | **197 lk / 34 teost**, holdout 18 (terved dok.). Välja: 4 lehte `<ann>` tekst pole pildil (märkus „ei ole siin kirjas“ / „AI interpretatsioon“, kkrxpe lk 1, 1c2590 lk 6–7 jt; kasutaja leid — VUTT-is 07.12 käsitsi parandatud, snapshot'is veel vana) + 1 sama leht teise fotona (kkrxpe lk 4/5). Transkribeerija sulud (kasutaja 07.12): `{läbikriipsutus}` → sisu välja (13), `[arvatav]` → sulud maha (161), `[…]`/`[.]` loetamatu (16) ja `sõna(laiendus)` (5) → leht välja. Pistekontroll otsustab |
| 2e | Kantiana/Klinger/Vasar uuesti 07.12 snapshot'ist | ✅ 07.12 | kasutaja 07.12: Klinger VUTT-ist (Riegeri kujud talutavad); tulemus **identne v7 koopiatega** (0 muutunud lehte), holdout samad; vanad `*.v7-20261124` /data all |
| 3 | Pistekontroll iga uue allika kohta | ✅ 07.12 | kõik 6 välist allikat kasutaja poolt läbi vaadatud (bozen, fondue, mkn, frauen, fanny, vennaste) → `KINNITATUD`; väljajäetud lehed `data/<allikas>/jata.txt` (logi allpool) |
| 4 | `build_kurrent_v8.py`: alus `data/kurrent_v7` + uued allikad, `yhtlusta` kõigile, kvoot 1 500, `jata.txt`, topelt 0/0 | ✅ 07.12 | **`data/kurrent_v8` (→ `/data/datasets/kurrent_v8`): 22 540 lk, holdout 363, topelt 0/0** (log `logs/build-kurrent-v8-20261207.log`). Esimesel ehitusel 5 sama tekstiga paari truk_vutt-is (sama oratsioon 1639 ja 1640 konvoluudis) → 1640 lehed `data/truk_kurrendiks/jata.txt`. Treening hinnang ~30 h H200 |
| 5 | Rocket: andmed üles, testtöö, treening (`scripts/rocket/train_v8.sbatch`) | 🔄 07.12 | andmed üleval + testtöö 4356484 OK; **täistreening 4356505 käivitatud 07.12** (kasutaja käsul; ~30 h, log `logs/train-v8-4356505.log`). Katkemisel `sbatch train_v8.sbatch --resume` |
| 6 | GGUF, eval segmentide kaupa vs v7, Herrnhut, tootmine | ✅ 09.12 | adapter LOSSis, GGUF `kurrent-20261207-Q8_0`; eval tehtud (`scripts/kurrent_v8_eval.sh`, logi allpool); tootmises 09.12 12:05 |

**Etapp 5 käsujada** (kui `data/kurrent_v8` on ehitatud ja topelt 0/0):
```bash
R=hpc_vutt_meelisfriedenthal@rocket.hpc.ut.ee            # üks sessioon korraga (rate limit)
scp scripts/rocket/train_v8.sbatch $R:qwen3.5/
# pildid: --link-dest jagab v7-ga samu faile (üles ainult uued), -L lahendab /data sümlingid
rsync -aL --link-dest=../kurrent_v7 data/kurrent_v8/ $R:qwen3.5/data/kurrent_v8/
ssh $R 'cd qwen3.5 && sbatch train_v8.sbatch --test'     # ~10 min: tipumälu, MAX_SEQ väljajäetud
ssh $R 'cd qwen3.5 && sbatch train_v8.sbatch'            # ~26 h; jälgi: tail -f logs/train-v8-<id>.log
```
Katkemisel: `sbatch train_v8.sbatch --resume`. Tähtaeg on **töö jooksnud**, mitte mudel tootmises.

**Logi** (uusim üleval; iga sessioon lisab rea — mis tehti, mis jäi pooleli, järgmine samm):
- 09.12: **v8 eval tehtud.** Töö 4356505 COMPLETED 09.12 00:06 (5 542 sammu, lõpu loss 0,12). Adapter Rocketis `runs/v8/models/` → LOSS `models/qwen3.5-ocr-kurrent-20261207`, GGUF `kurrent-20261207-Q8_0`. `scripts/kurrent_v8_eval.sh eval`: v8 (:8092) ja v7 (:8093) korraga SAMA GT vastu — `data/kurrent_v8` holdout 363 lk (ra_et GT sama mis v7 evalis, kasutaja 09.12: ei uuendata), `--prompt kurrent_v7`, 46 min. Tulemused `data/kurrent_v8/eval/kurrent-2026{1124,1207}-Q8_0`.
  **KOKKU 6,3 → 5,7 %** (mediaan → 2,6 %; lehti parem 148 / halvem 50). Ilma leibniz_val_0006-ta (mõlemad mudelid kordusesse, v7 101 %, v8 387 %): **6,0 → 4,6 %**, mediaan 3,5 → 2,6 %. Herrnhut (`mkn_tavad`) 2,24 → 2,22 %.
  Suurimad võidud uute allikate segmentides: truk_vutt 8,9 → 0,7, read_bozen 14,5 → 5,4, bergskollegium_rel 7,5 → 3,0, fondue 8,0 → 5,1, sbb_fanny 6,6 → 4,1, mkn_herrnhut (holdout) 3,6 → 2,3, vennaste 3,3 → 2,6. Püsinud: ra_et 6,9 = 6,9, kantiana 4,0 → 3,9, klinger 6,3 = 6,3, jogever 1,5 → 1,4, rootsi (svea/gota/krigs) ±0,4.
  Halvenemised: leibniz_val +18,7 pp = ainult lk 0006 (muud 9 lehte 30,8 → 19,8 %); trolldom +1,8 = üks juba katkine leht (50,7 → 61,0); hanse_kurrent_xvi +0,8 (16372: 2,1 → 6,6); **kantiana_65fgpj-495 3,6 → 25,6 %: v8 jättis vahele terve 6-realise lõigu** (muu lugem parem kui v7). Järgmine: kasutaja otsus tootmise kohta (teenus + `reocr_vutt` jäävad V7 juhisele, vahetub ainult GGUF unit'is).
- 09.12: **v8 TOOTMISES 12:05** (kasutaja otsus pärast evali). Muudetud ainult `llama-server-hand.service` `-m`/`--mmproj` → `kurrent-20261207`; teenus + `reocr_vutt` juhis jääb V7 (eval jooksis `--prompt kurrent_v7`). Repo unit-koopia oli vananenud (20261009) — sünkroonitud. v7 GGUF tagasiteeks alles (§1). Jälgida: kantiana 495 tüüpi vahelejäetud lõik tootmises. LOSS 500efa5.
- 07.12: ulatus kokku lepitud, §3.4n loodud. Snapshot `20261207T011502Z` (`~/vutt-backups` → `/data/backups/vutt`).
  Järgmine: etapp 1.
- 07.12: **etapp 1 tehtud.** `kurrent_kuju.py` (yhtlusta, u_kaar, toimetaja_valja, vutt_kurrendiks, fw_kuju) +
  9 testi; aa_kant/vasar/rieger ehitajad + build_kurrent_v7 impordivad sealt (v7 kuiv identne). Otsus: juhis jääb
  V7 (täitekriips ainult andmetes). `yhtlusta` v7 peal: 1 669 rea lõpu kriipsu → —, ſ/olemeid 0. Järgmine: 2a.
- 07.12: **etapp 2a tehtud.** `data/vutt_kasikiri` (sümlink → `/data/datasets/vutt_kasikiri`, rida `.git/info/exclude`-is)
  102 lk: EMIL sedelkataloog ~75, seminaritööd, Gustaviana/Carolina protokollid. Järgmine: 2b trükilehed.
- 07.12: **etapp 2b tehtud.** `data/truk_kurrendiks` (→ `/data/datasets/truk_kurrendiks`) 1 000 lk, lähe `data/vutt`
  (02.11 snapshot, muutmata). Pildid hardlink. Järgmine: 2c PAGE/ALTO ehitaja.
- 07.12: **2c pooleli** — `build_gt_allikad.py` (PAGE/ALTO, <m>/<fw> regioonitüübist, ¬, makron, Bozen u-kaar,
  toimetaja_valja Frauen/Fanny). Bozen + FONDUE valmis, mkn/Frauen/Fanny pildid laadimas (taustal). `gt_kontroll.py`
  sai `--data-dir --prompt kurrent_v7 --ka-holdout`. `piste_html.py` kirjutatud. Kasutaja otsused 07.12: Klinger
  VUTT-ist; vennastekoguduse Parandatud lehed kandidaadiks (2d).
  ⚠ **VUTT-i andmeviga:** ADR 0062 lühendusmärgi migratsioon tegi teostes, mille `languages` on tühi / ilma est-ita,
  õ → ō (sedelkataloogid „pōhjal", 1984-album-academicum, Gezelius 1690, 1759-diarium `<lōpp>` 116 lk …; skaneering
  ~40 teost / ~190 lk, osa valepositiivseid). Treeningusse ei lähe (ehitaja jätab välja), aga VUTT-is vaja parandada
  (õ git-ajaloost tagasi) → eraldi ülesanne. Fanny GT ei märgi reapoolitust (`Sonnen` / `schirms`) → pistekontrolli küsimus.
- 07.12: kasutaja otsused enne täistreeningut: trükilehed jäävad; ra_et sama mis v7 (kontrollimata, üliõpilane pole vahepeal teinud; kasutaja parandanud mõned lehed VUTT-is → ra_et holdouti GT VUTT-ist uuendada ENNE jaanuari evali, v7 baasjoon sama GT vastu uuesti). v7 baasjoon kogu v8 holdoutil olemas: 270 lk `data/kurrent_v7/eval/kurrent-20261124-Q8_0` + uued 93 lk allikate `gt_kontroll/kurrent-20261124-Q8_0/`. **Täistreening 4356505 sbatch'itud.**
- 07.12: **etapp 5a tehtud**: `data/kurrent_v8` Rocketis (rsync `--link-dest=../kurrent_v7`: üles 2 711 faili / 3,4 GB; metadata/holdout md5 = LOSS, 22 540 pilti). Testtöö **4356484** COMPLETED 26 min: holdout 363 välja, üle 8 192 tokeni 14 näidet välja, pikimad 7 548–8 171 tok, GPU tipumälu 28,5 GB / 141, loss langeb. Järgmine: täistreening `sbatch train_v8.sbatch` (kasutaja käsul).
- 07.12: **etapp 4 tehtud**: mkn KINNITATUD (viimane), `data/kurrent_v8` 22 540 lk / holdout 363, topelt 0/0. Järgmine: etapp 5 (Rocket).
- 07.12: mkn HTR-jäägid sõnatasemel (kasutaja: A_167_458 mudel parem; lehe CER 5,1 % ≈ mediaan → mediaan on suuresti GT viga). Kahtlane GT sõna = v7 sõnavaras (mkn-ita) puudub, mudeli sõna samas kohas ≥3×. Köiteti: A_171 3,53 %, A_167 1,36 %, A_174 1,01 %, A_158/A_148/A_110 0,7–0,9 %, A_250 0,49 %, A_351 0,18 %, A_354 0,10 %. jata.txt +47 lk: A_171 tervikuna (18) + lehed ≥ 2 % (holdoutis 0). Mõõdik näeb ainult mitte-sõnu (päris sõnaks muutunud vead jäävad) → vanad köited jäävad mürarikkamaks. mkn v8-sse **583 lk**.
- 07.12: mkn usaldusväärsus (kasutaja: A_250_169 ilma pealkirjata). Süsteemne skaneering mudeli lugemi vastu (15 008 GT rida): kontrollimata HTR-prügi GT-s 4 lehel (A_250_8 4 rida, A_148_95 lõik, A_148_18 „Conhagaa n9.“, A_250_271), puuduv pealkiri ainult A_250_169 → kõik 5 jata.txt-sse. Puuduvaid ridu muudel lehtedel ei ole (v.a juba välja jäetud 585/19). Vastupidine leid: A_351 jooksvad pealkirjad on GT-s õigesti, v7 jätab need vahele (mudeli viga).
- 07.12: mkn lehenumbrid (kasutaja: GT-s märgendamata). `fw_ylal` (üksik numbririda ülemises 15 % → `<fw>`, ka jooksva pealkirja järel) + **`jarjenr_kontroll`**: GT luges numbreid valesti (pildil „11.“ → GT „41.“, „20.“ → „90.“, „167“ → „1657“), osal puudus või oli prügi („.“, „1ch.“, „14.1.“). Oodatav nr = fail − dokumendi valdav nihe; muudetakse ainult kahe allika kokkulangemisel: järjestus + mudel (`scripts/andmed/mkn_mudeli_lehenumbrid.tsv`, v7 lugem) → parandatud 19, prügirea asemele 9, lisatud 7; järjestus + GT → pealkirjast lahku 5 („260. Br. Gregors…“); GT == mudel jääb (järjestuse katkestus); muu → välja 2. mkn **637 lk**, kõigil `<fw>`, holdout sama 20, CER mediaan 4,7 %. NB: `data/mkn_test` (eraldi eval-GT) kannab samu numbrivigu — võrreldavuse pärast puutumata.
- 07.12: mkn jata.txt: GN_A_351_00000585, GN_A_355_00000019 — pooleli transkriptsioon (allika PAGE-is 21/23 ja 17/24 rida ilma tekstita; kasutaja piste). Teisi tühjade ridadega lehti mkn-is ei ole.
- 07.12: **sbb_frauen KINNITATUD**; jata.txt 4 lk: 1841957879_00000050, 1841957429_00000012, 1841955086_00000007, 1841956589_00000008 (kasutaja piste).
- 07.12: Frauen lk nr ülemises 15 %-s → `<fw>` ka arhiivimärke („acc. Darmst. …“) järel (kasutaja: 1841956589_00000005; 13 lk said juurde). Ainult-numbriga lehed jäävad nüüd ehitusel ise välja (GT-ta leht). Frauen **177 lk**, `<fw>` 119, holdout 13 (uus valik), CER mediaan 4,4 %. Kuiv: 176 lk v8-sse.
- 07.12: Frauen jata.txt 16 lk (kasutaja: sisuliselt tühjad lehed, GT = ainult arhiivi lehenumber, 15 lk; + 1841957879_00000050 GT poolik). Frauen kuiv: 176 lk, holdout 9.
- 07.12: **sbb_fanny KINNITATUD**; jata.txt: 1878144588_00000074 (kasutaja: segadus GT-s).
- 07.12: Fanny (kasutaja piste): pööratud tekstiga lehed välja (baasjoon püsti/tagurpidi = ümbrikud, aadressiväljad, külgkiri; 92 lk, sh kasutaja 10); kirja järjekorranumber (üleval/all/küljel) → `<fw>` esimeseks (53 lk). Fanny nüüd **106 lk**, holdout 10 (uus valik), CER mediaan 6,7 %. Reapoolitus GT-s endiselt märkimata.
- 07.12: **read_bozen KINNITATUD** (kasutaja piste; lk 330 läbikriipsutus kinnitas reeglit).
- 07.12: Bozen lehenumber (kasutaja: lk 393): üksik numbririda lehe ülemises 15 %-s → `<fw>` regioonist sõltumata (varem ~20 lk `<m>N</m>`, osa tavareana keskel, „<16>“). GT `<fw>` 395/400 lehel. Holdout sama.
- 07.12: **fondue_de18 KINNITATUD** (kasutaja piste).
- 07.12: FONDUE kirjade viitetäht `litt. X.` veerisel → `<m>` (kasutaja: lk 130, 150): 10 kohta lehtedel 123–164 — üksik rida, põhirea algusse (vasakult väljaulatuv rida) või lõppu sulanud; tekstisisene „Sub litt. A.“ jääb. Holdout sama.
- 07.12: FONDUE esimene numbririda, mida pildil pole (P1120150 „11“, P1120167 „2“; P1120152 „1741“ jata-s) → ehitusel maha (`esinumber_valja`), muidu teeks v8 sellest `<fw>`. Allikas ümber ehitatud, holdout + jata.txt samad.
- 07.12: + FONDUE P1120152, vennaste u74ujs-4gn0nr → jata.txt (tsitaadimärgid osaliselt puudu; otsing: GT-s ≥3 märki vähem kui mudelil).
- 07.12: FONDUE P1120111 → jata.txt (kasutaja: GT vigane — kaunistustelt prügiread, pealkiri topelt); teistel FONDUE lehtedel sarnaseid prügiridu ei leitud.
- 07.12: **vutt_vennaste KINNITATUD** (kasutaja piste): 191 lk, holdout 17; jata.txt 6 lk (2 tsitaadimärgid + 4 piste „välja“).
- 07.12: **jata.txt** (kasutaja otsus): reaalguse tsitaadimärgid GT-st puudu → vennaste 9ekw2j, kqu2al-006; FONDUE P1120153, P1120157. Failid `data/<allikas>/jata.txt` (/data all, MITTE gitis — allika ümberehitusel säilita!). Kuiv `--koik`: 22 720 lk, holdout 361.
- 07.12: **Bozen läbikriipsutus + interlineaar** (kasutaja: lk 72): Transkribuse `textStyle strikethrough` (135 kohta / 100 lk) → tekst välja; `:sõna:` eraldi real (sisestuskoht teadmata) → leht välja (16). Bozen nüüd **384 lk**, holdout 10 (2 lehte vahetus); CER mediaan 13,0 %.
- 07.12: **Bozen veeris geomeetriast** (kasutaja küsimus lk 344): allikas regioonitüüpe ei märgi → GT-s 0 `<m>`, mudel märkis 256 lk. Nüüd põhiveerust kõrvale jääv regioon = `<m>` (304/400 lk), lühike numbriregioon üleval = `<fw>`. v7 mudeli CER mediaan 16,3 → 12,7 %; holdout sama. piste.html uuesti.
- 07.12: vennaste sulgude reeglid + `<ann>`-pole-pildil lehed välja (vt 2d), + sama-teksti topelt välja, allikas uuesti ehitatud 197 lk; õ→ō VUTT-i viga → VUTT issue #909.
- 07.12: `build_kurrent_v8.py` kirjutatud (etapp 4 skript). Ootel: piltide allalaadimine (Frauen/Fanny), v7 mudelikontroll,
  piste.html-id → kasutaja ülevaatus → `KINNITATUD` + `jata.txt` → ehitus.

### 3.4o v9 kandidaadid (alates 13.12.2026)

Taust: Riksarkiveti OOD-test (`scripts/riks_ood_eval.py`, `data/riks_ood/`): v8 15,9 % vs Riks 9,6 % (18 arhiivi lihtkeskmine; meie korpuse CER 13,3 % ei ole Riksi arvuga võrreldav — parandus 13.12 ülevaatusest);
nõrk 18.–19. saj rootsi käekiri (1723 33 %, 1824 30 %), 1654/1679 meie parem. Rootsi vihje juhises ei aita.

| allikas | olek | märkus |
|---|---|---|
| `fin_kohtud` (SSamDav/finnish-court-records-sub500, CC BY 4.0) | **ehitatud + piste OK (kasutaja 13.12)** — v9-sse | `scripts/fin_kohtud_gt.py`; 548 kärbet / ~22 900 rida, holdout 4 dok (89). Rootsi + soome, 1850–70. gt_kontroll v8 mediaan-CER 11,0 %. Ehitaja parandused pistest: `table_2` välja, ≥ 8 kõrvuti põhirida välja (märgistamata tabelid/allkirjad), vahetatud PAGE mõõdud, paragraph-tüüpi veeris → `<m>`. GT-s üksikuid toore HTR-i jälgi (förvaetningen, builjadt) — kasutaja hinnang: talutav |
| Riks `frihetstidens_utskottshandlingar`, `goteborgs_poliskammare_fore_1900` | ootab Riksarkiveti vastust (kiri 14.12) | page-level ehitaja tegemata; Göteborg kvoodiga |
| saksa sarjade kvoot (≤ 1500 lk sarja kohta) | kasutaja otsus ootel | §3.4m |

**13.12 välisülevaatus** (`docs/kurrent-v8-ulevaatus-20261213.md`) → tehtud: poolituse ühtlustus `kurrent_kuju.poolitus`
(tingimusteta nagu gt-stiil; piste `data/poolitus_piste.html` kasutaja OK 13.12), `build_kurrent_v9.py`.
**`data/kurrent_v9` (→ `/data/datasets/kurrent_v9`) EHITATUD 13.12: 23 087 lk, holdout 452 (v8 363 + fin_kohtud 89),
topelt 0/0**, MANIFEST.json (git a39018b). Poolitus 7430 lehte / 43 183 rida; Svea „<"-jäänuk 15 lk; BAASI_JATA 1 Leibniz.
Log `logs/build-kurrent-v9-20261213.log`. Pooleli: Riksi vastus, saksa kvoot. v8 vs v9 eval: mõlemad v9 holdouti (uue GT) vastu.

**Evali korratavus (13.12, `scripts/eval_korratavus.sh` + `.py` → `data/kurrent_v8/eval/korratavus.md`):** v8 :8081,
100 holdout-lehte, 3× np4 + 3× järjestikku. Korpuse CER 4,80–4,84 % (kõikumine ~0,04 pp); np4 muudab väljundit
25–33 lehel 100-st, järjestikused jooksud peaaegu deterministlikud. → v7→v8 võit 0,6 pp on päris. Ülevaataja v7 6,69 vs
6,05 kõikumine tuli muudest jooksutingimustest → evaliga koos salvestada llama.cpp versioon, lipud, räsid.

**Konteksti suuruse katse (14.12, `scripts/konteksti_katse.py --riba` → `data/konteksti_katse_riba/kokkuvote.md`):**
v8, fin_kohtud holdout 86 lk (ühe veeruga), sama juhis/skaala; kärped baasjoonte järgi ribana (polügoonivarjestusega v1
`data/konteksti_katse/` VIGANE — lõikas alapikendused). Ainult põhitekst, poolitus liidetud.

| tingimus | korpuse CER | ilma B silmuselehe (Lapinmaan 22_b) | parem/halvem kui A |
|---|---|---|---|
| A terve leht | 4,20 % | 4,23 % | — |
| A_mask põhitekst, muu valge | 3,61 % | 3,63 % | 27/33 |
| B pool lehte | 10,37 % | 3,77 % | 26/38 |
| C10 10 rida | 4,00 % | 4,02 % | 20/47 |
| D5 5 rida | 4,40 % | 4,42 % | 14/66 |
| E1 üks rida | 6,20 % | 6,22 % | 7/78 |
| E1_natiiv üks rida, oma skaala | 6,10 % | 6,12 % | 8/77 |

Järeldus: kontekst aitab, rida-realt on selgelt halvem (+2 pp, 77–78/86 lehel); ≥ 10 rida ≈ terve lehekülg. A vs A_mask
vahe tuleb Ahvenanmaa lehtedel (A 10–16 %) põhiteksti välise teksti lisamisest, mitte kontekstist. B üks silmus (1/172
kärbet, „v: v: …"). → praegune täislehe-lähenemine jääb; ribade/ridade kaupa OCR ei tasu (kooskõlas 13.12 leiuga).

### 3.5 Retsept, kui vaja korrata

**Praegu (v5, v7): Rocket H200**, `train_v7.sbatch` (= v5 retsept, `--data-dir=data/kurrent_v7`, §3.4g/k). Allolev
on LOSSi käsk ja selle `--test` numbrid on andmestiku v2 omad (02.10) — v7 õiged: holdout 270, >8192 välja 14.

`PYTHONUNBUFFERED=1 venv/bin/python scripts/train_kurrent.py --16bit` (alates 02.10; ilma PYTHONUNBUFFERED-ita jääb `| tee` logis loss puhvrisse; 29.08 jooks oli
ilma lippudeta, 4-bit) — muud vaikeväärtused
on õiged (baas `unsloth/Qwen3.5-9B`, r=64). `--test` peab näitama:
`Lähtepunkt: unsloth/Qwen3.5-9B`, `LoRA rank: 64`, `Holdout: 133`,
`Andmestik: 18773` + `Baasi laadimine: bf16` (andmestik v2, 02.10.2026, 2 liiga pikka välja; enne `Holdout: 73`, `Andmestik: 16971`). Kui ei näita — **peatu**.

Checkpointimine: `save_steps=250` (~2 h), `save_total_limit=3`, iga epohhi lõpus
rotatsioonist väljas `epohh-N-adapter/`. `--resume` leiab viimase checkpointi ise
ja **jätkab vana kuupäevatempliga** (jooks ületab südaöö).

Enne treeningut **kolm teenust maha** (`ocr-service llama-server-print
llama-server-hand`) — ainult `ocr-service` ei ole piisav, GPU-l on ka kaks
llama-serverit (~25 GB).

~~Kosmeetiline andmeviga (puuduv `allikas`-veerg)~~ — v4-s parandatud, kõigil 18 846 real 3 veergu (06.10).

---

## 4. Trükimudel `print-base-r64-mi-vl-20261006` (tootmises 06.10)

**Hindamine 06.10** (`logs/truki-v2-eval-20261006-0856.log`, skript `scripts/truki_v2_eval.sh`,
Q8_0 vana vs uus, kumbki oma juhisega): holdout `cer_plain` 0,8 = 0,8 %, `<m>` F1 0,81 → 0,85,
m_CER 9,8 → 8,1 %; Menii GGUF (`scripts/menii_gguf.py`) `<m>` 204 → 261, lehti 9 → 11/13
(0027/0029: 0 → 38/35); lühend makroniga (tildeid 0); Toores 205 lk loope 7 = 7.
**CER märgendusega 1,5 → 3,1 %** — kolm lehte, kus kursiivne põhitekst läheb `<i>`-sse, GT-s
mitte (pildil ongi kursiiv). v2-s valdavalt-`<i>`-põhitekstiga lehti 91 → 183 (43 → 69 teost):
VUTT-i konventsioon ebaühtlane, otsus kasutajal. Vahetus `scripts/truki_v2_tootmisse.sh`.

### 4.0 Eelmine: `print-base-r64-mi-vl-20260828`

Eelkäija `print-base-r64-20260827` võit oli päris (CER 5,0 → 2,0 %, `<m>`
75 → 170, `<cs>` 1 → 16), **aga katse oli neljakordselt confounded**: korraga
muutus (a) baas vs 1. etapi adapter, (b) r=16 → r=64, (c) +1 500 lk, (d)
`clean_markup` muudatused. „Suurem r on parem" **ei ole** sellest järeldatav.

Praeguse mudeli lisavõit tuli märgenduskatvusest (§2.3). Kasutaja hinnang
tootmises: käegakatsutavalt parem kui vana.

**Järelejäänud vealiik: `<i>` võidab `<m>` üle.** Menii lehtedel
0025/0027/0029/0037 loeb mudel veeru rida-realt välja ja paneb iga rea `<i>`-sse,
aga väline `<m>` jääb panemata. Sama neli lehte nullis **mõlemal mootoril**, ehk
see on mudeli, mitte ahela omadus. Kandidaat järgmiseks katseks.

**Treeningandmed on makroniga (05.10.2026, VUTT ADR 0062 / #533 samm 4).**
`data/lehekyljed` (mõlemad CSV-d) ja `data/vutt` läbisid `scripts/lyhend_makron_trukk.py`:
tilde → makron, prügi (U+E8BF → `q;`, U+F1A7 → `I`, kombineeriv märk rea alguses,
kreeka tilde → U+0342), kõik NFC. `build_vutt_dataset.py` teeb sama igal uuel ehitusel
(keelevalvur est/spa/por), `eval_print.py` võrdsustab tilde ja makroni.
**Järgmise trükitreeningu päeval** muuda `scripts/prompt.py` `INSTRUCTION`-is rida
„ũ, ñ, õ – keep as is (tilde preserved)" → lühendusmärk = makron — KOOS mudeliga (§3.3),
mitte varem. Detailid: `truki-andmestikud.md`.

**Järgmise trükitreeningu andmestik `data/vutt_v2` (05.10.2026)** — snapshot
`20261005T001501Z`, `--type print --keep-m-italics`: **1 488 lehte** (vana 1 120 + 368 uut,
vanad kõik alles, holdout 20/20 sama tekstiga). Uutel lehtedel on märgendus tihedam:
`<m>` 73 % lehtedest (vanadel 47 %), `<cs>` 25 % (17 %). Ehitaja rakendab
`lyhend_makron_trukk.puhasta`-t (makron + prügi), tildet/prügi ei ole.
Vahetus käsitsi treeningupäeval: `data/vutt` → `data/vutt_v1`, `vutt_v2` → `vutt`
(vii `eval/` ja `reocr/` kaasa — eval_print loeb `data/vutt/...`). Enne treeningut:
GT-kontroll 368 uuel lehel tootmismudeliga (GPU vaba pärast Kurrendi GT-kontrolli).

---

## 5. Mõõteriistad

| skript | mida mõõdab | lõks |
|---|---|---|
| `scripts/eval_print.py` | 20 GT-lehte: CER, `cer_plain`, `<m>` recall/F1 | `--keep-m-italics` peab vastama treeningule, muidu vale GT |
| `scripts/menii_probe.py` | 13 Menii lehte, treeninguga sama ahel | **see on trükipoole sihtmõõt**, mitte holdout |
| `scripts/reocr_vutt.py` | ~147 VUTT „Toores" lehte | GT-d EI OLE, ainult teine arvamus; nimekiri kasvab, ajalooline võrreldavus katki |
| `scripts/eval_kurrent.py` | Kurrendi holdout (`--data-dir`; v7: 270 lk, segmendid sh VUTT-i allikad ja eesti) | mõõdab GT tavasid: tava erinevus = CER (`taitekriips`, ſ, makron samastatud) |
| `scripts/mkn_test.py` + `mkn_tavad.py` | Herrnhuti 20 lk (`data/mkn_test`), treeningus nägemata sihtmaterjal | GT-s vigu (§3.4m); `mkn_tavad` samastab ka I/J, ¬/-, jooksva päise |

**Mõlemad holdoutid on osaliselt pimedad.** Trükipoolel on ta küllastunud
(`<m>` 170/185) — edasine paranemine on mõõdetav ainult Menii peal.
Käsikirjapoolel ei sisaldanud ta kuni v6-ni VUTT-i žanre; v7-s on Klinger, Kantiana, jbc88t ja eesti (ra_et, jogever).

**Iga jooks jätab tingimused faili** `<väljundikaust>/run.json` — kiirusnumbrit
ei tohi mälu järgi tsiteerida.

---

## 6. Lahtised küsimused, järjekorras

1. ~~**Käsikirjamudeli katsetamine**~~ — ammu tootmises (v5 alates 14.10, §1).
2. **`<i>` võidab `<m>` üle** (§4) — trükipoole järgmine katse.
3. **`<m>` märgendust juurde** — ainus päris allikas on VUTT-is märgendamine.
   Menii 58 „Toores" lehte on treeningust täiesti väljas. Inimtöö, mitte GPU.
4. **Holdouti laiendamine VUTT-i materjaliga** (§3.4) — muidu ei mõõda me seda,
   mida päriselt kasutame. **Osaliselt tehtud:** v7 holdoutis Klinger, Kantiana, jbc88t, eesti; Herrnhuti test
   (§3.4m p 0b); v8: ra_et holdout VUTT-ist (§3.4m p 5c).
5. **Loobituvastust on kaks koopiat ja need on lahku jooksnud.**
   `scripts/loop_detect.py`: `max_period=30, min_reps=3` (kalibreeritud 438
   Kurrendi väljundil, 0 valehäiret). Teenuse `LoopStopper`
   (`kataloogi-jalgimine-ja-ocr.py:421–422`): `max_period=20, min_reps=16` —
   vana piir, mis ei püüa mõõdetud 26-sõnalist loopi. HTTP-tee kutsub juba
   `loop_detect.is_looped()`-i, transformersi-tee jookseb oma koopial.
   Lahendus: lülitada `LoopStopper` mooduli konstantidele.
   **Nüüd mõõdetud vajadus, mitte teoreetiline** (§3.2).
6. **`bullinger_autoren` regressioon** (§3.2) — 9 lehte silmaga üle vaadata.
   **04.10:** põhjus leitud — osaline GT (tühjad TextLine-id + vale XML-versioon), §3.4d.
7. **`train_on_responses_only` A/B** — praegu treenitakse 813-tokenist juhist
   kaasa; mediaanlehel ~67 % treenitud tokenitest.
   **PLAANIS ööl 06.→07.10** (kasutaja otsus 06.10): A = `print-base-r64-mi-vl-20261006`
   (treenitud 06.10 öösel, vana retsept, andmed `data/vutt` v2 + makron), B = SAMA käsk ja
   SAMAD andmed, ainult `train_markup.py` collatorisse `train_on_responses_only=True`,
   `instruction_part="<|im_start|>user\n"`, `response_part="<|im_start|>assistant\n"`
   (nagu `train_kurrent.py` 325–327). Ainus muutuja = mask. B vajab eraldi nime (muidu
   sama `DATE_STAMP`-i loogika annab uue kuupäeva, aga `_LIIK` sama — lisa nt `-ro`).
   Makronireegel juhises: `logs/prompt-makron-20261006.patch` (B-l sama juhis kui A-l).
   Võrdle holdouti CER/`cer_plain`/`<m>` ja Menii sondi, mitte kadu.
8. **Tühjad/hõredad lehed** — trükikomplektis 0 näidet, juhis lubab
   `[tühi lehekülg]`. Kurrendi poolel juba tehtud.
9. **`finish_reason == "length"`** jääb kliendis kontrollimata → kärbitud leht
   kirjutatakse vaikselt tervena.
10. **`reocr_vutt.py` transformersi backend + nimekirja külmutamine.**

11. **Treeningmaterjali kvaliteedikontroll (Kurrent).** Leitud 02.10: sama pilt
    eri ID-de ja eri GT-ga, osa GT-st rämps-HTR (`bullinger_autoren`, vt §3.4c
    „Holdouti kontroll"). Automaatselt saab leida KANDIDAADID, otsus jääb
    inimesele: (a) pildiräsi → vastuolulised GT-d (odav, kohe tehtav);
    (b) sõnade kehtivus / tähe-n-grammi skoor → rämps-GT (odav, CPU);
    (c) mudel üle treeningkomplekti, kõrge CER GT vastu = raske leht VÕI vale
    GT → ülevaatusjärjekord (~8 h GPU, alles pärast treeningut).
    **Kasutaja valik 02.10: tee (c)** — eesmärk ei ole ideaalne GT, vaid
    vigaste ja täiesti kontrollimata lehtede väljafiltreerimine.
    **04.10:** jooks käib (`scripts/gt_kontroll.py`, ~25 h, lõpp ~05.10 17:00).
    Vahetulemusest leitud süsteemne viga → §3.4d, andmestik v4. Pärast jooksu:
    allikate kaupa näidised üle, siis kandidaadid v4-st välja.

12. **Masina koristus pärast Kurrendi v4 treeningut** (09.10 kokku lepitud):
    (a) ~~`~/_kustutamiseks_20261002/hf_cache/` (85 GB, toor-XML)~~ kustutatud 11.10; (b) vahemälud `~/.cache/pip` 25 GB, `~/.cache/uv` 16 GB,
    `~/.cache/huggingface` muu kui `models--unsloth--Qwen3.5-9B` (baasmudel,
    JÄÄB); (c) kasutaja otsustab: `qwen-treening`, `~/kraken-test`, `~/.pyenv`,
    väikesed `ERR-rel`, `pagexml-to-alto`, `jaanson`, `trocr`, `AUTO-OCR`,
    `gemini-cli`, `~/.paddlex`; (d) draiver 595-open (§1.2).
    Tehtud 09.10: `disp`, `tartu-acad`, `vanad - VUTT…`, `HTRflow-riksarkivet`,
    `EstLLM-finetune` kustutatud (279 GB); CUDA koristus §1.2.

13. **Kurrendi v5 andmestik** — **EHITATUD 12.10 (§3.4f), TOOTMISES 14.10 (§3.4g); v6 ehitatud 14.10 (§3.4h)** (allikad a–d sees; Klinger =
    `klinger_gt_vutt`, mitte allolev automaatklapitus). Algne kirje (10.10,
    v4 treeningu ajal). Järgmine Kurrendi ehitus = v4 + järgmised allikad:
    (a) **Leibniz clean** 248 lk, `DenisaBumba/htr_leibniz_dataset_v1`, CC BY 4.0;
    (b) **Gwalther** 142 lk, Zenodo 4780947, CC BY-NC 4.0;
    (c) **Leibniz val** 27 lk → **10 ladina holdout-lehte** (eraldi alam-CER), **17 treeningusse**
        (kasutaja 10.10: 27 on väärtusliku materjali jaoks liiga palju). Valik ehitusel
        fikseeritud seemnega, eri dokumentidest, ainult ladina lehed; nimekiri kirja.
    Toorikud `data/raw_xml/leibniz` + `gwalther` (gitis EI OLE — ära koorista §12 käigus),
    audit `scripts/audit_ladina.py`, detailid ja ehitusel lahendada (`MarginTextZone`,
    `DigitizationArtefactZone` välja, `MAX_SEQ = 8192` ületavad lehed):
    `kurrent-andmestikud.md` „Ladina käsikirja auk (2026-10-09)".
    Ehitusskript on kirjutamata. Enne treeningut veel: VUTT-i oma ladina eval
    (Fischeri kirjad, 15–20 lk käsitsi parandatud); Klingeri käsi (VUTT #576,
    Riegeri klapitus + Valmis-aadresslehed) — kui valmis, samasse ehitusse.
    (d) **Klingeri klapitus** (11.10): `data/rieger/klapitus/klinger_gt/` — 21 lk / 385 rida,
        `allikas=klinger_rieger`, `holdout.txt` 5 lk kirja kaupa (Klingeri eval; GT automaatne →
        enne evali käsitsi üle vaadata). Allikad: köide t9zd42 (ADA 10062/7822, 65 kirja) + 671arc +
        05nctg; 1816. a üksikkirjade teosed on SAMA skaneering mis t9zd42 → dedubleeritud.
        Värav τ=0,6 + vahe ≤5 + ilma Riegeri kuupäevareata (ka kirja lõpus) + ilma toimetaja
        nurksulgudeta + ≥6 rida (aadresslehed välja). Servaread välja — kasutaja otsus „vaatame hiljem".

14. **v6 lahtised (14.10):** (a) aaeb part-2 (`…_4428135_…`, 68 lk) GT kvaliteet kahtlane — erineva
    tekstiga duplikaadid välja, ülejäänud sarja lehed sees; (b) leheküljenumbrid lähevad `<m>`-i — **LAHENDATUD 24.11 (kasutaja otsus A):** v7-s on lehenumber
    `<fw>…</fw>` esimese reana (VUTT ADR 0070). `build_kurrent_v7.fw_kuju` teisendab kõigis allikates lehe alguse
    numbrirea (tavarida/`<m>`; N+1 ja N+2 hiljem = nummerdus, jääb; spreadi parema lehe N+1 samuti `<fw>`),
    ra_et geomeetriast; `KURRENT_INSTRUCTION_V7` p 8; train/eval_kurrent V7; eval CER `<fw>` maha.
    **Tootmisse viies** teenus + reocr_vutt.py samal ajal V7-le;
    (c) vasaku lehe veeris on lähte-XML-is osaliselt transkribeerimata (bergskoll 12729, trolldom 14172,
    14725, 14776) — pildipõhine kontroll; (d) interlineaari teadaolevad vead (eelmise rea ületäie sõna,
    päiseread); (e) ladina materjali juurde (kasutaja 14.10) — 22.11: praegu ainult statuudid (jbc88t, §3.4i).

15. ~~**v7 andmestik — ehitus ootab (22.11)**~~ — **EHITATUD 24.11, treening käib (§3.4k).** Allolev on 22.11 seis.
    Kõik detailid §3.4i.
    v6 (17 812: xix_read topelt + 389 gt_puudu eemaldatud) − vana `klinger_vutt` 92 + `klinger_vutt` 155 + `kantiana_vutt` 388
    + `vasar_jbc88t` 32. Reegel: VUTT „Valmis" = treeningus; enne ehitust `kontrolli_topelt.py` 0/0.
    Rocket: `ssh -o BatchMode=yes hpc_vutt_meelisfriedenthal@rocket.hpc.ut.ee` (rate limit → üks sessioon).
    **Ootab:** Rahvusarhiivi vastust eestikeelse GT kohta (p 17) — kasutaja tahab eesti materjali v7-sse.
    **Tegevusjuhend vastuse järel: §3.4k** (`scripts/build_kurrent_v7.py`, `scripts/page_gt.py`; kuivkäivitus 22.11: 18 527 lk).
    22.11: esimene eestikeelne allikas olemas — `jogever_ilias` 232 lk / 5161 rida (Jõgeveri Iliase tõlge, 7 laulu, VUTT-i varasem Transkribuse töö).
    Käsitsi VUTT-is: „Klingeri ülevaatus" 42, „Kantiana ülevaatus" 123, jbc88t lk 36/38/39; skriptiga
    „Valmis" lehed (Klinger 63, Kantiana 388, jbc88t 32) pisteliselt üle. Klingeri Morgensterni 80 Riegeri
    vasteta lehte said v5 lugemi (t9zd42-118 tsükkel → v4) — ainult käsitsi. Ladina: ainult statuudid (jbc88t).
16. **Alusmudeli kandidaadid (#858, 21.11):** Inkling 2 Mini null-lasuna trükis 8,8 % (Qwen alus 94,8 %,
    meie 0,4 %), kurrendis kõlbmatu 89,8 % (Qwen alus 54,6 %, meie 2,5 %) — null-lask ei ennusta
    peenhäälestust; treenitavus 5090-l teadmata, kaks Inklingut 32 GB-sse ei mahu. llama.cpp LoRA-adapter
    vs liidetud GGUF: 5,1 vs 4,4 s/lk (+16 %), CER sama; Qwen 3.5 LoRA teisendus vajab upstream
    `convert_lora_to_gguf.py`. SenseNova-Loop-9B vaadatud, praegu ei ole kandidaat. Jälgida.

17. **Eesti keel (22.11):** treeningmaterjalis praktiliselt puudub. **LAHENDATUD 23.11:** Rahvusarhiiv avaldas GT
    CC0-na (HF `Rahvusarhiiv/et_handwriting_complete`) → `ra_et` v7-s (§3.4k); allolev on ajalugu. Transkribuse „Estonian Court Records 19thC"
    (Rahvusarhiiv, 176 lk, Uue-Põltsamaa vallakohus 1852–64, mudel 48361 CER 4,1 %) on „View only", taaskasutus keelatud.
    Piloot vallakohtute ühistranskribeerimisega (`data/vallakohus/piloot/LOEMIND.md`): meie mudel eesti keelel
    ~20–25 % CER, transkriptsioon ilma vormi/päise/kohtunike/allkirjadeta → segu-GT praegu ei kõlba. Tee: küsida
    Rahvusarhiivilt GT + luba (vallakohtute tekstid, Saaga pildid) → treening → piloot uuesti.
    **22.11 kiri saadetud** Rahvusarhiivi (Helen Rohtmets, palve vahendada): (1) Transkribuse 176 lk GT PAGE XML
    + pildid, (2) luba vallakohtute transkriptsioonid + Saaga pildid treeninguks. Vastu pakutud: treenitud mudel /
    masintranskriptsioonid ja meie treeningmaterjal (VUTT-is niikuinii avalik). **Kasutaja soov: vähemalt natuke
    eestikeelset materjali v7-sse** → v7 ehitus ootab vastust; GT tulekul: PAGE XML → kurrendi kuju (¬, <m>/<add>),
    struktuurikontroll + topelt, holdouti üks dokumendiosa eraldi (eesti alam-CER).

Punktid 5, 7, 9, 10 pärinevad
`docs/arhiiv/treening-ja-inferentsi-koodi-ulevaade-20260828.md`-st.
